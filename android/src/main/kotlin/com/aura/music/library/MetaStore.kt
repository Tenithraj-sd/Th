package com.aura.music.library

import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.io.RandomAccessFile
import java.util.zip.CRC32

class LoadReport(
    val source: String,            // empty | snapshot | backup:<file>
    val replayed: Int,             // journal batches applied on top of the snapshot
    val tornTail: Boolean,         // a half-written last line was found and cut off
    val gap: Boolean,              // journal had a hole; later entries were unusable
    val warnings: List<String>
)

/**
 * The meta file: versioned snapshot + append-only journal.
 *
 *   library.meta.json          snapshot  ("<crc32>\n<json>")
 *   library.journal.ndjson     one line per commit ("<crc32>\t<json>\n"), fsync'd on every commit
 *   library.journal.prev.ndjson  previous journal generation (lets us recover from a bad snapshot)
 *   backup/snap-<seq>.json     last [keepBackups] snapshots
 *
 * Single writer: call from one thread (the engine actor). All methods are also @Synchronized as a safety net.
 * Crash safety: the journal line is durable BEFORE memory changes; a torn last line fails its CRC and is ignored;
 * compaction is write-tmp -> fsync -> rename, and entries with seq <= snapshot.seq are skipped on replay.
 */
class MetaStore(
    private val dir: File,
    private val compactEvery: Int = 256,
    private val keepBackups: Int = 3
) : TrackStore {
    companion object {
        const val SCHEMA = 1
        private const val META = "library.meta.json"
        private const val JOURNAL = "library.journal.ndjson"
        private const val JOURNAL_PREV = "library.journal.prev.ndjson"

        fun crcHex(bytes: ByteArray): String {
            val c = CRC32(); c.update(bytes); return String.format("%08x", c.value)
        }
    }

    private val metaFile = File(dir, META)
    private val journalFile = File(dir, JOURNAL)
    private val prevJournalFile = File(dir, JOURNAL_PREV)
    private val backupDir = File(dir, "backup")

    override val tracks = LinkedHashMap<String, Track>()
    override val tombstones = LinkedHashMap<String, Tombstone>()
    override var seq = 0L; private set
    override var generation = -1L; private set       // last MediaStore generation seen; -1 = unknown
    override var scanned = false                     // not stored in the old meta file

    private var snapshotSeq = 0L
    private var journalEntries = 0
    private var journalLength = 0L
    private var journalOut: FileOutputStream? = null

    private class Snap(val seq: Long, val generation: Long, val tracks: List<Track>, val tombs: List<Tombstone>)

    // ───────────────────────────── load ─────────────────────────────

    @Synchronized
    override fun load(): LoadReport {
        closeJournal()
        dir.mkdirs(); backupDir.mkdirs()
        tracks.clear(); tombstones.clear(); seq = 0; generation = -1; snapshotSeq = 0
        val warnings = ArrayList<String>()
        var source = "empty"

        var snap: Snap? = null
        if (metaFile.exists()) {
            snap = readSnapshot(metaFile)
            if (snap != null) source = "snapshot" else warnings += "Snapshot failed its check; trying backups"
        }
        if (snap == null) {
            val backups = backupDir.listFiles { f -> f.name.startsWith("snap-") }?.sortedByDescending { it.name } ?: emptyList()
            for (b in backups) {
                snap = readSnapshot(b)
                if (snap != null) { source = "backup:${b.name}"; break }
                warnings += "Backup ${b.name} is corrupt"
            }
        }
        if (snap != null) {
            snap.tracks.forEach { tracks[it.id] = it }
            snap.tombs.forEach { tombstones[it.key] = it }
            seq = snap.seq; snapshotSeq = snap.seq; generation = snap.generation
        }

        // Replay: previous journal first, then the current one. Only seq == current+1 is accepted.
        var replayed = 0; var gap = false; var torn = false
        var stop = false
        for (f in listOf(prevJournalFile, journalFile)) {
            if (stop || !f.exists()) continue
            val r = readJournal(f)
            for ((q, ops) in r.entries) {
                if (q <= seq) continue
                if (q != seq + 1) { gap = true; stop = true; warnings += "Journal gap: expected ${seq + 1}, found $q"; break }
                ops.forEach(::apply); seq = q; replayed++
            }
            if (r.torn) {
                torn = true
                if (f == journalFile && !stop) {
                    RandomAccessFile(f, "rw").use { it.setLength(r.goodLength) }   // drop the torn tail
                } else warnings += "Ignored torn tail in ${f.name}"
            }
        }
        journalLength = if (journalFile.exists()) journalFile.length() else 0L
        journalEntries = if (journalFile.exists()) readJournal(journalFile).entries.size else 0

        // Heal: anything other than a clean snapshot load is rewritten into a fresh snapshot now.
        if (gap || source.startsWith("backup") || (snap == null && metaFile.exists())) {
            compact(discardJournals = gap)
        }
        return LoadReport(source, replayed, torn, gap, warnings)
    }

    // ───────────────────────────── commit ─────────────────────────────

    /** Make [ops] durable as ONE journal line, then apply them to memory. Returns the new seq. */
    @Synchronized
    override fun commit(ops: List<Op>): Long {
        require(ops.isNotEmpty()) { "empty commit" }
        val next = seq + 1
        val body = Json.stringify(linkedMapOf("q" to next, "ops" to ops.map { it.toMap() }))
        val bodyBytes = body.toByteArray(Charsets.UTF_8)
        val line = (crcHex(bodyBytes) + "\t" + body + "\n").toByteArray(Charsets.UTF_8)
        try {
            dir.mkdirs()
            val out = journalOut ?: FileOutputStream(journalFile, true).also { journalOut = it }
            out.write(line); out.flush(); out.fd.sync()
        } catch (e: IOException) {
            closeJournal()
            runCatching { RandomAccessFile(journalFile, "rw").use { it.setLength(journalLength) } }
            throw e                                         // memory untouched, journal rolled back
        }
        journalLength += line.size
        ops.forEach(::apply)
        seq = next
        journalEntries++
        if (journalEntries >= compactEvery) compact()
        return seq
    }

    private fun apply(op: Op) {
        when (op) {
            is Op.Put -> {
                val t = op.track.copy()
                tracks[t.id] = t
                tombstones.remove(t.loc.key)                // a put re-adopts the path
            }
            is Op.Edit -> tracks[op.id]?.let { t ->
                for ((k, v) in op.patch) if (v == null) t.edits.remove(k) else t.edits[k] = v
            }
            is Op.SetState -> tracks[op.id]?.let { it.state = op.state; it.removedAt = op.removedAt }
            is Op.Delete -> tracks.remove(op.id)?.let { if (op.tombstone) Tombstone(it.loc.vol, it.loc.rel).let { z -> tombstones[z.key] = z } }
            is Op.SetGeneration -> generation = op.generation
            is Op.DropTombstone -> tombstones.remove(op.key)
            is Op.Played -> tracks[op.id]?.let { it.playCount++; it.lastPlayed = op.at }
        }
    }

    // ───────────────────────────── compaction ─────────────────────────────

    @Synchronized
    override fun compact(discardJournals: Boolean) {
        if (!discardJournals && seq == snapshotSeq && metaFile.exists()) return
        dir.mkdirs(); backupDir.mkdirs()
        closeJournal()
        val body = Json.stringify(snapshotMap())
        val tmp = File(dir, "$META.tmp")
        FileOutputStream(tmp).use { o ->
            o.write((crcHex(body.toByteArray(Charsets.UTF_8)) + "\n" + body).toByteArray(Charsets.UTF_8))
            o.flush(); o.fd.sync()
        }
        // keep the outgoing snapshot as a backup, but only if it was good
        if (metaFile.exists()) {
            val old = readSnapshot(metaFile)
            if (old != null) metaFile.copyTo(File(backupDir, String.format("snap-%012d.json", old.seq)), overwrite = true)
        }
        if (!tmp.renameTo(metaFile)) { metaFile.delete(); if (!tmp.renameTo(metaFile)) throw IOException("rename failed") }
        snapshotSeq = seq

        if (discardJournals) { prevJournalFile.delete(); journalFile.delete() }
        else if (journalFile.exists()) { prevJournalFile.delete(); journalFile.renameTo(prevJournalFile) }
        FileOutputStream(journalFile).use { it.fd.sync() }  // fresh empty journal
        journalEntries = 0; journalLength = 0

        backupDir.listFiles { f -> f.name.startsWith("snap-") }?.sortedBy { it.name }
            ?.dropLast(keepBackups)?.forEach { it.delete() }
    }

    @Synchronized override fun close() { closeJournal() }
    private fun closeJournal() { runCatching { journalOut?.close() }; journalOut = null }

    // ───────────────────────────── file formats ─────────────────────────────

    override fun snapshotMap(): Map<String, Any?> = linkedMapOf(
        "schema" to SCHEMA, "seq" to seq, "generation" to generation,
        "tracks" to tracks.values.map { it.toMap() },
        "tombstones" to tombstones.values.map { it.toMap() }
    )

    /** Stable text of the whole state; used by tests and integrity checks. */
    override fun fingerprint(): String = Json.stringify(snapshotMap())

    @Suppress("UNCHECKED_CAST")
    private fun readSnapshot(f: File): Snap? = try {
        val text = f.readText(Charsets.UTF_8)
        val nl = text.indexOf('\n')
        if (nl != 8) null else {
            val body = text.substring(nl + 1)
            if (crcHex(body.toByteArray(Charsets.UTF_8)) != text.substring(0, nl)) null else {
                val o = Json.parse(body) as Map<String, Any?>
                val schema = (o["schema"] as Number).toInt()
                if (schema > SCHEMA) null                    // written by a newer app version: do not guess
                else Snap(
                    (o["seq"] as Number).toLong(), (o["generation"] as? Number)?.toLong() ?: -1L,
                    (o["tracks"] as List<Map<String, Any?>>).map { Track.fromMap(it) },
                    (o["tombstones"] as? List<Map<String, Any?>> ?: emptyList()).map { Tombstone(it["vol"] as String, it["rel"] as String) }
                )
            }
        }
    } catch (e: Exception) { null }

    private class JournalRead(val entries: List<Pair<Long, List<Op>>>, val goodLength: Long, val torn: Boolean)

    /** Reads the longest valid prefix. A line with no trailing newline, a bad CRC or bad JSON ends it. */
    @Suppress("UNCHECKED_CAST")
    private fun readJournal(f: File): JournalRead {
        val bytes = f.readBytes()
        val out = ArrayList<Pair<Long, List<Op>>>()
        var pos = 0; var good = 0
        while (pos < bytes.size) {
            var nl = pos
            while (nl < bytes.size && bytes[nl] != '\n'.code.toByte()) nl++
            if (nl >= bytes.size) break                       // no newline: torn
            var tab = pos
            while (tab < nl && bytes[tab] != '\t'.code.toByte()) tab++
            val ok = try {
                if (tab >= nl) false else {
                    val crc = String(bytes, pos, tab - pos, Charsets.US_ASCII)
                    val bodyBytes = bytes.copyOfRange(tab + 1, nl)
                    if (crc != crcHex(bodyBytes)) false else {
                        val o = Json.parse(String(bodyBytes, Charsets.UTF_8)) as Map<String, Any?>
                        out.add((o["q"] as Number).toLong() to (o["ops"] as List<Map<String, Any?>>).map { Op.fromMap(it) })
                        true
                    }
                }
            } catch (e: Exception) { false }
            if (!ok) break
            pos = nl + 1; good = pos
        }
        return JournalRead(out, good.toLong(), good < bytes.size)
    }
}
