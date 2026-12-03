package app.trackcal.wear

import org.junit.Assert.assertEquals
import org.junit.Test

class HeartZonesTest {
    @Test fun zonesFollowShareOfMax() {
        assertEquals(0, HeartZones.zone(90, 190))      // 47 %
        assertEquals(1, HeartZones.zone(100, 190))     // 53 %
        assertEquals(2, HeartZones.zone(120, 190))     // 63 %
        assertEquals(3, HeartZones.zone(140, 190))     // 74 %
        assertEquals(4, HeartZones.zone(160, 190))     // 84 %
        assertEquals(5, HeartZones.zone(175, 190))     // 92 %
    }

    @Test fun unknownMaxUses190() = assertEquals(HeartZones.zone(150, 190), HeartZones.zone(150, null))

    @Test fun maxFromAgeChangesTheZone() {
        assertEquals(3, HeartZones.zone(150, 194))     // Tanaka at 20: 77 %
        assertEquals(5, HeartZones.zone(150, 166))     // Tanaka at 60: 90 %
    }

    @Test fun estimateMatchesServer() {
        assertEquals(8.3 * 70 * 0.5, Kind.RUN.estimate(1800, null), 0.001)   // MET x 70 kg x half an hour
        assertEquals(2.5 * 60, Kind.YOGA.estimate(3600, 60.0), 0.001)
    }
}

/** The QR the watch draws (Qr.kt uses the same writer and hints) reads back as the link to the web page with the code. */
class QrTest {
    @Test fun linkRoundTrips() {
        val url = "https://trackcal.example/watch?code=7N7R-DKS6"
        val hints = mapOf(com.google.zxing.EncodeHintType.MARGIN to 1, com.google.zxing.EncodeHintType.ERROR_CORRECTION to com.google.zxing.qrcode.decoder.ErrorCorrectionLevel.L)
        val matrix = com.google.zxing.qrcode.QRCodeWriter().encode(url, com.google.zxing.BarcodeFormat.QR_CODE, 300, 300, hints)
        val pixels = IntArray(matrix.width * matrix.height) { if (matrix.get(it % matrix.width, it / matrix.width)) 0xFF000000.toInt() else -1 }
        val source = com.google.zxing.RGBLuminanceSource(matrix.width, matrix.height, pixels)
        val read = com.google.zxing.qrcode.QRCodeReader().decode(com.google.zxing.BinaryBitmap(com.google.zxing.common.HybridBinarizer(source)))
        assertEquals(url, read.text)
    }
}
