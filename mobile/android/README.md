# TrackCal for Android

The Android app is a **Trusted Web Activity** (TWA): a small native app that opens the TrackCal web app full screen in Chrome.
Everything the website does works the same: the camera workouts, the 3D coach, yoga scoring, offline journal, reminders and
notifications. When the website is updated, the app is updated too, with no new Play Store release.

The app shows no browser bar only when the website proves it owns the app, through `/.well-known/assetlinks.json` (see step 4).
Until then (for example while testing against your own computer) it opens as a Chrome Custom Tab with a small address bar.

Package name: `app.trackcal`. Minimum Android 7.0 (API 24), target Android 15 (API 35).

## 1. Build a test app and try it in the emulator

Needs Android Studio's SDK (already in `%LOCALAPPDATA%\Android\Sdk`) and JDK 17 or newer.

```powershell
cd "F:\track cal\mobile\android"
.\gradlew.bat assembleDebug -PtrackcalHost=localhost -PtrackcalUrl=http://localhost:3000/
```

Start TrackCal on your computer (API on 8000, web app on 3000, see the main README), then:

```powershell
$sdk = "$env:LOCALAPPDATA\Android\Sdk"
& "$sdk\emulator\emulator.exe" -avd Pixel_8            # or plug in a phone with USB debugging on
& "$sdk\platform-tools\adb.exe" reverse tcp:3000 tcp:3000   # the phone's localhost:3000 is your computer's
& "$sdk\platform-tools\adb.exe" install -r app\build\outputs\apk\debug\app-debug.apk
```

Open TrackCal from the phone's app list.

If the build can't find the SDK, create `local.properties` here (it stays on your computer) with forward slashes:
`sdk.dir=C:/Users/<you>/AppData/Local/Android/Sdk` (backslashes are read as escapes and give "Invalid file path").

A fresh emulator's Chrome waits on its welcome screens, so TrackCal stays on its splash screen. Open Chrome once and finish them,
or skip them for testing:

```powershell
& "$sdk\platform-tools\adb.exe" shell "echo '_ --disable-fre --no-default-browser-check --no-first-run' > /data/local/tmp/chrome-command-line"
& "$sdk\platform-tools\adb.exe" shell am set-debug-app --persistent com.android.chrome
```

### Health Connect (Phase 11)

The app's own screen (`app/src/main/java/app/trackcal/health`) links the phone from Me → Health Connect in the web app, asks
Health Connect for access, syncs the last 30 days and then every 6 hours. Debug builds add an "Add test data" button that writes
sample steps, sleep, heart rate, weight, a run and glucose readings, so the whole sync can be tried on the emulator (Android 14 and
newer have Health Connect built in). To test without the web app, make a link code with the API and open the screen directly:

```powershell
& "$sdk\platform-tools\adb.exe" shell am start -a android.intent.action.VIEW -d "'trackcal://health-sync?code=THE_CODE'"
```

The screen's texts in 16 languages come from `tools/android/health_strings.py` (run it after editing).

On `localhost` the app shows a small address bar at the top: Android can only confirm that a real HTTPS site and the app belong
together (step 4). On your own domain it opens full screen.

## 1b. The Wear OS watch app (Phase 13)

`wear/` is a separate, standalone watch app with the same package name (`app.trackcal`), as Google Play expects for a watch
app listed with its phone app. It links with a code shown on the watch (approved on the web in Me → Watch), has a tile with
today's calories and a Workout button, and records workouts with heart rate (Health Services) and a rep counter. Gradle 8.13
needs Java 17 or 21: if Android Studio's own Java is newer, point `JAVA_HOME` at a 21 (Studio downloads one to `~\.jdks`).

```powershell
$env:JAVA_HOME = "$HOME\.jdks\jbr-21.0.11"
.\gradlew.bat :wear:testDebugUnitTest :wear:assembleDebug -PtrackcalUrl=http://localhost:8000/
$sdk = "$env:LOCALAPPDATA\Android\Sdk"
& "$sdk\cmdline-tools\latestinvdmanager.bat" create avd -n TrackCal_Wear -k "system-images;android-35-ext15;android-wear;x86_64" -d wearos_large_round
& "$sdk\emulator\emulator.exe" -avd TrackCal_Wear
& "$sdk\platform-toolsdb.exe" reverse tcp:8000 tcp:8000      # the watch talks to the API directly
& "$sdk\platform-toolsdb.exe" install -r wearuild\outputspk\debug\wear-debug.apk
```

Debug builds allow plain HTTP for this; release builds use HTTPS only. On the emulator, Health Services can make up a workout
so heart rate and calories move:

```powershell
& "$sdk\platform-toolsdb.exe" shell am broadcast -a whs.USE_SYNTHETIC_PROVIDERS com.google.android.wearable.healthservices
& "$sdk\platform-toolsdb.exe" shell am broadcast -a whs.synthetic.user.START_RUNNING com.google.android.wearable.healthservices
& "$sdk\platform-toolsdb.exe" emu sensor set acceleration 0:4:13     # then 0:0:9.81: one simulated lift for the rep counter
& "$sdk\platform-toolsdb.exe" shell am broadcast -a com.google.android.wearable.app.DEBUG_SURFACE --es operation add-tile --ecn component app.trackcal/app.trackcal.wear.TodayTileService
```

The watch's texts in 16 languages come from `tools/android/watch_strings.py` (run it after editing). For Play, upload the
watch's bundle (`:wear:bundleRelease`) to the same listing with the "Wear OS" form factor, with watch screenshots.

## 2. Make your upload key (once, and keep it safe)

Google Play signs the app for users with its own key (Play App Signing). You sign each upload with an **upload key**.
Keep the file and passwords private and backed up; never commit them (they are git-ignored here).

```powershell
cd "F:\track cal\mobile\android"
keytool -genkeypair -v -keystore trackcal-upload.jks -alias upload -keyalg RSA -keysize 2048 -validity 10000
```

Then create `keystore.properties` next to this README:

```ini
storeFile=trackcal-upload.jks
storePassword=the password you chose
keyAlias=upload
keyPassword=the password you chose
```

## 3. Build the release bundle for Play

Set your real domain (the one TrackCal is hosted on, with HTTPS):

```powershell
.\gradlew.bat bundleRelease -PtrackcalHost=your-domain.com
```

Upload `app\build\outputs\bundle\release\app-release.aab` in Play Console. Raise `versionCode` in `app\build.gradle` for
every upload.

## 4. Link the website to the app

In Play Console, open **Setup → App signing** and copy the **App signing key certificate SHA-256** fingerprint. Then:

```powershell
cd "F:\track cal"
node tools\android\assetlinks.mjs <that fingerprint> [<your upload key fingerprint>]
```

Deploy the website. `https://your-domain.com/.well-known/assetlinks.json` must load. Google's checker:
`https://digitalassetlinks.googleapis.com/v1/statements:list?source.web.site=https://your-domain.com&relation=delegate_permission/common.handle_all_urls`

## 5. Play Console checklist

- A Google Play developer account (US$25, one time).
- Store listing text and graphics: see `docs/PLAY_STORE.md`.
- Data safety form, content rating and target audience: see `docs/PLAY_STORE.md`.
- New personal developer accounts must run a **closed test with at least 12 testers for 14 days** before going to production.
- Health apps: complete the **Health apps declaration** in Play Console.
