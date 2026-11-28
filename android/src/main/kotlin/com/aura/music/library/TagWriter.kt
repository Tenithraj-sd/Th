package com.aura.music.library

import java.io.ByteArrayOutputStream
import java.io.OutputStream

/**
 * Writes the REAL tags inside an audio file. After writing, the file carries only these eight things:
 * title, singer, album, year, music director, lyricist, lyrics, cover. Everything else is removed.
 *   MP3  : new ID3v2.4 (TIT2 TPE1 TALB TDRC TCOM TEXT USLT APIC, UTF-8); old ID3v2 / ID3v1 tags dropped
 *   FLAC : STREAMINFO (+ SEEKTABLE, CUESHEET) kept, Vorbis comment TITLE ARTIST ALBUM DATE COMPOSER LYRICIST LYRICS, one PICTURE
 *   M4A  : moov/udta/meta/ilst rebuilt with (c)nam (c)ART (c)alb (c)day (c)wrt ----:com.apple.iTunes:LYRICIST (c)lyr covr; chunk offsets fixed
 * Pure JVM, streams the audio part untouched. A null field in [Edit] = keep what the file already says; "" = clear it.
 */
object TagWriter {
    class UnsupportedFormat(msg: String) : Exception(msg)

    /** [cover]: new picture bytes (JPEG / PNG); [removeCover]: drop the picture; both unset = keep the existing one. */
    class Edit(
        val title: String? = null, val singer: String? = null, val album: String? = null, val year: String? = null,
        val musicDirector: String? = null, val lyricist: String? = null, val lyrics: String? = null,
        val cover: ByteArray? = null, val removeCover: Boolean = false
    )

    /** The eight values after the merge. */
    class Final(val title: String, val singer: String, val album: String, val year: String, val md: String, val lyricist: String, val lyrics: String, val cover: ByteArray?)

    private const val MAX_BLOCK = 0xFFFFFF

    fun kindOf(src: RandomSource, fileName: String): String? {
        val h = src.read(0, 12); val n = fileName.lowercase()
        fun b(i: Int, c: Char) = h.size > i && h[i] == c.code.toByte()
        return when {
            b(0, 'f') && b(1, 'L') && b(2, 'a') && b(3, 'C') -> "flac"
            b(0, 'I') && b(1, 'D') && b(2, '3') -> "mp3"
            b(4, 'f') && b(5, 't') && b(6, 'y') && b(7, 'p') -> "m4a"
            n.endsWith(".mp3") -> "mp3"
            n.endsWith(".flac") -> "flac"
            else -> null
        }
    }

    fun merge(src: RandomSource, fileName: String, e: Edit): Final {
        val old = TagReader.readText(src, fileName) ?: TextTags()
        val needMeta = e.lyrics == null || (e.cover == null && !e.removeCover)
        val meta = if (needMeta) TagReader.read(src, fileName, e.cover == null && !e.removeCover, e.lyrics == null) else EmbeddedMeta(null, null)
        val cover = when { e.removeCover -> null; e.cover != null -> e.cover; else -> meta.picture }
        return Final(
            (e.title ?: old.title).trim(), (e.singer ?: old.artists.joinToString(", ")).trim(), (e.album ?: old.album).trim(),
            (e.year ?: (if (old.year > 0) old.year.toString() else "")).trim(), (e.musicDirector ?: old.composer).trim(),
            (e.lyricist ?: old.lyricist).trim(), e.lyrics ?: (meta.lyrics ?: ""), cover
        )
    }

    /** Writes the whole new file to [out]. Throws [UnsupportedFormat] for anything but mp3 / flac / m4a. */
    fun write(src: RandomSource, fileName: String, e: Edit, out: OutputStream) {
        val kind = kindOf(src, fileName) ?: throw UnsupportedFormat("Only MP3, FLAC and M4A files can be tagged")
        val f = merge(src, fileName, e)
        when (kind) { "mp3" -> writeMp3(src, f, out); "flac" -> writeFlac(src, f, out); else -> writeM4a(src, f, out) }
    }

