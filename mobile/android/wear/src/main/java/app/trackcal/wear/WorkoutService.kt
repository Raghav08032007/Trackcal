package app.trackcal.wear

import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.os.PowerManager
import android.os.SystemClock
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import androidx.core.content.ContextCompat
import androidx.health.services.client.ExerciseUpdateCallback
import androidx.health.services.client.HealthServices
import androidx.health.services.client.data.Availability
import androidx.health.services.client.data.DataType
import androidx.health.services.client.data.ExerciseConfig
import androidx.health.services.client.data.ExerciseLapSummary
import androidx.health.services.client.data.ExerciseUpdate
import androidx.lifecycle.LifecycleService
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.guava.await
import kotlinx.coroutines.launch
import org.json.JSONArray
import org.json.JSONObject
import java.time.Instant
import java.util.UUID
import kotlin.math.roundToInt

/** One workout at a time, kept running with the screen off as a foreground service. Heart rate and calories come from
 *  Health Services (the watch's own workout engine) when it is there, otherwise straight from the heart-rate sensor; reps
 *  from the accelerometer for strength and HIIT. When it ends, the workout is queued and saved to TrackCal. */
class WorkoutService : LifecycleService(), SensorEventListener {

    data class Live(val kind: Kind, val seconds: Long, val paused: Boolean, val bpm: Int?, val maxBpm: Int?, val avgBpm: Int?,
                    val kcal: Double, val kcalMeasured: Boolean, val reps: Int, val maxHr: Int?)
    data class Summary(val kind: Kind, val seconds: Long, val avgBpm: Int?, val maxBpm: Int?, val kcal: Double, val reps: Int, val saved: Boolean)

    companion object {
        const val START = "start"; const val PAUSE = "pause"; const val RESUME = "resume"; const val END = "end"
        const val REP_PLUS = "rep+"; const val REP_MINUS = "rep-"; const val EXTRA_KIND = "kind"
        private const val CHANNEL = "workout"; private const val NOTE = 7

        private val _live = MutableStateFlow<Live?>(null)
        private val _summary = MutableStateFlow<Summary?>(null)
        val live: StateFlow<Live?> = _live
        val summary: StateFlow<Summary?> = _summary
        fun clearSummary() { _summary.value = null }

        fun send(context: Context, action: String, kind: Kind? = null) {
            val intent = Intent(context, WorkoutService::class.java).setAction(action)
            if (kind != null) intent.putExtra(EXTRA_KIND, kind.id)
            if (action == START) ContextCompat.startForegroundService(context, intent) else context.startService(intent)
        }
    }

