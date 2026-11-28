package com.aura.music.library

import android.database.sqlite.SQLiteDatabase
import java.io.File
import java.io.FileOutputStream
import java.io.IOException

/**
 * user.json: favorites, playlists, recents, settings, albumOverrides. Separate from the library meta file so a
 * rescan or library repair can never wipe it. Kept as a tolerant Map so the UI's own shapes survive
 * (the web UI stores playlist items under "songs"; the plan used "trackIds" — both are handled).
 * Atomic write (tmp -> fsync -> rename) with the previous good copy kept as user.json.bak.
 *
 * data.db (SQLite, same folder) is a second, structured copy written on every save: settings, favorites, recents, playlists
 * with their tracks, album kinds, and a snapshot of title / artist / album / duration of every track the user data refers to.
 * If user.json and its backup are both missing or unreadable, data.db is used to restore everything.
 * (Tracks, artists and albums themselves live in library.db; artists and albums are grouped from it on every start.)
 */
class UserStore(private val dir: File) {
    companion object {
        const val SCHEMA = 2
        private val ID_LISTS = listOf("songs", "trackIds")
    }
    private val file = File(dir, "user.json")
    private val bak = File(dir, "user.json.bak")
    private val dbFile = File(dir, "data.db")

    /** Set by the engine: id -> title / artist / album / albumArtist / duration, for the data.db track snapshot. */
    @Volatile var trackInfo: ((String) -> Map<String, Any?>?)? = null

    /** True when any saved copy of the user data exists (user.json, its backup, or data.db). */
    fun exists(): Boolean = file.isFile || bak.isFile || dbFile.isFile

    var data: MutableMap<String, Any?> = defaults(); private set

    /** True once [load] has run (or [replace] was called). The plugin must never hand out or overwrite user data before this. */
    @Volatile var loaded = false; private set

    private fun defaults(): MutableMap<String, Any?> = linkedMapOf(
        "schemaVersion" to SCHEMA, "favorites" to ArrayList<Any?>(), "playlists" to ArrayList<Any?>(),
        "recents" to ArrayList<Any?>(), "settings" to LinkedHashMap<String, Any?>(), "albumOverrides" to LinkedHashMap<String, Any?>()
    )

    /** Returns true if saved data was found (main file or backup). */
    @Synchronized
    fun load(): Boolean {
        loaded = true
        for (f in listOf(file, bak)) {
            if (!f.isFile) continue
            try {
                @Suppress("UNCHECKED_CAST") val m = Json.parse(f.readText(Charsets.UTF_8)) as Map<String, Any?>
                data = sanitize(m); return true
            } catch (e: Exception) { /* try the next copy */ }
        }
        val fromDb = runCatching { loadDb() }.getOrNull()
        if (fromDb != null) { data = sanitize(fromDb); return true }
        data = defaults(); return false
    }

    /** Replace everything (JS sends the whole state, e.g. the one-time localStorage migration). Not saved until [save]. */
    @Synchronized fun replace(m: Map<String, Any?>) { data = sanitize(m); loaded = true }

    private fun sanitize(m: Map<String, Any?>): MutableMap<String, Any?> {
        val out = defaults()
        for ((k, v) in m) out[k] = v
        fun list(k: String) { if (out[k] !is List<*>) out[k] = ArrayList<Any?>() }
        fun map(k: String) { if (out[k] !is Map<*, *>) out[k] = LinkedHashMap<String, Any?>() }
        list("favorites"); list("playlists"); list("recents"); map("settings"); map("albumOverrides")
        out["favorites"] = (out["favorites"] as List<*>).filterIsInstance<String>().toMutableList<Any?>()
        out["recents"] = (out["recents"] as List<*>).filterIsInstance<String>().toMutableList<Any?>()
        out["playlists"] = (out["playlists"] as List<*>).filterIsInstance<Map<*, *>>().map { p ->
            val q = LinkedHashMap<String, Any?>(); p.forEach { (k, v) -> q[k.toString()] = v }
            for (key in ID_LISTS) if (q[key] is List<*>) q[key] = (q[key] as List<*>).filterIsInstance<String>().toMutableList<Any?>()
            q as Any?
        }.toMutableList()
        out["schemaVersion"] = SCHEMA
        return out
    }

    /** Writes the user data, retrying a few times so a transient I/O failure does not lose a change. */
    @Synchronized
    fun save() {
        var last: Exception? = null
        for (attempt in 0 until 3) {
            try { saveOnce(); return } catch (e: Exception) { last = e; try { Thread.sleep(150L * (attempt + 1)) } catch (ie: InterruptedException) { Thread.currentThread().interrupt() } }
        }
        throw last!!
    }

