package com.aura.music.library

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.database.ContentObserver
import android.media.AudioManager
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import android.provider.Settings

/**
 * Phone-level controls used by the UI: the MEDIA volume of the system (the same one the hardware volume buttons and the
 * Settings app change) and a very light haptic tick. Kept apart from the library engine: it only needs a Context.
 * [onVolume] is called (main thread) whenever the system media volume changes, from the buttons or anywhere else.
 */
class SystemControls(private val ctx: Context, private val onVolume: (Int) -> Unit) {
    private val am = ctx.getSystemService(Context.AUDIO_SERVICE) as AudioManager
    private val vib: Vibrator? = findVibrator()

    @Suppress("DEPRECATION")
    private fun findVibrator(): Vibrator? = try {
        if (Build.VERSION.SDK_INT >= 31) {
            val m = ctx.getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as VibratorManager
            m.defaultVibrator
        } else {
            ctx.getSystemService(Context.VIBRATOR_SERVICE) as Vibrator
        }
    } catch (t: Throwable) { null }
    @Volatile private var last = -1
    private var started = false
    private companion object { const val POLL_MS = 350L }

    private val main = Handler(Looper.getMainLooper())

    /** Reads the real system level and tells the UI if it differs from what the UI last knew. */
    private fun check() {
        val l = level()
        if (l != last) { last = l; onVolume(l) }
    }

    // Three independent triggers, because no single one works on every phone / output (speaker, wired, Bluetooth):
    // 1. the system's volume broadcast, 2. the Settings database observer, 3. a light poll while the app is in front.
    private val observer = object : ContentObserver(main) {
        override fun onChange(selfChange: Boolean) { check() }
    }
    private val receiver = object : BroadcastReceiver() {
        override fun onReceive(c: Context?, i: Intent?) { check() }
    }
    private val poll = object : Runnable {
        override fun run() { if (!started) return; check(); main.postDelayed(this, POLL_MS) }
    }
    private var receiverOn = false

    fun start() {
        if (started) return
        started = true
        if (last < 0) last = level()            // keep the old value across pause/resume so [refresh] can see a change made meanwhile
        runCatching { ctx.contentResolver.registerContentObserver(Settings.System.CONTENT_URI, true, observer) }
        runCatching {
            val f = IntentFilter("android.media.VOLUME_CHANGED_ACTION")
            if (Build.VERSION.SDK_INT >= 33) ctx.registerReceiver(receiver, f, Context.RECEIVER_EXPORTED) else ctx.registerReceiver(receiver, f)
            receiverOn = true
        }
        main.removeCallbacks(poll); main.postDelayed(poll, POLL_MS)
    }

    fun stop() {
        if (!started) return
        started = false
        main.removeCallbacks(poll)
        runCatching { ctx.contentResolver.unregisterContentObserver(observer) }
        if (receiverOn) { runCatching { ctx.unregisterReceiver(receiver) }; receiverOn = false }
    }

    /** Call when the app comes back to the front: picks up any change made while it was away and tells the UI. */
    fun refresh() { check() }

    /** System media volume as 0..100 (rounded from the device's own steps, usually 0..15). */
    fun level(): Int {
        val max = am.getStreamMaxVolume(AudioManager.STREAM_MUSIC).coerceAtLeast(1)
        return Math.round(am.getStreamVolume(AudioManager.STREAM_MUSIC) * 100f / max)
    }

    /** Sets the system media volume from 0..100; [showUi] also pops up Android's own volume panel. Returns the level now in effect. */
    fun setLevel(pct: Int, showUi: Boolean): Int {
        val max = am.getStreamMaxVolume(AudioManager.STREAM_MUSIC).coerceAtLeast(1)
        val idx = Math.round(pct.coerceIn(0, 100) * max / 100f).coerceIn(0, max)
        am.setStreamVolume(AudioManager.STREAM_MUSIC, idx, if (showUi) AudioManager.FLAG_SHOW_UI else 0)
        last = level()
        return last
    }

    @Suppress("DEPRECATION")
    private fun legacyVibrate(v: Vibrator, d: Long) { v.vibrate(d) }

    /** One short, soft tick. Returns false when the phone has no vibrator or the permission is missing (caller may fall back). */
    fun haptic(ms: Int, amplitude: Int): Boolean {
        val v = vib ?: return false
        if (!v.hasVibrator()) return false
        return try {
            val d = ms.coerceIn(3, 30).toLong()
            if (Build.VERSION.SDK_INT >= 26) {
                val amp = if (v.hasAmplitudeControl()) amplitude.coerceIn(1, 255) else VibrationEffect.DEFAULT_AMPLITUDE
                v.vibrate(VibrationEffect.createOneShot(d, amp))
            } else {
                legacyVibrate(v, d)
            }
            true
        } catch (t: Throwable) { false }
    }
}
