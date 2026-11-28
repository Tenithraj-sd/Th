package com.aura.music.library

import java.io.File
import java.io.FileOutputStream
import java.security.MessageDigest

enum class ArtSize(val dir: String, val px: Int) { THUMB("t", 300), FULL("f", 800);
    companion object { fun fromPx(px: Int) = if (px > 300) FULL else THUMB }
}

/**
 * On-disk cover cache (pure JVM, no Android):  art/t/<key>.jpg (300 px)  and  art/f/<key>.jpg (800 px).
 * key = hash of the ORIGINAL image bytes, so two tracks sharing one cover share one file.
 * Keys come from JS (getArt), so they are validated before touching the filesystem (no path traversal).
 */
class ArtStore(private val root: File) {
    companion object {
        private val KEY = Regex("^[0-9a-f]{8,40}$")
        fun validKey(k: String?) = k != null && KEY.matches(k)
    }

    fun keyOf(imageBytes: ByteArray): String =
        MessageDigest.getInstance("SHA-1").digest(imageBytes).joinToString("") { String.format("%02x", it) }.take(20)

    fun file(key: String, size: ArtSize): File {
        require(validKey(key)) { "invalid art key" }
        return File(File(root, size.dir), "$key.jpg")
    }

    fun has(key: String, size: ArtSize = ArtSize.THUMB) = validKey(key) && file(key, size).isFile

    /** Atomic: tmp -> fsync -> rename, so a crash never leaves a half-written cover. */
    fun write(key: String, size: ArtSize, jpeg: ByteArray) {
        val dest = file(key, size)
        dest.parentFile!!.mkdirs()
        val tmp = File(dest.parentFile, "$key.tmp")
        FileOutputStream(tmp).use { it.write(jpeg); it.flush(); it.fd.sync() }
        if (!tmp.renameTo(dest)) { dest.delete(); if (!tmp.renameTo(dest)) { tmp.delete(); throw java.io.IOException("art rename failed") } }
    }

    /** Delete covers no track references any more (also leftover .tmp files). Returns files deleted. */
    fun prune(usedKeys: Set<String>): Int {
        var n = 0
        for (s in ArtSize.values()) {
            File(root, s.dir).listFiles()?.forEach { f ->
                val key = f.name.substringBeforeLast('.')
                if (f.name.endsWith(".tmp") || key !in usedKeys) { if (f.delete()) n++ }
            }
        }
        return n
    }

    fun sizeBytes(): Long = ArtSize.values().sumOf { s -> File(root, s.dir).listFiles()?.sumOf { it.length() } ?: 0L }
}
