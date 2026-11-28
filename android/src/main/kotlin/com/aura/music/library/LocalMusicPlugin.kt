package com.aura.music.library

import android.Manifest
import android.app.Activity
import android.app.RecoverableSecurityException
import android.content.ContentUris
import android.content.Intent
import android.database.ContentObserver
import android.media.AudioManager
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.os.Handler
import android.os.Looper
import android.provider.DocumentsContract
import android.provider.MediaStore
import android.util.Log
import android.view.HapticFeedbackConstants
import androidx.activity.result.ActivityResult
import com.getcapacitor.JSArray
import com.getcapacitor.JSObject
import com.getcapacitor.PermissionState
import com.getcapacitor.Plugin
import com.getcapacitor.PluginCall
import com.getcapacitor.PluginMethod
import com.getcapacitor.annotation.ActivityCallback
import com.getcapacitor.annotation.CapacitorPlugin
import com.getcapacitor.annotation.Permission
import com.getcapacitor.annotation.PermissionCallback
import org.json.JSONArray
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicBoolean
import java.util.zip.ZipEntry
import java.util.zip.ZipInputStream
import java.util.zip.ZipOutputStream

/**
 * Capacitor bridge for the library engine (plan §7). JS name: `LocalMusic`.
 *
 * THREADING: [LibraryEngine], [MetaStore], [UserStore] are touched ONLY from [exec], a single-thread executor =
 * the single writer. Plugin methods just validate arguments and hand work to it. Cover files are read on [io].
 *
 * WIRE FORMAT: tracks are the UI shape from [LibraryEngine.ui]. Events: libraryChanged / scanProgress / trashChanged.
 * Every commit emits exactly one libraryChanged whose `seq` is previous+1; JS must re-open() on a gap.
 *
 * NOTE: needs the Android SDK + Capacitor 3+, so it is NOT covered by the JVM self-tests.
 */
@CapacitorPlugin(
    name = "LocalMusic",
    permissions = [
        Permission(alias = "audio", strings = [Manifest.permission.READ_MEDIA_AUDIO]),
        Permission(alias = "audioLegacy", strings = [Manifest.permission.READ_EXTERNAL_STORAGE]),
        Permission(alias = "notifications", strings = ["android.permission.POST_NOTIFICATIONS"])
    ]
)
class LocalMusicPlugin : Plugin() {

    companion object {
        private const val TAG = "AuraLibrary"
        private const val BIG_DELTA = 500                 // more changed tracks than this -> tell JS to reload the snapshot
        private const val PREFS = "aura_library"
        private const val PREF_FOLDERS = "folders"
        private const val PREF_EXCLUDE = "exclude_folders"      // Song Sources: "vol|rel/" strings (FolderFilter)
        private const val PROBE_VER = 2                 // bump to make every song's cover/lyrics be read again once
        private val SAFE_ID = Regex("^[A-Za-z0-9_-]{1,64}$")
        private val BACKUP_FILES = listOf("library.db", "library.meta.json", "library.journal.ndjson", "library.journal.prev.ndjson", "user.json", "data.db")
        private const val MAX_BACKUP_BYTES = 128L * 1024 * 1024
        private const val ACTION_INTENT_SENDER_REQUEST = "androidx.activity.result.contract.action.INTENT_SENDER_REQUEST"
        private const val EXTRA_INTENT_SENDER_REQUEST = "androidx.activity.result.contract.extra.INTENT_SENDER_REQUEST"
    }

    // ───────────────────────────── plumbing ─────────────────────────────

    private val exec = Executors.newSingleThreadExecutor { r -> Thread(r, "aura-library").apply { isDaemon = true } }
    private val io = Executors.newFixedThreadPool(2) { r -> Thread(r, "aura-art").apply { isDaemon = true } }
    private val main = Handler(Looper.getMainLooper())

    // created and used on [exec] only
    private var engine: LibraryEngine? = null
    private var phone: PhoneSource? = null
    private var artCache: ArtCache? = null
    private var artStore: ArtStore? = null
    private var opened = false
    private var lastResumeScan = 0L

    private val bgRunning = AtomicBoolean(false)
    private val scanQueued = AtomicBoolean(false)
    @Volatile private var observerRegistered = false

    /**
     * App data root: Android/data/<applicationId>/files  (= Android/data/org.yo.music/files), the app's own folder on primary
     * storage. Needs no permission. Falls back to the private filesDir when external storage is not available.
     * Data an older build kept in filesDir is copied over once (nothing else on the phone is touched).
     */
    private val dataRoot: File by lazy {
        val ext = runCatching { context.getExternalFilesDir(null) }.getOrNull()
        val root = if (ext != null && (ext.isDirectory || ext.mkdirs())) ext else context.filesDir
        if (root != context.filesDir) {
            runCatching { File(root, ".nomedia").createNewFile() }          // keep MediaStore from indexing our covers
            for (n in listOf("aura-library", "aura-ui", "aura-art", "aura-lyrics")) {
                val old = File(context.filesDir, n); val dst = File(root, n)
                if (old.isDirectory && !dst.exists()) runCatching { if (old.copyRecursively(dst, overwrite = false)) old.deleteRecursively() }
            }
        }
        root
    }
    private val libDir get() = File(dataRoot, "aura-library")
    private val uiDir get() = File(dataRoot, "aura-ui")
    private val artDir get() = File(dataRoot, "aura-art")
    private val lyricsDir get() = File(dataRoot, "aura-lyrics")
    private val snapshotFile get() = File(uiDir, "library.ui.json")

    private val observer = object : ContentObserver(main) {
        override fun onChange(selfChange: Boolean) { debounceScan() }
    }
    private val debounced = Runnable { autoScan() }

    // ───────────────────────────── phone volume + haptics ─────────────────────────────

    private var sys: SystemControls? = null

    override fun load() {
        super.load()
        sys = SystemControls(context) { lvl -> notifyListeners("volumeChanged", obj("level" to lvl)) }.also { it.start() }
        // hardware volume keys always control MEDIA volume while the app is in front (even when nothing is playing)
        runCatching { activity?.runOnUiThread { activity.volumeControlStream = AudioManager.STREAM_MUSIC } }
        // buttons of the phone's media notification / lock screen player come back to the JS player as "mediaControl"
        MediaNotifService.listener = { action, pos -> notifyListeners("mediaControl", obj("action" to action, "position" to pos)) }
    }

    // ───────────────────────────── notification + lock screen player ─────────────────────────────

    @Volatile private var npArtUrl = ""
    @Volatile private var npArt: android.graphics.Bitmap? = null
    @Volatile private var npPlaying = false
    /** One thread, so two quick updates (track change, then play) reach the service in the order JS sent them. */
    private val npExec = Executors.newSingleThreadExecutor { r -> Thread(r, "aura-notif").apply { isDaemon = true } }

    /**
     * Cover for the notification. Accepts our own `.../_capacitor_file_/<abs path>` urls (files in the app folder), `file://` urls,
     * absolute paths and `data:image/...;base64,` urls. Anything else (or a failure) = no cover.
     */
    private fun decodeArt(url: String): android.graphics.Bitmap? {
        if (url.isEmpty()) return null
        return try {
            if (url.startsWith("data:")) {
                val k = url.indexOf("base64,")
                if (k < 0) return null
                val bytes = android.util.Base64.decode(url.substring(k + 7), android.util.Base64.DEFAULT)
                return android.graphics.BitmapFactory.decodeByteArray(bytes, 0, bytes.size)
            }
            val marker = "/_capacitor_file_"
            val k = url.indexOf(marker)
            val path: String = when {
                k >= 0 -> Uri.decode(url.substring(k + marker.length).substringBefore('?'))
                url.startsWith("file://") -> Uri.parse(url).path ?: return null
                url.startsWith("/") -> url
                else -> return null
            }
            val f = File(path)
            if (!f.isFile) return null
            val bounds = android.graphics.BitmapFactory.Options().apply { inJustDecodeBounds = true }
            android.graphics.BitmapFactory.decodeFile(path, bounds)
            var sample = 1
            while (bounds.outWidth / sample > 1024 || bounds.outHeight / sample > 1024) sample *= 2
            val o = android.graphics.BitmapFactory.Options().apply { inSampleSize = sample }
            android.graphics.BitmapFactory.decodeFile(path, o)
        } catch (t: Throwable) { null }
    }