    // ───────────────────────── helpers ─────────────────────────

    private fun u(s: String) = s.toByteArray(Charsets.UTF_8)
    private fun be32(v: Long) = byteArrayOf((v shr 24).toByte(), (v shr 16).toByte(), (v shr 8).toByte(), v.toByte())
    private fun le32(v: Long) = byteArrayOf(v.toByte(), (v shr 8).toByte(), (v shr 16).toByte(), (v shr 24).toByte())
    private fun ss32(v: Int) = byteArrayOf(((v shr 21) and 0x7F).toByte(), ((v shr 14) and 0x7F).toByte(), ((v shr 7) and 0x7F).toByte(), (v and 0x7F).toByte())
    private fun mime(pic: ByteArray) = if (pic.size > 3 && pic[0] == 0x89.toByte() && pic[1] == 'P'.code.toByte()) "image/png" else "image/jpeg"

    private fun copy(src: RandomSource, from: Long, to: Long, out: OutputStream) {
        var p = from
        while (p < to) {
            val b = src.read(p, minOf(256 * 1024L, to - p).toInt())
            if (b.isEmpty()) throw java.io.IOException("file ended early at $p")
            out.write(b); p += b.size
        }
    }

    // ───────────────────────── MP3 ─────────────────────────

    private fun frame(id: String, body: ByteArray): ByteArray {
        val o = ByteArrayOutputStream(); o.write(id.toByteArray(Charsets.ISO_8859_1)); o.write(ss32(body.size)); o.write(0); o.write(0); o.write(body); return o.toByteArray()
    }
    private fun textFrame(id: String, v: String) = if (v.isEmpty()) null else frame(id, byteArrayOf(3) + u(v))

    internal fun id3Tag(f: Final): ByteArray {
        val fr = ByteArrayOutputStream()
        textFrame("TIT2", f.title)?.let(fr::write); textFrame("TPE1", f.singer)?.let(fr::write); textFrame("TALB", f.album)?.let(fr::write)
        textFrame("TDRC", f.year)?.let(fr::write); textFrame("TCOM", f.md)?.let(fr::write); textFrame("TEXT", f.lyricist)?.let(fr::write)
        if (f.lyrics.isNotEmpty()) fr.write(frame("USLT", byteArrayOf(3) + "eng".toByteArray() + byteArrayOf(0) + u(f.lyrics)))
        f.cover?.let { c -> fr.write(frame("APIC", byteArrayOf(0) + mime(c).toByteArray() + byteArrayOf(0, 3, 0) + c)) }
        val body = fr.toByteArray()
        val o = ByteArrayOutputStream(); o.write(byteArrayOf('I'.code.toByte(), 'D'.code.toByte(), '3'.code.toByte(), 4, 0, 0)); o.write(ss32(body.size)); o.write(body)
        return o.toByteArray()
    }

    private fun writeMp3(src: RandomSource, f: Final, out: OutputStream) {
        var start = 0L
        while (true) {                                                   // skip every ID3v2 tag at the front
            val h = src.read(start, 10)
            if (h.size == 10 && h[0] == 'I'.code.toByte() && h[1] == 'D'.code.toByte() && h[2] == '3'.code.toByte()) {
                start += 10 + TagReader.synchsafe(h, 6) + (if (h[5].toInt() and 0x10 != 0) 10 else 0)
            } else break
        }
        var end = src.size
        val v1 = src.read(end - 128, 3)
        if (end >= 128 && v1.size == 3 && v1[0] == 'T'.code.toByte() && v1[1] == 'A'.code.toByte() && v1[2] == 'G'.code.toByte()) end -= 128
        if (start > end) start = end
        out.write(id3Tag(f)); copy(src, start, end, out)
    }

    // ───────────────────────── FLAC ─────────────────────────

