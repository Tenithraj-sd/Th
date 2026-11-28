package com.aura.music.library

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.Bitmap
import android.media.MediaMetadata
import android.media.session.MediaSession
import android.media.session.PlaybackState
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper

/**
 * The phone's media notification + lock screen player: title, cover, progress bar, previous / play-pause / next.
 *
 * The audio itself still plays in the WebView (the JS player). This service only OWNS the system-facing side: a MediaSession (what
 * the lock screen, the notification shade, Bluetooth / headset buttons and Android's media output panel talk to) and a foreground
 * notification (keeps the app alive while music plays with the screen off). JS pushes the state with [update]; presses come back
 * through [listener] as ("play" | "pause" | "next" | "prev" | "seek" | "stop", positionMs).
 * Framework classes only (android.media.session, Notification.MediaStyle): no extra Gradle dependency.
 */
class MediaNotifService : Service() {

    class State(
        val title: String, val artist: String, val album: String,
        val durationMs: Long, val positionMs: Long, val playing: Boolean, val art: Bitmap?
    )

    companion object {
        const val CHANNEL = "yo_playback"
        const val NOTIF_ID = 4107
        const val ACT_PLAY = "yo.media.PLAY"
        const val ACT_PAUSE = "yo.media.PAUSE"
        const val ACT_NEXT = "yo.media.NEXT"
        const val ACT_PREV = "yo.media.PREV"
        const val ACT_STOP = "yo.media.STOP"

        @Volatile private var instance: MediaNotifService? = null
        @Volatile private var pending: State? = null
        @Volatile var listener: ((String, Long) -> Unit)? = null
        private val main = Handler(Looper.getMainLooper())

        /** Show / refresh the notification. Starts the service on the first call. Safe from any thread. */
        fun update(ctx: Context, st: State) {
            val app = ctx.applicationContext
            main.post {
                val inst = instance
                if (inst != null) {
                    inst.show(st)
                } else {
                    pending = st
                    try {
                        val i = Intent(app, MediaNotifService::class.java)
                        if (Build.VERSION.SDK_INT >= 26) app.startForegroundService(i) else app.startService(i)
                    } catch (t: Throwable) {
                        pending = null
                    }
                }
            }
        }

        /** Remove the notification and stop the service. */
        fun stop(ctx: Context) {
            val app = ctx.applicationContext
            main.post {
                pending = null
                val inst = instance
                if (inst != null) inst.shutdown()
                else runCatching { app.stopService(Intent(app, MediaNotifService::class.java)) }
            }
        }
    }

