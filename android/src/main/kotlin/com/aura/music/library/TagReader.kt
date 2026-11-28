package com.aura.music.library

import java.io.ByteArrayOutputStream

/** Random access to one audio file. [read] may return fewer bytes than asked at the end of the file (never null). */
interface RandomSource {
    val size: Long
    fun read(pos: Long, len: Int): ByteArray
}

class MemSource(private val b: ByteArray) : RandomSource {
    override val size: Long get() = b.size.toLong()
    override fun read(pos: Long, len: Int): ByteArray {
        if (pos < 0 || pos >= b.size || len <= 0) return ByteArray(0)
        val e = minOf(b.size.toLong(), pos + len).toInt()
        return b.copyOfRange(pos.toInt(), e)
    }
}

/** What was found inside one audio file. Both fields are null when the file does not carry them. */
class EmbeddedMeta(val picture: ByteArray?, val lyrics: String?)

/** Text tags stored INSIDE the audio file. Empty string / empty list / 0 = the file does not carry that field. */
class TextTags(
    val title: String = "", val artists: List<String> = emptyList(), val album: String = "", val year: Int = 0,
    val composer: String = "", val lyricist: String = ""
)

/**
 * Reads the cover picture and the lyrics that are stored INSIDE the audio file. Nothing is fetched from the internet.
 *   MP3  : ID3v2.2 / 2.3 / 2.4   APIC / PIC (cover), SYLT (timed lyrics), USLT (lyrics), TXXX LYRICS
 *   FLAC : PICTURE block, Vorbis comments LYRICS / UNSYNCEDLYRICS / SYNCEDLYRICS
 *   M4A  : covr, (c)lyr
 * Pure JVM (no Android classes) so it can be tested on a desktop. Reads only headers plus the wanted frames, so asking
 * for lyrics does not drag a 5 MB cover through memory.
 */
object TagReader {
    private const val MAX_PIC = 40 * 1024 * 1024
    private const val MAX_TEXT = 4 * 1024 * 1024

    fun read(src: RandomSource, fileName: String, wantPicture: Boolean, wantLyrics: Boolean): EmbeddedMeta {
        return try {
            val head = src.read(0, 12)
            val name = fileName.lowercase()
            when {
                head.size >= 4 && head[0] == 'f'.code.toByte() && head[1] == 'L'.code.toByte() && head[2] == 'a'.code.toByte() && head[3] == 'C'.code.toByte() ->
                    Flac.read(src, wantPicture, wantLyrics)
                head.size >= 3 && head[0] == 'I'.code.toByte() && head[1] == 'D'.code.toByte() && head[2] == '3'.code.toByte() ->
                    Id3.read(src, wantPicture, wantLyrics)
                head.size >= 8 && head[4] == 'f'.code.toByte() && head[5] == 't'.code.toByte() && head[6] == 'y'.code.toByte() && head[7] == 'p'.code.toByte() ->
                    Mp4.read(src, wantPicture, wantLyrics)
                name.endsWith(".flac") -> Flac.read(src, wantPicture, wantLyrics)
                else -> EmbeddedMeta(null, null)
            }
        } catch (t: Throwable) { EmbeddedMeta(null, null) }
    }

    /**
     * Title, singers, album, year (4 digits), composer (= music director) and lyricist from the file itself.
     * Never guesses: a missing tag stays empty. Null only when the file cannot be read at all.
     */
    fun readText(src: RandomSource, fileName: String): TextTags? {
        return try {
            val head = src.read(0, 12)
            val name = fileName.lowercase()
            when {
                head.size >= 4 && head[0] == 'f'.code.toByte() && head[1] == 'L'.code.toByte() && head[2] == 'a'.code.toByte() && head[3] == 'C'.code.toByte() -> Flac.readText(src)
                head.size >= 3 && head[0] == 'I'.code.toByte() && head[1] == 'D'.code.toByte() && head[2] == '3'.code.toByte() -> Id3.readText(src)
                head.size >= 8 && head[4] == 'f'.code.toByte() && head[5] == 't'.code.toByte() && head[6] == 'y'.code.toByte() && head[7] == 'p'.code.toByte() -> Mp4.readText(src)
                name.endsWith(".flac") -> Flac.readText(src)
                else -> TextTags()
            }
        } catch (t: Throwable) { null }
    }