    /**
     * `{title, artist, album, duration (ms), position (ms), playing, art?}`: show / refresh the notification + lock screen player.
     * `art` (url / path / data: url) is optional: leave it out to keep the cover of the previous call, send "" for "no cover".
     * The system moves the progress bar by itself from position + playing, so JS only calls this on change, never per second.
     */
    @PluginMethod
    fun setNowPlaying(call: PluginCall) {
        val d = call.data
        val title = call.getString("title") ?: ""
        val artist = call.getString("artist") ?: ""
        val album = call.getString("album") ?: ""
        val dur = d.optDouble("duration", 0.0).let { if (it.isNaN() || it < 0.0) 0L else it.toLong() }
        val pos = d.optDouble("position", 0.0).let { if (it.isNaN() || it < 0.0) 0L else it.toLong() }
        val playing = call.getBoolean("playing") ?: false
        val hasArt = call.hasOption("art")
        val art = call.getString("art") ?: ""
        npPlaying = playing
        val ctx = context
        npExec.execute {
            try {
                if (hasArt && art != npArtUrl) { npArt = decodeArt(art); npArtUrl = art }
                MediaNotifService.update(ctx, MediaNotifService.State(title, artist, album, dur, pos, playing, npArt))
            } catch (t: Throwable) { Log.w(TAG, "setNowPlaying failed", t) }
        }
        call.resolve()
    }

    /** Remove the notification (queue emptied). */
    @PluginMethod
    fun clearNowPlaying(call: PluginCall) {
        npPlaying = false
        npExec.execute { npArt = null; npArtUrl = "" }
        MediaNotifService.stop(context)
        call.resolve()
    }

    /** Android 13+ asks before showing any notification. Older Androids: always granted. */
    @PluginMethod
    fun requestNotifPermission(call: PluginCall) {
        if (Build.VERSION.SDK_INT < 33 || getPermissionState("notifications") == PermissionState.GRANTED) call.resolve(obj("granted" to true))
        else requestPermissionForAlias("notifications", call, "notifPermResult")
    }

    @PermissionCallback
    fun notifPermResult(call: PluginCall) {
        call.resolve(obj("granted" to (getPermissionState("notifications") == PermissionState.GRANTED)))
    }

    /** System media volume 0..100. */
    @PluginMethod
    fun getVolume(call: PluginCall) {
        val s = sys ?: return call.reject("not ready")
        call.resolve(obj("level" to s.level()))
    }

    /** `{level: 0..100, ui?: bool}` sets the SYSTEM media volume (what the hardware buttons change); `ui` shows Android's volume panel. */
    @PluginMethod
    fun setVolume(call: PluginCall) {
        val s = sys ?: return call.reject("not ready")
        val lvl = call.getInt("level") ?: return call.reject("level missing")
        call.resolve(obj("level" to s.setLevel(lvl, call.getBoolean("ui") ?: false)))
    }

