package com.aura.music.library

/**
 * What [LibraryEngine] needs from its storage. The phone uses [DbStore] (one SQLite file, `library.db`);
 * [MetaStore] (snapshot + journal) stays as the plain-JVM implementation and as the source of the one-time
 * import of a library written by an older version of the app.
 */
interface TrackStore {
    val tracks: LinkedHashMap<String, Track>
    val tombstones: LinkedHashMap<String, Tombstone>
    val seq: Long
    val generation: Long

    /** true once a first scan finished: from then on the app only reads the database and scans when the user asks. */
    var scanned: Boolean

    fun load(): LoadReport
    fun commit(ops: List<Op>): Long
    fun compact(discardJournals: Boolean = false)
    fun close()
    fun snapshotMap(): Map<String, Any?>
    fun fingerprint(): String
}