    /** First four digits in a date string ("2019", "2019-03-01", "03/2019"), 0 when there are none. */
    internal fun yearOf(s: String): Int = Regex("(?<!\\d)\\d{4}(?!\\d)").find(s)?.value?.toIntOrNull() ?: 0
    /** One name per slot: split a multi-value field on NUL (ID3v2.4 / Vorbis style) and on ", ", drop blanks and repeats. */
    internal fun names(values: List<String>): List<String> {
        val out = ArrayList<String>()
        for (v in values) for (p in v.split('\u0000', '\n')) {
            val n = p.trim(); if (n.isNotEmpty() && out.none { it.equals(n, ignoreCase = true) }) out.add(n)
        }
        return out
    }

    // ───────────────────────── shared helpers ─────────────────────────

    internal fun be32(b: ByteArray, o: Int): Long =
        ((b[o].toLong() and 0xFF) shl 24) or ((b[o + 1].toLong() and 0xFF) shl 16) or ((b[o + 2].toLong() and 0xFF) shl 8) or (b[o + 3].toLong() and 0xFF)
    internal fun le32(b: ByteArray, o: Int): Long =
        ((b[o + 3].toLong() and 0xFF) shl 24) or ((b[o + 2].toLong() and 0xFF) shl 16) or ((b[o + 1].toLong() and 0xFF) shl 8) or (b[o].toLong() and 0xFF)
    internal fun be24(b: ByteArray, o: Int): Int = ((b[o].toInt() and 0xFF) shl 16) or ((b[o + 1].toInt() and 0xFF) shl 8) or (b[o + 2].toInt() and 0xFF)
    internal fun synchsafe(b: ByteArray, o: Int): Int =
        ((b[o].toInt() and 0x7F) shl 21) or ((b[o + 1].toInt() and 0x7F) shl 14) or ((b[o + 2].toInt() and 0x7F) shl 7) or (b[o + 3].toInt() and 0x7F)

    /** Picture type 3 = front cover; any picture is better than none. */
    internal class Pic(val type: Int, val data: ByteArray)
    internal fun bestPicture(pics: List<Pic>): ByteArray? =
        (pics.firstOrNull { it.type == 3 } ?: pics.firstOrNull { it.type == 0 } ?: pics.firstOrNull())?.data

    internal fun looksImage(b: ByteArray): Boolean =
        b.size > 4 && ((b[0] == 0xFF.toByte() && b[1] == 0xD8.toByte()) || (b[0] == 0x89.toByte() && b[1] == 'P'.code.toByte()) ||
            (b[0] == 'G'.code.toByte() && b[1] == 'I'.code.toByte()) || (b[0] == 'R'.code.toByte() && b[1] == 'I'.code.toByte()) ||
            (b[0] == 'B'.code.toByte() && b[1] == 'M'.code.toByte()))

    /** Longest non-blank candidate wins (a file sometimes holds an empty USLT next to a real one). */
    internal fun pickText(c: List<String>): String? = c.filter { it.isNotBlank() }.maxByOrNull { it.length }

    internal fun lrcStamp(ms: Long): String {
        val cs = ms / 10
        val m = cs / 6000; val s = (cs % 6000) / 100; val h = cs % 100
        return String.format("[%02d:%02d.%02d]", m, s, h)
    }

    // ───────────────────────── MP3 / ID3v2 ─────────────────────────

