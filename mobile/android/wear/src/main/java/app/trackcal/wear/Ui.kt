package app.trackcal.wear

import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.wear.compose.material.Colors
import androidx.wear.compose.material.MaterialTheme

/** TrackCal's colours on a black watch screen: green for food and progress, orange for calories burned, blue for steps. */
object Palette {
    val green = Color(0xFF4ADE80); val greenDark = Color(0xFF06210F); val orange = Color(0xFFFB923C); val blue = Color(0xFF5AB4FF)
    val pink = Color(0xFFF472B6); val grey = Color(0xFFB8C0CC); val track = Color(0xFF2A2F3A); val surface = Color(0xFF1B1F27)
}

@Composable
fun TrackCalTheme(content: @Composable () -> Unit) = MaterialTheme(
    colors = Colors(primary = Palette.green, primaryVariant = Color(0xFF22C55E), onPrimary = Palette.greenDark, secondary = Palette.orange,
        onSecondary = Color(0xFF2A1200), surface = Palette.surface, onSurface = Color.White, onSurfaceVariant = Palette.grey),
    content = content)
