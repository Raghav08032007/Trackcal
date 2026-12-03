package app.trackcal.health

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.activity.result.ActivityResultLauncher
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.health.connect.client.HealthConnectClient
import androidx.health.connect.client.PermissionController
import androidx.lifecycle.lifecycleScope
import app.trackcal.BuildConfig
import app.trackcal.R
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** Health Connect for TrackCal (Phase 11). Opened from the web app (Me → Health Connect) with a one-time code:
 *  trackcal://health-sync?code=… It links this phone, asks Health Connect for access, syncs the last 30 days, and returns.
 *  Health Connect also opens it to show why TrackCal asks for access (the privacy explanation). */
class HealthSyncActivity : AppCompatActivity() {
    private lateinit var status: TextView
    private lateinit var actions: LinearLayout
    private lateinit var ask: ActivityResultLauncher<Set<String>>
    private val api by lazy { SyncApi(this) }
    private val store by lazy { HealthStore(this) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        ask = registerForActivityResult(PermissionController.createRequestPermissionResultContract()) { granted ->
            if (granted.isEmpty()) show(getString(R.string.hs_denied), retry = true) else syncNow()
        }
        val pad = (20 * resources.displayMetrics.density).toInt()
        status = TextView(this).apply { textSize = 17f; setTextColor(ContextCompat.getColor(context, R.color.ink)) }
        actions = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        val title = TextView(this).apply { text = getString(R.string.hs_title); textSize = 26f; setTextColor(ContextCompat.getColor(context, R.color.brand)) }
        val privacy = TextView(this).apply { text = getString(R.string.hs_privacy); textSize = 14f; setTextColor(ContextCompat.getColor(context, R.color.muted)); setPadding(0, pad, 0, 0) }
        setContentView(ScrollView(this).apply {
            setBackgroundColor(ContextCompat.getColor(context, R.color.surface))
            addView(LinearLayout(context).apply {
                orientation = LinearLayout.VERTICAL; setPadding(pad, pad * 2, pad, pad); gravity = Gravity.TOP
                addView(title); addView(status.apply { setPadding(0, pad, 0, pad) }); addView(actions); addView(privacy)
            })
        })
        start(intent)
    }

    override fun onNewIntent(intent: Intent) { super.onNewIntent(intent); setIntent(intent); start(intent) }

    private fun start(intent: Intent) {
        // Health Connect asking why we want access: the explanation below is the answer, with nothing to link.
        if (intent.action == "androidx.health.ACTION_SHOW_PERMISSIONS_RATIONALE" || intent.action == "android.intent.action.VIEW_PERMISSION_USAGE") { show(getString(R.string.hs_privacy_title)); return }
        when (HealthStore.status(this)) {
            HealthConnectClient.SDK_UNAVAILABLE -> { show(getString(R.string.hs_unsupported)); return }
            HealthConnectClient.SDK_UNAVAILABLE_PROVIDER_UPDATE_REQUIRED -> { show(getString(R.string.hs_need_app)); button(R.string.hs_install) { install() }; return }
        }
        val code = intent.data?.takeIf { it.scheme == "trackcal" && it.host == "health-sync" }?.getQueryParameter("code")
        if (code != null) {
            show(getString(R.string.hs_linking))
            lifecycleScope.launch {
                try { withContext(Dispatchers.IO) { api.pair(code) }; askOrSync() }
                catch (failure: Exception) { show(getString(R.string.hs_failed, failure.message ?: "")); back() }
            }
        } else if (api.key == null) { show(getString(R.string.hs_not_linked)); back() }
        else lifecycleScope.launch { askOrSync() }
    }

    private suspend fun askOrSync() {
        val missing = store.wanted() - store.granted()
        if (missing.isNotEmpty() && store.granted().isEmpty()) { show(getString(R.string.hs_allow)); ask.launch(store.wanted()) } else syncNow()
    }

    private fun syncNow() {
        show(getString(R.string.hs_syncing))
        lifecycleScope.launch {
            try {
                val r = withContext(Dispatchers.IO) { Sync.run(this@HealthSyncActivity, 30) }
                Sync.schedule(this@HealthSyncActivity)
                show(getString(R.string.hs_done, r.days, r.weights, r.workouts, r.glucose, r.written))
                button(R.string.hs_choose) { ask.launch(store.wanted()) }
            } catch (failure: SyncApi.Failure) {
                if (failure.status == 401) { api.forget(); Sync.cancel(this@HealthSyncActivity); show(failure.message ?: getString(R.string.hs_not_linked)) }
                else show(getString(R.string.hs_failed, failure.message ?: ""))
                button(R.string.hs_sync_now) { syncNow() }
            } catch (failure: Exception) {
                show(getString(R.string.hs_failed, failure.message ?: "")); button(R.string.hs_sync_now) { syncNow() }
            }
            if (BuildConfig.DEBUG) button(R.string.hs_sample) { lifecycleScope.launch {
                val missing = SampleData.PERMISSIONS - store.granted()
                if (missing.isNotEmpty()) { ask.launch(store.wanted()); return@launch }
                try { withContext(Dispatchers.IO) { SampleData.insert(store) }; syncNow() } catch (failure: Exception) { show(getString(R.string.hs_failed, failure.message ?: "")); back() }
            } }
            back()
        }
    }

    private fun show(text: String, retry: Boolean = false) {
        status.text = text; actions.removeAllViews()
        if (retry) button(R.string.hs_choose) { ask.launch(store.wanted()) }
    }

    private fun button(label: Int, action: () -> Unit) {
        actions.addView(Button(this).apply { text = getString(label); isAllCaps = false; setOnClickListener { action() } },
            LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT).apply { bottomMargin = 12 })
    }

    private fun back() = button(R.string.hs_back) { finish() }

    private fun install() {
        val uri = Uri.parse("market://details?id=com.google.android.apps.healthdata&url=healthconnect%3A%2F%2Fonboarding")
        startActivity(Intent(Intent.ACTION_VIEW, uri).setPackage("com.android.vending").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    }

    @Suppress("unused") private fun hide(view: View) { view.visibility = View.GONE }
}