    internal object Id3 {
        fun read(src: RandomSource, wantPic: Boolean, wantLyr: Boolean): EmbeddedMeta {
            val h = src.read(0, 10)
            if (h.size < 10) return EmbeddedMeta(null, null)
            val major = h[3].toInt() and 0xFF
            if (major !in 2..4) return EmbeddedMeta(null, null)
            val flags = h[5].toInt() and 0xFF
            val tagSize = synchsafe(h, 6)
            if (tagSize <= 0) return EmbeddedMeta(null, null)
            val limit = minOf(tagSize.toLong(), src.size - 10).toInt()

            // whole-tag unsynchronisation (v2.2 / v2.3 flag): undo it in memory, then parse the copy
            var r: RandomSource = src; var base = 10L; var end = limit.toLong()
            if (flags and 0x80 != 0 && major < 4) {
                val raw = src.read(10, limit)
                val un = unsync(raw); r = MemSource(un); base = 0; end = un.size.toLong()
            }
            var pos = base
            if (flags and 0x40 != 0 && major >= 3) {                        // extended header: skip it
                val x = r.read(pos, 6)
                if (x.size >= 4) pos += if (major == 4) synchsafe(x, 0).toLong() else be32(x, 0) + 4
            }
            val limitPos = base + end
            val pics = ArrayList<Pic>()
            val uslt = ArrayList<String>(); val txx = ArrayList<String>(); val sylt = ArrayList<String>()
            val idLen = if (major == 2) 3 else 4
            val hdrLen = if (major == 2) 6 else 10

            while (pos + hdrLen <= limitPos) {
                val fh = r.read(pos, hdrLen)
                if (fh.size < hdrLen || fh[0].toInt() == 0) break
                val id = String(fh, 0, idLen, Charsets.ISO_8859_1)
                val size = when (major) { 2 -> be24(fh, 3); 3 -> be32(fh, 4).toInt(); else -> synchsafe(fh, 4) }
                val fFlags = if (major == 2) 0 else ((fh[8].toInt() and 0xFF) shl 8) or (fh[9].toInt() and 0xFF)
                val bodyPos = pos + hdrLen
                if (size < 0 || bodyPos > limitPos) break
                val wants = when (id) {
                    "APIC", "PIC" -> wantPic
                    "USLT", "ULT", "SYLT", "SLT" -> wantLyr
                    "TXXX", "TXX" -> wantLyr
                    else -> false
                }
                if (wants && size > 1) {
                    val cap = if (id == "APIC" || id == "PIC") MAX_PIC else MAX_TEXT
                    val avail = minOf(size.toLong(), limitPos - bodyPos).toInt()
                    if (avail in 1..cap) {
                        var body = r.read(bodyPos, avail)
                        var ok = true
                        if (major == 3) {
                            if (fFlags and 0x8000 != 0 || fFlags and 0x4000 != 0) ok = false           // compressed / encrypted
                            else if (fFlags and 0x0020 != 0 && body.isNotEmpty()) body = body.copyOfRange(1, body.size)   // grouping byte
                        } else if (major == 4) {
                            if (fFlags and 0x000C != 0) ok = false                                      // compressed / encrypted
                            else {
                                if (fFlags and 0x0040 != 0 && body.isNotEmpty()) body = body.copyOfRange(1, body.size)    // grouping byte
                                if (fFlags and 0x0001 != 0 && body.size >= 4) body = body.copyOfRange(4, body.size)       // data length indicator
                                if (fFlags and 0x0002 != 0) body = unsync(body)
                            }
                        }
                        if (ok) when (id) {
                            "APIC" -> parseApic(body, false)?.let { pics.add(it) }
                            "PIC" -> parseApic(body, true)?.let { pics.add(it) }
                            "USLT", "ULT" -> parseUslt(body)?.let { uslt.add(it) }
                            "SYLT", "SLT" -> parseSylt(body)?.let { sylt.add(it) }
                            "TXXX", "TXX" -> parseTxxx(body)?.let { txx.add(it) }
                        }
                    }
                }
                pos = bodyPos + size
            }
            val lyrics = pickText(sylt) ?: pickText(uslt.filter { Lrc.looksLrc(it) }) ?: pickText(txx.filter { Lrc.looksLrc(it) }) ?: pickText(uslt) ?: pickText(txx)
            return EmbeddedMeta(bestPicture(pics), lyrics)
        }

