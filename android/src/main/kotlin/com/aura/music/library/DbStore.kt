package com.aura.music.library

import android.database.sqlite.SQLiteDatabase
import java.io.File

/**
 * The library database: one SQLite file, `library.db`, in the app's private folder.
 *
 *   tracks      one row per song  (id, path, state, title / artist / album for quick looks, json = the full record)
 *   tombstones  paths the user removed for good, so a scan cannot bring them back
 *   meta        seq, generation (last MediaStore generation), scanned (1 once the first scan finished), schema
 *
 * The app scans the phone ONCE after install and writes the result here. Every later start only reads this file.
 * A new scan runs only when the user taps Rescan. Files the player cannot find are deleted from the table.
 *
 * Every [commit] is ONE SQLite transaction (all or nothing, durable when it returns). Memory ([tracks], [tombstones])
 * mirrors the file so the engine keeps its fast in-memory lookups; if a write fails memory is reloaded from the file.
 * A library written by an older version (library.meta.json + journal) is imported once, the first time this file is empty.
 * Single writer: call from one thread (the engine executor). All methods are also @Synchronized as a safety net.
 */
class DbStore(private val dir: File) : TrackStore {
    companion object {
        const val SCHEMA = 1
        const val FILE = "library.db"
    }

    private val dbFile = File(dir, FILE)
    private var db: SQLiteDatabase? = null

    override val tracks = LinkedHashMap<String, Track>()
    override val tombstones = LinkedHashMap<String, Tombstone>()
    override var seq = 0L; private set
    override var generation = -1L; private set

    private var scannedFlag = false
    override var scanned: Boolean
        get() = scannedFlag
        set(v) {
            if (scannedFlag == v) return
            scannedFlag = v
            runCatching { openDb().execSQL("INSERT OR REPLACE INTO meta(k, v) VALUES ('scanned', ?)", arrayOf<Any?>(if (v) "1" else "0")) }
        }

    // ───────────────────────────── file ─────────────────────────────

    private fun openDb(): SQLiteDatabase {
        db?.let { if (it.isOpen) return it }
        dir.mkdirs()
        val d = SQLiteDatabase.openOrCreateDatabase(dbFile, null)
        d.execSQL("CREATE TABLE IF NOT EXISTS tracks (id TEXT PRIMARY KEY, vol TEXT NOT NULL, rel TEXT NOT NULL, state TEXT NOT NULL, title TEXT, artist TEXT, album TEXT, json TEXT NOT NULL)")
        d.execSQL("CREATE INDEX IF NOT EXISTS tracks_path ON tracks(vol, rel)")
        d.execSQL("CREATE TABLE IF NOT EXISTS tombstones (vol TEXT NOT NULL, rel TEXT NOT NULL, PRIMARY KEY (vol, rel))")
        d.execSQL("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT)")
        db = d
        return d
    }

    private fun getMeta(d: SQLiteDatabase, k: String): String? =
        d.rawQuery("SELECT v FROM meta WHERE k = ?", arrayOf(k)).use { c -> if (c.moveToFirst()) c.getString(0) else null }

    private fun putMeta(d: SQLiteDatabase, k: String, v: String) =
        d.execSQL("INSERT OR REPLACE INTO meta(k, v) VALUES (?, ?)", arrayOf<Any?>(k, v))

    private fun writeTrack(d: SQLiteDatabase, t: Track) =
        d.execSQL(
            "INSERT OR REPLACE INTO tracks(id, vol, rel, state, title, artist, album, json) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            arrayOf<Any?>(t.id, t.loc.vol, t.loc.rel, t.state, t.title, t.artist, t.album, Json.stringify(t.toMap()))
        )

    // ───────────────────────────── load ─────────────────────────────

    @Suppress("UNCHECKED_CAST")
    private fun readFromDb(d: SQLiteDatabase) {
        tracks.clear(); tombstones.clear()
        val schema = getMeta(d, "schema")?.toIntOrNull() ?: SCHEMA
        if (schema > SCHEMA) throw IllegalStateException("library.db was written by a newer version of the app")
        d.rawQuery("SELECT json FROM tracks", null).use { c ->
            while (c.moveToNext()) {
                val t = Track.fromMap(Json.parse(c.getString(0)) as Map<String, Any?>)
                tracks[t.id] = t
            }
        }
        d.rawQuery("SELECT vol, rel FROM tombstones", null).use { c ->
            while (c.moveToNext()) { val z = Tombstone(c.getString(0), c.getString(1)); tombstones[z.key] = z }
        }
        seq = getMeta(d, "seq")?.toLongOrNull() ?: 0L
        generation = getMeta(d, "generation")?.toLongOrNull() ?: -1L
        scannedFlag = getMeta(d, "scanned") == "1"
    }

