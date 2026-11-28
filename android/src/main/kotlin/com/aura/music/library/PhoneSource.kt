package com.aura.music.library

import android.net.Uri

/**
 * What the engine scans: MediaStore  +  remembered SAF source folders  +  individually picked files that MediaStore
 * does not know. Without the last two, a scan would mark every SAF-only song "missing" (it is not in MediaStore).
 *
 * Called only from the engine's single thread (inside LibraryEngine.scan), so reading [known] is safe.
 * NOTE: needs the Android SDK, so it is NOT covered by the JVM self-tests.
 */
class PhoneSource(
    private val media: MediaStoreReader,
    private val saf: SafImporter,
    private val folders: () -> List<Uri>,
    private val known: () -> Collection<Track>,
    private val now: () -> Long = { System.currentTimeMillis() },
    /** Song Sources: folders ("vol|rel/", see [FolderFilter]) whose songs must not enter the library. */
    private val excluded: () -> Collection<String> = { emptyList() }
) : LibrarySource {
    companion object { const val FOLDER_REWALK_MS = 10 * 60 * 1000L }

    @Volatile private var lastFolderWalk = 0L

    /** Include folders as "vol|rel/" (the remembered SAF trees that sit on phone storage). */
    fun includePrefixes(): List<String> = folders().mapNotNull { tree ->
        val a = tree.authority ?: return@mapNotNull null
        val id = try { android.provider.DocumentsContract.getTreeDocumentId(tree) } catch (e: Exception) { return@mapNotNull null }
        val (vol, rel) = saf.locOf(a, id)
        if (vol == SafImporter.SAF_VOL) null else FolderFilter.key(vol, rel)
    }
    private fun filterSig(): String = (FolderFilter.lower(excluded()).sorted() + "#" + FolderFilter.lower(includePrefixes()).sorted()).joinToString("\n")
    /** the rules the last scan used; a different rule set means the cheap "nothing changed" skip must not be taken */
    @Volatile private var lastSig: String? = null
    /** Sidecar .lrc documents seen during the last folder walk, by track key. Consumed by the lyrics probe. */
    val sidecars = HashMap<String, Uri>()

    /**
     * MediaStore's generation cannot see changes inside SAF folders, so with remembered folders we only trust it
     * for [FOLDER_REWALK_MS] after the last walk; after that we return -1 (= "unknown", never skip).
     */
    override fun generation(): Long {
        val g = media.generation()
        if (lastSig == null) lastSig = filterSig()
        if (filterSig() != lastSig) return -1L
        return if (g >= 0 && folders().isNotEmpty() && now() - lastFolderWalk > FOLDER_REWALK_MS) -1L else g
    }

    override fun volumes(): Set<String> = media.volumes()
    override fun head(uri: String): ByteArray? = media.head(uri)

    override fun readAll(onProgress: ((Int) -> Unit)?): List<DiskFile> {
        val out = ArrayList<DiskFile>(media.readAll(onProgress))
        val keys = HashSet<String>(out.size * 2).also { s -> out.forEach { s.add(it.key) } }
        val byKey = HashMap<String, Track>().also { m -> known().forEach { m[it.loc.key] = it } }

        // 1. remembered folders: new files appear, known ones are matched by size+mtime (tags are not re-read)
        for (tree in folders()) {
            val w = saf.walk(tree)
            for (e in w.audio) {
                val (vol, rel) = saf.locOf(e.authority, e.docId); val key = "$vol|$rel"
                w.sidecars[e.sidecarKey]?.let { sidecars[key] = it }
                if (!keys.add(key)) continue                                  // MediaStore already has it (or duplicate)
                val t = byKey[key]
                val tags = if (t != null && t.loc.size == e.size && t.loc.mtime == e.mtime) t.tags else saf.readTags(e.uri, e.name)
                out.add(DiskFile(vol, rel, e.uri.toString(), e.size, e.mtime, tags))
            }
            onProgress?.invoke(out.size)
        }

        // 2. individually picked files (not in MediaStore, not in a remembered folder): still there?
        for (t in known()) {
            if (t.state == TrackState.REMOVED || t.loc.key in keys || t.loc.uri.startsWith("content://media/")) continue
            val uri = Uri.parse(t.loc.uri)
            val st = saf.stat(uri) ?: continue                                // gone or permission lost -> missing
            val tags = if (st.first == t.loc.size && st.second == t.loc.mtime) t.tags else saf.readTags(uri, t.loc.rel.substringAfterLast('/'))
            out.add(DiskFile(t.loc.vol, t.loc.rel, t.loc.uri, st.first, st.second, tags)); keys.add(t.loc.key)
        }
        if (folders().isNotEmpty()) lastFolderWalk = now()
        lastSig = filterSig()
        // Song Sources: drop every file the Exclude folders cover (an Include folder inside an excluded one still counts).
        // The diff then removes such tracks from the library, so an excluded folder never contributes songs.
        val ex = FolderFilter.lower(excluded())
        val kept = if (ex.isEmpty()) out else {
            val inc = FolderFilter.lower(includePrefixes())
            out.filter { FolderFilter.allowed(it.key, inc, ex) }
        }
        onProgress?.invoke(kept.size)
        return kept
    }
}
