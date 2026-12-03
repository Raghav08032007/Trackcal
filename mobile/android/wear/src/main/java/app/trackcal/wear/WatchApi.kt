package app.trackcal.wear

import android.content.Context
import android.os.Build
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale

/** TrackCal's watch routes (backend routers/watch.py). Linking is a device code: the watch asks for a code, the person
 *  approves it on the web while signed in, and the watch collects its own key. The key can only read today's summary and
 *  save workouts; it lives in "watch" preferences, which are left out of backups (res/xml/backup_rules.xml). */
class WatchApi(context: Context) {
    private val prefs = context.getSharedPreferences("watch", Context.MODE_PRIVATE)
    private val base = BuildConfig.TRACKCAL_URL.trimEnd('/') + "/api/v1/watch"
    val webUrl: String = BuildConfig.TRACKCAL_URL.trimEnd('/')

    class Failure(val status: Int, message: String) : Exception(message)
    data class Code(val deviceCode: String, val userCode: String, val expiresIn: Int, val interval: Int)

    var key: String?
        get() = prefs.getString("key", null)
        private set(value) { prefs.edit().putString("key", value).apply() }
    val linked get() = key != null

    fun forget() { prefs.edit().clear().apply() }

    fun start(): Code {
        val label = "${Build.MANUFACTURER} ${Build.MODEL}".trim().replaceFirstChar { it.uppercase() }.take(80)
        val got = call("POST", "/start", JSONObject().put("label", label), auth = false)
        return Code(got.getString("device_code"), got.getString("user_code"), got.optInt("expires_in", 600), got.optInt("interval", 5))
    }

    /** True once the person approved the code (the key is then stored); false while they haven't yet. */
    fun claim(deviceCode: String): Boolean {
        val got = call("POST", "/claim", JSONObject().put("device_code", deviceCode), auth = false)
        if (got.optString("status") != "linked") return false
        key = got.getString("key"); return true
    }

    fun today(): JSONObject = call("GET", "/today", null)
    fun saveWorkout(body: JSONObject): JSONObject = call("POST", "/workouts", body).getJSONObject("workout")

    private fun call(method: String, path: String, body: JSONObject?, auth: Boolean = true): JSONObject {
        val connection = URL(base + path).openConnection() as HttpURLConnection
        try {
            connection.requestMethod = method; connection.connectTimeout = 15000; connection.readTimeout = 30000
            connection.setRequestProperty("Accept", "application/json")
            connection.setRequestProperty("Accept-Language", Locale.getDefault().toLanguageTag())
            if (auth) connection.setRequestProperty("Authorization", "Bearer " + (key ?: throw Failure(401, "not linked")))
            if (body != null) {
                connection.doOutput = true; connection.setRequestProperty("Content-Type", "application/json")
                connection.outputStream.use { it.write(body.toString().toByteArray()) }
            }
            val status = connection.responseCode
            val text = (if (status < 400) connection.inputStream else connection.errorStream)?.bufferedReader()?.use { it.readText() } ?: "{}"
            val json = runCatching { JSONObject(text) }.getOrDefault(JSONObject())
            if (status >= 400) throw Failure(status, json.optString("detail").ifBlank { json.optString("error").ifBlank { "HTTP $status" } })
            return json
        } finally { connection.disconnect() }
    }
}
