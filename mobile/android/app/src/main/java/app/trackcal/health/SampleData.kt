package app.trackcal.health

import androidx.health.connect.client.records.BloodGlucoseRecord
import androidx.health.connect.client.records.ExerciseSessionRecord
import androidx.health.connect.client.records.Record
import androidx.health.connect.client.records.RestingHeartRateRecord
import androidx.health.connect.client.records.SleepSessionRecord
import androidx.health.connect.client.records.StepsRecord
import androidx.health.connect.client.records.WeightRecord
import androidx.health.connect.client.records.metadata.Device
import androidx.health.connect.client.records.metadata.Metadata
import androidx.health.connect.client.units.BloodGlucose
import androidx.health.connect.client.units.Mass
import java.time.LocalDate
import java.time.ZoneId

/** Test data for the emulator (debug builds only, behind a button): three days of steps, sleep, resting heart rate, a weight,
 *  a run and two glucose readings, so the whole sync can be checked without a watch. Each record keeps a fixed client id, so
 *  pressing the button twice replaces rather than adds. Written as this app, so it reads back only as test data would. */
object SampleData {
    /** Asked for in debug builds only (src/debug/AndroidManifest.xml). */
    val PERMISSIONS: Set<String> = listOf(StepsRecord::class, SleepSessionRecord::class, RestingHeartRateRecord::class, WeightRecord::class, BloodGlucoseRecord::class)
        .map { androidx.health.connect.client.permission.HealthPermission.getWritePermission(it) }.toSet()

    suspend fun insert(store: HealthStore) {
        val zone = ZoneId.systemDefault(); val today = LocalDate.now(zone); val records = mutableListOf<Record>()
        fun meta(id: String) = Metadata.autoRecorded(device = Device(type = Device.TYPE_PHONE), clientRecordId = "sample-$id", clientRecordVersion = 1)
        for (n in 0L..2L) {
            val day = today.minusDays(n)
            val walk = day.atTime(9, 0).atZone(zone).toInstant(); val off = zone.rules.getOffset(walk)
            records += StepsRecord(startTime = walk, startZoneOffset = off, endTime = walk.plusSeconds(3600), endZoneOffset = off, count = 6000L + 900 * n, metadata = meta("steps-$n"))
            val bed = day.minusDays(1).atTime(23, 15).atZone(zone).toInstant(); val wake = day.atTime(6, 45).atZone(zone).toInstant()
            records += SleepSessionRecord(startTime = bed, startZoneOffset = zone.rules.getOffset(bed), endTime = wake, endZoneOffset = zone.rules.getOffset(wake), metadata = meta("sleep-$n"),
                stages = listOf(SleepSessionRecord.Stage(bed, bed.plusSeconds(3 * 3600), SleepSessionRecord.STAGE_TYPE_LIGHT),
                    SleepSessionRecord.Stage(bed.plusSeconds(3 * 3600), bed.plusSeconds(3 * 3600 + 600), SleepSessionRecord.STAGE_TYPE_AWAKE),
                    SleepSessionRecord.Stage(bed.plusSeconds(3 * 3600 + 600), wake, SleepSessionRecord.STAGE_TYPE_DEEP)))
            records += RestingHeartRateRecord(time = wake, zoneOffset = zone.rules.getOffset(wake), beatsPerMinute = 58L + n, metadata = meta("rhr-$n"))
        }
        val morning = today.atTime(7, 0).atZone(zone).toInstant(); val off = zone.rules.getOffset(morning)
        records += WeightRecord(time = morning, zoneOffset = off, weight = Mass.kilograms(72.4), metadata = meta("weight"))
        records += ExerciseSessionRecord(startTime = morning.minusSeconds(7200), startZoneOffset = off, endTime = morning.minusSeconds(7200 - 32 * 60), endZoneOffset = off,
            metadata = meta("run"), exerciseType = ExerciseSessionRecord.EXERCISE_TYPE_RUNNING, title = null)
        records += BloodGlucoseRecord(time = morning, zoneOffset = off, metadata = meta("glucose-1"), level = BloodGlucose.milligramsPerDeciliter(96.0),
            relationToMeal = BloodGlucoseRecord.RELATION_TO_MEAL_FASTING)
        records += BloodGlucoseRecord(time = morning.plusSeconds(3 * 3600), zoneOffset = off, metadata = meta("glucose-2"), level = BloodGlucose.milligramsPerDeciliter(138.0),
            relationToMeal = BloodGlucoseRecord.RELATION_TO_MEAL_AFTER_MEAL)
        store.client.insertRecords(records)
    }
}
