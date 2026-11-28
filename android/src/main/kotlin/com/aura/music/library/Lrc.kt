package com.aura.music.library

/** One timed lyric line; [t] is seconds from the start of the track. */
class LrcLine(val t: Double, val text: String)

/** Pure LRC parser (no Android), so it is covered by the JVM self-tests. */
object Lrc {
    private val STAMP = Regex("""\[(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?]""")
    private val META = Regex("""^\[([A-Za-z#]+):(.*)]\s*$""")

    /** Bytes of a lyrics file -> text: UTF-8 / UTF-16 BOMs, strict UTF-8, else Latin-1 (old Windows files). */
    fun decode(b: ByteArray): String {
        if (b.size >= 2 && b[0] == 0xFF.toByte() && b[1] == 0xFE.toByte()) return String(b, 2, b.size - 2, Charsets.UTF_16LE)
        if (b.size >= 2 && b[0] == 0xFE.toByte() && b[1] == 0xFF.toByte()) return String(b, 2, b.size - 2, Charsets.UTF_16BE)
        return try {
            val d = Charsets.UTF_8.newDecoder().onMalformedInput(java.nio.charset.CodingErrorAction.REPORT).onUnmappableCharacter(java.nio.charset.CodingErrorAction.REPORT)
            d.decode(java.nio.ByteBuffer.wrap(b)).toString()
        } catch (e: java.nio.charset.CharacterCodingException) { String(b, Charsets.ISO_8859_1) }
    }

    /** File name without extension, lower case, letters and digits only: "Song - Artist" matches "Song_-_Artist". */
    fun stemKey(fileName: String): String {
        val stem = fileName.substringBeforeLast('.')
        val sb = StringBuilder(stem.length)
        for (ch in stem) if (Character.isLetterOrDigit(ch)) sb.append(ch.lowercaseChar())
        return sb.toString()
    }

    fun clean(raw: String): String = raw.removePrefix("\uFEFF").replace("\r\n", "\n").replace('\r', '\n')

    /** True when at least one line starts with a [mm:ss] time stamp. */
    fun looksLrc(text: String): Boolean = clean(text).lineSequence().any { STAMP.find(it.trimStart())?.range?.first == 0 }

    /** "lrc" | "text" | "none" */
    fun kindOf(text: String): String = when {
        text.isBlank() -> "none"
        looksLrc(text) -> "lrc"
        else -> "text"
    }

    /** Lines sorted by time. A line with several stamps is repeated; [offset:+ms] is applied; metadata tags are skipped. */
    fun parse(raw: String): List<LrcLine> {
        val out = ArrayList<LrcLine>()
        var offsetMs = 0L
        for (line0 in clean(raw).lineSequence()) {
            val line = line0.trim()
            if (line.isEmpty()) continue
            val stamps = ArrayList<Double>()
            var pos = 0
            while (true) {
                val m = STAMP.find(line, pos) ?: break
                if (m.range.first != pos) break
                val frac = m.groupValues[3]
                val f = if (frac.isEmpty()) 0.0 else "0.$frac".toDouble()
                stamps.add(m.groupValues[1].toInt() * 60.0 + m.groupValues[2].toInt() + f)
                pos = m.range.last + 1
            }
            if (stamps.isEmpty()) {
                val meta = META.find(line)
                if (meta != null && meta.groupValues[1].equals("offset", true)) offsetMs = meta.groupValues[2].trim().toLongOrNull() ?: 0L
                continue
            }
            val text = line.substring(pos).trim()   /* word stamps <mm:ss.xx> stay in the text: the UI uses them for word-synced lyrics */
            stamps.forEach { out.add(LrcLine(it, text)) }
        }
        val shift = offsetMs / 1000.0
        return out.map { LrcLine(maxOf(0.0, it.t - shift), it.text) }.sortedBy { it.t }
    }
}