        fun readText(src: RandomSource): TextTags? {
            val h = src.read(0, 10)
            if (h.size < 10) return null
            val major = h[3].toInt() and 0xFF
            if (major !in 2..4) return TextTags()
            val flags = h[5].toInt() and 0xFF
            val tagSize = synchsafe(h, 6)
            if (tagSize <= 0) return TextTags()
            val limit = minOf(tagSize.toLong(), src.size - 10).toInt()
            var r: RandomSource = src; var base = 10L; var end = limit.toLong()
            if (flags and 0x80 != 0 && major < 4) { val un = unsync(src.read(10, limit)); r = MemSource(un); base = 0; end = un.size.toLong() }
            var pos = base
            if (flags and 0x40 != 0 && major >= 3) {
                val x = r.read(pos, 6)
                if (x.size >= 4) pos += if (major == 4) synchsafe(x, 0).toLong() else be32(x, 0) + 4
            }
            val limitPos = base + end
            val idLen = if (major == 2) 3 else 4
            val hdrLen = if (major == 2) 6 else 10
            val title = ArrayList<String>(); val artist = ArrayList<String>(); val album = ArrayList<String>()
            val year = ArrayList<String>(); val comp = ArrayList<String>(); val text = ArrayList<String>(); val txxLyr = ArrayList<String>()
            while (pos + hdrLen <= limitPos) {
                val fh = r.read(pos, hdrLen)
                if (fh.size < hdrLen || fh[0].toInt() == 0) break
                val id = String(fh, 0, idLen, Charsets.ISO_8859_1)
                val size = when (major) { 2 -> be24(fh, 3); 3 -> be32(fh, 4).toInt(); else -> synchsafe(fh, 4) }
                val fFlags = if (major == 2) 0 else ((fh[8].toInt() and 0xFF) shl 8) or (fh[9].toInt() and 0xFF)
                val bodyPos = pos + hdrLen
                if (size < 0 || bodyPos > limitPos) break
                val bucket: ArrayList<String>? = when (id) {
                    "TIT2", "TT2" -> title
                    "TPE1", "TP1" -> artist
                    "TALB", "TAL" -> album
                    "TDRC", "TYER", "TYE", "TDRL" -> year
                    "TCOM", "TCM" -> comp
                    "TEXT", "TXT" -> text
                    "TXXX", "TXX" -> txxLyr
                    else -> null
                }
                if (bucket != null && size in 2..65536) {
                    var body = r.read(bodyPos, minOf(size.toLong(), limitPos - bodyPos).toInt())
                    var ok = true
                    if (major == 3) {
                        if (fFlags and 0x8000 != 0 || fFlags and 0x4000 != 0) ok = false
                        else if (fFlags and 0x0020 != 0 && body.isNotEmpty()) body = body.copyOfRange(1, body.size)
                    } else if (major == 4) {
                        if (fFlags and 0x000C != 0) ok = false
                        else {
                            if (fFlags and 0x0040 != 0 && body.isNotEmpty()) body = body.copyOfRange(1, body.size)
                            if (fFlags and 0x0001 != 0 && body.size >= 4) body = body.copyOfRange(4, body.size)
                            if (fFlags and 0x0002 != 0) body = unsync(body)
                        }
                    }
                    if (ok && body.size >= 2) {
                        if (bucket === txxLyr) parseTxxxPerson(body)?.let { txxLyr.add(it) } else textValues(body).forEach { v -> bucket.add(v) }
                    }
                }
                pos = bodyPos + size
            }
            // the TXXX bucket only ever holds lyricist-type custom frames (parseTxxxPerson filters)
            val lyricist = names(if (text.isNotEmpty()) text else txxLyr)
            return TextTags(
                title = title.firstOrNull { it.isNotBlank() }?.trim().orEmpty(),
                artists = names(artist),
                album = album.firstOrNull { it.isNotBlank() }?.trim().orEmpty(),
                year = year.map { yearOf(it) }.firstOrNull { it > 0 } ?: 0,
                composer = names(comp).joinToString(", "),
                lyricist = lyricist.joinToString(", ")
            )
        }

        /** Text frame body: encoding byte, then one or more NUL-separated strings. */
        private fun textValues(b: ByteArray): List<String> {
            val enc = b[0].toInt() and 0xFF
            val out = ArrayList<String>()
            var p = 1
            while (p < b.size) {
                val e = termAt(b, p, enc)
                val to = if (e < 0) b.size else e
                val s = decode(b, p, to, enc).trim('\u0000', '\uFEFF').trim()
                if (s.isNotEmpty()) out.add(s)
                if (e < 0) break
                p = e + termLen(enc)
            }
            return out
        }