    private fun saveOnce() {
        var err: Exception? = null
        try {
            dir.mkdirs()
            val tmp = File(dir, "user.json.tmp")
            FileOutputStream(tmp).use { it.write(Json.stringify(data).toByteArray(Charsets.UTF_8)); it.flush(); it.fd.sync() }
            if (file.isFile) file.copyTo(bak, overwrite = true)
            if (!tmp.renameTo(file)) { file.delete(); if (!tmp.renameTo(file)) throw IOException("user.json rename failed") }
        } catch (e: Exception) { err = e }
        runCatching { saveDb() }          // second copy; a failure here never breaks the json save
        if (err != null) throw err
    }

    // ───────────────────────────── data.db ─────────────────────────────

    private val DB_TABLES = listOf("settings", "favorites", "recents", "playlists", "playlist_tracks", "extra", "track_info")
    private val CORE_KEYS = setOf("schemaVersion", "favorites", "playlists", "recents", "settings")

    private fun openDb(): SQLiteDatabase {
        dir.mkdirs()
        val d = SQLiteDatabase.openOrCreateDatabase(dbFile, null)
        d.execSQL("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT)")
        d.execSQL("CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT)")
        d.execSQL("CREATE TABLE IF NOT EXISTS favorites (pos INTEGER PRIMARY KEY, track_id TEXT NOT NULL)")
        d.execSQL("CREATE TABLE IF NOT EXISTS recents (pos INTEGER PRIMARY KEY, track_id TEXT NOT NULL)")
        d.execSQL("CREATE TABLE IF NOT EXISTS playlists (id TEXT PRIMARY KEY, name TEXT, pos INTEGER, json TEXT)")
        d.execSQL("CREATE TABLE IF NOT EXISTS playlist_tracks (playlist_id TEXT NOT NULL, pos INTEGER NOT NULL, track_id TEXT NOT NULL, PRIMARY KEY (playlist_id, pos))")
        d.execSQL("CREATE TABLE IF NOT EXISTS extra (k TEXT PRIMARY KEY, v TEXT)")
        d.execSQL("CREATE TABLE IF NOT EXISTS track_info (id TEXT PRIMARY KEY, title TEXT, artist TEXT, album TEXT, album_artist TEXT, duration TEXT)")
        return d
    }

    private fun saveDb() {
        val d = openDb()
        try {
            d.beginTransaction()
            try {
                for (tb in DB_TABLES) d.execSQL("DELETE FROM $tb")
                (data["settings"] as? Map<*, *>)?.forEach { (k, v) -> d.execSQL("INSERT OR REPLACE INTO settings(k, v) VALUES (?, ?)", arrayOf<Any?>(k.toString(), Json.stringify(v))) }
                ids("favorites").forEachIndexed { i, id -> d.execSQL("INSERT OR REPLACE INTO favorites(pos, track_id) VALUES (?, ?)", arrayOf<Any?>(i, id)) }
                ids("recents").forEachIndexed { i, id -> d.execSQL("INSERT OR REPLACE INTO recents(pos, track_id) VALUES (?, ?)", arrayOf<Any?>(i, id)) }
                var pos = 0
                for (p in (data["playlists"] as? List<*>) ?: emptyList<Any?>()) {
                    val m = p as? Map<*, *> ?: continue
                    val pid = m["id"]?.toString() ?: continue
                    val rest = LinkedHashMap<String, Any?>()
                    for ((k, v) in m) { val key = k.toString(); if (key !in ID_LISTS) rest[key] = v }
                    d.execSQL("INSERT OR REPLACE INTO playlists(id, name, pos, json) VALUES (?, ?, ?, ?)", arrayOf<Any?>(pid, m["name"]?.toString() ?: "", pos++, Json.stringify(rest)))
                    val list = ID_LISTS.firstNotNullOfOrNull { key -> (m[key] as? List<*>)?.filterIsInstance<String>() } ?: emptyList()
                    list.forEachIndexed { i, id -> d.execSQL("INSERT OR REPLACE INTO playlist_tracks(playlist_id, pos, track_id) VALUES (?, ?, ?)", arrayOf<Any?>(pid, i, id)) }
                }
                for ((k, v) in data) if (k !in CORE_KEYS) d.execSQL("INSERT OR REPLACE INTO extra(k, v) VALUES (?, ?)", arrayOf<Any?>(k, Json.stringify(v)))
                val info = trackInfo
                if (info != null) for (id in referencedIds()) {
                    val r = info(id) ?: continue
                    d.execSQL("INSERT OR REPLACE INTO track_info(id, title, artist, album, album_artist, duration) VALUES (?, ?, ?, ?, ?, ?)",
                        arrayOf<Any?>(id, r["title"]?.toString(), r["artist"]?.toString(), r["album"]?.toString(), r["albumArtist"]?.toString(), r["duration"]?.toString()))
                }
                d.execSQL("INSERT OR REPLACE INTO meta(k, v) VALUES ('schema', ?)", arrayOf<Any?>(SCHEMA.toString()))
                d.execSQL("INSERT OR REPLACE INTO meta(k, v) VALUES ('saved', '1')")
                d.execSQL("INSERT OR REPLACE INTO meta(k, v) VALUES ('savedAt', ?)", arrayOf<Any?>((System.currentTimeMillis() / 1000).toString()))
                d.setTransactionSuccessful()
            } finally { d.endTransaction() }
        } finally { d.close() }
    }

