package app.trackcal.wear

import kotlin.math.sqrt

/** Counts reps from the wrist's accelerometer: each rep is one swing of the arm's acceleration above and back below the
 *  resting level. The signal is smoothed, the resting level follows slowly, and a rep needs a clear rise (hysteresis) and
 *  at least [minGapMs] since the last one, so shaking or a single jolt does not count. Pure logic: tested on the computer. */
class RepCounter(
    private val rise: Float = 1.6f,          // m/s² above the resting level that starts a rep
    private val fall: Float = 0.5f,          // ...and back to within this of it, which ends the rep
    private val minGapMs: Long = 550,        // faster than ~110 reps a minute is noise, not lifting
    private val maxGapMs: Long = 8000,       // the first rep after a long rest needs no gap check
) {
    var reps = 0; private set
    private var smooth = Float.NaN
    private var rest = Float.NaN
    private var up = false
    private var lastRep = Long.MIN_VALUE / 2

    /** One reading: time in milliseconds and the three axes in m/s². Returns true when this reading completes a rep. */
    fun add(timeMs: Long, x: Float, y: Float, z: Float): Boolean = addMagnitude(timeMs, sqrt(x * x + y * y + z * z))

    fun addMagnitude(timeMs: Long, magnitude: Float): Boolean {
        smooth = if (smooth.isNaN()) magnitude else smooth + 0.3f * (magnitude - smooth)     // low-pass: about 3 readings
        rest = if (rest.isNaN()) smooth else rest + 0.02f * (smooth - rest)                    // resting level: a few seconds
        val above = smooth - rest
        if (!up && above > rise) up = true
        else if (up && above < fall) {
            up = false
            val gap = timeMs - lastRep
            if (gap >= minGapMs || gap > maxGapMs) { reps++; lastRep = timeMs; return true }
        }
        return false
    }

    /** The person corrects the count with the + and − buttons. */
    fun adjust(by: Int) { reps = (reps + by).coerceAtLeast(0) }
    fun reset() { reps = 0; smooth = Float.NaN; rest = Float.NaN; up = false; lastRep = Long.MIN_VALUE / 2 }
}