        /** TXXX frame that names a lyricist (LYRICIST, LYRICS BY, WRITER...): returns its value, else null. */
        private fun parseTxxxPerson(b: ByteArray): String? {
            val enc = b[0].toInt() and 0xFF
            val d = termAt(b, 1, enc); if (d < 0) return null
            val name = decode(b, 1, d, enc).trim().uppercase().replace(" ", "").replace("_", "")
            if (name != "LYRICIST" && name != "LYRICSBY" && name != "WRITER" && name != "LYRICWRITER") return null
            return decode(b, d + termLen(enc), b.size, enc).trim('\u0000').trim().ifEmpty { null }
        }

        private fun unsync(b: ByteArray): ByteArray {
            val o = ByteArrayOutputStream(b.size)
            var i = 0
            while (i < b.size) {
                o.write(b[i].toInt())
                if (b[i] == 0xFF.toByte() && i + 1 < b.size && b[i + 1] == 0.toByte()) i++
                i++
            }
            return o.toByteArray()
        }

        private fun charset(enc: Int) = when (enc) { 1 -> Charsets.UTF_16; 2 -> Charsets.UTF_16BE; 3 -> Charsets.UTF_8; else -> Charsets.ISO_8859_1 }

        /** Index of the terminator that ends a string starting at [from], or -1. UTF-16 terminators are 2 zero bytes on an even offset. */
        private fun termAt(b: ByteArray, from: Int, enc: Int): Int {
            if (enc == 1 || enc == 2) {
                var i = from
                while (i + 1 < b.size) { if (b[i].toInt() == 0 && b[i + 1].toInt() == 0) return i; i += 2 }
                return -1
            }
            var i = from
            while (i < b.size) { if (b[i].toInt() == 0) return i; i++ }
            return -1
        }
        private fun termLen(enc: Int) = if (enc == 1 || enc == 2) 2 else 1

        private fun decode(b: ByteArray, from: Int, to: Int, enc: Int): String {
            if (to <= from) return ""
            val part = b.copyOfRange(from, to)
            return if (enc == 1 && part.size >= 2 && part[0] == 0xFF.toByte() && part[1] == 0xFE.toByte()) String(part, 2, part.size - 2, Charsets.UTF_16LE)
            else if (enc == 1 && part.size >= 2 && part[0] == 0xFE.toByte() && part[1] == 0xFF.toByte()) String(part, 2, part.size - 2, Charsets.UTF_16BE)
            else if (enc == 1) String(part, Charsets.UTF_16LE)        // no BOM: assume little endian (what Windows taggers write)
            else String(part, charset(enc))
        }

        private fun parseApic(b: ByteArray, v22: Boolean): Pic? {
            if (b.size < 8) return null
            val enc = b[0].toInt() and 0xFF
            var p = 1
            if (v22) p += 3 else { val e = termAt(b, p, 0); if (e < 0) return null; p = e + 1 }
            if (p >= b.size) return null
            val type = b[p].toInt() and 0xFF; p++
            val d = termAt(b, p, enc); if (d < 0) return null
            p = d + termLen(enc)
            if (p >= b.size) return null
            var data = b.copyOfRange(p, b.size)
            if (!looksImage(data)) {                                // a few taggers write the picture right after a shorter description
                val k = findImage(data); if (k < 0) return null; data = data.copyOfRange(k, data.size)
            }
            return Pic(type, data)
        }

        private fun findImage(d: ByteArray): Int {
            val n = minOf(d.size - 4, 512)
            for (i in 0..n) {
                if (d[i] == 0xFF.toByte() && d[i + 1] == 0xD8.toByte() && d[i + 2] == 0xFF.toByte()) return i
                if (d[i] == 0x89.toByte() && d[i + 1] == 'P'.code.toByte() && d[i + 2] == 'N'.code.toByte() && d[i + 3] == 'G'.code.toByte()) return i
            }
            return -1
        }

        private fun parseUslt(b: ByteArray): String? {
            if (b.size < 5) return null
            val enc = b[0].toInt() and 0xFF
            val d = termAt(b, 4, enc); if (d < 0) return null
            val p = d + termLen(enc)
            return decode(b, p, b.size, enc).trimEnd('\u0000')
        }

        private fun parseTxxx(b: ByteArray): String? {
            if (b.size < 3) return null
            val enc = b[0].toInt() and 0xFF
            val d = termAt(b, 1, enc); if (d < 0) return null
            val name = decode(b, 1, d, enc).trim().uppercase().replace(" ", "").replace("_", "")
            if (name != "LYRICS" && name != "UNSYNCEDLYRICS" && name != "SYNCEDLYRICS" && name != "LYRICSENG" && name != "USLT") return null
            return decode(b, d + termLen(enc), b.size, enc).trimEnd('\u0000')
        }

