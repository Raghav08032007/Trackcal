package app.trackcal.wear

import org.junit.Assert.assertEquals
import org.junit.Test
import kotlin.math.PI
import kotlin.math.sin
import kotlin.random.Random

class RepCounterTest {
    private val g = 9.81f

    /** A wrist at 50 readings a second, doing [reps] curls of [period] ms each with [swing] m/s² of extra acceleration. */
    private fun lift(counter: RepCounter, reps: Int, period: Long, swing: Float, start: Long = 0, noise: Float = 0f, seed: Int = 1): Long {
        val random = Random(seed); var t = start
        // Two seconds standing still first, so the resting level settles.
        while (t < start + 2000) { counter.addMagnitude(t, g + (random.nextFloat() - 0.5f) * noise); t += 20 }
        val begin = t
        while (t < begin + reps * period) {
            val phase = ((t - begin) % period).toDouble() / period
            counter.addMagnitude(t, g + swing * sin(phase * PI).toFloat().let { it * it } + (random.nextFloat() - 0.5f) * noise); t += 20
        }
        repeat(100) { counter.addMagnitude(t, g); t += 20 }
        return t
    }

    @Test fun countsSteadyReps() {
        val counter = RepCounter(); lift(counter, 12, 2000, 4f)
        assertEquals(12, counter.reps)
    }

    @Test fun countsWithSensorNoise() {
        val counter = RepCounter(); lift(counter, 10, 1800, 4.5f, noise = 0.6f)
        assertEquals(10, counter.reps)
    }

    @Test fun stillWristCountsNothing() {
        val counter = RepCounter(); val random = Random(3)
        for (i in 0 until 3000) counter.addMagnitude(i * 20L, g + (random.nextFloat() - 0.5f) * 0.8f)
        assertEquals(0, counter.reps)
    }

    @Test fun shakingFasterThanARepIsNotCounted() {
        val counter = RepCounter(); lift(counter, 30, 200, 5f)                    // 5 a second: shaking, not lifting
        assert(counter.reps <= 8) { "counted ${counter.reps}" }
    }

    @Test fun adjustNeverGoesBelowZero() {
        val counter = RepCounter(); counter.adjust(-3); assertEquals(0, counter.reps)
        counter.adjust(2); assertEquals(2, counter.reps)
    }

    @Test fun twoSetsWithARest() {
        val counter = RepCounter(); val t = lift(counter, 8, 2000, 4f); lift(counter, 8, 2000, 4f, start = t + 60_000, seed = 2)
        assertEquals(16, counter.reps)
    }
}
