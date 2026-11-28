package com.aura.music.library

/**
 * Song Sources: Include / Exclude folder rules. Pure Kotlin (no Android), so it can be self-tested on the JVM.
 *
 * A folder is written "vol|rel/" (volume name as MediaStore reports it, then the path inside the volume, always ending in "/").
 * Case is kept for display; every comparison is case-insensitive.
 *
 * Rule: the MOST SPECIFIC (longest) matching folder wins.
 *   - no Exclude folder contains the file           -> the file stays
 *   - an Exclude folder contains it, no Include does -> the file is dropped
 *   - both contain it: the longer one wins, a tie goes to Include
 *   so  exclude Music/ + include Music/Keep/ keeps every file inside Music/Keep/;  include Music/ + exclude Music/Skip/ drops every file inside Music/Skip/.
 */
object FolderFilter {
    /** "vol|rel/" for a folder; rel may have leading / trailing slashes. */
    fun key(vol: String, rel: String): String {
        val r = rel.replace('\\', '/').trim('/')
        return vol + "|" + (if (r.isEmpty()) "" else "$r/")
    }

    fun lower(list: Collection<String>): List<String> = list.map { it.lowercase() }.distinct()

    private fun longest(k: String, folders: List<String>): Int {
        var best = -1
        for (p in folders) if (p.length > best && k.startsWith(p)) best = p.length
        return best
    }

    /** [fileKey] = "vol|rel/of/file.mp3" (DiskFile.key). [include] / [exclude] must already be lower-cased ([lower]). */
    fun allowed(fileKey: String, include: List<String>, exclude: List<String>): Boolean {
        if (exclude.isEmpty()) return true
        val k = fileKey.lowercase()
        val ex = longest(k, exclude)
        if (ex < 0) return true
        return longest(k, include) >= ex
    }

    /** Directory walks: skip a whole folder when it is excluded and no Include folder lies inside it. [dirKey] ends with "/". */
    fun skipDir(dirKey: String, include: List<String>, exclude: List<String>): Boolean {
        if (exclude.isEmpty()) return false
        val k = dirKey.lowercase()
        if (allowed(k, include, exclude)) return false
        return include.none { it.startsWith(k) }
    }
}
