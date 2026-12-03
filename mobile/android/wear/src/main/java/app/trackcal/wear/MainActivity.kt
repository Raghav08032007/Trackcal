package app.trackcal.wear

import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.wear.compose.foundation.lazy.AutoCenteringParams
import androidx.wear.compose.foundation.lazy.ScalingLazyColumn
import androidx.wear.compose.foundation.lazy.rememberScalingLazyListState
import androidx.wear.compose.material.Chip
import androidx.wear.compose.material.ChipDefaults
import androidx.wear.compose.material.CircularProgressIndicator
import androidx.wear.compose.material.ListHeader
import androidx.wear.compose.material.PositionIndicator
import androidx.wear.compose.material.Scaffold
import androidx.wear.compose.material.Text
import androidx.wear.compose.material.TimeText
import androidx.wear.compose.material.Vignette
import androidx.wear.compose.material.VignettePosition
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.text.NumberFormat
import java.text.DateFormat
import java.util.Date

/** The watch app: link the account with a code (or QR), then today's summary and the workouts to start. */
class MainActivity : ComponentActivity() {
    private var pick by mutableStateOf(false)
    private var resumed by mutableStateOf(0)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        pick = intent?.getStringExtra(WorkoutActivity.EXTRA_PICK) != null
        setContent { TrackCalTheme { App(pick, resumed) { pick = false } } }
    }

    override fun onResume() { super.onResume(); resumed++ }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent); pick = intent.getStringExtra(WorkoutActivity.EXTRA_PICK) != null
    }
}

@Composable
private fun App(pick: Boolean, resumed: Int, picked: () -> Unit) {
    val context = androidx.compose.ui.platform.LocalContext.current
    var linked by remember { mutableStateOf(WatchApi(context).linked) }
    if (!linked) LinkScreen { linked = true; Jobs.scheduleToday(context) }
    else HomeScreen(pick, resumed, picked) { linked = false }
}

// ── Linking ─────────────────────────────────────────────────────────────────────────────────────────────────────

@Composable
private fun LinkScreen(done: () -> Unit) {
    val context = androidx.compose.ui.platform.LocalContext.current
    val api = remember { WatchApi(context) }
    var code by remember { mutableStateOf<WatchApi.Code?>(null) }
    var problem by remember { mutableStateOf<String?>(null) }
    var expired by remember { mutableStateOf(false) }
    var attempt by remember { mutableStateOf(0) }
    val list = rememberScalingLazyListState(initialCenterItemIndex = 0)

    LaunchedEffect(attempt) {
        if (attempt == 0) return@LaunchedEffect
        problem = null; expired = false; code = null
        val got = runCatching { withContext(Dispatchers.IO) { api.start() } }
        got.onFailure { problem = it.message?.takeIf { m -> it is WatchApi.Failure && m.isNotBlank() } ?: context.getString(R.string.w_offline) }
        val issued = got.getOrNull() ?: return@LaunchedEffect
        code = issued
        val until = System.currentTimeMillis() + issued.expiresIn * 1000L
        while (System.currentTimeMillis() < until) {
            delay(issued.interval * 1000L)
            val result = runCatching { withContext(Dispatchers.IO) { api.claim(issued.deviceCode) } }
            if (result.getOrNull() == true) {
                runCatching { withContext(Dispatchers.IO) { Jobs.refreshToday(context) } }
                done(); return@LaunchedEffect
            }
            if ((result.exceptionOrNull() as? WatchApi.Failure)?.status == 400) break                         // expired or used
        }
        code = null; expired = true
    }

    Scaffold(timeText = { TimeText() }, vignette = { Vignette(VignettePosition.TopAndBottom) }, positionIndicator = { PositionIndicator(list) }) {
        ScalingLazyColumn(state = list, modifier = Modifier.fillMaxSize(), horizontalAlignment = Alignment.CenterHorizontally,
            contentPadding = PaddingValues(start = 14.dp, end = 14.dp, top = 28.dp, bottom = 48.dp), autoCentering = AutoCenteringParams(itemIndex = 0)) {
            item { ListHeader { Text(stringResource(R.string.w_link_title), textAlign = TextAlign.Center) } }
            val shown = code
            if (shown == null) {
                if (expired) item { Text(stringResource(R.string.w_link_expired), color = Palette.orange, textAlign = TextAlign.Center) }
                problem?.let { item { Text(it, color = Palette.orange, textAlign = TextAlign.Center, fontSize = 13.sp) } }
                item {
                    Chip(onClick = { attempt++ }, label = { Text(stringResource(if (expired || problem != null) R.string.w_try_again else R.string.w_link_button)) },
                        colors = ChipDefaults.primaryChipColors(), modifier = Modifier.fillMaxWidth())
                }
                item { Text(stringResource(R.string.w_link_intro), color = Palette.grey, textAlign = TextAlign.Center, fontSize = 13.sp, modifier = Modifier.padding(top = 6.dp)) }
            } else {
                item { Text(stringResource(R.string.w_link_how), color = Palette.grey, textAlign = TextAlign.Center, fontSize = 13.sp) }
                item {
                    Text(shown.userCode, fontSize = 26.sp, fontWeight = FontWeight.Bold, color = Palette.green, letterSpacing = 2.sp,
                        modifier = Modifier.padding(vertical = 6.dp))
                }
                item { Text(stringResource(R.string.w_link_scan), color = Palette.grey, textAlign = TextAlign.Center, fontSize = 12.sp) }
                item {
                    val description = stringResource(R.string.w_cd_qr)
                    val bitmap = remember(shown.userCode) { Qr.bitmap("${api.webUrl}/watch?code=${shown.userCode}", 300).asImageBitmap() }
                    Image(bitmap, contentDescription = description, modifier = Modifier.padding(top = 6.dp).size(110.dp)
                        .background(androidx.compose.ui.graphics.Color.White, RoundedCornerShape(8.dp)).padding(4.dp))
                }
                item {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.Center, modifier = Modifier.padding(top = 8.dp)) {
                        CircularProgressIndicator(modifier = Modifier.size(14.dp), strokeWidth = 2.dp, indicatorColor = Palette.green)
                        Text(stringResource(R.string.w_link_waiting), color = Palette.grey, fontSize = 12.sp, modifier = Modifier.padding(start = 6.dp))
                    }
                }
            }
        }
    }
}

