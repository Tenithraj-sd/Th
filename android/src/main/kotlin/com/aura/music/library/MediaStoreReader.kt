package com.aura.music.library

import android.content.ContentResolver
import android.content.ContentUris
import android.content.Context
import android.net.Uri
import android.os.Build
import android.provider.MediaStore

/**
 * Android side of the scanner: reads every audio row from MediaStore in ONE query per volume
 * (MediaStore already indexed the tags, so no file is opened) and turns them into [DiskFile]s.
 *
 * NOTE: needs the Android SDK, so it is NOT covered by the JVM self-tests. Compile it in Android Studio / CI.
 */
class MediaStoreReader(private val ctx: Context) : LibrarySource {

    /** Combined per-volume generation, or -1 when unsupported (Android < 11). Equal value => nothing changed. */
    override fun generation(): Long {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R) return -1L
        var g = 17L
        for (v in MediaStore.getExternalVolumeNames(ctx).sorted()) {
            g = g * 31 + MediaStore.getGeneration(ctx, v)
        }
        return g
    }

    override fun volumes(): Set<String> =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) MediaStore.getExternalVolumeNames(ctx) else setOf("external")

    override fun readAll(onProgress: ((Int) -> Unit)?): List<DiskFile> {
        val out = ArrayList<DiskFile>(4096)
        val volumes: Set<String> = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q)
            MediaStore.getExternalVolumeNames(ctx) else setOf("external")
        for (vol in volumes) {
            val base: Uri = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q)
                MediaStore.Audio.Media.getContentUri(vol) else MediaStore.Audio.Media.EXTERNAL_CONTENT_URI
            val cols = ArrayList<String>().apply {
                addAll(listOf(
                    MediaStore.Audio.Media._ID, MediaStore.Audio.Media.TITLE, MediaStore.Audio.Media.ARTIST,
                    MediaStore.Audio.Media.ALBUM, MediaStore.Audio.Media.TRACK, MediaStore.Audio.Media.YEAR,
                    MediaStore.Audio.Media.DURATION, MediaStore.Audio.Media.SIZE, MediaStore.Audio.Media.DATE_MODIFIED,
                    MediaStore.Audio.Media.DISPLAY_NAME, MediaStore.Audio.Media.MIME_TYPE
                ))
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) add(MediaStore.Audio.Media.RELATIVE_PATH)
                else add(MediaStore.Audio.Media.DATA)
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                    add(MediaStore.Audio.Media.ALBUM_ARTIST); add(MediaStore.Audio.Media.GENRE)
                    add(MediaStore.Audio.Media.DISC_NUMBER); add(MediaStore.Audio.Media.BITRATE)
                }
            }.toTypedArray()

            val c = ctx.contentResolver.query(
                base, cols, "${MediaStore.Audio.Media.IS_MUSIC} != 0 AND ${MediaStore.Audio.Media.SIZE} > 0", null, null
            ) ?: continue
            c.use {
                fun idx(n: String) = it.getColumnIndex(n)
                val iId = idx(MediaStore.Audio.Media._ID); val iTitle = idx(MediaStore.Audio.Media.TITLE)
                val iArtist = idx(MediaStore.Audio.Media.ARTIST); val iAlbum = idx(MediaStore.Audio.Media.ALBUM)
                val iTrack = idx(MediaStore.Audio.Media.TRACK); val iYear = idx(MediaStore.Audio.Media.YEAR)
                val iDur = idx(MediaStore.Audio.Media.DURATION); val iSize = idx(MediaStore.Audio.Media.SIZE)
                val iMod = idx(MediaStore.Audio.Media.DATE_MODIFIED); val iName = idx(MediaStore.Audio.Media.DISPLAY_NAME)
                val iMime = idx(MediaStore.Audio.Media.MIME_TYPE)
                val iRel = idx(MediaStore.Audio.Media.RELATIVE_PATH); val iData = idx(MediaStore.Audio.Media.DATA)
                val iAA = idx("album_artist"); val iGenre = idx("genre"); val iDisc = idx("disc_number"); val iBr = idx("bitrate")

                while (it.moveToNext()) {
                    val name = it.getString(iName) ?: continue
                    val rel = if (iRel >= 0) (it.getString(iRel) ?: "") + name
                    else (it.getString(iData) ?: name).substringAfter("/storage/emulated/0/")
                    var track = it.getInt(iTrack); var disc = if (iDisc >= 0) parseLeadingInt(it.getString(iDisc)) else 0
                    if (track >= 1000) { disc = track / 1000; track %= 1000 }      // pre-Android 11 encodes disc*1000+track
                    val title = it.getString(iTitle)?.takeIf { s -> s.isNotBlank() && !Mojibake.looksBroken(s) }
                        ?: name.substringBeforeLast('.')
                    val tags = Tags(
                        title = title,
                        artist = it.getString(iArtist)?.takeIf { s -> s != "<unknown>" } ?: "",
                        album = it.getString(iAlbum) ?: "",
                        albumArtist = if (iAA >= 0) it.getString(iAA) ?: "" else "",
                        trackNo = track, discNo = disc, year = it.getInt(iYear),
                        genre = if (iGenre >= 0) it.getString(iGenre) ?: "" else "",
                        duration = (it.getLong(iDur) / 1000).toInt(),
                        format = (it.getString(iMime) ?: "").substringAfter('/').ifEmpty { name.substringAfterLast('.', "") },
                        bitrate = if (iBr >= 0) it.getInt(iBr) / 1000 else 0
                    )
                    val uri = ContentUris.withAppendedId(base, it.getLong(iId)).toString()
                    out.add(DiskFile(vol, rel, uri, it.getLong(iSize), it.getLong(iMod), tags))
                    if (out.size % 500 == 0) onProgress?.invoke(out.size)
                }
            }
        }
        onProgress?.invoke(out.size)
        return out
    }

    /** First 64 KB of a file: input for [Fingerprint.of]. Returns null if unreadable. */
    override fun head(uri: String): ByteArray? = try {
        ctx.contentResolver.openInputStream(Uri.parse(uri))?.use { s ->
            val buf = ByteArray(Fingerprint.HEAD_BYTES)
            var n = 0
            while (n < buf.size) { val r = s.read(buf, n, buf.size - n); if (r < 0) break; n += r }
            buf.copyOf(n)
        }
    } catch (e: Exception) { null }

    private fun parseLeadingInt(s: String?): Int = s?.takeWhile { it.isDigit() }?.toIntOrNull() ?: 0
}

/** Old ID3 tags are sometimes decoded with the wrong charset. Detect the obvious cases and fall back to the filename. */
object Mojibake {
    fun looksBroken(s: String): Boolean {
        if (s.contains('�')) return true
        var odd = 0
        for (ch in s) if (ch in 'À'..'ÿ' || ch in '\u0080'..'\u009F') odd++
        return s.length >= 4 && odd * 3 >= s.length * 2 && s.any { it in '\u0080'..'\u009F' || it == 'Ã' || it == 'Â' }
    }
}
