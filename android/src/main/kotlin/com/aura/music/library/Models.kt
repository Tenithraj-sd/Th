package com.aura.music.library

/** Where the file lives. vol+rel is the identity; uri is a refreshable cache only. */
class Loc(var vol: String, var rel: String, var uri: String, var size: Long, var mtime: Long) {
    val key: String get() = "$vol|$rel"
    fun toMap(): Map<String, Any?> = linkedMapOf("vol" to vol, "rel" to rel, "uri" to uri, "size" to size, "mtime" to mtime)
}

/** What the FILE says. Refreshed by every scan; never holds user edits. */
class Tags(
    var title: String = "", var artist: String = "", var album: String = "", var albumArtist: String = "",
    var trackNo: Int = 0, var discNo: Int = 0, var year: Int = 0, var genre: String = "",
    var duration: Int = 0, var format: String = "", var bitrate: Int = 0,
    var composer: String = "", var lyricist: String = ""        // music director + lyricist, read from the file by TagReader
) {
    fun toMap(): Map<String, Any?> = linkedMapOf(
        "title" to title, "artist" to artist, "album" to album, "albumArtist" to albumArtist,
        "trackNo" to trackNo, "discNo" to discNo, "year" to year, "genre" to genre,
        "duration" to duration, "format" to format, "bitrate" to bitrate,
        "composer" to composer, "lyricist" to lyricist
    )
}

/** Stored in edits{} when the user clears a text tag (a plain blank would mean "no edit"). Reads back as "". */
const val EDIT_CLEARED = "\u200B"

object TrackState { const val ACTIVE = "active"; const val MISSING = "missing"; const val REMOVED = "removed" }

/** The only persisted library entity. Effective value = edits[x] ?: tags.x */
class Track(
    val id: String,
    var state: String,
    var loc: Loc,
    var tags: Tags,
    var fp: String? = null,
    var edits: MutableMap<String, Any?> = LinkedHashMap(),
    var lyricsKind: String = "none",       // lrc | text | none
    var lyricsSrc: String? = null,         // sidecar | embedded | user
    var art: String? = null,               // art cache key
    var addedAt: Long = 0,
    var playCount: Int = 0,
    var lastPlayed: Long = 0,
    var removedAt: Long? = null,
    var textVer: Int = 0                   // version of the text-tag probe that last read this file (0 = never)
) {
    private fun str(k: String, fallback: String) = (edits[k] as? String)?.let { if (it == EDIT_CLEARED) "" else it } ?: fallback   // EDIT_CLEARED = the user cleared this tag
    private fun num(k: String, fallback: Int) = (edits[k] as? Number)?.toInt() ?: fallback

    val title: String get() = str("title", tags.title)
    val artist: String get() = str("artist", tags.artist)
    val album: String get() = str("album", tags.album)
    val albumArtist: String get() = str("albumArtist", tags.albumArtist)
    val genre: String get() = str("genre", tags.genre)
    val composer: String get() = str("composer", tags.composer)
    val lyricist: String get() = str("lyricist", tags.lyricist)
    val year: Int get() = num("year", tags.year)
    val trackNo: Int get() = num("trackNo", tags.trackNo)
    val discNo: Int get() = num("discNo", tags.discNo)

    val albumKey: String get() = Norm.albumKey(albumArtist, artist, album)
    val artists: List<String> get() = Norm.artistsOf(artist, title)

    fun toMap(): Map<String, Any?> = linkedMapOf(
        "id" to id, "state" to state, "loc" to loc.toMap(), "fp" to fp, "tags" to tags.toMap(),
        "edits" to LinkedHashMap(edits), "lyrics" to mapOf("kind" to lyricsKind, "src" to lyricsSrc),
        "art" to art, "addedAt" to addedAt, "playCount" to playCount, "lastPlayed" to lastPlayed,
        "removedAt" to removedAt, "textVer" to textVer
    )

    fun copy(): Track = fromMap(toMap())

    companion object {
        @Suppress("UNCHECKED_CAST")
        private fun m(v: Any?): Map<String, Any?> = (v as? Map<String, Any?>) ?: emptyMap()
        private fun s(m: Map<String, Any?>, k: String) = (m[k] as? String) ?: ""
        private fun n(m: Map<String, Any?>, k: String) = (m[k] as? Number)?.toLong() ?: 0L

        fun fromMap(o: Map<String, Any?>): Track {
            val l = m(o["loc"]); val t = m(o["tags"]); val ly = m(o["lyrics"])
            return Track(
                id = s(o, "id"),
                state = (o["state"] as? String) ?: TrackState.ACTIVE,
                loc = Loc(s(l, "vol"), s(l, "rel"), s(l, "uri"), n(l, "size"), n(l, "mtime")),
                tags = Tags(
                    s(t, "title"), s(t, "artist"), s(t, "album"), s(t, "albumArtist"),
                    n(t, "trackNo").toInt(), n(t, "discNo").toInt(), n(t, "year").toInt(), s(t, "genre"),
                    n(t, "duration").toInt(), s(t, "format"), n(t, "bitrate").toInt(),
                    s(t, "composer"), s(t, "lyricist")
                ),
                fp = o["fp"] as? String,
                edits = LinkedHashMap(m(o["edits"])),
                lyricsKind = (ly["kind"] as? String) ?: "none",
                lyricsSrc = ly["src"] as? String,
                art = o["art"] as? String,
                addedAt = n(o, "addedAt"),
                playCount = n(o, "playCount").toInt(),
                lastPlayed = n(o, "lastPlayed"),
                removedAt = (o["removedAt"] as? Number)?.toLong(),
                textVer = n(o, "textVer").toInt()
            )
        }
    }
}

