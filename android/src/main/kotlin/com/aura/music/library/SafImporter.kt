package com.aura.music.library

import android.content.ContentResolver
import android.content.Context
import android.media.MediaMetadataRetriever
import android.net.Uri
import android.os.Build
import android.provider.DocumentsContract

/**
 * Storage Access Framework side: files picked by the user (ACTION_OPEN_DOCUMENT) and folders (ACTION_OPEN_DOCUMENT_TREE).
 * Produces [DiskFile]s whose vol|rel identity matches what MediaStore would report for the same file, so a later
 * MediaStore scan finds the same track instead of creating a duplicate.
 *
 * NOTE: needs the Android SDK, so it is NOT covered by the JVM self-tests.
 */
class SafImporter(private val ctx: Context) {
    companion object {
        val AUDIO_EXT = setOf("mp3", "flac", "m4a", "aac", "ogg", "oga", "opus", "wav", "wma", "aif", "aiff", "alac", "amr", "mka", "wv", "ape")
        const val MEDIA_DOCS = "com.android.providers.media.documents"
        const val EXTERNAL_DOCS = "com.android.externalstorage.documents"
        const val SAF_VOL = "saf"
        fun extOf(name: String) = name.substringAfterLast('.', "").lowercase()
        fun isAudioName(name: String) = extOf(name) in AUDIO_EXT
    }

    private val cr: ContentResolver get() = ctx.contentResolver

    /** One audio file found while walking a tree. */
    class Entry(val uri: Uri, val docId: String, val authority: String, val name: String, val size: Long, val mtime: Long, val sidecarKey: String)
    class Walk(val audio: List<Entry>, val sidecars: Map<String, Uri>)

