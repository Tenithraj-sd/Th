package com.aura.music.library

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.media.MediaMetadataRetriever
import android.net.Uri
import java.io.ByteArrayOutputStream
import java.io.File

/**
 * Android side of the cover cache: reads the embedded picture, scales it, stores JPEGs through [ArtStore].
 * Covers are served to the WebView as FILES (lazy <img> URLs), never as base64 through the bridge.
 *
 * NOTE: needs the Android SDK, so it is NOT covered by the JVM self-tests. Compile it in Android Studio / CI.
 * Call [extract] from the scan/ingest background coroutine for NEW tracks only, never on the UI thread.
 */
class ArtCache(private val ctx: Context, val store: ArtStore) : ArtPort {

    /** Embedded cover of [uri] -> art key (thumbnail written). Null when the file has no cover. */
    override fun extract(uri: String): String? {
        val bytes = embedded(uri) ?: return null
        val key = store.keyOf(bytes)
        if (!store.has(key, ArtSize.THUMB)) {
            val thumb = scale(bytes, ArtSize.THUMB.px) ?: return null
            store.write(key, ArtSize.THUMB, thumb)
        }
        return key
    }

    /** File for (key,size). The 800 px version is made on first request from the track's own file. */
    fun get(key: String, size: ArtSize, sourceUri: String?): File? {
        if (!ArtStore.validKey(key)) return null
        val f = store.file(key, size)
        if (f.isFile) return f
        if (sourceUri == null) return null
        val bytes = embedded(sourceUri) ?: return null
        if (store.keyOf(bytes) != key) return null                 // file was retagged: the key no longer matches
        val jpeg = scale(bytes, size.px) ?: return null
        store.write(key, size, jpeg)
        return f
    }

    /** Our own reader first (MP3 / FLAC / M4A: reliable for lossless files), Android's retriever only as a backup. */
    private fun embedded(uri: String): ByteArray? {
        AndroidTags.read(ctx, uri, "", wantPicture = true, wantLyrics = false)?.picture?.let { return it }
        val r = MediaMetadataRetriever()
        return try {
            r.setDataSource(ctx, Uri.parse(uri)); r.embeddedPicture
        } catch (e: Exception) { null } finally { runCatching { r.release() } }
    }

    /** Decode with sampling (no full-size bitmap in memory), scale so the longest side <= maxPx, never upscale. */
    private fun scale(src: ByteArray, maxPx: Int): ByteArray? {
        val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        BitmapFactory.decodeByteArray(src, 0, src.size, bounds)
        if (bounds.outWidth <= 0 || bounds.outHeight <= 0) return null
        var sample = 1
        while (bounds.outWidth / (sample * 2) >= maxPx && bounds.outHeight / (sample * 2) >= maxPx) sample *= 2
        val bmp = BitmapFactory.decodeByteArray(src, 0, src.size, BitmapFactory.Options().apply { inSampleSize = sample }) ?: return null
        val longest = maxOf(bmp.width, bmp.height)
        val out = if (longest > maxPx) {
            val k = maxPx.toFloat() / longest
            Bitmap.createScaledBitmap(bmp, maxOf(1, (bmp.width * k).toInt()), maxOf(1, (bmp.height * k).toInt()), true)
        } else bmp
        val bos = ByteArrayOutputStream()
        out.compress(Bitmap.CompressFormat.JPEG, 85, bos)
        if (out !== bmp) bmp.recycle()
        out.recycle()
        return bos.toByteArray()
    }
}

/** [RandomSource] over a content:// uri (MediaStore or SAF) using a seekable file descriptor. */
class ContentSource(ctx: Context, uri: Uri) : RandomSource, java.io.Closeable {
    private val pfd = ctx.contentResolver.openFileDescriptor(uri, "r") ?: throw java.io.IOException("cannot open $uri")
    private val ch = java.io.FileInputStream(pfd.fileDescriptor).channel
    override val size: Long = ch.size()
    override fun read(pos: Long, len: Int): ByteArray {
        if (pos < 0 || pos >= size || len <= 0) return ByteArray(0)
        val n = minOf(len.toLong(), size - pos).toInt()
        val buf = java.nio.ByteBuffer.allocate(n)
        var p = pos
        while (buf.hasRemaining()) { val r = ch.read(buf, p); if (r <= 0) break; p += r }
        return buf.array().copyOf(buf.position())
    }
    override fun close() { runCatching { ch.close() }; runCatching { pfd.close() } }
}

object AndroidTags {
    /** Cover and/or lyrics stored inside the audio file at [uri]; null when the file cannot be opened. */
    fun read(ctx: Context, uri: String, fileName: String, wantPicture: Boolean, wantLyrics: Boolean): EmbeddedMeta? = try {
        ContentSource(ctx, Uri.parse(uri)).use { TagReader.read(it, fileName, wantPicture, wantLyrics) }
    } catch (e: Throwable) { null }

    /** Title, singers, album, year, composer and lyricist stored inside the file at [uri]; null when it cannot be opened. */
    fun readText(ctx: Context, uri: String, fileName: String): TextTags? = try {
        ContentSource(ctx, Uri.parse(uri)).use { TagReader.readText(it, fileName) }
    } catch (e: Throwable) { null }
}
