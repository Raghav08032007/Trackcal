package app.trackcal.wear

import androidx.annotation.StringRes
import androidx.health.services.client.data.ExerciseType

/** The workouts the watch can record, matching the server's kinds (routers/watch.py). [met] gives a live estimate of
 *  calories when the watch can't measure them; TrackCal works out the final figure when the workout is saved. */
enum class Kind(val id: String, @StringRes val label: Int, val exercise: ExerciseType, val met: Double, val reps: Boolean) {
    RUN("run", R.string.w_kind_run, ExerciseType.RUNNING, 8.3, false),
    WALK("walk", R.string.w_kind_walk, ExerciseType.WALKING, 3.5, false),
    RIDE("ride", R.string.w_kind_ride, ExerciseType.BIKING, 6.8, false),
    STRENGTH("strength", R.string.w_kind_strength, ExerciseType.STRENGTH_TRAINING, 5.0, true),
    HIIT("hiit", R.string.w_kind_hiit, ExerciseType.HIGH_INTENSITY_INTERVAL_TRAINING, 8.0, true),
    YOGA("yoga", R.string.w_kind_yoga, ExerciseType.YOGA, 2.5, false),
    OTHER("other", R.string.w_kind_other, ExerciseType.WORKOUT, 4.0, false);

    /** MET × kg × hours, the same rule as the server's last resort (services/watch_calories.py). */
    fun estimate(seconds: Long, kg: Double?): Double = met * (kg ?: 70.0) * seconds / 3600.0

    companion object { fun of(id: String?) = entries.firstOrNull { it.id == id } ?: OTHER }
}
