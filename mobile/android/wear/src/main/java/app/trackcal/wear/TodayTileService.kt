package app.trackcal.wear

import androidx.wear.protolayout.ActionBuilders
import androidx.wear.protolayout.ColorBuilders.argb
import androidx.wear.protolayout.DeviceParametersBuilders.DeviceParameters
import androidx.wear.protolayout.DimensionBuilders.expand
import androidx.wear.protolayout.LayoutElementBuilders
import androidx.wear.protolayout.ModifiersBuilders
import androidx.wear.protolayout.ResourceBuilders
import androidx.wear.protolayout.TimelineBuilders
import androidx.wear.protolayout.material.ChipColors
import androidx.wear.protolayout.material.CircularProgressIndicator
import androidx.wear.protolayout.material.CompactChip
import androidx.wear.protolayout.material.ProgressIndicatorColors
import androidx.wear.protolayout.material.Text
import androidx.wear.protolayout.material.Typography
import androidx.wear.protolayout.material.layouts.EdgeContentLayout
import androidx.wear.tiles.RequestBuilders
import androidx.wear.tiles.TileBuilders
import androidx.wear.tiles.TileService
import com.google.common.util.concurrent.Futures
import com.google.common.util.concurrent.ListenableFuture
import java.text.NumberFormat

/** The tile beside the watch face: a ring for today's calories eaten against the target, the calories left in the middle,
 *  what was burned underneath, and a chip that starts a workout. It draws from the last summary the watch fetched (every
 *  30 minutes and after each workout), so it shows at once and works offline. */
class TodayTileService : TileService() {
    private val green = 0xFF4ADE80.toInt(); private val orange = 0xFFFB923C.toInt(); private val track = 0xFF2A2F3A.toInt()
    private val grey = 0xFFB8C0CC.toInt(); private val white = 0xFFFFFFFF.toInt()

    override fun onTileRequest(requestParams: RequestBuilders.TileRequest): ListenableFuture<TileBuilders.Tile> {
        val layout = layout(requestParams.deviceConfiguration)
        return Futures.immediateFuture(TileBuilders.Tile.Builder().setResourcesVersion("1").setFreshnessIntervalMillis(30 * 60_000L)
            .setTileTimeline(TimelineBuilders.Timeline.fromLayoutElement(layout)).build())
    }

    override fun onTileResourcesRequest(requestParams: RequestBuilders.ResourcesRequest): ListenableFuture<ResourceBuilders.Resources> =
        Futures.immediateFuture(ResourceBuilders.Resources.Builder().setVersion("1").build())

    private fun launch(id: String, activity: Class<*>, kind: String? = null): ModifiersBuilders.Clickable {
        val target = ActionBuilders.AndroidActivity.Builder().setPackageName(packageName).setClassName(activity.name)
        if (kind != null) target.addKeyToExtraMapping(WorkoutActivity.EXTRA_PICK, ActionBuilders.AndroidStringExtra.Builder().setValue(kind).build())
        return ModifiersBuilders.Clickable.Builder().setId(id).setOnClick(ActionBuilders.LaunchAction.Builder().setAndroidActivity(target.build()).build()).build()
    }

    private fun text(value: String, typography: Int, color: Int) = Text.Builder(this, value).setTypography(typography).setColor(argb(color)).build()

    private fun layout(device: DeviceParameters): LayoutElementBuilders.LayoutElement {
        val open = launch("open", MainActivity::class.java)
        val linked = WatchApi(this).linked
        val today = if (linked) Store(this).today else null
        val number = NumberFormat.getIntegerInstance()
        val over = today?.left != null && today.left < 0
        val ring = CircularProgressIndicator.Builder().setProgress(today?.progress ?: 0f)
            .setCircularProgressIndicatorColors(ProgressIndicatorColors(argb(if (over) orange else green), argb(track))).build()

        val middle = LayoutElementBuilders.Column.Builder().setHorizontalAlignment(LayoutElementBuilders.HORIZONTAL_ALIGN_CENTER)
        when {
            !linked -> middle.addContent(text(getString(R.string.w_tile_link), Typography.TYPOGRAPHY_BODY1, white))
            today == null -> middle.addContent(text(getString(R.string.w_tile_loading), Typography.TYPOGRAPHY_BODY1, grey))
            today.left != null -> {
                middle.addContent(text(number.format(kotlin.math.abs(today.left)), Typography.TYPOGRAPHY_DISPLAY2, if (over) orange else white))
                middle.addContent(text(getString(if (over) R.string.w_kcal_over else R.string.w_kcal_left), Typography.TYPOGRAPHY_CAPTION1, grey))
                middle.addContent(text(getString(R.string.w_burned, number.format(today.burned)), Typography.TYPOGRAPHY_CAPTION2, orange))
            }
            else -> {
                middle.addContent(text(number.format(today.eaten), Typography.TYPOGRAPHY_DISPLAY2, white))
                middle.addContent(text(getString(R.string.w_kcal_eaten), Typography.TYPOGRAPHY_CAPTION1, grey))
                middle.addContent(text(getString(R.string.w_burned, number.format(today.burned)), Typography.TYPOGRAPHY_CAPTION2, orange))
            }
        }
        if (linked) middle.addContent(LayoutElementBuilders.Spacer.Builder().setHeight(androidx.wear.protolayout.DimensionBuilders.dp(6f)).build())
            .addContent(CompactChip.Builder(this, getString(R.string.w_start_workout), launch("workout", MainActivity::class.java, "pick"), device)
                .setChipColors(ChipColors(argb(green), argb(0xFF06210F.toInt()))).build())

        val content = EdgeContentLayout.Builder(device).setResponsiveContentInsetEnabled(true).setEdgeContent(ring)
            .setPrimaryLabelTextContent(text(getString(R.string.w_today), Typography.TYPOGRAPHY_CAPTION1, grey))
            .setContent(middle.build())
        return LayoutElementBuilders.Box.Builder().setWidth(expand()).setHeight(expand())
            .setModifiers(ModifiersBuilders.Modifiers.Builder().setClickable(open).build()).addContent(content.build()).build()
    }
}