    internal fun vorbis(f: Final): ByteArray {
        val c = ArrayList<ByteArray>()
        fun add(k: String, v: String) { if (v.isNotEmpty()) c.add(u("$k=$v")) }
        add("TITLE", f.title); add("ARTIST", f.singer); add("ALBUM", f.album); add("DATE", f.year)
        add("COMPOSER", f.md); add("LYRICIST", f.lyricist); add("LYRICS", f.lyrics)
        val o = ByteArrayOutputStream(); val vendor = u("yo")
        o.write(le32(vendor.size.toLong())); o.write(vendor); o.write(le32(c.size.toLong()))
        for (x in c) { o.write(le32(x.size.toLong())); o.write(x) }
        return o.toByteArray()
    }

    internal fun flacPicture(pic: ByteArray): ByteArray {
        val m = u(mime(pic)); val o = ByteArrayOutputStream()
        o.write(be32(3)); o.write(be32(m.size.toLong())); o.write(m); o.write(be32(0))
        o.write(be32(0)); o.write(be32(0)); o.write(be32(0)); o.write(be32(0))            // width, height, depth, colours: 0 = unknown
        o.write(be32(pic.size.toLong())); o.write(pic); return o.toByteArray()
    }

    private fun writeFlac(src: RandomSource, f: Final, out: OutputStream) {
        var pos = 4L
        val keep = ArrayList<Pair<Int, ByteArray>>()
        while (true) {
            val h = src.read(pos, 4); if (h.size < 4) throw java.io.IOException("bad FLAC header")
            val last = h[0].toInt() and 0x80 != 0; val type = h[0].toInt() and 0x7F; val len = TagReader.be24(h, 1)
            if (type == 0 || type == 3 || type == 5) keep.add(type to src.read(pos + 4, len))
            pos += 4 + len
            if (last) break
        }
        if (keep.none { it.first == 0 }) throw java.io.IOException("FLAC has no STREAMINFO")
        val blocks = ArrayList<Pair<Int, ByteArray>>(keep)
        val vc = vorbis(f); if (vc.size > MAX_BLOCK) throw java.io.IOException("tags too large"); blocks.add(4 to vc)
        f.cover?.let { c -> val p = flacPicture(c); if (p.size > MAX_BLOCK) throw java.io.IOException("cover too large for FLAC (max 16 MB)"); blocks.add(6 to p) }
        out.write(byteArrayOf('f'.code.toByte(), 'L'.code.toByte(), 'a'.code.toByte(), 'C'.code.toByte()))
        for ((i, b) in blocks.withIndex()) {
            out.write((b.first or (if (i == blocks.size - 1) 0x80 else 0)))
            out.write(byteArrayOf((b.second.size shr 16).toByte(), (b.second.size shr 8).toByte(), b.second.size.toByte())); out.write(b.second)
        }
        copy(src, pos, src.size, out)
    }

    // ───────────────────────── M4A ─────────────────────────

    private fun atom(type: String, vararg parts: ByteArray): ByteArray {
        val len = 8 + parts.sumOf { it.size }
        val o = ByteArrayOutputStream(len); o.write(be32(len.toLong())); o.write(type.toByteArray(Charsets.ISO_8859_1)); parts.forEach(o::write); return o.toByteArray()
    }
    private fun dataAtom(flag: Int, payload: ByteArray) = atom("data", be32(flag.toLong()), be32(0), payload)
    private fun item(key: String, payload: ByteArray, flag: Int): ByteArray = atom(key, dataAtom(flag, payload))
    private val C = 0xA9.toChar()

    internal fun ilst(f: Final): ByteArray {
        val o = ByteArrayOutputStream()
        fun txt(k: String, v: String) { if (v.isNotEmpty()) o.write(item(k, u(v), 1)) }
        txt("${C}nam", f.title); txt("${C}ART", f.singer); txt("${C}alb", f.album); txt("${C}day", f.year); txt("${C}wrt", f.md)
        if (f.lyricist.isNotEmpty()) o.write(atom("----", atom("mean", be32(0), u("com.apple.iTunes")), atom("name", be32(0), u("LYRICIST")), dataAtom(1, u(f.lyricist))))
        txt("${C}lyr", f.lyrics)
        f.cover?.let { c -> o.write(item("covr", c, if (mime(c) == "image/png") 14 else 13)) }
        return atom("ilst", o.toByteArray())
    }