    @Synchronized
    override fun load(): LoadReport {
        runCatching { db?.close() }; db = null
        tracks.clear(); tombstones.clear(); seq = 0; generation = -1; scannedFlag = false
        val warnings = ArrayList<String>()
        var source = if (dbFile.exists()) "db" else "empty"
        try {
            readFromDb(openDb())
        } catch (e: Exception) {
            // unreadable file: keep it aside (never delete user data silently) and start a fresh database
            warnings += "library.db could not be read (${e.message}); a new one was started"
            runCatching { db?.close() }; db = null
            runCatching { dbFile.renameTo(File(dir, "library.db.bad-" + System.currentTimeMillis())) }
            tracks.clear(); tombstones.clear(); seq = 0; generation = -1; scannedFlag = false
            openDb()
            source = "empty"
        }
        // a library written by the older meta-file format: import it once so nobody has to scan again
        val d = openDb()
        if (tracks.isEmpty() && getMeta(d, "legacy_checked") == null) {
            putMeta(d, "legacy_checked", "1")
            if (File(dir, "library.meta.json").exists()) {
                val old = MetaStore(dir)
                try {
                    val rep = old.load()
                    if (old.tracks.isNotEmpty() || old.tombstones.isNotEmpty()) {
                        importFrom(old, d)
                        source = "migrated"
                        warnings.addAll(rep.warnings)
                    }
                } catch (e: Exception) {
                    warnings += "old library file could not be imported (${e.message})"
                } finally { old.close() }
            }
        }
        return LoadReport(source, 0, false, false, warnings)
    }

    private fun importFrom(old: MetaStore, d: SQLiteDatabase) {
        d.beginTransaction()
        try {
            old.tracks.values.forEach { writeTrack(d, it) }
            old.tombstones.values.forEach { d.execSQL("INSERT OR REPLACE INTO tombstones(vol, rel) VALUES (?, ?)", arrayOf<Any?>(it.vol, it.rel)) }
            putMeta(d, "schema", SCHEMA.toString())
            putMeta(d, "seq", old.seq.toString())
            putMeta(d, "generation", old.generation.toString())
            putMeta(d, "scanned", if (old.tracks.isNotEmpty()) "1" else "0")   // an existing library never needs a first scan
            d.setTransactionSuccessful()
        } finally { d.endTransaction() }
        readFromDb(d)
    }

    // ───────────────────────────── commit ─────────────────────────────

    /** Make [ops] durable in ONE transaction, then keep memory in step. Returns the new seq. */
    @Synchronized
    override fun commit(ops: List<Op>): Long {
        require(ops.isNotEmpty()) { "empty commit" }
        val d = openDb()
        val next = seq + 1
        val touchedIds = LinkedHashSet<String>()
        val touchedTombs = LinkedHashSet<String>()
        for (op in ops) {
            when (op) {
                is Op.Put -> {
                    val t = op.track.copy()
                    tracks[t.id] = t; tombstones.remove(t.loc.key)          // a put re-adopts the path
                    touchedIds.add(t.id); touchedTombs.add(t.loc.key)
                }
                is Op.Edit -> tracks[op.id]?.let { t ->
                    for ((k, v) in op.patch) if (v == null) t.edits.remove(k) else t.edits[k] = v
                    touchedIds.add(op.id)
                }
                is Op.SetState -> tracks[op.id]?.let { t -> t.state = op.state; t.removedAt = op.removedAt; touchedIds.add(op.id) }
                is Op.Delete -> {
                    val t = tracks.remove(op.id)
                    touchedIds.add(op.id)
                    if (t != null && op.tombstone) {
                        val z = Tombstone(t.loc.vol, t.loc.rel)
                        tombstones[z.key] = z; touchedTombs.add(z.key)
                    }
                }
                is Op.SetGeneration -> generation = op.generation
                is Op.DropTombstone -> { tombstones.remove(op.key); touchedTombs.add(op.key) }
                is Op.Played -> tracks[op.id]?.let { t -> t.playCount++; t.lastPlayed = op.at; touchedIds.add(op.id) }
            }
        }
        try {
            d.beginTransaction()
            try {
                for (id in touchedIds) {
                    val t = tracks[id]
                    if (t != null) writeTrack(d, t) else d.execSQL("DELETE FROM tracks WHERE id = ?", arrayOf<Any?>(id))
                }
                for (key in touchedTombs) {
                    val z = tombstones[key]
                    if (z != null) d.execSQL("INSERT OR REPLACE INTO tombstones(vol, rel) VALUES (?, ?)", arrayOf<Any?>(z.vol, z.rel))
                    else {
                        val i = key.indexOf('|')
                        if (i >= 0) d.execSQL("DELETE FROM tombstones WHERE vol = ? AND rel = ?", arrayOf<Any?>(key.substring(0, i), key.substring(i + 1)))
                    }
                }
                putMeta(d, "schema", SCHEMA.toString())
                putMeta(d, "seq", next.toString())
                putMeta(d, "generation", generation.toString())
                d.setTransactionSuccessful()
            } finally { d.endTransaction() }
        } catch (e: Exception) {
            runCatching { readFromDb(d) }                                   // the file is the truth: undo what memory did
            throw e
        }
        seq = next
        return seq
    }

    // ───────────────────────────── misc ─────────────────────────────

    /** Nothing to compact: SQLite keeps the file consistent by itself. */
    @Synchronized
    override fun compact(discardJournals: Boolean) { }

    @Synchronized
    override fun close() { runCatching { db?.close() }; db = null }

    override fun snapshotMap(): Map<String, Any?> = linkedMapOf(
        "schema" to SCHEMA, "seq" to seq, "generation" to generation,
        "tracks" to tracks.values.map { it.toMap() },
        "tombstones" to tombstones.values.map { it.toMap() }
    )

    override fun fingerprint(): String = Json.stringify(snapshotMap())
}
