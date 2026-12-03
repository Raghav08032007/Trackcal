package app.trackcal.wear

import android.Manifest
import android.os.Build
import android.os.Bundle
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.animateColorAsState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.wear.compose.material.Button
import androidx.wear.compose.material.ButtonDefaults
import androidx.wear.compose.material.Chip
import androidx.wear.compose.material.ChipDefaults
import androidx.wear.compose.material.CircularProgressIndicator
import androidx.wear.compose.material.Text
import androidx.wear.compose.material.TimeText
import java.text.NumberFormat
import kotlin.math.roundToInt

/** A workout as it happens: time, heart rate with its zone, calories, and reps for strength and HIIT; then a summary. */
class WorkoutActivity : ComponentActivity() {
    companion object { const val EXTRA_KIND = "kind"; const val EXTRA_PICK = "pick" }

    private val ask = registerForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { pending?.let { WorkoutService.send(this, WorkoutService.START, it) }; pending = null }
    private var pending: Kind? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        val kind = intent?.getStringExtra(EXTRA_KIND)?.let { Kind.of(it) }
        if (savedInstanceState == null && kind != null && WorkoutService.live.value == null) {
            WorkoutService.clearSummary()
            // Heart rate needs the body-sensor permission; reps and the workout itself the activity one. A "no" still records time.
            val wanted = mutableListOf(Manifest.permission.BODY_SENSORS, Manifest.permission.ACTIVITY_RECOGNITION)
            if (Build.VERSION.SDK_INT >= 33) wanted += Manifest.permission.POST_NOTIFICATIONS
            pending = kind; ask.launch(wanted.toTypedArray())
        }
        setContent { TrackCalTheme { WorkoutScreen(kind, close = { finish() }) } }
    }
}

@Composable
private fun WorkoutScreen(starting: Kind?, close: () -> Unit) {
    val live by WorkoutService.live.collectAsState()
    val summary by WorkoutService.summary.collectAsState()
    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        TimeText()
        when {
            live != null -> LiveView(live!!)
            summary != null -> SummaryView(summary!!) { WorkoutService.clearSummary(); close() }
            starting != null -> CircularProgressIndicator(indicatorColor = Palette.green)
            else -> androidx.compose.runtime.LaunchedEffect(Unit) { close() }
        }
    }
}

