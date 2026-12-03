package app.trackcal.health

import android.content.Context
import android.os.Build
import app.trackcal.BuildConfig
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/** The TrackCal server's Health Connect routes (routers/health_sync.py), called with this phone's sync key. The key is kept
 *  in this app's private storage, left out of backups (res/xml/backup_rules.xml), and can only sync health data. */
class SyncApi(context: Context) {
    private val prefs = context.getSharedPreferences("health_sync", Context.MODE_PRIVATE)
    private val base = BuildConfig.TRACKCAL_URL.trimEnd('/') + "/api/v1/health-sync"

    class Failure(val status: Int, message: String) : Exception(message)

    var key: String?
        get() = prefs.getString("key", null)
        private set(value) { prefs.edit().putString("key", value).apply() }
    var lastExport: String?
        get() = prefs.getString("last_export", null)
        set(value) { prefs.edit().putString("last_export", value).apply() }

    fun forget() { prefs.edit().clear().apply() }

    /** Trades the one-time code from the web app for this phone's own sync key. */
    fun pair(code: String) {
        val got = call("POST", "/pair", JSONObject().put("code", code).put("label", "${Build.MANUFACTURER} ${Build.MODEL}".trim().take(80)), auth = false)
        key = got.getString("key")
    }

    fun upload(body: JSONObject): JSONObject = call("POST", "/import", body).getJSONObject("imported")
    fun export(since: String): JSONObject = call("GET", "/export?since=$since", null)

    private fun call(method: String, path: String, body: JSONObject?, auth: Boolean = true): JSONObject {
        val connection = URL(base + path).openConnection() as HttpURLConnection
        try {
            connection.requestMethod = method; connection.connectTimeout = 15000; connection.readTimeout = 30000
            connection.setRequestProperty("Accept", "application/json")
            connection.setRequestProperty("Accept-Language", java.util.Locale.getDefault().toLanguageTag())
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