    private var session: MediaSession? = null
    private var fg = false
    private var mustFg = false
    private var last: State? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        instance = this
        createChannel()
        val s = MediaSession(this, "yo")
        s.setCallback(object : MediaSession.Callback() {
            override fun onPlay() { emit("play", 0L) }
            override fun onPause() { emit("pause", 0L) }
            override fun onSkipToNext() { emit("next", 0L) }
            override fun onSkipToPrevious() { emit("prev", 0L) }
            override fun onSeekTo(pos: Long) { emit("seek", pos) }
            override fun onStop() { emit("stop", 0L) }
        })
        s.setActive(true)
        session = s
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val act = intent?.action
        if (act != null && act != ACT_STOP && listener == null) {   // a button was pressed but the app (the audio) is gone: nothing to control
            shutdown(); return START_NOT_STICKY
        }
        when (act) {
            ACT_PLAY -> { flip(true); emit("play", 0L); return START_NOT_STICKY }
            ACT_PAUSE -> { flip(false); emit("pause", 0L); return START_NOT_STICKY }
            ACT_NEXT -> { emit("next", 0L); return START_NOT_STICKY }
            ACT_PREV -> { emit("prev", 0L); return START_NOT_STICKY }
            ACT_STOP -> { emit("stop", 0L); shutdown(); return START_NOT_STICKY }
        }
        mustFg = true                                   // started with startForegroundService: startForeground must follow quickly
        val st = pending ?: last
        pending = null
        if (st != null) show(st)
        else {
            // started but nothing to show (stop() raced the start): satisfy the startForeground contract, then leave
            runCatching { startFg(baseBuilder().setContentTitle("yo").build()) }
            mustFg = false
            shutdown()
        }
        return START_NOT_STICKY
    }

    /** Pressing play / pause in the notification: flip the icon at once, JS confirms with the real state a moment later. */
    private fun flip(playing: Boolean) {
        val l = last ?: return
        show(State(l.title, l.artist, l.album, l.durationMs, l.positionMs, playing, l.art))
    }

    fun show(st: State) {
        last = st
        val s = session ?: return
        val md = MediaMetadata.Builder()
            .putString(MediaMetadata.METADATA_KEY_TITLE, st.title)
            .putString(MediaMetadata.METADATA_KEY_ARTIST, st.artist)
            .putString(MediaMetadata.METADATA_KEY_ALBUM, st.album)
        if (st.durationMs > 0L) md.putLong(MediaMetadata.METADATA_KEY_DURATION, st.durationMs)
        if (st.art != null) md.putBitmap(MediaMetadata.METADATA_KEY_ALBUM_ART, st.art)
        s.setMetadata(md.build())
        val actions = PlaybackState.ACTION_PLAY or PlaybackState.ACTION_PAUSE or PlaybackState.ACTION_PLAY_PAUSE or
            PlaybackState.ACTION_SKIP_TO_NEXT or PlaybackState.ACTION_SKIP_TO_PREVIOUS or PlaybackState.ACTION_SEEK_TO or
            PlaybackState.ACTION_STOP
        val ps = PlaybackState.Builder()
            .setActions(actions)
            .setState(
                if (st.playing) PlaybackState.STATE_PLAYING else PlaybackState.STATE_PAUSED,
                st.positionMs, if (st.playing) 1f else 0f
            )
            .build()
        s.setPlaybackState(ps)

        val n = buildNotification(st)
        if (st.playing) {
            if (!fg) {
                fg = startFgSafe(n)
                if (!fg) post(n)                                 // the system refused foreground (background start limits): still show it
            } else post(n)
        } else {
            if (!fg && mustFg) fg = startFgSafe(n)
            if (fg) { runCatching { stopForegroundCompat() }; fg = false }   // paused: the notification stays but can be swiped away
            post(n)
        }
        mustFg = false
    }

    @Suppress("DEPRECATION")
    private fun removeForeground() {
        if (Build.VERSION.SDK_INT >= 24) stopForeground(Service.STOP_FOREGROUND_REMOVE) else stopForeground(true)
    }

    fun shutdown() {
        if (instance === this) instance = null
        runCatching { removeForeground() }
        runCatching { nm().cancel(NOTIF_ID) }
        fg = false
        runCatching { session?.setActive(false); session?.release() }
        session = null
        stopSelf()
    }

    /** The app was swiped away from the recents list: the WebView (the audio) goes with it, so the notification must not stay. */
    override fun onTaskRemoved(rootIntent: Intent?) {
        shutdown()
        super.onTaskRemoved(rootIntent)
    }

    override fun onDestroy() {
        if (instance === this) instance = null
        runCatching { session?.setActive(false); session?.release() }
        session = null
        super.onDestroy()
    }

    // ───────────────────────────── notification ─────────────────────────────

    private fun nm() = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager

    private fun createChannel() {
        if (Build.VERSION.SDK_INT < 26) return
        val ch = NotificationChannel(CHANNEL, "Now playing", NotificationManager.IMPORTANCE_LOW)
        ch.description = "Playback controls"
        ch.setShowBadge(false)
        ch.lockscreenVisibility = Notification.VISIBILITY_PUBLIC
        nm().createNotificationChannel(ch)
    }

    private fun post(n: Notification) { runCatching { nm().notify(NOTIF_ID, n) } }

    private fun startFgSafe(n: Notification): Boolean = try { startFg(n); true } catch (t: Throwable) { false }

    private fun startFg(n: Notification) {
        if (Build.VERSION.SDK_INT >= 29) startForeground(NOTIF_ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK)
        else startForeground(NOTIF_ID, n)
    }

    @Suppress("DEPRECATION")
    private fun stopForegroundCompat() {
        if (Build.VERSION.SDK_INT >= 24) stopForeground(Service.STOP_FOREGROUND_DETACH) else stopForeground(false)
    }

    private fun res(name: String, fallback: Int): Int {
        val id = resources.getIdentifier(name, "drawable", packageName)
        return if (id != 0) id else fallback
    }

    private fun flags(): Int = PendingIntent.FLAG_UPDATE_CURRENT or (if (Build.VERSION.SDK_INT >= 23) PendingIntent.FLAG_IMMUTABLE else 0)

    private fun svc(action: String): PendingIntent =
        PendingIntent.getService(this, action.hashCode(), Intent(this, MediaNotifService::class.java).setAction(action), flags())

    @Suppress("DEPRECATION")
    private fun baseBuilder(): Notification.Builder {
        val b = if (Build.VERSION.SDK_INT >= 26) Notification.Builder(this, CHANNEL) else Notification.Builder(this)
        b.setSmallIcon(res("ic_stat_yo", android.R.drawable.ic_media_play))
        b.setShowWhen(false)
        b.setOnlyAlertOnce(true)
        b.setVisibility(Notification.VISIBILITY_PUBLIC)
        b.setCategory(Notification.CATEGORY_TRANSPORT)
        val launch = packageManager.getLaunchIntentForPackage(packageName)
        if (launch != null) b.setContentIntent(PendingIntent.getActivity(this, 0, launch, flags()))
        return b
    }

    @Suppress("DEPRECATION")
    private fun buildNotification(st: State): Notification {
        val b = baseBuilder()
        b.setContentTitle(st.title)
        b.setContentText(st.artist)
        if (st.album.isNotEmpty()) b.setSubText(st.album)
        if (st.art != null) b.setLargeIcon(st.art)
        b.setOngoing(st.playing)
        b.setDeleteIntent(svc(ACT_STOP))
        b.addAction(Notification.Action.Builder(res("ic_media_prev", android.R.drawable.ic_media_previous), "Previous", svc(ACT_PREV)).build())
        if (st.playing) b.addAction(Notification.Action.Builder(res("ic_media_pause", android.R.drawable.ic_media_pause), "Pause", svc(ACT_PAUSE)).build())
        else b.addAction(Notification.Action.Builder(res("ic_media_play", android.R.drawable.ic_media_play), "Play", svc(ACT_PLAY)).build())
        b.addAction(Notification.Action.Builder(res("ic_media_next", android.R.drawable.ic_media_next), "Next", svc(ACT_NEXT)).build())
        val style = Notification.MediaStyle().setShowActionsInCompactView(0, 1, 2)
        session?.let { style.setMediaSession(it.sessionToken) }
        b.setStyle(style)
        return b.build()
    }

    private fun emit(action: String, pos: Long) {
        listener?.invoke(action, pos)
    }
}
