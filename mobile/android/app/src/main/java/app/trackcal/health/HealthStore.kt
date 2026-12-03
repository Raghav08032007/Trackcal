package app.trackcal.health

import android.content.Context
import androidx.health.connect.client.HealthConnectClient
import androidx.health.connect.client.HealthConnectFeatures
import androidx.health.connect.client.permission.HealthPermission
import androidx.health.connect.client.records.BloodGlucoseRecord
import androidx.health.connect.client.records.ExerciseSessionRecord
import androidx.health.connect.client.records.NutritionRecord
import androidx.health.connect.client.records.MealType
import androidx.health.connect.client.records.Record
import androidx.health.connect.client.records.RestingHeartRateRecord
import androidx.health.connect.client.records.SleepSessionRecord
import androidx.health.connect.client.records.StepsRecord
import androidx.health.connect.client.records.WeightRecord
import androidx.health.connect.client.records.metadata.Metadata
import androidx.health.connect.client.request.AggregateRequest
import androidx.health.connect.client.request.ReadRecordsRequest
import androidx.health.connect.client.time.TimeRangeFilter
import androidx.health.connect.client.units.BloodGlucose
import androidx.health.connect.client.units.Energy
import androidx.health.connect.client.units.Mass
import org.json.JSONArray
import org.json.JSONObject
import java.time.Duration
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import kotlin.reflect.KClass

/** Reads the last days from Health Connect into the shape the TrackCal server takes (routers/health_sync.py), and writes
 *  TrackCal's meals and workouts back. Records this app wrote itself are never read back in, so nothing loops. */
class HealthStore(private val context: Context) {
    val client: HealthConnectClient by lazy { HealthConnectClient.getOrCreate(context) }
    private val zone: ZoneId = ZoneId.systemDefault()

    companion object {
        const val OWN_PACKAGE = "app.trackcal"
        /** Ours, so not read back in: written by TrackCal, except the debug build's test data (SampleData). */
        fun ours(r: Record) = r.metadata.dataOrigin.packageName == OWN_PACKAGE && r.metadata.clientRecordId?.startsWith("sample-") != true
        private val READS: List<KClass<out Record>> = listOf(StepsRecord::class, SleepSessionRecord::class, RestingHeartRateRecord::class,
            WeightRecord::class, ExerciseSessionRecord::class, BloodGlucoseRecord::class)
        private val WRITES: List<KClass<out Record>> = listOf(NutritionRecord::class, ExerciseSessionRecord::class)
        val PERMISSIONS: Set<String> = READS.map { HealthPermission.getReadPermission(it) }.toSet() + WRITES.map { HealthPermission.getWritePermission(it) }.toSet()
        const val BACKGROUND = HealthPermission.PERMISSION_READ_HEALTH_DATA_IN_BACKGROUND

        /** Installed and usable; or needs installing or updating from the Play Store. */
        fun status(context: Context): Int = HealthConnectClient.getSdkStatus(context)
    }

    /** What to ask for: everything above, plus reading in the background where this phone's Health Connect supports it. */
    fun wanted(): Set<String> {
        val base = if (client.features.getFeatureStatus(HealthConnectFeatures.FEATURE_READ_HEALTH_DATA_IN_BACKGROUND) == HealthConnectFeatures.FEATURE_STATUS_AVAILABLE) PERMISSIONS + BACKGROUND else PERMISSIONS
        return if (app.trackcal.BuildConfig.DEBUG) base + SampleData.PERMISSIONS else base   // the debug build's test-data button
    }

    suspend fun granted(): Set<String> = client.permissionController.getGrantedPermissions()

    private fun range(day: LocalDate) = TimeRangeFilter.between(day.atStartOfDay(zone).toInstant(), day.plusDays(1).atStartOfDay(zone).toInstant())
    private fun hhmm(at: Instant) = at.atZone(zone).toLocalTime().format(DateTimeFormatter.ofPattern("HH:mm"))
    private suspend fun <T : Record> all(type: KClass<T>, from: Instant, to: Instant): List<T> {
        val out = mutableListOf<T>(); var token: String? = null
        do {
            val page = client.readRecords(ReadRecordsRequest(type, TimeRangeFilter.between(from, to), pageSize = 500, pageToken = token))
            out += page.records; token = page.pageToken
        } while (!token.isNullOrEmpty() && out.size < 5000)
        return out
    }