@Composable
private fun LiveView(live: WorkoutService.Live) {
    val context = LocalContext.current
    var confirmEnd by remember { mutableStateOf(false) }
    val zone = live.bpm?.let { HeartZones.zone(it, live.maxHr) } ?: 0
    val zoneColor by animateColorAsState(Color(HeartZones.color(zone)), label = "zone")
    val number = remember { NumberFormat.getIntegerInstance() }
    val maxHr = live.maxHr ?: HeartZones.DEFAULT_MAX

    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        // The ring is heart rate against the person's maximum, coloured by zone.
        CircularProgressIndicator(progress = ((live.bpm ?: 0).toFloat() / maxHr).coerceIn(0f, 1f), modifier = Modifier.fillMaxSize().padding(3.dp),
            startAngle = 300f, endAngle = 240f, strokeWidth = 6.dp, indicatorColor = zoneColor, trackColor = Palette.track)
        if (confirmEnd) Column(horizontalAlignment = Alignment.CenterHorizontally, modifier = Modifier.padding(horizontal = 24.dp)) {
            Text(stringResource(R.string.w_end_confirm), textAlign = TextAlign.Center, fontSize = 16.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.padding(top = 10.dp)) {
                Button(onClick = { confirmEnd = false }, colors = ButtonDefaults.secondaryButtonColors()) { Text(stringResource(R.string.w_keep_going), fontSize = 11.sp, textAlign = TextAlign.Center) }
                Button(onClick = { WorkoutService.send(context, WorkoutService.END) }, colors = ButtonDefaults.primaryButtonColors(backgroundColor = Palette.orange)) { Text(stringResource(R.string.w_end), fontSize = 12.sp) }
            }
        } else Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Text(stringResource(live.kind.label) + if (live.paused) " · " + stringResource(R.string.w_paused) else "", color = if (live.paused) Palette.orange else Palette.grey, fontSize = 12.sp)
            Text(clock(live.seconds), fontSize = 30.sp, fontWeight = FontWeight.Bold, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite })
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(live.bpm?.toString() ?: "--", color = zoneColor, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                    Text(if (live.bpm == null) stringResource(R.string.w_bpm) else stringResource(R.string.w_zone, zone), color = Palette.grey, fontSize = 10.sp)
                }
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(number.format(live.kcal.roundToInt()), color = Palette.orange, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                    Text(stringResource(R.string.w_kcal), color = Palette.grey, fontSize = 10.sp)
                }
            }
            if (live.kind.reps) Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.padding(top = 2.dp)) {
                val less = stringResource(R.string.w_cd_less); val more = stringResource(R.string.w_cd_more)
                Button(onClick = { WorkoutService.send(context, WorkoutService.REP_MINUS) }, modifier = Modifier.size(ButtonDefaults.ExtraSmallButtonSize).semantics { contentDescription = less },
                    colors = ButtonDefaults.secondaryButtonColors()) { Text("−") }
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(live.reps.toString(), color = Palette.pink, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                    Text(stringResource(R.string.w_reps), color = Palette.grey, fontSize = 10.sp)
                }
                Button(onClick = { WorkoutService.send(context, WorkoutService.REP_PLUS) }, modifier = Modifier.size(ButtonDefaults.ExtraSmallButtonSize).semantics { contentDescription = more },
                    colors = ButtonDefaults.secondaryButtonColors()) { Text("+") }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.padding(top = 6.dp)) {
                Button(onClick = { WorkoutService.send(context, if (live.paused) WorkoutService.RESUME else WorkoutService.PAUSE) },
                    modifier = Modifier.size(ButtonDefaults.SmallButtonSize), colors = ButtonDefaults.secondaryButtonColors()) {
                    Text(stringResource(if (live.paused) R.string.w_resume else R.string.w_pause), fontSize = 10.sp)
                }
                Button(onClick = { confirmEnd = true }, modifier = Modifier.size(ButtonDefaults.SmallButtonSize),
                    colors = ButtonDefaults.primaryButtonColors(backgroundColor = Palette.orange)) { Text(stringResource(R.string.w_end), fontSize = 11.sp) }
            }
        }
    }
}

@Composable
private fun SummaryView(summary: WorkoutService.Summary, done: () -> Unit) {
    val number = remember { NumberFormat.getIntegerInstance() }
    Column(horizontalAlignment = Alignment.CenterHorizontally, modifier = Modifier.fillMaxWidth().padding(horizontal = 20.dp)) {
        Text(stringResource(summary.kind.label), color = Palette.grey, fontSize = 13.sp)
        Text(clock(summary.seconds), fontSize = 28.sp, fontWeight = FontWeight.Bold)
        Text(stringResource(R.string.w_summary_kcal, number.format(summary.kcal.roundToInt())), color = Palette.orange, fontSize = 15.sp)
        summary.avgBpm?.let { Text(stringResource(R.string.w_avg_max, it, summary.maxBpm ?: it), color = Palette.grey, fontSize = 12.sp) }
        if (summary.reps > 0) Text(stringResource(R.string.w_summary_reps, summary.reps), color = Palette.pink, fontSize = 12.sp)
        Text(stringResource(if (summary.saved) R.string.w_summary_saving else R.string.w_summary_short), color = if (summary.saved) Palette.green else Palette.orange,
            fontSize = 12.sp, textAlign = TextAlign.Center, modifier = Modifier.padding(top = 4.dp))
        Chip(onClick = done, label = { Text(stringResource(R.string.w_done)) }, colors = ChipDefaults.primaryChipColors(), modifier = Modifier.padding(top = 6.dp))
    }
}
