package app.trackcal.wear

/** The five heart-rate zones as a share of maximum heart rate (50–60, 60–70, 70–80, 80–90, 90+ %). The maximum comes from
 *  TrackCal (Tanaka: 208 − 0.7 × age) when the person's age is known, otherwise 190. */
object HeartZones {
    const val DEFAULT_MAX = 190
    /** Watch-friendly colours, light enough to read on black: grey, blue, green, amber, red. */
    val COLORS = longArrayOf(0xFF9AA4B2, 0xFF5AB4FF, 0xFF4ADE80, 0xFFFBBF24, 0xFFF87171)

    /** Zone 0 (below 50 %) to 5. */
    fun zone(bpm: Int, maxHr: Int?): Int {
        val max = (maxHr ?: DEFAULT_MAX).coerceIn(120, 230)
        val share = bpm.toDouble() / max
        return when { share < 0.5 -> 0; share < 0.6 -> 1; share < 0.7 -> 2; share < 0.8 -> 3; share < 0.9 -> 4; else -> 5 }
    }

    fun color(zone: Int): Long = if (zone <= 0) COLORS[0] else COLORS[(zone - 1).coerceAtMost(4)]
}