    /** The last `days` days (today included), with only what this person allowed TrackCal to read. */
    suspend fun read(days: Int, allowed: Set<String>): JSONObject {
        fun can(type: KClass<out Record>) = HealthPermission.getReadPermission(type) in allowed
        val today = LocalDate.now(zone); val from = today.minusDays(days.toLong() - 1).atStartOfDay(zone).toInstant(); val to = Instant.now()
        val sleeps = if (can(SleepSessionRecord::class)) all(SleepSessionRecord::class, from.minus(Duration.ofHours(18)), to) else emptyList()
        val dayList = JSONArray()
        for (n in 0 until days) {
            val day = today.minusDays(n.toLong()); val item = JSONObject().put("day", day.toString())
            val metrics = buildSet {
                if (can(StepsRecord::class)) add(StepsRecord.COUNT_TOTAL)
                if (can(ExerciseSessionRecord::class)) add(ExerciseSessionRecord.EXERCISE_DURATION_TOTAL)
                if (can(RestingHeartRateRecord::class)) add(RestingHeartRateRecord.BPM_MIN)
            }
            if (metrics.isNotEmpty()) {
                val sum = client.aggregate(AggregateRequest(metrics = metrics, timeRangeFilter = range(day)))
                sum[StepsRecord.COUNT_TOTAL]?.let { if (it > 0) item.put("steps", it.coerceAtMost(150000)) }
                sum[ExerciseSessionRecord.EXERCISE_DURATION_TOTAL]?.let { if (!it.isZero) item.put("active_minutes", it.toMinutes().coerceAtMost(1440)) }
                sum[RestingHeartRateRecord.BPM_MIN]?.let { if (it in 25..200) item.put("resting_hr", it) }
            }
            // The night that ended on this day: the longest sleep that finished between midnight and 6 pm.
            val night = sleeps.filter { it.endTime.atZone(zone).toLocalDate() == day && it.endTime.atZone(zone).hour < 18 }.maxByOrNull { Duration.between(it.startTime, it.endTime) }
            if (night != null) {
                val awake = night.stages.filter { it.stage == SleepSessionRecord.STAGE_TYPE_AWAKE || it.stage == SleepSessionRecord.STAGE_TYPE_OUT_OF_BED }
                val asleep = Duration.between(night.startTime, night.endTime).minus(awake.fold(Duration.ZERO) { d, s -> d.plus(Duration.between(s.startTime, s.endTime)) })
                item.put("sleep", JSONObject().put("bed_time", hhmm(night.startTime)).put("wake_time", hhmm(night.endTime))
                    .put("hours", Math.round(asleep.toMinutes() / 6.0) / 10.0).apply { if (night.stages.isNotEmpty()) put("awakenings", awake.size.coerceAtMost(50)) })
            }
            if (item.length() > 1) dayList.put(item)
        }
        val body = JSONObject().put("days", dayList)
        if (can(WeightRecord::class)) body.put("weights", JSONArray().apply {
            all(WeightRecord::class, from, to).filter { !ours(it) }.takeLast(300)
                .forEach { put(JSONObject().put("id", it.metadata.id).put("at", it.time.toString()).put("kg", it.weight.inKilograms)) }
        })
        if (can(ExerciseSessionRecord::class)) body.put("workouts", JSONArray().apply {
            all(ExerciseSessionRecord::class, from, to).filter { !ours(it) }.takeLast(300).forEach {
                val minutes = Duration.between(it.startTime, it.endTime).toMinutes()
                if (minutes >= 1) put(JSONObject().put("id", it.metadata.id).put("day", it.startTime.atZone(zone).toLocalDate().toString())
                    .put("name", it.title?.takeIf { t -> t.isNotBlank() } ?: Workouts.name(it.exerciseType)).put("minutes", minutes.coerceAtMost(1440)))
            }
        })
        if (can(BloodGlucoseRecord::class)) body.put("glucose", JSONArray().apply {
            all(BloodGlucoseRecord::class, from, to).takeLast(3000).forEach {
                val mg = it.level.inMilligramsPerDeciliter
                if (mg in 10.0..1000.0) put(JSONObject().put("id", it.metadata.id).put("at", it.time.toString()).put("mg_dl", mg).put("relation", when (it.relationToMeal) {
                    BloodGlucoseRecord.RELATION_TO_MEAL_FASTING -> "fasting"; BloodGlucoseRecord.RELATION_TO_MEAL_BEFORE_MEAL -> "before_meal"
                    BloodGlucoseRecord.RELATION_TO_MEAL_AFTER_MEAL -> "after_meal"; BloodGlucoseRecord.RELATION_TO_MEAL_GENERAL -> "general"; else -> "" }))
            }
        })
        return body
    }