/** Kept after "empty trash" so the next scan does not resurrect a file that is still on the phone. */
data class Tombstone(val vol: String, val rel: String) {
    val key: String get() = "$vol|$rel"
    fun toMap(): Map<String, Any?> = linkedMapOf("vol" to vol, "rel" to rel)
}

/** One atomic change. A commit is a list of ops written as ONE journal line (all-or-nothing). */
sealed class Op {
    data class Put(val track: Track) : Op()
    /** patch value null = clear that edit ("reset to file tags") */
    data class Edit(val id: String, val patch: Map<String, Any?>) : Op()
    data class SetState(val id: String, val state: String, val removedAt: Long?) : Op()
    data class Delete(val id: String, val tombstone: Boolean) : Op()
    data class SetGeneration(val generation: Long) : Op()
    /** Forget a tombstone (the file is gone from a mounted volume, so it can no longer resurrect). */
    data class DropTombstone(val key: String) : Op()
    /** Play statistics; cheap, not a user edit. */
    data class Played(val id: String, val at: Long) : Op()

    fun toMap(): Map<String, Any?> = when (this) {
        is Put -> linkedMapOf("o" to "put", "t" to track.toMap())
        is Edit -> linkedMapOf("o" to "edit", "id" to id, "p" to patch)
        is SetState -> linkedMapOf("o" to "state", "id" to id, "s" to state, "r" to removedAt)
        is Delete -> linkedMapOf("o" to "del", "id" to id, "z" to tombstone)
        is SetGeneration -> linkedMapOf("o" to "gen", "g" to generation)
        is DropTombstone -> linkedMapOf("o" to "dtomb", "k" to key)
        is Played -> linkedMapOf("o" to "played", "id" to id, "a" to at)
    }

    companion object {
        @Suppress("UNCHECKED_CAST")
        fun fromMap(m: Map<String, Any?>): Op = when (m["o"]) {
            "put" -> Put(Track.fromMap(m["t"] as Map<String, Any?>))
            "edit" -> Edit(m["id"] as String, (m["p"] as? Map<String, Any?>) ?: emptyMap())
            "state" -> SetState(m["id"] as String, m["s"] as String, (m["r"] as? Number)?.toLong())
            "del" -> Delete(m["id"] as String, m["z"] == true)
            "gen" -> SetGeneration((m["g"] as Number).toLong())
            "dtomb" -> DropTombstone(m["k"] as String)
            "played" -> Played(m["id"] as String, (m["a"] as Number).toLong())
            else -> throw IllegalArgumentException("Unknown op ${m["o"]}")
        }
    }
}
