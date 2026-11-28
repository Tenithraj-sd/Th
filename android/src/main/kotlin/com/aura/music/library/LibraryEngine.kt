package com.aura.music.library

import java.io.File
import java.io.FileOutputStream

/** What the engine needs from the phone. Android implements it with [MediaStoreReader]; tests use a fake. */
interface LibrarySource {
    fun generation(): Long                                   // -1 when unsupported
    fun volumes(): Set<String>                               // volumes mounted right now
    fun readAll(onProgress: ((Int) -> Unit)?): List<DiskFile>
    fun head(uri: String): ByteArray?                        // first 64 KB for fingerprints
}
/** Cover extraction. Returns the art key, or null if the file has no cover. */
interface ArtPort { fun extract(uri: String): String? }

/** Small change set for the UI. Booleans are ints on the wire; tracks are UI-shaped maps (see [LibraryEngine.ui]). */
class Delta(val seq: Long, val added: List<Map<String, Any?>>, val updated: List<Map<String, Any?>>, val removedIds: List<String>) {
    val isEmpty: Boolean get() = added.isEmpty() && updated.isEmpty() && removedIds.isEmpty()
    fun toMap(): Map<String, Any?> = linkedMapOf("seq" to seq, "added" to added, "updated" to updated, "removedIds" to removedIds)
}
class OpenResult(val seq: Long, val generation: Long, val trackCount: Int, val report: LoadReport)
class ScanOutcome(val skipped: Boolean, val note: String?, val result: ScanResult?, val delta: Delta?)
class DeleteRequest(val ids: List<String>, val uris: List<String>)
class IntegrityReport(
    val duplicatePaths: List<String>, val danglingFavorites: Int, val danglingPlaylistItems: Int,
    val danglingRecents: Int, val missingArt: Int, val repaired: Boolean
) {
    val ok: Boolean get() = duplicatePaths.isEmpty() && danglingFavorites + danglingPlaylistItems + danglingRecents + missingArt == 0
}

/**
 * The single writer. Call every method from ONE thread (the plugin wraps it in a single-thread executor).
 * Every public mutation = one MetaStore commit (all-or-nothing) + the user.json cascade + one [Delta].
 *
 * Collection semantics (plan §5.1): collection = MediaStore audio − removed − tombstoned.
 *   hide    -> state=removed (file untouched, reversible)
 *   delete  -> separate, confirmed, destructive (requestDelete / completeDelete)
 */