    /** TrackCal's meals and workouts into Health Connect. Each keeps TrackCal's id as its client id, so writing it again
     *  replaces the earlier copy instead of adding another. Returns how many were written. */
    suspend fun write(export: JSONObject, allowed: Set<String>): Int {
        val records = mutableListOf<Record>()
        if (HealthPermission.getWritePermission(NutritionRecord::class) in allowed) {
            val meals = export.optJSONArray("meals") ?: JSONArray()
            for (i in 0 until meals.length()) {
                val m = meals.getJSONObject(i); val at = Instant.parse(m.getString("at")); val offset = zone.rules.getOffset(at)
                records += NutritionRecord(startTime = at, startZoneOffset = offset, endTime = at.plusSeconds(60), endZoneOffset = offset,
                    metadata = Metadata.manualEntry(clientRecordId = "trackcal-meal-" + m.getString("id"), clientRecordVersion = 1),
                    energy = Energy.kilocalories(m.optDouble("kcal", 0.0)), protein = Mass.grams(m.optDouble("protein_g", 0.0)),
                    totalCarbohydrate = Mass.grams(m.optDouble("carbs_g", 0.0)), totalFat = Mass.grams(m.optDouble("fat_g", 0.0)),
                    mealType = when (m.optString("meal")) { "breakfast" -> MealType.MEAL_TYPE_BREAKFAST; "lunch" -> MealType.MEAL_TYPE_LUNCH
                        "dinner" -> MealType.MEAL_TYPE_DINNER; "snack" -> MealType.MEAL_TYPE_SNACK; else -> MealType.MEAL_TYPE_UNKNOWN })
            }
        }
        if (HealthPermission.getWritePermission(ExerciseSessionRecord::class) in allowed) {
            val workouts = export.optJSONArray("workouts") ?: JSONArray()
            for (i in 0 until workouts.length()) {
                val w = workouts.getJSONObject(i)
                // A workout logged by hand has a day but no time: it is placed at midday that day.
                val start = LocalDate.parse(w.getString("day")).atTime(12, 0).atZone(zone).toInstant(); val offset = zone.rules.getOffset(start)
                records += ExerciseSessionRecord(startTime = start, startZoneOffset = offset, endTime = start.plus(Duration.ofMinutes(w.getLong("minutes"))), endZoneOffset = offset,
                    metadata = Metadata.manualEntry(clientRecordId = "trackcal-workout-" + w.getString("id"), clientRecordVersion = 1),
                    exerciseType = ExerciseSessionRecord.EXERCISE_TYPE_OTHER_WORKOUT, title = w.getString("name"))
            }
        }
        records.chunked(200).forEach { client.insertRecords(it) }
        return records.size
    }
}

/** Readable names for the commonest workout types Health Connect stores without a title. */
object Workouts {
    fun name(type: Int): String = when (type) {
        ExerciseSessionRecord.EXERCISE_TYPE_WALKING -> "Walking"; ExerciseSessionRecord.EXERCISE_TYPE_RUNNING -> "Running"
        ExerciseSessionRecord.EXERCISE_TYPE_BIKING -> "Cycling"; ExerciseSessionRecord.EXERCISE_TYPE_SWIMMING_POOL, ExerciseSessionRecord.EXERCISE_TYPE_SWIMMING_OPEN_WATER -> "Swimming"
        ExerciseSessionRecord.EXERCISE_TYPE_YOGA -> "Yoga"; ExerciseSessionRecord.EXERCISE_TYPE_STRENGTH_TRAINING, ExerciseSessionRecord.EXERCISE_TYPE_WEIGHTLIFTING -> "Strength training"
        ExerciseSessionRecord.EXERCISE_TYPE_HIKING -> "Hiking"; ExerciseSessionRecord.EXERCISE_TYPE_DANCING -> "Dancing"
        ExerciseSessionRecord.EXERCISE_TYPE_BADMINTON -> "Badminton"; ExerciseSessionRecord.EXERCISE_TYPE_CRICKET -> "Cricket"
        ExerciseSessionRecord.EXERCISE_TYPE_SOCCER -> "Football"; ExerciseSessionRecord.EXERCISE_TYPE_HIGH_INTENSITY_INTERVAL_TRAINING -> "HIIT"
        else -> "Workout"
    }
}