// ── Home ────────────────────────────────────────────────────────────────────────────────────────────────────────

@Composable
private fun HomeScreen(pick: Boolean, resumed: Int, picked: () -> Unit, signedOut: () -> Unit) {
    val context = androidx.compose.ui.platform.LocalContext.current
    val store = remember { Store(context) }
    var today by remember { mutableStateOf(store.today) }
    var queued by remember { mutableStateOf(store.queued().size) }
    var busy by remember { mutableStateOf(false) }
    var problem by remember { mutableStateOf<String?>(null) }
    var confirmSignOut by remember { mutableStateOf(false) }
    val live by WorkoutService.live.collectAsState()
    val scope = rememberCoroutineScope()
    val list = rememberScalingLazyListState(initialCenterItemIndex = 0)
    val number = remember { NumberFormat.getIntegerInstance() }

    fun refresh() {
        busy = true; problem = null
        scope.launch {
            try { today = withContext(Dispatchers.IO) { Jobs.refreshToday(context) } }
            catch (f: WatchApi.Failure) { if (f.status == 401) { withContext(Dispatchers.IO) { Jobs.unlinked(context) }; signedOut() } else problem = f.message }
            catch (e: Exception) { problem = context.getString(R.string.w_offline) }
            queued = store.queued().size; busy = false
        }
    }
    LaunchedEffect(Unit) { Jobs.scheduleToday(context); if (store.queued().isNotEmpty()) Jobs.upload(context) }
    LaunchedEffect(resumed) { if (resumed > 0) refresh() }                                   // each time the app comes back
    // A finished workout saves in the background; when it has, show the new calories burned.
    LaunchedEffect(queued) { while (queued > 0) { delay(3000); val left = store.queued().size; if (left < queued) { queued = left; refresh() } } }
    // Opened from the tile's Workout chip: go straight to the list of workouts.
    LaunchedEffect(pick) { if (pick) { list.scrollToItem(if (live != null) 3 else 2); picked() } }

    fun start(kind: Kind) = context.startActivity(Intent(context, WorkoutActivity::class.java).putExtra(WorkoutActivity.EXTRA_KIND, kind.id))

    Scaffold(timeText = { TimeText() }, vignette = { Vignette(VignettePosition.TopAndBottom) }, positionIndicator = { PositionIndicator(list) }) {
        ScalingLazyColumn(state = list, modifier = Modifier.fillMaxSize(), horizontalAlignment = Alignment.CenterHorizontally,
            contentPadding = PaddingValues(start = 14.dp, end = 14.dp, top = 28.dp, bottom = 48.dp), autoCentering = AutoCenteringParams(itemIndex = 0)) {
            item { TodayCard(today, number) }
            if (live != null) item {
                Chip(onClick = { context.startActivity(Intent(context, WorkoutActivity::class.java)) }, colors = ChipDefaults.primaryChipColors(),
                    label = { Text(stringResource(R.string.w_back_to_workout)) }, secondaryLabel = { Text(clock(live!!.seconds)) },
                    icon = { androidx.wear.compose.material.Icon(painterResource(R.drawable.ic_workout), contentDescription = null) }, modifier = Modifier.fillMaxWidth())
            }
            item { ListHeader { Text(stringResource(R.string.w_start)) } }
            Kind.entries.forEach { kind ->
                item {
                    Chip(onClick = { start(kind) }, enabled = live == null, label = { Text(stringResource(kind.label)) },
                        icon = { KindDot(kind) }, colors = ChipDefaults.secondaryChipColors(), modifier = Modifier.fillMaxWidth())
                }
            }
            if (queued > 0) item { Text(stringResource(R.string.w_waiting_saves, queued), color = Palette.orange, fontSize = 12.sp, textAlign = TextAlign.Center) }
            problem?.let { item { Text(it, color = Palette.orange, fontSize = 12.sp, textAlign = TextAlign.Center) } }
            item {
                Chip(onClick = { refresh() }, enabled = !busy, colors = ChipDefaults.childChipColors(), modifier = Modifier.fillMaxWidth(),
                    label = { Text(stringResource(if (busy) R.string.w_tile_loading else R.string.w_refresh)) },
                    secondaryLabel = today?.let { t -> { Text(stringResource(R.string.w_updated, DateFormat.getTimeInstance(DateFormat.SHORT).format(Date(t.updatedAt)))) } })
            }
            item {
                if (!confirmSignOut) Chip(onClick = { confirmSignOut = true }, colors = ChipDefaults.childChipColors(), modifier = Modifier.fillMaxWidth(),
                    label = { Text(stringResource(R.string.w_sign_out), color = Palette.grey) })
                else Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(stringResource(R.string.w_sign_out_note), color = Palette.grey, fontSize = 12.sp, textAlign = TextAlign.Center)
                    Chip(onClick = { Jobs.unlinked(context); signedOut() }, colors = ChipDefaults.primaryChipColors(backgroundColor = Palette.orange),
                        label = { Text(stringResource(R.string.w_sign_out)) }, modifier = Modifier.fillMaxWidth().padding(top = 6.dp))
                }
            }
        }
    }
}

