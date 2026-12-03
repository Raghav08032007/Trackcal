package app.trackcal.wear

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

/** What the watch keeps between runs: the last summary from TrackCal (for the tile and the home screen when offline) and
 *  the finished workouts still waiting to be saved. Both in the app's private files. */
class Store(context: Context) {
    private val dir = context.filesDir
    private val todayFile = File(dir, "today.json")
    private val queueFile = File(dir, "queue.json")

    data class Today(val eaten: Int, val target: Int?, val left: Int?, val burned: Int, val steps: Int, val proteinG: Int,
                     val proteinTarget: Int?, val waterMl: Int, val waterGoal: Int?, val maxHr: Int?, val weightKg: Double?,
                     val day: String, val updatedAt: Long) {
        /** Share of the calorie target eaten, 0..1 (0 when there is no target). */
        val progress: Float get() = if (target == null || target <= 0) 0f else (eaten.toFloat() / target).coerceIn(0f, 1f)

        companion object {
            fun from(json: JSONObject, at: Long = System.currentTimeMillis()) = Today(
                json.optInt("kcal_eaten"), json.optIntOrNull("kcal_target"), json.optIntOrNull("kcal_left"), json.optInt("kcal_burned"),
                json.optInt("steps"), json.optInt("protein_g"), json.optIntOrNull("protein_target_g"), json.optInt("water_ml"),
                json.optIntOrNull("water_goal_ml"), json.optIntOrNull("max_hr"),
                if (json.isNull("weight_kg") || !json.has("weight_kg")) null else json.optDouble("weight_kg"), json.optString("day"), at)
        }
    }

    val today: Today?
        get() = runCatching { JSONObject(todayFile.readText()).let { Today.from(it.getJSONObject("data"), it.getLong("at")) } }.getOrNull()

    fun saveToday(json: JSONObject) {
        todayFile.writeText(JSONObject().put("data", json).put("at", System.currentTimeMillis()).toString())
    }

    @Synchronized fun queued(): List<JSONObject> = runCatching {
        val array = JSONArray(queueFile.readText()); (0 until array.length()).map { array.getJSONObject(it) }
    }.getOrDefault(emptyList())

    @Synchronized fun enqueue(workout: JSONObject) = writeQueue(queued().filter { it.optString("id") != workout.optString("id") } + workout)
    @Synchronized fun dequeue(id: String) = writeQueue(queued().filter { it.optString("id") != id })

    private fun writeQueue(items: List<JSONObject>) {
        val tmp = File(dir, "queue.json.tmp"); tmp.writeText(JSONArray(items).toString()); tmp.renameTo(queueFile)
    }

    /** Signing out on the watch: nothing of the account stays behind. */
    fun clear() { todayFile.delete(); queueFile.delete() }
}

fun JSONObject.optIntOrNull(name: String): Int? = if (!has(name) || isNull(name)) null else optInt(name)