    private lateinit var kind: Kind
    private var running = false
    private var startedAt: Instant = Instant.now()
    private var activeMs = 0L
    private var resumedAt = 0L
    private var paused = false
    private var bpm: Int? = null
    private var maxBpm: Int? = null
    private var bpmSum = 0L
    private var bpmCount = 0
    private val samples = mutableListOf<Pair<Int, Int>>()
    private var measuredKcal: Double? = null
    private val reps = RepCounter()
    private var today: Store.Today? = null
    private var ticker: Job? = null
    private var usingHealthServices = false
    private var wakeLock: PowerManager.WakeLock? = null
    private val sensors by lazy { getSystemService(SensorManager::class.java) }
    private val exercise by lazy { HealthServices.getClient(this).exerciseClient }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        super.onStartCommand(intent, flags, startId)
        when (intent?.action) {
            START -> if (!running) begin(Kind.of(intent.getStringExtra(EXTRA_KIND)))
            PAUSE -> if (running && !paused) { activeMs += SystemClock.elapsedRealtime() - resumedAt; paused = true
                if (usingHealthServices) lifecycleScope.launch { runCatching { exercise.pauseExerciseAsync().await() } }; publish() }
            RESUME -> if (running && paused) { resumedAt = SystemClock.elapsedRealtime(); paused = false
                if (usingHealthServices) lifecycleScope.launch { runCatching { exercise.resumeExerciseAsync().await() } }; publish() }
            REP_PLUS -> { reps.adjust(1); publish() }
            REP_MINUS -> { reps.adjust(-1); publish() }
            END -> finish()
        }
        if (!running) stopSelf()
        return START_NOT_STICKY
    }

    private fun begin(kind: Kind) {
        this.kind = kind; running = true; paused = false; startedAt = Instant.now()
        activeMs = 0; resumedAt = SystemClock.elapsedRealtime(); today = Store(this).today
        _summary.value = null
        goForeground()
        wakeLock = getSystemService(PowerManager::class.java).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "trackcal:workout").apply { acquire(6 * 3600_000L) }
        lifecycleScope.launch { if (!startHealthServices()) startSensor() }
        if (kind.reps) sensors.getDefaultSensor(Sensor.TYPE_ACCELEROMETER)?.let { sensors.registerListener(this, it, SensorManager.SENSOR_DELAY_GAME) }
        ticker = lifecycleScope.launch { var n = 0; while (true) { publish(); if (n++ % 5 == 0) notifyNow(); delay(1000) } }
    }

    private fun granted(permission: String) = ContextCompat.checkSelfPermission(this, permission) == PackageManager.PERMISSION_GRANTED

    private fun goForeground() {
        val manager = getSystemService(NotificationManager::class.java)
        manager.createNotificationChannel(NotificationChannel(CHANNEL, getString(R.string.w_channel), NotificationManager.IMPORTANCE_LOW))
        // Android 14 lets a "health" foreground service start only with a body-sensor or activity permission.
        val type = if (granted(Manifest.permission.BODY_SENSORS) || granted(Manifest.permission.ACTIVITY_RECOGNITION)) ServiceInfo.FOREGROUND_SERVICE_TYPE_HEALTH else 0
        runCatching { ServiceCompat.startForeground(this, NOTE, note(), type) }
    }

    private fun note(): Notification {
        val open = PendingIntent.getActivity(this, 0, Intent(this, WorkoutActivity::class.java), PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        val state = _live.value
        val text = listOfNotNull(state?.let { clock(it.seconds) }, state?.bpm?.let { "$it ${getString(R.string.w_bpm)}" }).joinToString(" · ")
        return NotificationCompat.Builder(this, CHANNEL).setSmallIcon(R.drawable.ic_workout).setContentTitle(getString(kind.label))
            .setContentText(text).setOngoing(true).setOnlyAlertOnce(true).setCategory(NotificationCompat.CATEGORY_WORKOUT)
            .setContentIntent(open).setVisibility(NotificationCompat.VISIBILITY_PUBLIC).build()
    }

    private fun notifyNow() { if (running) runCatching { getSystemService(NotificationManager::class.java).notify(NOTE, note()) } }

    /** Health Services: the watch's own workout engine, which also keeps the heart-rate sensor on with the screen off. */
    private suspend fun startHealthServices(): Boolean = runCatching {
        if (!granted(Manifest.permission.BODY_SENSORS)) return false
        val capabilities = exercise.getCapabilitiesAsync().await()
        if (kind.exercise !in capabilities.supportedExerciseTypes) return false
        val supported = capabilities.getExerciseTypeCapabilities(kind.exercise).supportedDataTypes
        val wanted = setOf(DataType.HEART_RATE_BPM, DataType.CALORIES_TOTAL).filter { it in supported }.toSet()
        if (DataType.HEART_RATE_BPM !in wanted) return false
        exercise.setUpdateCallback(callback)
        exercise.startExerciseAsync(ExerciseConfig.builder(kind.exercise).setDataTypes(wanted).setIsAutoPauseAndResumeEnabled(false).setIsGpsEnabled(false).build()).await()
        usingHealthServices = true; true
    }.getOrDefault(false)

    private val callback = object : ExerciseUpdateCallback {
        override fun onExerciseUpdateReceived(update: ExerciseUpdate) {
            update.latestMetrics.getData(DataType.HEART_RATE_BPM).lastOrNull()?.value?.let { heart(it.roundToInt()) }
            update.latestMetrics.getData(DataType.CALORIES_TOTAL)?.total?.let { if (it > 0) measuredKcal = it }
        }
        override fun onLapSummaryReceived(lapSummary: ExerciseLapSummary) {}
        override fun onRegistered() {}
        override fun onRegistrationFailed(throwable: Throwable) {}
        override fun onAvailabilityChanged(dataType: DataType<*, *>, availability: Availability) {}
    }

    /** Without Health Services (or its permission): the heart-rate sensor itself, while it is allowed. */
    private fun startSensor() {
        if (!granted(Manifest.permission.BODY_SENSORS)) return
        sensors.getDefaultSensor(Sensor.TYPE_HEART_RATE)?.let { sensors.registerListener(this, it, SensorManager.SENSOR_DELAY_NORMAL) }
    }

    override fun onSensorChanged(event: SensorEvent) {
        if (!running || paused) return
        when (event.sensor.type) {
            Sensor.TYPE_ACCELEROMETER -> if (reps.add(event.timestamp / 1_000_000, event.values[0], event.values[1], event.values[2])) publish()
            Sensor.TYPE_HEART_RATE -> if (event.accuracy >= SensorManager.SENSOR_STATUS_ACCURACY_LOW && event.values[0] > 0) heart(event.values[0].roundToInt())
        }
    }
    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) {}

    private fun heart(value: Int) {
        if (value !in 30..240 || paused) return
        bpm = value; maxBpm = maxOf(maxBpm ?: 0, value); bpmSum += value; bpmCount++
        val second = (elapsed() / 1000).toInt()
        if (samples.isEmpty() || second - samples.last().first >= 5) samples += second to value     // one point per 5 s
    }

    private fun elapsed() = activeMs + if (paused) 0 else SystemClock.elapsedRealtime() - resumedAt
    private fun kcalNow(seconds: Long) = measuredKcal ?: kind.estimate(seconds, today?.weightKg)

    private fun publish() {
        if (!running) return
        val seconds = elapsed() / 1000
        _live.value = Live(kind, seconds, paused, bpm, maxBpm, if (bpmCount > 0) (bpmSum / bpmCount).toInt() else null,
            kcalNow(seconds), measuredKcal != null, reps.reps, today?.maxHr)
    }

    private fun finish() {
        if (!running) return
        val seconds = elapsed() / 1000
        val avg = if (bpmCount > 0) (bpmSum / bpmCount).toInt() else null
        val saved = seconds >= 60                                                   // TrackCal keeps workouts of a minute or more
        if (saved) {
            val body = JSONObject().put("id", UUID.randomUUID().toString()).put("kind", kind.id).put("started_at", startedAt.toString())
                .put("seconds", seconds.coerceAtMost(6 * 3600)).put("reps", reps.reps)
                .put("hr", JSONArray(samples.map { JSONArray(listOf(it.first.coerceAtMost(6 * 3600), it.second)) }))
            avg?.let { body.put("avg_hr", it) }; maxBpm?.let { body.put("max_hr", it) }; measuredKcal?.let { body.put("kcal", it) }
            Store(this).enqueue(body); Jobs.upload(this)
        }
        _summary.value = Summary(kind, seconds, avg, maxBpm, kcalNow(seconds), reps.reps, saved)
        stopAll()
    }

    private fun stopAll() {
        running = false; ticker?.cancel(); sensors.unregisterListener(this)
        if (usingHealthServices) { lifecycleScope.launch { runCatching { exercise.endExerciseAsync().await() }; runCatching { exercise.clearUpdateCallbackAsync(callback).await() } } }
        usingHealthServices = false
        wakeLock?.let { if (it.isHeld) it.release() }; wakeLock = null
        _live.value = null
        ServiceCompat.stopForeground(this, ServiceCompat.STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    override fun onDestroy() { if (running) finish(); super.onDestroy() }
}

fun clock(seconds: Long): String {
    val h = seconds / 3600; val m = seconds % 3600 / 60; val s = seconds % 60
    return if (h > 0) "%d:%02d:%02d".format(h, m, s) else "%d:%02d".format(m, s)
}