private val KIND_COLORS = mapOf(Kind.RUN to Palette.orange, Kind.WALK to Palette.green, Kind.RIDE to Palette.blue, Kind.STRENGTH to Palette.pink,
    Kind.HIIT to androidx.compose.ui.graphics.Color(0xFFFBBF24), Kind.YOGA to androidx.compose.ui.graphics.Color(0xFFA78BFA), Kind.OTHER to Palette.grey)

@Composable
fun KindDot(kind: Kind) = Box(Modifier.size(12.dp).background(KIND_COLORS.getValue(kind), RoundedCornerShape(6.dp)))

@Composable
private fun TodayCard(today: Store.Today?, number: NumberFormat) {
    val ring = Modifier.size(132.dp)
    Box(contentAlignment = Alignment.Center) {
        CircularProgressIndicator(progress = today?.progress ?: 0f, modifier = ring, strokeWidth = 8.dp,
            indicatorColor = if ((today?.left ?: 0) < 0) Palette.orange else Palette.green, trackColor = Palette.track)
        Column(horizontalAlignment = Alignment.CenterHorizontally, modifier = Modifier.semantics(mergeDescendants = true) {}) {
            if (today == null) Text(stringResource(R.string.w_tile_loading), color = Palette.grey, fontSize = 13.sp)
            else {
                val over = today.left != null && today.left < 0
                Text(number.format(kotlin.math.abs(today.left ?: today.eaten)), fontSize = 30.sp, fontWeight = FontWeight.Bold, color = if (over) Palette.orange else androidx.compose.ui.graphics.Color.White)
                Text(stringResource(when { today.left == null -> R.string.w_kcal_eaten; over -> R.string.w_kcal_over; else -> R.string.w_kcal_left }), color = Palette.grey, fontSize = 12.sp)
                Text(stringResource(R.string.w_burned, number.format(today.burned)), color = Palette.orange, fontSize = 12.sp, modifier = Modifier.padding(top = 2.dp))
                Text(stringResource(R.string.w_steps, number.format(today.steps)), color = Palette.blue, fontSize = 12.sp)
            }
        }
    }
}