class LibraryEngine(
    val store: TrackStore,
    val user: UserStore,
    private val source: LibrarySource,
    private val art: ArtPort? = null,
    private val artStore: ArtStore? = null,
    private val clock: () -> Long = { System.currentTimeMillis() / 1000 }
) {
    var listener: ((Delta) -> Unit)? = null

    companion object {
        val EDIT_STRINGS = setOf("title", "artist", "album", "albumArtist", "genre", "composer", "lyricist")
        const val TEXT_VER = 1                       // bump to read every file's text tags (title, singers, composer, lyricist...) again once
        val EDIT_NUMBERS = setOf("year", "trackNo", "discNo")
        const val NO_ART = ""            // art == "" means "checked, the file has no cover"; null means "not tried yet"
    }

    // ───────────────────────────── open / views ─────────────────────────────

    fun open(): OpenResult {
        val report = store.load()
        user.trackInfo = { id -> store.tracks[id]?.let { t -> linkedMapOf<String, Any?>("title" to t.title, "artist" to t.artist, "album" to t.album, "albumArtist" to t.albumArtist, "duration" to t.tags.duration) } }
        user.load()
        return OpenResult(store.seq, store.generation, store.tracks.size, report)
    }

    /** UI shape of a track (effective values already applied). */
    fun ui(t: Track): Map<String, Any?> = linkedMapOf(
        "id" to t.id, "title" to t.title, "artist" to t.artist, "album" to t.album, "albumArtist" to t.albumArtist,
        "artists" to t.artists, "albumKey" to t.albumKey, "year" to t.year, "trackNo" to t.trackNo, "discNo" to t.discNo,
        "genre" to t.genre, "composer" to t.composer, "lyricist" to t.lyricist, "duration" to t.tags.duration, "format" to t.tags.format, "bitrate" to t.tags.bitrate,
        "state" to t.state, "size" to t.loc.size, "src" to t.loc.uri, "art" to (t.art?.takeIf { it.isNotEmpty() }),
        "addedAt" to t.addedAt, "playCount" to t.playCount, "lastPlayed" to t.lastPlayed, "lyrics" to t.lyricsKind,
        "edits" to t.edits.keys.toList(),                       // which fields the user edited (for the Edit tags screen)
        "tagv" to (if (t.edits.isEmpty()) null else mapOf<String, Any?>(      // what the file says, only sent for edited tracks
            "title" to t.tags.title, "artist" to t.tags.artist, "album" to t.tags.album, "year" to t.tags.year,
            "composer" to t.tags.composer, "lyricist" to t.tags.lyricist, "genre" to t.tags.genre))
    )

    /** Everything the UI shows: active + missing (greyed). Removed tracks live in [trash]. */
    fun visibleTracks(): List<Map<String, Any?>> = store.tracks.values.filter { it.state != TrackState.REMOVED }.map(::ui)
    fun trash(): List<Map<String, Any?>> = store.tracks.values.filter { it.state == TrackState.REMOVED }.map(::ui)

    /** Fast-boot file for the WebView (served via convertFileSrc): {seq, generation, tracks:[...]}. Atomic write. */
    fun writeUiSnapshot(dest: File) {
        val body = Json.stringify(linkedMapOf("seq" to store.seq, "generation" to store.generation, "tracks" to visibleTracks()))
        dest.parentFile?.mkdirs()
        val tmp = File(dest.parentFile, dest.name + ".tmp")
        FileOutputStream(tmp).use { it.write(body.toByteArray(Charsets.UTF_8)); it.flush(); it.fd.sync() }
        if (!tmp.renameTo(dest)) { dest.delete(); tmp.renameTo(dest) }
    }

    fun albumTrackIds(albumKey: String): List<String> =
        store.tracks.values.filter { it.state != TrackState.REMOVED && it.albumKey == albumKey }.map { it.id }

    // ───────────────────────────── core mutate ─────────────────────────────

    private fun touched(op: Op): String? = when (op) {
        is Op.Put -> op.track.id; is Op.Edit -> op.id; is Op.SetState -> op.id; is Op.Delete -> op.id; is Op.Played -> op.id
        else -> null
    }

    /** Commit [ops] as one batch and describe what changed for the UI. */
    private fun mutate(ops: List<Op>): Delta {
        if (ops.isEmpty()) return Delta(store.seq, emptyList(), emptyList(), emptyList())
        val ids = LinkedHashSet<String>(); ops.forEach { o -> touched(o)?.let { ids.add(it) } }
        val before = ids.associateWith { id -> store.tracks[id]?.let { it.state != TrackState.REMOVED } == true }
        store.commit(ops)
        val added = ArrayList<Map<String, Any?>>(); val updated = ArrayList<Map<String, Any?>>(); val removed = ArrayList<String>()
        for (id in ids) {
            val t = store.tracks[id]; val visible = t != null && t.state != TrackState.REMOVED; val was = before[id] == true
            when {
                visible && !was -> added.add(ui(t!!))
                visible && was -> updated.add(ui(t!!))
                !visible && was -> removed.add(id)
            }
        }
        // Always notify: every commit advances seq by exactly 1, so the UI can detect a missed event (seq gap) reliably.
        return Delta(store.seq, added, updated, removed).also { listener?.invoke(it) }
    }

    // ───────────────────────────── scan / ingest ─────────────────────────────

    fun scan(full: Boolean = false, onProgress: ((Int) -> Unit)? = null): ScanOutcome {
        val gen = source.generation()
        if (!full && ScanPolicy.canSkip(store.generation, gen)) { if (store.tracks.isNotEmpty()) store.scanned = true; return ScanOutcome(true, "generation unchanged", null, null) }
        val disk = source.readAll(onProgress)
        if (!full && disk.isEmpty() && store.tracks.isNotEmpty())
            return ScanOutcome(true, "MediaStore returned nothing; not marking the whole library missing (run a full scan to force)", null, null)

        val r = ScanDiff.diff(disk, store.tracks.values, store.tombstones.keys, clock()) { f ->
            source.head(f.uri)?.let { Fingerprint.of(it, f.size) }
        }
        // A track whose file is gone from a volume that is mounted now is deleted from the database (library.db).
        // Tracks on a volume that is not mounted (SD card out) stay as "missing", so favorites and playlists survive.
        val present = source.volumes()
        val ops = ArrayList<Op>(); val purge = HashSet<String>()
        for (op in r.ops) {
            if (op is Op.SetState && op.state == TrackState.MISSING) {
                val t = store.tracks[op.id]
                if (t != null && t.loc.vol in present) { ops.add(Op.Delete(op.id, false)); purge.add(op.id); continue }
            }
            ops.add(op)
        }
        // A tombstone only matters while the file is still on the phone. Drop stale ones, but only for volumes that
        // are mounted now (an SD card that is out must not release its tombstones).
        val diskKeys = HashSet<String>(disk.size * 2).also { s -> disk.forEach { s.add(it.key) } }
        store.tombstones.values.filter { it.vol in present && it.key !in diskKeys }.forEach { ops.add(Op.DropTombstone(it.key)) }
        if (gen != store.generation) ops.add(Op.SetGeneration(gen))
        val delta = mutate(ops)
        // A scan never touches favorites / playlists: ids of tracks no longer on disk stay in the user data (harmless, the UI skips
        // unknown ids) so they come back if the file returns. Only explicit user actions remove entries.
        if (store.tracks.isNotEmpty()) store.scanned = true
        return ScanOutcome(false, null, r, delta)
    }

    /**
     * The player could not find these files: delete their records from the database (no tombstone, so a later
     * rescan adopts a file again if it comes back) and drop them from favorites, playlists and recents.
     */
    fun forget(ids: Collection<String>): Delta {
        val targets = ids.distinct().filter { store.tracks.containsKey(it) }
        if (targets.isEmpty()) return Delta(store.seq, emptyList(), emptyList(), emptyList())
        val d = mutate(targets.map { Op.Delete(it, false) })
        // not a user action (the player merely failed to open the file): favorites and playlists keep the ids
        return d
    }

    /**
     * Explicitly chosen files (picker / SAF folder). Unlike a scan, nothing else is marked missing.
     * A removed track at the same path is restored (same id); a tombstoned path is adopted again.
     */
    fun ingest(files: List<DiskFile>): Delta {
        val byKey = HashMap<String, Track>(); store.tracks.values.forEach { byKey[it.loc.key] = it }
        val ids = HashSet<String>(); store.tracks.keys.forEach { ids.add(it) }
        val ops = ArrayList<Op>(); val seen = HashSet<String>()
        for (f in files) {
            if (!seen.add(f.key)) continue
            val t = byKey[f.key]
            if (t != null) {
                val c = t.copy(); c.loc = Loc(f.vol, f.rel, f.uri, f.size, f.mtime)
                if (t.loc.size != f.size || t.loc.mtime != f.mtime) { c.tags = f.tags.also { it.composer = t.tags.composer; it.lyricist = t.tags.lyricist }; c.fp = null; c.textVer = 0 }
                c.state = TrackState.ACTIVE; c.removedAt = null
                ops.add(Op.Put(c))
            } else {
                val id = Ids.mint(f.vol, f.rel) { it in ids }; ids.add(id)
                val fp = source.head(f.uri)?.let { Fingerprint.of(it, f.size) }
                ops.add(Op.Put(Track(id, TrackState.ACTIVE, Loc(f.vol, f.rel, f.uri, f.size, f.mtime), f.tags, fp = fp, addedAt = clock())))
            }
        }
        return mutate(ops)
    }

    /** Background covers for tracks not tried yet; call repeatedly until [pendingArt] is 0. */
    fun extractArt(max: Int = 200): Delta {
        val a = art ?: return Delta(store.seq, emptyList(), emptyList(), emptyList())
        val ops = store.tracks.values.filter { it.art == null && it.state != TrackState.REMOVED }.take(max).map { t ->
            Op.Put(t.copy().also { c -> c.art = a.extract(t.loc.uri) ?: NO_ART })
        }
        return mutate(ops)
    }
    /** Lyrics probing result. kind = lrc|text|none, src = sidecar|embedded|user, "" = checked, nothing found (null = not tried yet). */
    fun setLyrics(info: Map<String, Pair<String, String?>>): Delta =
        mutate(info.mapNotNull { (id, v) ->
            val t = store.tracks[id] ?: return@mapNotNull null
            if (t.lyricsKind == v.first && t.lyricsSrc == v.second) null
            else Op.Put(t.copy().also { c -> c.lyricsKind = v.first; c.lyricsSrc = v.second })
        })
    /**
     * Text tags read from INSIDE the audio file. A value the file does not carry never erases what MediaStore gave
     * (blank = keep). One commit for the whole batch. [TextTags.read] false = the file could not be opened: try again later.
     */
    fun setText(info: Map<String, TextTags>): Delta =
        mutate(info.mapNotNull { (id, x) ->
            val t = store.tracks[id] ?: return@mapNotNull null
            val c = t.copy()
            if (x.title.isNotBlank()) c.tags.title = x.title
            if (x.artists.isNotEmpty()) c.tags.artist = x.artists.joinToString(", ")
            if (x.album.isNotBlank()) c.tags.album = x.album
            if (x.year in 1000..9999) c.tags.year = x.year
            c.tags.composer = x.composer          // these two exist only in the file: blank really means "none"
            c.tags.lyricist = x.lyricist
            c.textVer = TEXT_VER
            Op.Put(c)
        })
    fun pendingText(): Int = store.tracks.values.count { it.textVer < TEXT_VER && it.state != TrackState.REMOVED }

    /** After the tag reader improved: songs that were once marked "no cover" / "no lyrics" are looked at again. */
    fun resetProbes(): Delta {
        val ops = store.tracks.values.filter { it.state != TrackState.REMOVED && (it.art == NO_ART || it.lyricsSrc == "") }.map { t ->
            Op.Put(t.copy().also { c -> if (c.art == NO_ART) c.art = null; if (c.lyricsSrc == "") c.lyricsSrc = null })
        }
        return mutate(ops)
    }
    /** A lyrics folder was just added: songs that had none are probed again (the new folder may hold their .lrc files). */
    fun reprobeLyrics(): Delta = mutate(store.tracks.values.filter { it.state != TrackState.REMOVED && it.lyricsSrc == "" }.map { t ->
        Op.Put(t.copy().also { c -> c.lyricsSrc = null })
    })
    fun pendingLyrics(): Int = store.tracks.values.count { it.lyricsSrc == null && it.state != TrackState.REMOVED }
    fun trashCount(): Int = store.tracks.values.count { it.state == TrackState.REMOVED }

    fun pendingArt(): Int = if (art == null) 0 else store.tracks.values.count { it.art == null && it.state != TrackState.REMOVED }

    fun notePlayed(id: String): Delta =
        if (store.tracks.containsKey(id)) mutate(listOf(Op.Played(id, clock()))) else Delta(store.seq, emptyList(), emptyList(), emptyList())

    // ───────────────────────────── edit ─────────────────────────────

    /** Writes only to edits{}. A null (or blank string) value clears that edit. Whole call = one batch. */
    fun edit(ids: Collection<String>, patch: Map<String, Any?>): Delta {
        val clean = LinkedHashMap<String, Any?>()
        for ((k, v) in patch) when (k) {
            in EDIT_STRINGS -> clean[k] = when (v) { null -> null; is String -> if (v == EDIT_CLEARED) EDIT_CLEARED else v.trim().ifEmpty { null }; else -> throw IllegalArgumentException("$k must be text") }
            in EDIT_NUMBERS -> clean[k] = when (v) { null -> null; is Number -> v.toLong(); else -> throw IllegalArgumentException("$k must be a number") }
            else -> throw IllegalArgumentException("not editable: $k")
        }
        require(clean.isNotEmpty()) { "empty patch" }
        return mutate(ids.distinct().filter { store.tracks.containsKey(it) }.map { Op.Edit(it, clean) })
    }

    /** "Reset to file tags". */
    fun resetEdits(ids: Collection<String>): Delta = edit(ids, (EDIT_STRINGS + EDIT_NUMBERS).associateWith { null })

    // ───────────────────────────── remove / restore / trash / delete ─────────────────────────────

    /** Remove from collection: hide only, file stays on the phone, reversible. */
    fun hide(ids: Collection<String>): Delta {
        val now = clock()
        val targets = ids.distinct().filter { store.tracks[it]?.state.let { s -> s != null && s != TrackState.REMOVED } }
        val d = mutate(targets.map { Op.SetState(it, TrackState.REMOVED, now) })
        if (targets.isNotEmpty()) {
            // favorites and playlists keep the id so Restore brings everything back; recents drop it immediately
            user.removeFromRecents(targets.toSet()); user.save()
        }
        return d
    }

    fun removeAlbum(albumKey: String): Delta = hide(albumTrackIds(albumKey))

    fun restore(ids: Collection<String>): Delta =
        mutate(ids.distinct().filter { store.tracks[it]?.state == TrackState.REMOVED }.map { Op.SetState(it, TrackState.ACTIVE, null) })

    /** Drop trashed records but keep a tombstone {vol,rel} so the next scan cannot bring them back. */
    fun emptyTrash(): Int {
        val ids = store.tracks.values.filter { it.state == TrackState.REMOVED }.map { it.id }
        if (ids.isEmpty()) return 0
        mutate(ids.map { Op.Delete(it, tombstone = true) })
        user.dropIds(ids.toSet()); user.save()
        return ids.size
    }

    /** Step 1 of "delete from phone": which content URIs to hand to the system confirmation dialog. */
    fun requestDelete(ids: Collection<String>): DeleteRequest {
        val ts = ids.distinct().mapNotNull { store.tracks[it] }
        return DeleteRequest(ts.map { it.id }, ts.map { it.loc.uri })
    }

    /** Step 2, after the system confirmed: hard-remove the records (+ tombstone) and cascade into user data. */
    fun completeDelete(deletedIds: Collection<String>): Delta {
        val ids = deletedIds.distinct().filter { store.tracks.containsKey(it) }
        val d = mutate(ids.map { Op.Delete(it, tombstone = true) })
        if (ids.isNotEmpty()) { user.dropIds(ids.toSet()); user.save() }
        return d
    }

    // ───────────────────────────── integrity ─────────────────────────────

    fun integrityCheck(repair: Boolean = false): IntegrityReport {
        val dupes = store.tracks.values.filter { it.state != TrackState.REMOVED }.groupBy { it.loc.key }.filter { it.value.size > 1 }.keys.toList()
        val known = store.tracks.keys
        val favDead = user.ids("favorites").count { it !in known }
        val recDead = user.ids("recents").count { it !in known }
        var plDead = 0
        for (p in user.data["playlists"] as List<*>) for (key in listOf("songs", "trackIds"))
            plDead += ((p as Map<*, *>)[key] as? List<*>)?.filterIsInstance<String>()?.count { it !in known } ?: 0
        val brokenArt = if (artStore == null) emptyList() else
            store.tracks.values.filter { !it.art.isNullOrEmpty() && ArtStore.validKey(it.art) && !artStore.has(it.art!!) }
        if (repair) {
            val dead = user.referencedIds().filter { it !in known }.toSet()
            if (dead.isNotEmpty()) { user.dropIds(dead); user.save() }
            if (brokenArt.isNotEmpty()) mutate(brokenArt.map { Op.Put(it.copy().also { c -> c.art = null }) })
        }
        return IntegrityReport(dupes, favDead, plDead, recDead, brokenArt.size, repair)
    }
}