        /** Timed lyrics -> LRC text. Only the millisecond time format can be converted (MPEG-frame stamps cannot without the bit rate). */
        private fun parseSylt(b: ByteArray): String? {
            if (b.size < 8) return null
            val enc = b[0].toInt() and 0xFF
            val fmt = b[4].toInt() and 0xFF
            if (fmt != 2) return null
            val d = termAt(b, 6, enc); if (d < 0) return null
            var p = d + termLen(enc)
            val out = StringBuilder()
            while (p < b.size) {
                val e = termAt(b, p, enc); if (e < 0) break
                var text = decode(b, p, e, enc)
                p = e + termLen(enc)
                if (p + 4 > b.size) break
                val ms = be32(b, p); p += 4
                text = text.removePrefix("\n").trimEnd('\n', '\r')
                out.append(lrcStamp(ms)).append(text).append('\n')
            }
            return out.toString().ifBlank { null }
        }
    }

    // ───────────────────────── FLAC ─────────────────────────

    internal object Flac {
        private val LYRIC_KEYS = setOf("LYRICS", "UNSYNCEDLYRICS", "UNSYNCED LYRICS", "SYNCEDLYRICS", "SYNCED LYRICS", "LYRICS_SYNCED", "LYRICSENG", "UNSYNCED_LYRICS", "SYNCED_LYRICS")

        fun read(src: RandomSource, wantPic: Boolean, wantLyr: Boolean): EmbeddedMeta {
            var pos = 4L
            val pics = ArrayList<Pic>(); val lyr = ArrayList<String>()
            var guard = 0
            while (pos + 4 <= src.size && guard++ < 200) {
                val h = src.read(pos, 4); if (h.size < 4) break
                val last = h[0].toInt() and 0x80 != 0
                val type = h[0].toInt() and 0x7F
                val len = be24(h, 1)
                val body = pos + 4
                if (type == 6 && wantPic && len in 33..MAX_PIC) parsePicture(src.read(body, len))?.let { pics.add(it) }
                else if (type == 4 && (wantLyr || wantPic) && len in 8..(MAX_TEXT * 2)) parseComments(src.read(body, len), wantPic)?.let { c ->
                    c.first?.let { lyr.add(it) }; c.second?.let { pics.add(Pic(3, it)) }
                }
                pos = body + len
                if (last) break
            }
            // lyrics are looked up only when asked for, but a Vorbis comment block may also carry a base64 picture: handled above
            val lyrics = pickText(lyr.filter { Lrc.looksLrc(it) }) ?: pickText(lyr)
            return EmbeddedMeta(bestPicture(pics), lyrics)
        }

        fun readText(src: RandomSource): TextTags? {
            var pos = 4L; var guard = 0
            while (pos + 4 <= src.size && guard++ < 200) {
                val h = src.read(pos, 4); if (h.size < 4) break
                val last = h[0].toInt() and 0x80 != 0
                val type = h[0].toInt() and 0x7F
                val len = be24(h, 1)
                val body = pos + 4
                if (type == 4 && len in 8..MAX_TEXT) return parseTextComments(src.read(body, len))
                pos = body + len
                if (last) break
            }
            return TextTags()
        }

