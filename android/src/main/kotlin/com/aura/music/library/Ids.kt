package com.aura.music.library

import java.security.MessageDigest

object Ids {
    private const val ALPHABET = "0123456789abcdefghjkmnpqrstvwxyz"

    /**
     * Mint a track id ONCE. The path is only the seed; the id is then stored in the meta file forever,
     * so retagging or moving a file never changes it. Collisions get a salt.
     */
    fun mint(vol: String, rel: String, exists: (String) -> Boolean): String {
        var salt = 0
        while (true) {
            val h = MessageDigest.getInstance("SHA-1").digest(("$vol|$rel" + if (salt == 0) "" else "#$salt").toByteArray())
            var bits = 0L
            for (i in 0 until 7) bits = (bits shl 8) or (h[i].toLong() and 0xff)
            val sb = StringBuilder("t_")
            for (i in 0 until 10) sb.append(ALPHABET[((bits shr (50 - 5 * (i + 1) + 6)) and 31).toInt()])
            val id = sb.toString()
            if (!exists(id)) return id
            salt++
        }
    }
}

object Fingerprint {
    /** sha1(first 64 KB + size), 24 hex chars. Cheap, and survives moves and renames. */
    fun of(head: ByteArray, size: Long): String {
        val md = MessageDigest.getInstance("SHA-1")
        md.update(head); md.update(size.toString().toByteArray())
        return md.digest().joinToString("") { String.format("%02x", it) }.take(24)
    }
    const val HEAD_BYTES = 64 * 1024
}