    private class A(val type: String, val start: Long, val hdr: Int, val size: Long) { val end get() = start + size; val body get() = start + hdr }

    private fun atomAt(src: RandomSource, pos: Long, limit: Long): A? {
        if (pos + 8 > limit) return null
        val h = src.read(pos, 16); if (h.size < 8) return null
        var size = TagReader.be32(h, 0); var hdr = 8
        val type = String(h, 4, 4, Charsets.ISO_8859_1)
        if (size == 1L) { if (h.size < 16) return null; size = (TagReader.be32(h, 8) shl 32) or TagReader.be32(h, 12); hdr = 16 }
        else if (size == 0L) size = limit - pos
        if (size < hdr || pos + size > limit) return null
        return A(type, pos, hdr, size)
    }

    private fun children(b: ByteArray, from: Int, to: Int): List<Triple<String, Int, Int>> {     // type, start, size
        val r = ArrayList<Triple<String, Int, Int>>(); var p = from
        while (p + 8 <= to) {
            val sz = TagReader.be32(b, p).toInt(); if (sz < 8 || p + sz > to) break
            r.add(Triple(String(b, p + 4, 4, Charsets.ISO_8859_1), p, sz)); p += sz
        }
        return r
    }

    /** Adds [delta] to every stco / co64 entry inside a trak (recursive over mdia / minf / stbl). */
    private fun shiftOffsets(b: ByteArray, from: Int, to: Int, delta: Long) {
        for ((t, s, sz) in children(b, from, to)) when (t) {
            "trak", "mdia", "minf", "stbl" -> shiftOffsets(b, s + 8, s + sz, delta)
            "stco" -> { val n = TagReader.be32(b, s + 12).toInt(); for (i in 0 until n) { val o = s + 16 + i * 4; val v = TagReader.be32(b, o) + delta; System.arraycopy(be32(v), 0, b, o, 4) } }
            "co64" -> { val n = TagReader.be32(b, s + 12).toInt(); for (i in 0 until n) {
                val o = s + 16 + i * 8; val v = ((TagReader.be32(b, o) shl 32) or TagReader.be32(b, o + 4)) + delta
                System.arraycopy(be32(v shr 32), 0, b, o, 4); System.arraycopy(be32(v and 0xFFFFFFFFL), 0, b, o + 4, 4) } }
        }
    }

    private fun writeM4a(src: RandomSource, f: Final, out: OutputStream) {
        var pos = 0L; var moov: A? = null; var mdatStart = -1L
        while (true) {
            val a = atomAt(src, pos, src.size) ?: break
            if (a.type == "moov") moov = a
            if (a.type == "mdat" && mdatStart < 0) mdatStart = a.start
            pos = a.end
        }
        val mv = moov ?: throw java.io.IOException("no moov atom")
        if (mv.size > 64L * 1024 * 1024) throw java.io.IOException("moov too large")
        val old = src.read(mv.body, (mv.size - mv.hdr).toInt())
        val kept = ByteArrayOutputStream()
        for ((t, s, sz) in children(old, 0, old.size)) if (t != "udta" && t != "meta") kept.write(old, s, sz)
        val meta = atom("meta", be32(0), atom("hdlr", be32(0), be32(0), "mdir".toByteArray(), "appl".toByteArray(), be32(0), be32(0), byteArrayOf(0)), ilst(f))
        kept.write(atom("udta", meta))
        val body = kept.toByteArray()
        val newSize = 8L + body.size
        val delta = newSize - mv.size
        if (delta != 0L && mdatStart > mv.start) shiftOffsets(body, 0, body.size, delta)     // media data after moov moved
        copy(src, 0, mv.start, out)
        out.write(be32(newSize)); out.write("moov".toByteArray()); out.write(body)
        copy(src, mv.end, src.size, out)
    }
}