        private fun parseTextComments(b: ByteArray): TextTags {
            var p = 0
            if (b.size < 8) return TextTags()
            val vl = le32(b, p).toInt(); p += 4
            if (vl < 0 || p + vl + 4 > b.size) return TextTags()
            p += vl
            val n = le32(b, p).toInt(); p += 4
            val title = ArrayList<String>(); val artist = ArrayList<String>(); val album = ArrayList<String>(); val date = ArrayList<String>()
            val comp = ArrayList<String>(); val lyr = ArrayList<String>(); val lyrAlt = ArrayList<String>()
            var i = 0
            while (i < n && p + 4 <= b.size) {
                val l = le32(b, p).toInt(); p += 4
                if (l < 0 || p + l > b.size) break
                val eq = (p until p + l).firstOrNull { b[it] == '='.code.toByte() }
                if (eq != null && l < 4096) {
                    val key = String(b, p, eq - p, Charsets.UTF_8).uppercase().replace(" ", "").replace("_", "")
                    val v = String(b, eq + 1, p + l - eq - 1, Charsets.UTF_8)
                    when (key) {
                        "TITLE" -> title.add(v)
                        "ARTIST" -> artist.add(v)
                        "ALBUM" -> album.add(v)
                        "DATE", "YEAR", "ORIGINALDATE" -> date.add(v)
                        "COMPOSER" -> comp.add(v)
                        "LYRICIST" -> lyr.add(v)
                        "WRITER", "LYRICSBY", "LYRICWRITER" -> lyrAlt.add(v)
                    }
                }
                p += l; i++
            }
            return TextTags(
                title = title.firstOrNull { it.isNotBlank() }?.trim().orEmpty(),
                artists = names(artist),
                album = album.firstOrNull { it.isNotBlank() }?.trim().orEmpty(),
                year = date.map { yearOf(it) }.firstOrNull { it > 0 } ?: 0,
                composer = names(comp).joinToString(", "),
                lyricist = names(if (lyr.isNotEmpty()) lyr else lyrAlt).joinToString(", ")
            )
        }

        private fun parsePicture(b: ByteArray): Pic? {
            if (b.size < 32) return null
            var p = 0
            val type = be32(b, p).toInt(); p += 4
            val ml = be32(b, p).toInt(); p += 4; if (ml < 0 || p + ml + 4 > b.size) return null; p += ml
            val dl = be32(b, p).toInt(); p += 4; if (dl < 0 || p + dl + 20 > b.size) return null; p += dl
            p += 16                                                           // width, height, depth, colours
            val n = be32(b, p).toInt(); p += 4
            if (n <= 0 || p + n > b.size) return null
            val data = b.copyOfRange(p, p + n)
            return if (looksImage(data)) Pic(type, data) else null
        }

        /** Returns (lyrics, base64 picture bytes) found in one VORBIS_COMMENT block. */
        private fun parseComments(b: ByteArray, wantPic: Boolean): Pair<String?, ByteArray?>? {
            var p = 0
            if (b.size < 8) return null
            val vl = le32(b, p).toInt(); p += 4
            if (vl < 0 || p + vl + 4 > b.size) return null
            p += vl
            val n = le32(b, p).toInt(); p += 4
            val cands = ArrayList<String>()
            var pic: ByteArray? = null
            var i = 0
            while (i < n && p + 4 <= b.size) {
                val l = le32(b, p).toInt(); p += 4
                if (l < 0 || p + l > b.size) break
                val eq = (p until p + l).firstOrNull { b[it] == '='.code.toByte() }
                if (eq != null) {
                    val key = String(b, p, eq - p, Charsets.UTF_8).uppercase()
                    if (key in LYRIC_KEYS) cands.add(String(b, eq + 1, p + l - eq - 1, Charsets.UTF_8))
                    else if (wantPic && key == "METADATA_BLOCK_PICTURE" && pic == null) {
                        pic = try { parsePicture(java.util.Base64.getMimeDecoder().decode(String(b, eq + 1, p + l - eq - 1, Charsets.ISO_8859_1)))?.data } catch (e: Exception) { null }
                    }
                }
                p += l; i++
            }
            val text = pickText(cands.filter { Lrc.looksLrc(it) }) ?: pickText(cands)
            return text to pic
        }
    }

    // ───────────────────────── M4A / MP4 ─────────────────────────

    internal object Mp4 {
        private class Atom(val type: String, val start: Long, val hdr: Int, val size: Long) { val body get() = start + hdr; val end get() = start + size }

        private fun atomAt(src: RandomSource, pos: Long, limit: Long): Atom? {
            if (pos + 8 > limit) return null
            val h = src.read(pos, 16); if (h.size < 8) return null
            var size = be32(h, 0); var hdr = 8
            val type = String(h, 4, 4, Charsets.ISO_8859_1)
            if (size == 1L) { if (h.size < 16) return null; size = (be32(h, 8) shl 32) or be32(h, 12); hdr = 16 }
            else if (size == 0L) size = limit - pos
            if (size < hdr || pos + size > limit) size = minOf(size, limit - pos).coerceAtLeast(hdr.toLong())
            return Atom(type, pos, hdr, size)
        }