    /** `{ms, amp}`: one very short, soft vibration. Falls back to the system's own touch feedback without the VIBRATE permission. */
    @PluginMethod
    fun haptic(call: PluginCall) {
        val ok = sys?.haptic(call.getInt("ms") ?: 8, call.getInt("amp") ?: 50) ?: false
        if (!ok) main.post { runCatching { bridge.webView.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY) } }
        call.resolve()
    }

    override fun handleOnDestroy() {
        npPlaying = false
        npExec.shutdown()
        MediaNotifService.listener = null
        MediaNotifService.stop(context)                 // the WebView (the audio) is going away: no notification without sound
        sys?.stop()
        runCatching { context.contentResolver.unregisterContentObserver(observer) }
        main.removeCallbacks(debounced)
        exec.execute { runCatching { engine?.store?.close() } ; exec.shutdown() }
        io.shutdown()
        super.handleOnDestroy()
    }

    override fun handleOnPause() {
        sys?.stop()                                     // no polling while the app is in the background
        super.handleOnPause()
        // music keeps playing with the screen off / app in the background: make sure the WebView is not paused behind the notification
        if (npPlaying) main.post { runCatching { bridge.webView.onResume() } }
    }

    override fun handleOnResume() {
        super.handleOnResume()
        sys?.start(); sys?.refresh()                    // follow the system volume again, and pick up changes made meanwhile
        if (!opened) return
        val t = System.currentTimeMillis()
        if (t - lastResumeScan > 10_000) { lastResumeScan = t; autoScan() }      // cheap: generation check skips if nothing changed
    }

    /** Run [block] on the single writer thread; the result (or the error) goes to [call]. */
    private fun work(call: PluginCall, block: (LibraryEngine) -> JSObject?) {
        exec.execute {
            try { call.resolve(block(ensureEngine()) ?: JSObject()) }
            catch (t: Throwable) { Log.e(TAG, "${call.methodName} failed", t); call.reject(t.message ?: t.javaClass.simpleName, t as? Exception) }
        }
    }

    /** Like [work] but the block resolves/rejects the call itself later (system dialogs). */
    private fun workAsync(call: PluginCall, block: (LibraryEngine) -> Unit) {
        exec.execute {
            try { block(ensureEngine()) }
            catch (t: Throwable) { Log.e(TAG, "${call.methodName} failed", t); call.reject(t.message ?: t.javaClass.simpleName, t as? Exception) }
        }
    }

    /** exec thread only. Builds the engine once; does NOT read the meta file (that is [LibraryEngine.open]). */
    private fun ensureEngine(): LibraryEngine {
        engine?.let { return it }
        val ctx = context
        val aStore = ArtStore(artDir); artStore = aStore
        val aCache = ArtCache(ctx, aStore); artCache = aCache
        val saf = SafImporter(ctx)
        lateinit var e: LibraryEngine
        val ph = PhoneSource(MediaStoreReader(ctx), saf, { loadFolders() }, { e.store.tracks.values }, excluded = { loadExcluded() })
        phone = ph
        e = LibraryEngine(DbStore(libDir), UserStore(libDir), ph, aCache, aStore)
        e.listener = ::emitDelta
        engine = e
        return e
    }

    // ───────────────────────────── JSON <-> Kotlin ─────────────────────────────

    private fun js(v: Any?): Any? = when (v) {
        null -> JSONObject.NULL
        is Map<*, *> -> JSObject().also { o -> v.forEach { (k, x) -> o.put(k.toString(), js(x)) } }
        is Iterable<*> -> JSArray().also { a -> v.forEach { a.put(js(it)) } }
        is Boolean, is String, is Int, is Long, is Double -> v
        is Number -> v.toDouble()
        else -> v.toString()
    }
    private fun obj(vararg p: Pair<String, Any?>) = JSObject().also { o -> p.forEach { (k, v) -> o.put(k, js(v)) } }

    private fun kt(v: Any?): Any? = when (v) {
        null, JSONObject.NULL -> null
        is JSONObject -> LinkedHashMap<String, Any?>().also { m -> v.keys().forEach { k -> m[k] = kt(v.opt(k)) } }
        is JSONArray -> ArrayList<Any?>().also { l -> for (i in 0 until v.length()) l.add(kt(v.opt(i))) }
        else -> v
    }
    @Suppress("UNCHECKED_CAST")
    private fun ktMap(o: JSONObject?): Map<String, Any?> = if (o == null) emptyMap() else kt(o) as Map<String, Any?>
    private fun strings(a: JSONArray?): List<String> {
        if (a == null) return emptyList()
        val out = ArrayList<String>(a.length()); for (i in 0 until a.length()) a.optString(i, "").takeIf { it.isNotEmpty() }?.let { out.add(it) }
        return out
    }

    // ───────────────────────────── events ─────────────────────────────

    private fun emitDelta(d: Delta) {
        if (d.added.size + d.updated.size > BIG_DELTA) {
            // too big to ship through the bridge: refresh the snapshot file and tell JS to re-fetch it
            runCatching { engine?.writeUiSnapshot(snapshotFile) }
            notifyListeners("libraryChanged", obj("seq" to d.seq, "reload" to true))
        } else notifyListeners("libraryChanged", obj("seq" to d.seq, "added" to d.added, "updated" to d.updated, "removedIds" to d.removedIds))
    }

    private fun emitProgress(done: Int, finished: Boolean = false, note: String? = null) =
        notifyListeners("scanProgress", obj("done" to done, "finished" to finished, "note" to note))

    private fun emitTrash(e: LibraryEngine) = notifyListeners("trashChanged", obj("count" to e.trashCount()))

    // ───────────────────────────── permission + legacy ─────────────────────────────

    private fun audioAlias() = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) "audio" else "audioLegacy"
    private fun hasAccess() = getPermissionState(audioAlias()) == PermissionState.GRANTED

    @PluginMethod
    fun requestAccess(call: PluginCall) {
        if (hasAccess()) call.resolve(obj("granted" to true, "state" to "granted"))
        else requestPermissionForAlias(audioAlias(), call, "accessResult")
    }

    @PermissionCallback
    fun accessResult(call: PluginCall) {
        val ok = hasAccess()
        call.resolve(obj("granted" to ok, "state" to if (ok) "granted" else "denied"))
    }

    // ───────────────────────────── open / snapshot / scan ─────────────────────────────

    /** Loads the meta file once, writes the fast-boot snapshot, returns where to fetch it. Later calls re-write the snapshot only. */
    @PluginMethod
    fun open(call: PluginCall) = work(call) { e ->
        var report: LoadReport? = null
        if (!opened) { report = e.open().report; opened = true; registerObserver(); migrateProbes(e) }
        e.writeUiSnapshot(snapshotFile)
        val base = bridge.localUrl + "/_capacitor_file_"
        obj(
            "seq" to e.store.seq, "generation" to e.store.generation, "trackCount" to e.store.tracks.size,
            "snapshotPath" to snapshotFile.absolutePath, "snapshotUrl" to "$base${snapshotFile.absolutePath}?v=${e.store.seq}",
            "artDir" to artDir.absolutePath + "/", "artUrl" to "$base${artDir.absolutePath}/",
            "trashCount" to e.trashCount(), "pendingArt" to e.pendingArt(), "scanned" to e.store.scanned,
            "source" to report?.source, "tornTail" to report?.tornTail, "gap" to report?.gap, "warnings" to (report?.warnings ?: emptyList<String>())
        ).also { kickBackground() }
    }

    /** One time after the cover/lyrics reader was replaced: look again at songs earlier marked "none". exec thread. */
    private fun migrateProbes(e: LibraryEngine) {
        val prefs = context.getSharedPreferences(PREFS, 0)
        if (prefs.getInt("probe_ver", 0) >= PROBE_VER) return
        runCatching { e.resetProbes() }
        prefs.edit().putInt("probe_ver", PROBE_VER).apply()
    }

    /** Fallback when fetching snapshotUrl fails: the same payload through the bridge (slow for big libraries). */
    @PluginMethod
    fun snapshot(call: PluginCall) = work(call) { e -> obj("seq" to e.store.seq, "generation" to e.store.generation, "tracks" to e.visibleTracks()) }

    /**
     * scan({mode:'auto'|'full'}). Without `mode` this is the OLD plugin call: it also returns `songs` (UI-shaped) so existing
     * JS keeps working until index.html is patched.
     */
    @PluginMethod
    fun scan(call: PluginCall) {
        val legacy = !call.data.has("mode")
        val full = call.getString("mode") == "full"
        work(call) { e ->
            if (!opened) { e.open(); opened = true; registerObserver(); migrateProbes(e) }
            val r = runScan(e, full)
            val res = obj(
                "seq" to e.store.seq, "skipped" to r.skipped, "note" to r.note,
                "added" to (r.delta?.added?.size ?: 0), "updated" to (r.delta?.updated?.size ?: 0), "removed" to (r.delta?.removedIds?.size ?: 0),
                "result" to r.result?.toString()
            )
            if (legacy) { res.put("songs", js(e.visibleTracks())); res.put("tracks", res.get("songs")) }
            res
        }
    }

    private fun runScan(e: LibraryEngine, full: Boolean): ScanOutcome {
        var lastEmit = 0L
        emitProgress(0)
        val r = e.scan(full) { n -> val t = System.currentTimeMillis(); if (t - lastEmit > 250) { lastEmit = t; emitProgress(n) } }
        emitProgress(e.store.tracks.size, finished = true, note = r.note)
        if (!r.skipped) kickBackground()
        return r
    }

    private fun autoScan() {
        if (!opened || !hasAccess()) return
        if (scanQueued.compareAndSet(false, true)) exec.execute {
            scanQueued.set(false)
            try { engine?.let { runScan(it, false) } } catch (t: Throwable) { Log.w(TAG, "auto scan failed", t) }
        }
    }

    private fun debounceScan() { main.removeCallbacks(debounced); main.postDelayed(debounced, 1500) }

    /** Intentionally empty: the library lives in library.db and is rescanned only when the user taps Rescan (no MediaStore observer). */
    private fun registerObserver() { }

    // ───────────────────────────── background: covers + lyrics ─────────────────────────────

    /** One small step at a time, re-queued on [exec], so edits and taps interleave instead of waiting for the whole job. */
    private fun kickBackground() { if (bgRunning.compareAndSet(false, true)) exec.execute(::backgroundStep) }

    private fun backgroundStep() {
        try {
            val e = engine ?: run { bgRunning.set(false); return }
            val more = when {
                e.pendingArt() > 0 -> { e.extractArt(40); true }
                e.pendingText() > 0 -> { probeText(e, 60); true }
                e.pendingLyrics() > 0 -> { probeLyrics(e, 100); true }
                else -> false
            }
            if (more) exec.execute(::backgroundStep) else bgRunning.set(false)
        } catch (t: Throwable) {
            Log.w(TAG, "background step stopped", t); bgRunning.set(false)        // retried on the next scan/open
        }
    }

    /** Reads the text tags of up to [max] files (title, singers, album, year, composer, lyricist). Unreadable files are skipped for now. */
    private fun probeText(e: LibraryEngine, max: Int) {
        val todo = e.store.tracks.values.filter { it.textVer < LibraryEngine.TEXT_VER && it.state != TrackState.REMOVED }.take(max)
        val info = LinkedHashMap<String, TextTags>()
        val failed = ArrayList<String>()
        for (t in todo) {
            val x = AndroidTags.readText(context, t.loc.uri, t.loc.rel.substringAfterLast('/'))
            if (x != null) info[t.id] = x else failed.add(t.id)
        }
        if (failed.isNotEmpty()) for (id in failed) info[id] = TextTags()          // cannot be opened (missing file): mark as done, a rescan re-arms it when the file changes
        e.setText(info)
    }

    private fun lyricsFile(id: String) = File(lyricsDir, "$id.lrc")

    private fun probeLyrics(e: LibraryEngine, max: Int) {
        val todo = e.store.tracks.values.filter { it.lyricsSrc == null && it.state != TrackState.REMOVED }.take(max)
        val info = LinkedHashMap<String, Pair<String, String?>>()
        for (t in todo) info[t.id] = try { probeOne(t) } catch (x: Exception) { "none" to "" }
        e.setLyrics(info)
    }

    /**
     * Lyrics come from INSIDE the audio file (ID3 USLT/SYLT, FLAC LYRICS, M4A lyrics). Nothing is fetched online.
     * Only when the file has none is a .lrc file next to it used. The text is cached in app storage for fast display.
     */
    private fun probeOne(t: Track): Pair<String, String?> {
        val emb = AndroidTags.read(context, t.loc.uri, t.loc.rel.substringAfterLast('/'), wantPicture = false, wantLyrics = true)?.lyrics
        var text = emb; var src = "embedded"
        if (text.isNullOrBlank()) {
            text = phone?.sidecars?.get(t.loc.key)?.let { SafImporter(context).readText(it) } ?: fileSidecar(t); src = "sidecar"
        }
        val f = lyricsFile(t.id)
        if (text.isNullOrBlank()) { f.delete(); return "none" to "" }
        lyricsDir.mkdirs(); f.writeText(Lrc.clean(text))
        return Lrc.kindOf(text) to src
    }

    /** A .lrc next to the file, by lenient name match (works on Android <= 10 or with all-files access). */
    private fun fileSidecar(t: Track): String? {
        val base = volumeRoot(t.loc.vol) ?: return null
        val audio = File(base, t.loc.rel)
        val want = Lrc.stemKey(audio.name)
        try {
            val f = audio.parentFile?.listFiles()?.firstOrNull { it.isFile && it.name.endsWith(".lrc", true) && Lrc.stemKey(it.name) == want }
            if (f != null && f.canRead()) return Lrc.decode(f.readBytes())
        } catch (e: Exception) { /* not readable: no sidecar */ }
        return null
    }

    private fun volumeRoot(vol: String): File? = when {
        vol == "external" || vol == "external_primary" -> Environment.getExternalStorageDirectory()
        vol == SafImporter.SAF_VOL -> null
        else -> File("/storage/${vol.uppercase()}").takeIf { it.isDirectory }
    }

    // ───────────────────────────── add files / folders ─────────────────────────────

    @PluginMethod
    fun addFiles(call: PluginCall) {
        val i = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE); type = "audio/*"
            putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION)
        }
        startActivityForResult(call, i, "pickFilesResult")
    }

    @ActivityCallback
    fun pickFilesResult(call: PluginCall?, result: ActivityResult) {
        if (call == null) return
        val data = result.data
        if (result.resultCode != Activity.RESULT_OK || data == null) { call.resolve(obj("cancelled" to true)); return }
        val uris = ArrayList<Uri>()
        data.clipData?.let { c -> for (k in 0 until c.itemCount) uris.add(c.getItemAt(k).uri) }
        data.data?.let { if (uris.isEmpty()) uris.add(it) }
        uris.forEach { u -> runCatching { context.contentResolver.takePersistableUriPermission(u, Intent.FLAG_GRANT_READ_URI_PERMISSION) } }
        work(call) { e ->
            val saf = SafImporter(context)
            val files = ArrayList<DiskFile>(); var skipped = 0
            val mediaIds = HashSet<String>()
            uris.forEachIndexed { k, u ->
                if (saf.isMediaDocument(u)) { saf.mediaIdOf(u)?.let { mediaIds.add(it) } }
                else saf.describe(u)?.let { files.add(it) } ?: run { skipped++ }
                emitProgress(k + 1)
            }
            // the system "Audio" picker hands out media-provider documents: MediaStore already has the data
            if (mediaIds.isNotEmpty()) {
                files.addAll(MediaStoreReader(context).readAll(null).filter { f -> mediaIds.contains(f.uri.substringAfterLast('/')) })
            }
            val d = e.ingest(files)
            emitProgress(files.size, finished = true)
            kickBackground()
            obj("picked" to uris.size, "added" to d.added.size, "restoredOrUpdated" to d.updated.size, "skipped" to skipped, "seq" to e.store.seq)
        }
    }

    @PluginMethod
    fun addFolder(call: PluginCall) {
        val i = Intent(Intent.ACTION_OPEN_DOCUMENT_TREE).apply {
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION or Intent.FLAG_GRANT_PREFIX_URI_PERMISSION)
        }
        startActivityForResult(call, i, "pickFolderResult")
    }

    @ActivityCallback
    fun pickFolderResult(call: PluginCall?, result: ActivityResult) {
        if (call == null) return
        val tree = result.data?.data
        if (result.resultCode != Activity.RESULT_OK || tree == null) { call.resolve(obj("cancelled" to true)); return }
        runCatching { context.contentResolver.takePersistableUriPermission(tree, Intent.FLAG_GRANT_READ_URI_PERMISSION) }
        treeKey(tree)?.let { (v, r) -> val k = FolderFilter.key(v, r); saveExcluded(loadExcluded().filterNot { it.equals(k, true) }.toSet()) }   // Song Sources: Include wins over the same Exclude
        work(call) { e ->
            saveFolders(loadFolders().map { it.toString() }.toSet() + tree.toString())     // remembered: later scans re-walk it
            val saf = SafImporter(context)
            val w = saf.walk(tree)
            val known = HashMap<String, Track>().also { m -> e.store.tracks.values.forEach { m[it.loc.key] = it } }
            val files = ArrayList<DiskFile>(w.audio.size)
            for ((k, en) in w.audio.withIndex()) {
                val (vol, rel) = saf.locOf(en.authority, en.docId); val key = "$vol|$rel"
                w.sidecars[en.sidecarKey]?.let { phone?.sidecars?.put(key, it) }
                val t = known[key]
                val tags = if (t != null && t.loc.size == en.size && t.loc.mtime == en.mtime) t.tags else saf.readTags(en.uri, en.name)
                files.add(DiskFile(vol, rel, en.uri.toString(), en.size, en.mtime, tags))
                if (k % 25 == 0) emitProgress(k)
            }
            val d = e.ingest(files)
            e.reprobeLyrics()                                           // songs that had no lyrics may have a .lrc in this folder
            emitProgress(files.size, finished = true)
            kickBackground()
            obj("found" to w.audio.size, "added" to d.added.size, "restoredOrUpdated" to d.updated.size, "lyricsFiles" to w.sidecars.size, "seq" to e.store.seq)
        }
    }

    private fun loadFolders(): List<Uri> =
        context.getSharedPreferences(PREFS, 0).getStringSet(PREF_FOLDERS, emptySet())!!.map { Uri.parse(it) }

    private fun saveFolders(s: Set<String>) { context.getSharedPreferences(PREFS, 0).edit().putStringSet(PREF_FOLDERS, s).apply() }

    @PluginMethod
    fun listFolders(call: PluginCall) = call.resolve(obj("folders" to loadFolders().map { it.toString() }))

    /** Forget a source folder. Its tracks stay until the next scan finds them gone (then they turn `missing`). */
    @PluginMethod
    fun removeFolder(call: PluginCall) {
        val u = call.getString("uri") ?: return call.reject("uri required")
        saveFolders(loadFolders().map { it.toString() }.toSet() - u)
        runCatching { context.contentResolver.releasePersistableUriPermission(Uri.parse(u), Intent.FLAG_GRANT_READ_URI_PERMISSION) }
        call.resolve(obj("folders" to loadFolders().map { it.toString() }))
    }

    // ───────────────────────────── Song Sources (Include / Exclude folders, full storage scan) ─────────────────────────────

    private fun loadExcluded(): List<String> =
        context.getSharedPreferences(PREFS, 0).getStringSet(PREF_EXCLUDE, emptySet())!!.toList()

    private fun saveExcluded(s: Set<String>) { context.getSharedPreferences(PREFS, 0).edit().putStringSet(PREF_EXCLUDE, s).apply() }

    /** (volume, path inside it) of a picked tree, or null when it is not on phone storage / an SD card. */
    private fun treeKey(tree: Uri): Pair<String, String>? {
        val a = tree.authority ?: return null
        val id = try { DocumentsContract.getTreeDocumentId(tree) } catch (e: Exception) { return null }
        val (v, r) = SafImporter(context).locOf(a, id)
        return if (v == SafImporter.SAF_VOL) null else v to r
    }

    private fun pathLabel(vol: String, rel: String): String {
        val root = if (vol == SafImporter(context).primaryVolume()) "Internal storage" else "SD card"
        val r = rel.trim('/')
        return if (r.isEmpty()) root else "$root/$r"
    }

    /** Include = remembered folders (same list as addFolder / listFolders), Exclude = folders the scan must ignore. */
    private fun sourcesJson() = obj(
        "include" to loadFolders().map { u ->
            val k = treeKey(u)
            mapOf("uri" to u.toString(), "path" to (if (k != null) pathLabel(k.first, k.second) else Uri.decode(u.lastPathSegment ?: u.toString())))
        },
        "exclude" to loadExcluded().sortedBy { it.lowercase() }.map { k ->
            mapOf("key" to k, "path" to pathLabel(k.substringBefore('|'), k.substringAfter('|')))
        },
        "access" to hasAccess()
    )

    @PluginMethod
    fun listSources(call: PluginCall) = call.resolve(sourcesJson())

    @PluginMethod
    fun addExcludedFolder(call: PluginCall) {
        startActivityForResult(call, Intent(Intent.ACTION_OPEN_DOCUMENT_TREE), "pickExcludeResult")
    }

    @ActivityCallback
    fun pickExcludeResult(call: PluginCall?, result: ActivityResult) {
        if (call == null) return
        val tree = result.data?.data
        if (result.resultCode != Activity.RESULT_OK || tree == null) { call.resolve(obj("cancelled" to true)); return }
        val k = treeKey(tree) ?: return call.reject("Pick a folder on the phone's storage or an SD card")
        val key: String = FolderFilter.key(k.first, k.second)
        if (loadFolders().any { u -> treeKey(u)?.let { FolderFilter.key(it.first, it.second).equals(key, true) } == true }) {
            return call.reject("This folder is in Include. Remove it there first")
        }
        saveExcluded(loadExcluded().filterNot { it.equals(key, true) }.toSet() + key)
        call.resolve(sourcesJson())
    }

    @PluginMethod
    fun removeExcludedFolder(call: PluginCall) {
        val key = call.getString("key") ?: return call.reject("key required")
        saveExcluded(loadExcluded().filterNot { it.equals(key, true) }.toSet())
        call.resolve(sourcesJson())
    }

    /**
     * Full scan of the phone's internal storage: walks every folder the app may list (skipping Android/, hidden and .nomedia
     * folders and Excluded folders), asks the system media scanner to index audio files MediaStore does not know yet, then runs a
     * full library scan (which applies Include / Exclude and de-duplicates by volume + path).
     */
    @PluginMethod
    fun scanStorage(call: PluginCall) {
        if (!hasAccess()) return call.reject("Storage permission needed")
        work(call) { e ->
            if (!opened) { e.open(); opened = true; registerObserver(); migrateProbes(e) }
            val before = e.store.tracks.size
            val found = indexStorage(e)
            val r = runScan(e, true)
            obj("found" to found, "added" to (r.delta?.added?.size ?: 0), "removed" to (r.delta?.removedIds?.size ?: 0),
                "total" to e.store.tracks.size, "before" to before, "seq" to e.store.seq)
        }
    }

    /** exec thread only. Returns how many audio files the walk found. */
    private fun indexStorage(e: LibraryEngine): Int {
        val root = Environment.getExternalStorageDirectory()
        val rootPath = root.absolutePath.trimEnd('/') + "/"
        val prim = SafImporter(context).primaryVolume()
        val ex = FolderFilter.lower(loadExcluded())
        val inc = FolderFilter.lower(phone?.includePrefixes() ?: emptyList())
        val known = HashSet<String>().also { s -> e.store.tracks.values.forEach { s.add(it.loc.key.lowercase()) } }
        val seen = HashSet<String>()                                   // real paths already visited (symlinks / bind mounts)
        val toIndex = ArrayList<String>(); var found = 0; var dirs = 0; var lastEmit = 0L
        val stack = ArrayDeque<File>(); stack.addLast(root)
        while (stack.isNotEmpty() && dirs < 50_000) {
            val d = stack.removeLast(); dirs++
            if (!seen.add(try { d.canonicalPath } catch (t: Throwable) { d.absolutePath })) continue
            val kids = try { d.listFiles() } catch (t: Throwable) { null } ?: continue
            if (kids.any { it.name == ".nomedia" }) continue
            for (f in kids) {
                val name = f.name
                if (f.isDirectory) {
                    if (name.startsWith(".") || (d == root && name == "Android")) continue
                    val rel = f.absolutePath.removePrefix(rootPath).trim('/') + "/"
                    if (FolderFilter.skipDir(FolderFilter.key(prim, rel), inc, ex)) continue
                    stack.addLast(f)
                } else if (SafImporter.isAudioName(name)) {
                    found++
                    val key = FolderFilter.key(prim, f.absolutePath.removePrefix(rootPath)).trimEnd('/').lowercase()
                    if (key !in known) toIndex.add(f.absolutePath)
                }
            }
            val nowMs = System.currentTimeMillis(); if (nowMs - lastEmit > 300) { lastEmit = nowMs; emitProgress(found, note = "Looking through storage") }
        }
        // new files only: the media scanner makes MediaStore know them; the scan that follows reads them from there
        for (chunk in toIndex.chunked(500)) {
            val latch = java.util.concurrent.CountDownLatch(chunk.size)
            try {
                android.media.MediaScannerConnection.scanFile(context, chunk.toTypedArray(), null) { _, _ -> latch.countDown() }
                latch.await(60, java.util.concurrent.TimeUnit.SECONDS)
            } catch (t: Throwable) { Log.w(TAG, "media scan failed", t) }
        }
        return found
    }

    // ───────────────────────────── edit ─────────────────────────────

    @PluginMethod
    fun editTracks(call: PluginCall) {
        val ids = strings(call.getArray("ids")); val patch = ktMap(call.getObject("patch"))
        if (ids.isEmpty()) return call.reject("ids required")
        work(call) { e -> val d = e.edit(ids, patch); obj("seq" to d.seq, "updated" to d.updated.size) }
    }

    @PluginMethod
    fun resetEdits(call: PluginCall) {
        val ids = strings(call.getArray("ids"))
        work(call) { e -> val d = e.resetEdits(ids); obj("seq" to d.seq, "updated" to d.updated.size) }
    }

    @PluginMethod
    fun notePlayed(call: PluginCall) {
        val id = call.getString("id") ?: return call.reject("id required")
        work(call) { e -> obj("seq" to e.notePlayed(id).seq) }
    }

    // ───────────────────────────── remove / restore / trash / delete ─────────────────────────────

    /** removeTracks({ids, mode:'hide'|'deleteFile'}). deleteFile asks the system for confirmation first. */
    @PluginMethod
    fun removeTracks(call: PluginCall) {
        val ids = strings(call.getArray("ids")); val mode = call.getString("mode") ?: "hide"
        if (ids.isEmpty()) return call.reject("ids required")
        when (mode) {
            "hide" -> work(call) { e -> val d = e.hide(ids); emitTrash(e); obj("seq" to d.seq, "removed" to d.removedIds.size) }
            "forget" -> work(call) { e -> val d = e.forget(ids); emitTrash(e); obj("seq" to d.seq, "removed" to d.removedIds.size) }
            "deleteFile" -> workAsync(call) { e -> beginDelete(e, call, ids) }
            else -> call.reject("mode must be hide, forget or deleteFile")
        }
    }

    /** checkTrack({id}) -> {exists, forgotten}. When the file can no longer be opened its record is deleted from library.db. */
    @PluginMethod
    fun checkTrack(call: PluginCall) {
        val id = call.getString("id") ?: return call.reject("id required")
        work(call) { e ->
            val t = e.store.tracks[id]
            if (t == null) obj("exists" to false, "forgotten" to true)
            else if (fileReadable(t.loc.uri)) obj("exists" to true, "forgotten" to false)
            else { val d = e.forget(listOf(id)); emitTrash(e); obj("exists" to false, "forgotten" to true, "seq" to d.seq) }
        }
    }

    private fun fileReadable(uri: String): Boolean = try {
        context.contentResolver.openFileDescriptor(Uri.parse(uri), "r")?.use { true } ?: false
    } catch (e: java.io.FileNotFoundException) { false }
    catch (e: Exception) { true }                      // permission trouble etc.: do not delete anything on a guess

    @PluginMethod
    fun removeAlbum(call: PluginCall) {
        val key = call.getString("albumKey") ?: return call.reject("albumKey required")
        val mode = call.getString("mode") ?: "hide"
        when (mode) {
            "hide" -> work(call) { e -> val d = e.removeAlbum(key); emitTrash(e); obj("seq" to d.seq, "removed" to d.removedIds.size) }
            "deleteFile" -> workAsync(call) { e -> beginDelete(e, call, e.albumTrackIds(key)) }
            else -> call.reject("mode must be hide or deleteFile")
        }
    }

    @PluginMethod
    fun restoreTracks(call: PluginCall) {
        val ids = strings(call.getArray("ids"))
        work(call) { e -> val d = e.restore(ids); emitTrash(e); obj("seq" to d.seq, "restored" to d.added.size) }
    }

    @PluginMethod
    fun trash(call: PluginCall) = work(call) { e -> obj("tracks" to e.trash(), "count" to e.trashCount()) }

    @PluginMethod
    fun emptyTrash(call: PluginCall) = work(call) { e ->
        val n = e.emptyTrash()
        val used = HashSet<String>().also { s -> e.store.tracks.values.forEach { t -> t.art?.takeIf { it.isNotEmpty() }?.let(s::add) } }
        val pruned = artStore?.prune(used) ?: 0
        emitTrash(e)
        obj("emptied" to n, "artPruned" to pruned, "seq" to e.store.seq)
    }

    // — delete from phone: system confirmation (Android 11+: one dialog for all; Android 10: per file) —

    private class DeleteJob(val call: PluginCall, val ids: List<String>, val uris: List<Uri>) {
        val deleted = LinkedHashSet<String>()
        val pending = ArrayDeque<Int>()          // indexes into uris still to delete (media uris)
        var cancelled = false
    }
    private var job: DeleteJob? = null

    private fun isMediaUri(u: Uri) = u.authority == MediaStore.AUTHORITY

    /** exec thread. */
    private fun beginDelete(e: LibraryEngine, call: PluginCall, ids: List<String>) {
        val req = e.requestDelete(ids)
        if (req.ids.isEmpty()) { call.resolve(obj("deleted" to 0, "failed" to 0, "cancelled" to false)); return }
        val j = DeleteJob(call, req.ids, req.uris.map(Uri::parse)); job = j
        for (i in j.uris.indices) {
            val u = j.uris[i]
            if (isMediaUri(u)) j.pending.addLast(i)
            else if (try { DocumentsContract.deleteDocument(context.contentResolver, u) } catch (x: Exception) { false }) j.deleted.add(j.ids[i])
        }
        if (j.pending.isEmpty()) { finishDelete(e, j); return }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            val pi = MediaStore.createDeleteRequest(context.contentResolver, j.pending.map { j.uris[it] })
            launchSender(j, pi.intentSender)
        } else legacyDeleteStep(e, j)
    }

    /** Android 10 and below: delete one by one; on RecoverableSecurityException ask the user, then retry the same file. */
    private fun legacyDeleteStep(e: LibraryEngine, j: DeleteJob) {
        while (j.pending.isNotEmpty()) {
            val i = j.pending.first()
            try {
                context.contentResolver.delete(j.uris[i], null, null)
                j.deleted.add(j.ids[i]); j.pending.removeFirst()
            } catch (x: SecurityException) {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q && x is RecoverableSecurityException) {
                    launchSender(j, x.userAction.actionIntent.intentSender); return        // continue in deleteResult
                }
                j.pending.removeFirst()                                                     // not allowed: counts as failed
            } catch (x: Exception) { j.pending.removeFirst() }
        }
        finishDelete(e, j)
    }

    /** Capacitor's launcher only takes Intents; androidx recognises this action and starts the IntentSender for us. */
    private fun launchSender(j: DeleteJob, sender: android.content.IntentSender) {
        val req = androidx.activity.result.IntentSenderRequest.Builder(sender).build()
        val i = Intent(ACTION_INTENT_SENDER_REQUEST).putExtra(EXTRA_INTENT_SENDER_REQUEST, req)
        activity.runOnUiThread { startActivityForResult(j.call, i, "deleteResult") }
    }

    @ActivityCallback
    fun deleteResult(call: PluginCall?, result: ActivityResult) {
        exec.execute {
            val j = job ?: return@execute
            val e = engine ?: return@execute
            try {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                    if (result.resultCode != Activity.RESULT_OK) j.cancelled = true
                    for (i in j.pending) if (!exists(j.uris[i])) j.deleted.add(j.ids[i])      // trust the file system, not the dialog
                    j.pending.clear(); finishDelete(e, j)
                } else if (result.resultCode == Activity.RESULT_OK) legacyDeleteStep(e, j)     // retry the file the user just approved
                else { j.cancelled = true; j.pending.clear(); finishDelete(e, j) }
            } catch (t: Throwable) { job = null; j.call.reject(t.message ?: "delete failed", t as? Exception) }
        }
    }

    private fun exists(u: Uri): Boolean = try {
        context.contentResolver.query(u, arrayOf(MediaStore.MediaColumns._ID), null, null, null)?.use { it.count > 0 } ?: false
    } catch (x: Exception) { false }

    private fun finishDelete(e: LibraryEngine, j: DeleteJob) {
        job = null
        e.completeDelete(j.deleted)
        emitTrash(e)
        j.call.resolve(obj("deleted" to j.deleted.size, "failed" to (j.ids.size - j.deleted.size), "cancelled" to j.cancelled, "seq" to e.store.seq))
    }

    // — write REAL tags into the audio files (TagWriter): system permission dialog when the file is not ours —

    private class WriteJob(val call: PluginCall, val ids: List<String>, val uris: List<Uri>, val names: List<String>, val edit: TagWriter.Edit, val overlay: Map<String, Any?>) {
        val done = LinkedHashSet<String>()
        val errors = LinkedHashMap<String, String>()
        val need = ArrayDeque<Int>()             // indexes that need the user's write permission
        var cancelled = false
    }
    private var wjob: WriteJob? = null

    /**
     * writeTags({ids, tags:{title,singer,album,year,musicDirector,lyricist,lyrics}, cover:'<base64>'|'REMOVE', overlay:{...}})
     * A key missing from tags keeps what the file has; "" clears it. overlay = the same change in yo's own edit format; it is applied to the
     * tracks whose file was written, so the screens show the new tags at once. -> {written, failed, cancelled, error}
     */
    @PluginMethod
    fun writeTags(call: PluginCall) {
        val ids = strings(call.getArray("ids"))
        if (ids.isEmpty()) return call.reject("ids required")
        val tg = call.getObject("tags") ?: JSObject()
        fun opt(k: String): String? = if (tg.has(k) && !tg.isNull(k)) tg.getString(k) else null
        val coverArg = call.getString("cover")
        val cover = if (coverArg != null && coverArg != "REMOVE") android.util.Base64.decode(coverArg, android.util.Base64.DEFAULT) else null
        val edit = TagWriter.Edit(opt("title"), opt("singer"), opt("album"), opt("year"), opt("musicDirector"), opt("lyricist"), opt("lyrics"), cover, coverArg == "REMOVE")
        val overlay = ktMap(call.getObject("overlay"))
        workAsync(call) { e ->
            val ts = ids.distinct().mapNotNull { e.store.tracks[it] }
            if (ts.isEmpty()) { call.resolve(obj("written" to 0, "failed" to 0, "cancelled" to false)); return@workAsync }
            val j = WriteJob(call, ts.map { it.id }, ts.map { Uri.parse(it.loc.uri) }, ts.map { it.loc.rel.substringAfterLast('/') }, edit, overlay)
            wjob = j
            for (i in j.uris.indices) if (!tryWrite(j, i)) j.need.addLast(i)
            if (j.need.isEmpty()) { finishWrite(e, j); return@workAsync }
            askWritePermission(e, j)
        }
    }

    /** true = handled (written or failed for good); false = the system must ask the user first. */
    private fun tryWrite(j: WriteJob, i: Int): Boolean {
        val tmp = File(context.cacheDir, "tagw_$i.tmp")
        try {
            ContentSource(context, j.uris[i]).use { src -> tmp.outputStream().buffered().use { TagWriter.write(src, j.names[i], j.edit, it) } }
            val os = context.contentResolver.openOutputStream(j.uris[i], "wt") ?: throw java.io.IOException("cannot open for writing")
            os.use { o -> tmp.inputStream().use { it.copyTo(o) } }
            j.done.add(j.ids[i]); return true
        } catch (x: SecurityException) { return false }
        catch (x: TagWriter.UnsupportedFormat) { j.errors[j.ids[i]] = x.message ?: "unsupported format"; return true }
        catch (x: Exception) { Log.e(TAG, "writeTags failed", x); j.errors[j.ids[i]] = x.message ?: x.javaClass.simpleName; return true }
        finally { tmp.delete() }
    }

    private fun askWritePermission(e: LibraryEngine, j: WriteJob) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            val media = j.need.filter { isMediaUri(j.uris[it]) }
            val other = j.need.filter { !isMediaUri(j.uris[it]) }
            other.forEach { j.errors[j.ids[it]] = "no permission to change this file"; j.need.remove(it) }
            if (media.isEmpty()) { finishWrite(e, j); return }
            val pi = MediaStore.createWriteRequest(context.contentResolver, media.map { j.uris[it] })
            launchSenderTo(j.call, pi.intentSender, "writeResult")
        } else legacyWriteStep(e, j)
    }

    /** Android 10 and below: one RecoverableSecurityException dialog per file. */
    private fun legacyWriteStep(e: LibraryEngine, j: WriteJob) {
        while (j.need.isNotEmpty()) {
            val i = j.need.first()
            try {
                val tmp = File(context.cacheDir, "tagw_$i.tmp")
                try {
                    ContentSource(context, j.uris[i]).use { src -> tmp.outputStream().buffered().use { TagWriter.write(src, j.names[i], j.edit, it) } }
                    val os = context.contentResolver.openOutputStream(j.uris[i], "wt") ?: throw java.io.IOException("cannot open for writing")
                    os.use { o -> tmp.inputStream().use { it.copyTo(o) } }
                } finally { tmp.delete() }
                j.done.add(j.ids[i]); j.need.removeFirst()
            } catch (x: SecurityException) {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q && x is RecoverableSecurityException) {
                    launchSenderTo(j.call, x.userAction.actionIntent.intentSender, "writeResult"); return
                }
                j.errors[j.ids[i]] = "no permission to change this file"; j.need.removeFirst()
            } catch (x: Exception) { j.errors[j.ids[i]] = x.message ?: x.javaClass.simpleName; j.need.removeFirst() }
        }
        finishWrite(e, j)
    }

    private fun launchSenderTo(call: PluginCall, sender: android.content.IntentSender, callback: String) {
        val req = androidx.activity.result.IntentSenderRequest.Builder(sender).build()
        val i = Intent(ACTION_INTENT_SENDER_REQUEST).putExtra(EXTRA_INTENT_SENDER_REQUEST, req)
        activity.runOnUiThread { startActivityForResult(call, i, callback) }
    }

    @ActivityCallback
    fun writeResult(call: PluginCall?, result: ActivityResult) {
        exec.execute {
            val j = wjob ?: return@execute
            val e = engine ?: return@execute
            try {
                if (result.resultCode != Activity.RESULT_OK) {
                    j.cancelled = true; j.need.clear(); finishWrite(e, j)
                } else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                    for (i in j.need.toList()) if (tryWrite(j, i)) j.need.remove(i) else { j.errors[j.ids[i]] = "no permission to change this file"; j.need.remove(i) }
                    finishWrite(e, j)
                } else legacyWriteStep(e, j)
            } catch (t: Throwable) { wjob = null; j.call.reject(t.message ?: "write failed", t as? Exception) }
        }
    }

    private fun finishWrite(e: LibraryEngine, j: WriteJob) {
        wjob = null
        if (j.done.isNotEmpty() && j.overlay.isNotEmpty()) e.edit(j.done.toList(), j.overlay)
        j.call.resolve(obj("written" to j.done.size, "failed" to j.errors.size, "cancelled" to j.cancelled, "error" to j.errors.values.firstOrNull(), "seq" to e.store.seq))
    }

    // ───────────────────────────── lyrics + covers ─────────────────────────────

    /** getLyrics({id}) -> {kind:'lrc', lines:[{t,text}]} | {kind:'text', text} | {kind:'none'} */
    @PluginMethod
    fun getLyrics(call: PluginCall) {
        val id = call.getString("id") ?: return call.reject("id required")
        if (!SAFE_ID.matches(id)) return call.reject("bad id")
        work(call) { e ->
            val t = e.store.tracks[id]
            val f = lyricsFile(id)
            if (t == null || t.lyricsKind == "none" || !f.isFile) obj("kind" to "none")
            else {
                val text = Lrc.clean(f.readText())
                if (t.lyricsKind == "lrc") obj("kind" to "lrc", "lines" to Lrc.parse(text).map { l -> mapOf("t" to l.t, "text" to l.text) })
                else obj("kind" to "text", "text" to text)
            }
        }
    }

    /** User pasted/edited lyrics. Stored in app storage; src = "user". Empty text clears them. */
    @PluginMethod
    fun saveLyrics(call: PluginCall) {
        val id = call.getString("id") ?: return call.reject("id required")
        if (!SAFE_ID.matches(id)) return call.reject("bad id")
        val text = Lrc.clean(call.getString("text") ?: "")
        work(call) { e ->
            if (!e.store.tracks.containsKey(id)) throw IllegalArgumentException("unknown track")
            val kind = Lrc.kindOf(text)
            if (kind == "none") lyricsFile(id).delete() else { lyricsDir.mkdirs(); lyricsFile(id).writeText(text) }
            val d = e.setLyrics(mapOf(id to (kind to if (kind == "none") "" else "user")))
            obj("kind" to kind, "seq" to d.seq)
        }
    }

    /** pickLyrics({id}): the user picks a .lrc / .txt file for one song; it is kept in app storage (src = "user"). */
    @PluginMethod
    fun pickLyrics(call: PluginCall) {
        val id = call.getString("id") ?: return call.reject("id required")
        if (!SAFE_ID.matches(id)) return call.reject("bad id")
        val i = Intent(Intent.ACTION_OPEN_DOCUMENT).apply { addCategory(Intent.CATEGORY_OPENABLE); type = "*/*" }
        startActivityForResult(call, i, "pickLyricsResult")
    }

    @ActivityCallback
    fun pickLyricsResult(call: PluginCall?, result: ActivityResult) {
        if (call == null) return
        val src = result.data?.data
        if (result.resultCode != Activity.RESULT_OK || src == null) { call.resolve(obj("cancelled" to true)); return }
        val id = call.getString("id") ?: return call.reject("id required")
        val text = Lrc.clean(SafImporter(context).readText(src) ?: "")
        work(call) { e ->
            if (!e.store.tracks.containsKey(id)) throw IllegalArgumentException("unknown track")
            val kind = Lrc.kindOf(text)
            if (kind == "none") return@work obj("kind" to "none")
            lyricsDir.mkdirs(); lyricsFile(id).writeText(text)
            val d = e.setLyrics(mapOf(id to (kind to "user")))
            obj("kind" to kind, "seq" to d.seq)
        }
    }

    /**
     * getArt({key, size, src}) -> {path}. Thumbnails need no call: JS builds `artUrl + 't/' + key + '.jpg'` from open().
     * This is for the 800 px version (made on first request). `src` = the track's content:// uri.
     */
    @PluginMethod
    fun getArt(call: PluginCall) {
        val key = call.getString("key") ?: return call.reject("key required")
        if (!ArtStore.validKey(key)) return call.reject("bad key")
        val size = ArtSize.fromPx(call.getInt("size", 300) ?: 300)
        val src = call.getString("src")?.takeIf { it.startsWith("content://") }
        io.execute {
            try {
                val cache = artCache ?: return@execute call.resolve(obj("path" to null))
                val f = cache.get(key, size, src)
                call.resolve(obj("path" to f?.absolutePath, "url" to f?.let { bridge.localUrl + "/_capacitor_file_" + it.absolutePath }))
            } catch (t: Throwable) { call.reject(t.message ?: "art failed", t as? Exception) }
        }
    }

    // ───────────────────────────── user data ─────────────────────────────

    @PluginMethod
    fun loadUser(call: PluginCall) = work(call) { e ->
        // loadUser can arrive BEFORE open() (the UI prefetches it): read the saved copy now, never hand out the empty defaults
        if (!e.user.loaded) e.user.load()
        obj("data" to e.user.data, "exists" to e.user.exists())
    }

    /** saveUser({data}) replaces everything (favorites, playlists, recents, settings, albumOverrides). */
    @PluginMethod
    fun saveUser(call: PluginCall) {
        val data = call.getObject("data") ?: return call.reject("data required")
        val m = ktMap(data)
        work(call) { e -> if (!e.user.loaded) e.user.load(); e.user.replace(m); e.user.save(); obj("ok" to true) }
    }

    // ───────────────────────────── backup / restore ─────────────────────────────

    @PluginMethod
    fun exportBackup(call: PluginCall) {
        val name = "aura-backup-" + SimpleDateFormat("yyyyMMdd-HHmm", Locale.US).format(Date()) + ".zip"
        val i = Intent(Intent.ACTION_CREATE_DOCUMENT).apply { addCategory(Intent.CATEGORY_OPENABLE); type = "application/zip"; putExtra(Intent.EXTRA_TITLE, name) }
        startActivityForResult(call, i, "exportBackupResult")
    }

    @ActivityCallback
    fun exportBackupResult(call: PluginCall?, result: ActivityResult) {
        if (call == null) return
        val dest = result.data?.data
        if (result.resultCode != Activity.RESULT_OK || dest == null) { call.resolve(obj("cancelled" to true)); return }
        work(call) { e ->
            // we are on the single writer thread, so no commit can happen while the files are copied
            var bytes = 0L
            context.contentResolver.openOutputStream(dest, "w")!!.use { os ->
                ZipOutputStream(os.buffered()).use { z ->
                    val manifest = Json.stringify(mapOf("app" to "aura-music", "kind" to "library-backup", "metaSchema" to MetaStore.SCHEMA, "userSchema" to UserStore.SCHEMA,
                        "seq" to e.store.seq, "tracks" to e.store.tracks.size, "createdAt" to System.currentTimeMillis() / 1000)).toByteArray()
                    z.putNextEntry(ZipEntry("manifest.json")); z.write(manifest); z.closeEntry(); bytes += manifest.size
                    for (n in BACKUP_FILES) {
                        val f = File(libDir, n); if (!f.isFile) continue
                        z.putNextEntry(ZipEntry(n)); f.inputStream().use { it.copyTo(z) }; z.closeEntry(); bytes += f.length()
                    }
                }
            }
            obj("ok" to true, "tracks" to e.store.tracks.size, "bytes" to bytes)
        }
    }

    @PluginMethod
    fun importBackup(call: PluginCall) {
        val i = Intent(Intent.ACTION_OPEN_DOCUMENT).apply { addCategory(Intent.CATEGORY_OPENABLE); type = "*/*" }
        startActivityForResult(call, i, "importBackupResult")
    }

    @ActivityCallback
    fun importBackupResult(call: PluginCall?, result: ActivityResult) {
        if (call == null) return
        val src = result.data?.data
        if (result.resultCode != Activity.RESULT_OK || src == null) { call.resolve(obj("cancelled" to true)); return }
        work(call) { e ->
            // 1. read only whitelisted names, with a size cap (no path traversal, no zip bombs)
            val files = LinkedHashMap<String, ByteArray>(); var total = 0L
            context.contentResolver.openInputStream(src)!!.use { ins ->
                ZipInputStream(ins.buffered()).use { z ->
                    while (true) {
                        val en = z.nextEntry ?: break
                        if (en.name !in BACKUP_FILES) continue
                        val bos = ByteArrayOutputStream(); val buf = ByteArray(65536)
                        while (true) { val n = z.read(buf); if (n < 0) break; total += n; if (total > MAX_BACKUP_BYTES) throw IllegalArgumentException("backup too large"); bos.write(buf, 0, n) }
                        files[en.name] = bos.toByteArray()
                    }
                }
            }
            if ("library.db" !in files && "library.meta.json" !in files && "user.json" !in files) throw IllegalArgumentException("not an Aura backup")
            // 2. validate in a scratch dir BEFORE touching the live data
            val scratch = File(context.cacheDir, "aura-import-${System.nanoTime()}"); scratch.mkdirs()
            try {
                files.forEach { (n, b) -> File(scratch, n).writeBytes(b) }
                if ("library.db" in files) {
                    val probe = DbStore(scratch); val rep = probe.load(); val n = probe.tracks.size; probe.close()
                    if (rep.source == "empty") throw IllegalArgumentException("backup library file is unreadable")
                    if (n == 0 && files["library.db"]!!.size > 40000) throw IllegalArgumentException("backup library file is unreadable")
                } else if ("library.meta.json" in files) {
                    val probe = MetaStore(scratch); val rep = probe.load(); val n = probe.tracks.size; probe.close()
                    if (rep.source == "empty") throw IllegalArgumentException("backup library file is unreadable")
                    if (n == 0 && files["library.meta.json"]!!.size > 200) throw IllegalArgumentException("backup library file is unreadable")
                }
                if ("user.json" in files) { val u = UserStore(scratch); if (!u.load()) throw IllegalArgumentException("backup user data is unreadable") }
                // 3. keep what is there now, then swap
                e.store.close()
                val safety = File(libDir, "pre-import-" + System.currentTimeMillis()); safety.mkdirs()
                for (n in BACKUP_FILES) { val f = File(libDir, n); if (f.isFile) f.copyTo(File(safety, n), overwrite = true) }
                if ("library.db" in files || "library.meta.json" in files) for (n in BACKUP_FILES.filter { it.startsWith("library") }) File(libDir, n).delete()
                files.forEach { (n, b) -> File(libDir, n).writeBytes(b) }
            } finally { scratch.deleteRecursively() }
            val rep = e.open().report; opened = true
            e.writeUiSnapshot(snapshotFile)
            notifyListeners("libraryChanged", obj("seq" to e.store.seq, "reload" to true))
            emitTrash(e); kickBackground()
            obj("ok" to true, "tracks" to e.store.tracks.size, "seq" to e.store.seq, "source" to rep.source)
        }
    }

    // ───────────────────────────── integrity ─────────────────────────────

    @PluginMethod
    fun integrityCheck(call: PluginCall) {
        val repair = call.getBoolean("repair", false) ?: false
        work(call) { e ->
            val r = e.integrityCheck(repair)
            obj("ok" to r.ok, "repaired" to r.repaired, "duplicatePaths" to r.duplicatePaths, "danglingFavorites" to r.danglingFavorites,
                "danglingPlaylistItems" to r.danglingPlaylistItems, "danglingRecents" to r.danglingRecents, "missingArt" to r.missingArt)
        }
    }
}
