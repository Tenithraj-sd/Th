package com.aura.music.library

import java.text.Normalizer

/**
 * Text rules shared by album/artist identity. Mirrors the splitting rule of the web
 * app's artistsOf() so the Kotlin engine and the JS UI always agree.
 */
object Norm {
    private val MARKS = Regex("\\p{M}+")
    private val APOS = Regex("['\u2019`]")
    private val PUNCT = Regex("[^\\p{L}\\p{N}\\s]")
    private val WS = Regex("\\s+")
    private val SPLIT = Regex(
        "\\s*(?:,|&|;|/|\\bfeat\\.?|\\bft\\.?|\\bfeaturing\\b|\\bwith\\b|\\bx\\b|\\band\\b)\\s*",
        RegexOption.IGNORE_CASE
    )
    private val TITLE_FEAT = Regex(
        "[(\\[]\\s*(?:feat\\.?|ft\\.?|featuring|with)\\s+([^)\\]]+)[)\\]]",
        RegexOption.IGNORE_CASE
    )
    const val UNKNOWN_ALBUM = "Unknown Album"
    const val UNKNOWN_ARTIST = "Unknown Artist"
    const val VARIOUS = "various artists"

    /** lowercase, no diacritics, no punctuation, single spaces. "Café  Del Mar!" -> "cafe del mar" */
    fun norm(s: String?): String {
        if (s.isNullOrBlank()) return ""
        return Normalizer.normalize(s, Normalizer.Form.NFD)
            .replace(MARKS, "")
            .lowercase()
            .replace(APOS, "")
            .replace(PUNCT, " ")
            .replace(WS, " ")
            .trim()
    }

    fun splitNames(s: String?): List<String> =
        (s ?: "").split(SPLIT).map { it.trim() }.filter { it.isNotEmpty() }

    /** Every credited artist: the artist tag plus "(feat. X)" in the title. Deduplicated by norm(). */
    fun artistsOf(artist: String?, title: String?): List<String> {
        val out = ArrayList<String>()
        val seen = HashSet<String>()
        fun add(n: String) { val k = norm(n); if (k.isNotEmpty() && seen.add(k)) out.add(n) }
        splitNames(artist).forEach(::add)
        TITLE_FEAT.find(title ?: "")?.let { splitNames(it.groupValues[1]).forEach(::add) }
        return out
    }

    /**
     * Album identity: norm(albumArtist || primary artist) | norm(album).
     * Same title + different album artist = different albums, unless the album artist is "Various Artists".
     */
    fun albumKey(albumArtist: String?, artist: String?, album: String?): String {
        val owner = norm(albumArtist).ifEmpty { norm(splitNames(artist).firstOrNull()) }
        val a = norm(album).ifEmpty { norm(UNKNOWN_ALBUM) }
        return "$owner|$a"
    }

    fun artistKey(name: String?): String = norm(name)
}