        private fun child(src: RandomSource, parent: Atom, skip: Int, type: String): Atom? {
            var pos = parent.body + skip
            var guard = 0
            while (guard++ < 4000) {
                val a = atomAt(src, pos, parent.end) ?: return null
                if (a.type == type) return a
                pos = a.end
            }
            return null
        }

        fun readText(src: RandomSource): TextTags? {
            val file = Atom("", 0, 0, src.size)
            val moov = child(src, file, 0, "moov") ?: return TextTags()
            val udta = child(src, moov, 0, "udta") ?: return TextTags()
            val meta = child(src, udta, 0, "meta") ?: return TextTags()
            val ilst = child(src, meta, 4, "ilst") ?: return TextTags()
            var title = ""; var album = ""; var year = 0; var comp = ""; var lyr = ""
            val artist = ArrayList<String>()
            var pos = ilst.body; var guard = 0
            while (guard++ < 500) {
                val item = atomAt(src, pos, ilst.end) ?: break
                pos = item.end
                val kind = item.type
                if (kind != "©nam" && kind != "©ART" && kind != "©alb" && kind != "©day" && kind != "©wrt" && kind != "----") continue
                var freeName = ""
                var q = item.body; var g2 = 0
                while (g2++ < 20) {
                    val d = atomAt(src, q, item.end) ?: break
                    q = d.end
                    if (d.type == "name") { val n = (d.size - d.hdr - 4).toInt(); if (n in 1..64) freeName = String(src.read(d.body + 4, n), Charsets.UTF_8).trim().uppercase().replace(" ", "").replace("_", ""); continue }
                    if (d.type != "data") continue
                    val len = (d.size - d.hdr - 8).toInt()
                    if (len <= 0 || len > 4096) continue
                    val v = String(src.read(d.body + 8, len), Charsets.UTF_8).trim('\u0000').trim()
                    if (v.isEmpty()) continue
                    when (kind) {
                        "©nam" -> if (title.isEmpty()) title = v
                        "©ART" -> artist.add(v)
                        "©alb" -> if (album.isEmpty()) album = v
                        "©day" -> if (year == 0) year = yearOf(v)
                        "©wrt" -> if (comp.isEmpty()) comp = v
                        "----" -> if (lyr.isEmpty() && (freeName == "LYRICIST" || freeName == "LYRICSBY" || freeName == "WRITER")) lyr = v
                    }
                }
            }
            return TextTags(title, names(artist), album, year, names(listOf(comp)).joinToString(", "), names(listOf(lyr)).joinToString(", "))
        }

        fun read(src: RandomSource, wantPic: Boolean, wantLyr: Boolean): EmbeddedMeta {
            val file = Atom("", 0, 0, src.size)
            val moov = child(src, file, 0, "moov") ?: return EmbeddedMeta(null, null)
            val udta = child(src, moov, 0, "udta") ?: return EmbeddedMeta(null, null)
            val meta = child(src, udta, 0, "meta") ?: return EmbeddedMeta(null, null)
            val ilst = child(src, meta, 4, "ilst") ?: return EmbeddedMeta(null, null)
            var pic: ByteArray? = null; var lyr: String? = null
            var pos = ilst.body; var guard = 0
            while (guard++ < 500) {
                val item = atomAt(src, pos, ilst.end) ?: break
                pos = item.end
                val isCovr = item.type == "covr"
                val isLyr = item.type == "©lyr"
                if (!(isCovr && wantPic) && !(isLyr && wantLyr)) continue
                var q = item.body; var g2 = 0
                while (g2++ < 50) {
                    val d = atomAt(src, q, item.end) ?: break
                    q = d.end
                    if (d.type != "data") continue
                    val len = (d.size - d.hdr - 8).toInt()
                    if (len <= 0 || len > MAX_PIC) continue
                    val payload = src.read(d.body + 8, len)
                    if (isCovr && pic == null && looksImage(payload)) pic = payload
                    if (isLyr && lyr == null) lyr = String(payload, Charsets.UTF_8)
                }
            }
            return EmbeddedMeta(pic, lyr)
        }
    }
}
