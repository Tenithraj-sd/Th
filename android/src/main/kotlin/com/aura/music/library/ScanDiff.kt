package com.aura.music.library

/** One audio file as MediaStore reports it right now. */
class DiskFile(val vol: String, val rel: String, val uri: String, val size: Long, val mtime: Long, val tags: Tags) {
    val key: String get() = "$vol|$rel"
}

class ScanResult(
    val ops: List<Op>,
    val added: Int, val changed: Int, val moved: Int, val missing: Int, val restored: Int, val uriRefreshed: Int
) {
    val isEmpty: Boolean get() = ops.isEmpty()
    override fun toString() = "added=$added changed=$changed moved=$moved missing=$missing restored=$restored uri=$uriRefreshed"
}

object ScanPolicy {
    /** MediaStore generation unchanged since the last scan => nothing was added/changed/removed: skip the whole scan. */
    fun canSkip(storedGeneration: Long, currentGeneration: Long) = currentGeneration >= 0 && storedGeneration == currentGeneration
}

/**
 * Pure incremental diff: what MediaStore has now vs. what the meta file knows.
 * No Android, no I/O except the injected [fingerprint] (called lazily, only inside size+duration buckets).
 *
 * Rules (plan §5.2):
 *  - tombstoned path                 -> ignored (a removed song never comes back by itself)
 *  - known path, state removed       -> stays removed
 *  - known path, size/mtime changed  -> re-read tags, user edits untouched
 *  - known path, was missing         -> restored to active (SD card back)
 *  - known path, only uri changed    -> refresh uri
 *  - new path matching a vanished track (same size+duration, same fingerprint) -> MOVED: same id, favorites survive
 *  - otherwise new path -> mint id;  vanished active track -> missing
 */
object ScanDiff {
    fun diff(
        disk: Collection<DiskFile>,
        tracks: Collection<Track>,
        tombstoneKeys: Set<String>,
        now: Long,
        fingerprint: (DiskFile) -> String? = { null }
    ): ScanResult {
        val ops = ArrayList<Op>()
        var added = 0; var changed = 0; var moved = 0; var missing = 0; var restored = 0; var uriRefreshed = 0

        val known = HashMap<String, Track>(tracks.size * 2)
        tracks.forEach { known[it.loc.key] = it }
        val diskKeys = HashSet<String>(disk.size * 2)
        val newOnes = ArrayList<DiskFile>()

        for (f in disk) {
            if (!diskKeys.add(f.key)) continue                         // duplicate row from MediaStore
            if (f.key in tombstoneKeys) continue
            val t = known[f.key]
            if (t == null) { newOnes.add(f); continue }
            if (t.state == TrackState.REMOVED) continue
            val fileChanged = t.loc.size != f.size || t.loc.mtime != f.mtime
            val wasMissing = t.state == TrackState.MISSING
            if (fileChanged || wasMissing || t.loc.uri != f.uri) {
                val c = t.copy()
                c.loc = Loc(f.vol, f.rel, f.uri, f.size, f.mtime)
                if (fileChanged) { c.tags = f.tags.also { it.composer = t.tags.composer; it.lyricist = t.tags.lyricist }; c.fp = null; c.textVer = 0 }      // edits{} is never touched
                if (wasMissing) { c.state = TrackState.ACTIVE; restored++ }
                else if (fileChanged) changed++ else uriRefreshed++
                ops.add(Op.Put(c))
            }
        }

        // tracks whose path is no longer on disk (any state): candidates for "missing" or "moved"
        val vanished = tracks.filter { it.loc.key !in diskKeys }
        val usedVanished = HashSet<String>()

        if (newOnes.isNotEmpty() && vanished.isNotEmpty()) {
            val buckets = HashMap<Pair<Long, Int>, MutableList<Track>>()
            vanished.forEach { buckets.getOrPut(it.loc.size to it.tags.duration) { ArrayList() }.add(it) }
            val remaining = ArrayList<DiskFile>()
            for (f in newOnes) {
                val bucket = buckets[f.size to f.tags.duration]?.filter { it.id !in usedVanished }.orEmpty()
                if (bucket.isEmpty()) { remaining.add(f); continue }
                val fpF by lazy(LazyThreadSafetyMode.NONE) { fingerprint(f) }
                val match = bucket.firstOrNull { it.fp != null && fpF != null && it.fp == fpF }
                    ?: bucket.singleOrNull { it.fp == null && sameFileTags(it.tags, f.tags) }
                if (match == null) { remaining.add(f); continue }
                usedVanished.add(match.id)
                val c = match.copy()
                c.loc = Loc(f.vol, f.rel, f.uri, f.size, f.mtime)
                c.tags = f.tags.also { it.composer = match.tags.composer; it.lyricist = match.tags.lyricist }
                c.fp = fpF ?: match.fp
                if (c.state == TrackState.MISSING) c.state = TrackState.ACTIVE      // removed stays removed
                ops.add(Op.Put(c)); moved++
            }
            newOnes.clear(); newOnes.addAll(remaining)
        }

        for (t in vanished) {
            if (t.id in usedVanished) continue
            if (t.state == TrackState.ACTIVE) { ops.add(Op.SetState(t.id, TrackState.MISSING, null)); missing++ }
        }

        if (newOnes.isNotEmpty()) {
            val ids = HashSet<String>(tracks.size + newOnes.size).also { s -> tracks.forEach { s.add(it.id) } }
            for (f in newOnes) {
                val id = Ids.mint(f.vol, f.rel) { it in ids }
                ids.add(id)
                val t = Track(id, TrackState.ACTIVE, Loc(f.vol, f.rel, f.uri, f.size, f.mtime), f.tags, fp = fingerprint(f), addedAt = now)
                ops.add(Op.Put(t)); added++
            }
        }
        return ScanResult(ops, added, changed, moved, missing, restored, uriRefreshed)
    }

    private fun sameFileTags(a: Tags, b: Tags) =
        Norm.norm(a.title) == Norm.norm(b.title) && Norm.norm(a.artist) == Norm.norm(b.artist) && Norm.norm(a.album) == Norm.norm(b.album)
}