    /** Whole user data from data.db, or null when there is no (complete) file. */
    private fun loadDb(): Map<String, Any?>? {
        if (!dbFile.isFile) return null
        val d = SQLiteDatabase.openDatabase(dbFile.path, null, SQLiteDatabase.OPEN_READONLY)
        try {
            val saved = d.rawQuery("SELECT v FROM meta WHERE k = 'saved'", null).use { c -> if (c.moveToFirst()) c.getString(0) else null }
            if (saved != "1") return null
            fun strings(sql: String, args: Array<String>? = null): ArrayList<Any?> =
                d.rawQuery(sql, args).use { c -> val l = ArrayList<Any?>(); while (c.moveToNext()) l.add(c.getString(0)); l }
            val out = LinkedHashMap<String, Any?>()
            out["favorites"] = strings("SELECT track_id FROM favorites ORDER BY pos")
            out["recents"] = strings("SELECT track_id FROM recents ORDER BY pos")
            val settings = LinkedHashMap<String, Any?>()
            d.rawQuery("SELECT k, v FROM settings", null).use { c -> while (c.moveToNext()) settings[c.getString(0)] = runCatching { Json.parse(c.getString(1)) }.getOrNull() }
            out["settings"] = settings
            val pls = ArrayList<Any?>()
            d.rawQuery("SELECT id, name, json FROM playlists ORDER BY pos", null).use { c ->
                while (c.moveToNext()) {
                    val id = c.getString(0)
                    val q = LinkedHashMap<String, Any?>()
                    (runCatching { Json.parse(c.getString(2)) }.getOrNull() as? Map<*, *>)?.forEach { (k, v) -> q[k.toString()] = v }
                    q["id"] = id; q["name"] = c.getString(1) ?: ""
                    q["songs"] = strings("SELECT track_id FROM playlist_tracks WHERE playlist_id = ? ORDER BY pos", arrayOf(id))
                    pls.add(q)
                }
            }
            out["playlists"] = pls
            d.rawQuery("SELECT k, v FROM extra", null).use { c -> while (c.moveToNext()) out[c.getString(0)] = runCatching { Json.parse(c.getString(1)) }.getOrNull() }
            return out
        } finally { d.close() }
    }

    fun ids(key: String): List<String> = (data[key] as? List<*>)?.filterIsInstance<String>() ?: emptyList()

    /** Immediately forget these ids in recents (hiding a track). */
    @Synchronized
    fun removeFromRecents(ids: Set<String>): Int {
        val before = ids("recents"); val after = before.filter { it !in ids }
        data["recents"] = after.toMutableList<Any?>()
        return before.size - after.size
    }

    /** Hard removal: drop ids from favorites, recents and every playlist. Returns how many entries were removed. */
    @Synchronized
    fun dropIds(ids: Set<String>): Int {
        var n = removeFromRecents(ids)
        val fav = ids("favorites"); data["favorites"] = fav.filter { it !in ids }.toMutableList<Any?>(); n += fav.size - ids("favorites").size
        val pls = data["playlists"] as List<*>
        for (p in pls) {
            @Suppress("UNCHECKED_CAST") val m = p as MutableMap<String, Any?>
            for (key in ID_LISTS) {
                val l = (m[key] as? List<*>)?.filterIsInstance<String>() ?: continue
                val k = l.filter { it !in ids }; n += l.size - k.size; m[key] = k.toMutableList<Any?>()
            }
        }
        return n
    }

    /** Ids referenced anywhere in user data (for integrity checks). */
    fun referencedIds(): Set<String> {
        val s = HashSet<String>(); s.addAll(ids("favorites")); s.addAll(ids("recents"))
        for (p in data["playlists"] as List<*>) { val m = p as Map<*, *>; for (key in ID_LISTS) (m[key] as? List<*>)?.filterIsInstance<String>()?.let { s.addAll(it) } }
        return s
    }
}