    fun primaryVolume() = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) "external_primary" else "external"

    /** (vol, rel) for a document id. Internal storage and SD cards line up with MediaStore volume names. */
    fun locOf(authority: String, docId: String): Pair<String, String> {
        if (authority == EXTERNAL_DOCS) {
            val i = docId.indexOf(':')
            if (i > 0) {
                val v = docId.substring(0, i); val p = docId.substring(i + 1)
                return (if (v.equals("primary", true)) primaryVolume() else v.lowercase()) to p
            }
        }
        if (docId.startsWith("raw:")) {                                  // Downloads provider on some devices
            val path = docId.removePrefix("raw:"); val root = "/storage/emulated/0/"
            if (path.startsWith(root)) return primaryVolume() to path.removePrefix(root)
        }
        return SAF_VOL to "$authority/$docId"
    }

    /** (size, mtime in seconds) of a document, or null when it is gone or we lost the permission. */
    fun stat(uri: Uri): Pair<Long, Long>? = try {
        cr.query(uri, arrayOf(DocumentsContract.Document.COLUMN_SIZE, DocumentsContract.Document.COLUMN_LAST_MODIFIED), null, null, null)?.use { c ->
            if (c.moveToFirst()) (if (c.isNull(0)) 0L else c.getLong(0)) to ((if (c.isNull(1)) 0L else c.getLong(1)) / 1000) else null
        }
    } catch (e: Exception) { null }

    fun readText(uri: Uri, maxBytes: Int = 512 * 1024): String? = try {
        cr.openInputStream(uri)?.use { s -> Lrc.decode(s.readBytes().let { if (it.size > maxBytes) it.copyOf(maxBytes) else it }) }
    } catch (e: Exception) { null }

    /** Tags via MediaMetadataRetriever (SAF files may not be in MediaStore). Never throws. */
    fun readTags(uri: Uri, fileName: String): Tags {
        val base = fileName.substringBeforeLast('.')
        val ext = extOf(fileName)
        val r = MediaMetadataRetriever()
        return try {
            r.setDataSource(ctx, uri)
            fun g(k: Int) = r.extractMetadata(k)?.trim().orEmpty()
            val track = g(MediaMetadataRetriever.METADATA_KEY_CD_TRACK_NUMBER).substringBefore('/').toIntOrNull() ?: 0
            val disc = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P)
                g(MediaMetadataRetriever.METADATA_KEY_DISC_NUMBER).substringBefore('/').toIntOrNull() ?: 0 else 0
            val year = (g(MediaMetadataRetriever.METADATA_KEY_YEAR).ifEmpty { g(MediaMetadataRetriever.METADATA_KEY_DATE) }).take(4).toIntOrNull() ?: 0
            val title = g(MediaMetadataRetriever.METADATA_KEY_TITLE).takeIf { it.isNotBlank() && !Mojibake.looksBroken(it) } ?: base
            Tags(
                title = title,
                artist = g(MediaMetadataRetriever.METADATA_KEY_ARTIST).takeIf { it != "<unknown>" } ?: "",
                album = g(MediaMetadataRetriever.METADATA_KEY_ALBUM),
                albumArtist = g(MediaMetadataRetriever.METADATA_KEY_ALBUMARTIST),
                trackNo = track, discNo = disc, year = year,
                genre = g(MediaMetadataRetriever.METADATA_KEY_GENRE),
                duration = ((g(MediaMetadataRetriever.METADATA_KEY_DURATION).toLongOrNull() ?: 0L) / 1000).toInt(),
                format = g(MediaMetadataRetriever.METADATA_KEY_MIMETYPE).substringAfter('/').ifEmpty { ext },
                bitrate = ((g(MediaMetadataRetriever.METADATA_KEY_BITRATE).toLongOrNull() ?: 0L) / 1000).toInt()
            )
        } catch (e: Exception) {
            Tags(title = base, format = ext)
        } finally { runCatching { r.release() } }
    }

    /** A document picked with ACTION_OPEN_DOCUMENT. Returns null for non-audio, unreadable, or media-provider documents (see [isMediaDocument]). */
    fun describe(uri: Uri): DiskFile? {
        val authority = uri.authority ?: return null
        val docId = try { DocumentsContract.getDocumentId(uri) } catch (e: Exception) { return null }
        val q = try {
            cr.query(uri, arrayOf(
                DocumentsContract.Document.COLUMN_DISPLAY_NAME, DocumentsContract.Document.COLUMN_MIME_TYPE,
                DocumentsContract.Document.COLUMN_SIZE, DocumentsContract.Document.COLUMN_LAST_MODIFIED
            ), null, null, null)
        } catch (e: Exception) { null } ?: return null
        val name: String; val mime: String; val size: Long; val mtime: Long
        q.use { c ->
            if (!c.moveToFirst()) return null
            name = c.getString(0) ?: return null; mime = c.getString(1) ?: ""
            size = if (c.isNull(2)) 0L else c.getLong(2); mtime = (if (c.isNull(3)) 0L else c.getLong(3)) / 1000
        }
        if (!(mime.startsWith("audio/") || isAudioName(name))) return null
        val (vol, rel) = locOf(authority, docId)
        return DiskFile(vol, rel, uri.toString(), size, mtime, readTags(uri, name))
    }

    /** Documents from the system "Audio" picker live in the media provider; MediaStore already knows them. */
    fun isMediaDocument(uri: Uri) = uri.authority == MEDIA_DOCS
    /** The MediaStore row id behind such a document ("audio:1234" -> "1234"). */
    fun mediaIdOf(uri: Uri): String? = try { DocumentsContract.getDocumentId(uri).substringAfter(':') } catch (e: Exception) { null }

    /** Walk a granted tree: all audio files (stat only, no tags) and .lrc files, keyed so they can be paired. */
    fun walk(tree: Uri, shouldStop: () -> Boolean = { false }): Walk {
        val authority = tree.authority ?: return Walk(emptyList(), emptyMap())
        val rootId = try { DocumentsContract.getTreeDocumentId(tree) } catch (e: Exception) { return Walk(emptyList(), emptyMap()) }
        val audio = ArrayList<Entry>(); val lrc = HashMap<String, Uri>()
        val stack = ArrayDeque<String>(); stack.addLast(rootId)
        val cols = arrayOf(
            DocumentsContract.Document.COLUMN_DOCUMENT_ID, DocumentsContract.Document.COLUMN_DISPLAY_NAME,
            DocumentsContract.Document.COLUMN_MIME_TYPE, DocumentsContract.Document.COLUMN_SIZE, DocumentsContract.Document.COLUMN_LAST_MODIFIED
        )
        while (stack.isNotEmpty() && !shouldStop()) {
            val dir = stack.removeLast()
            try {
                cr.query(DocumentsContract.buildChildDocumentsUriUsingTree(tree, dir), cols, null, null, null)?.use { c ->
                    while (c.moveToNext()) {
                        val id = c.getString(0) ?: continue; val name = c.getString(1) ?: continue; val mime = c.getString(2) ?: ""
                        if (mime == DocumentsContract.Document.MIME_TYPE_DIR) { stack.addLast(id); continue }
                        val key = "$dir/${Lrc.stemKey(name)}"
                        val uri = DocumentsContract.buildDocumentUriUsingTree(tree, id)
                        when {
                            extOf(name) == "lrc" -> lrc[key] = uri
                            mime.startsWith("audio/") || isAudioName(name) -> audio.add(Entry(
                                uri, id, authority, name,
                                if (c.isNull(3)) 0L else c.getLong(3), (if (c.isNull(4)) 0L else c.getLong(4)) / 1000, key
                            ))
                        }
                    }
                }
            } catch (e: Exception) { /* a folder we may not read: skip it, keep walking */ }
        }
        return Walk(audio, lrc)
    }
}
