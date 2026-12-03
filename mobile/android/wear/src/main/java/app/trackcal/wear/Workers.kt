package app.trackcal.wear

import android.content.Context
import androidx.wear.tiles.TileService
import androidx.work.BackoffPolicy
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.ExistingWorkPolicy
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import java.util.concurrent.TimeUnit

private val online = Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()

/** Background jobs: refresh today's summary for the tile every 30 minutes, and save finished workouts when there is a
 *  connection (a run without the phone or Wi-Fi is kept until then). */
object Jobs {
    fun scheduleToday(context: Context) {
        val work = PeriodicWorkRequestBuilder<TodayWorker>(30, TimeUnit.MINUTES).setConstraints(online).build()
        WorkManager.getInstance(context).enqueueUniquePeriodicWork("watch-today", ExistingPeriodicWorkPolicy.UPDATE, work)
    }

    fun upload(context: Context) {
        val work = OneTimeWorkRequestBuilder<UploadWorker>().setConstraints(online)
            .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 30, TimeUnit.SECONDS).build()
        WorkManager.getInstance(context).enqueueUniqueWork("watch-upload", ExistingWorkPolicy.APPEND_OR_REPLACE, work)
    }

    fun cancel(context: Context) = WorkManager.getInstance(context).run { cancelUniqueWork("watch-today"); cancelUniqueWork("watch-upload") }

    /** Fetches today's summary, keeps it and redraws the tile. Throws WatchApi.Failure; a 401 means unlinked on the web. */
    fun refreshToday(context: Context): Store.Today {
        val json = WatchApi(context).today()
        Store(context).saveToday(json)
        TileService.getUpdater(context).requestUpdate(TodayTileService::class.java)
        return Store.Today.from(json)
    }

    /** Unlinked on the web (or by a newer watch): forget the key and stop, so the app asks to link again. */
    fun unlinked(context: Context) { WatchApi(context).forget(); Store(context).clear(); cancel(context)
        TileService.getUpdater(context).requestUpdate(TodayTileService::class.java) }
}

class TodayWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        if (!WatchApi(applicationContext).linked) return Result.success()
        return try { Jobs.refreshToday(applicationContext); Result.success() }
        catch (f: WatchApi.Failure) { if (f.status == 401) { Jobs.unlinked(applicationContext); Result.success() } else Result.retry() }
        catch (e: Exception) { Result.retry() }
    }
}

class UploadWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        val api = WatchApi(applicationContext); val store = Store(applicationContext)
        if (!api.linked) return Result.success()
        for (workout in store.queued()) {
            try { api.saveWorkout(workout); store.dequeue(workout.getString("id")) }
            catch (f: WatchApi.Failure) {
                when {
                    f.status == 401 -> { Jobs.unlinked(applicationContext); return Result.success() }
                    f.status in 400..499 && f.status != 429 -> store.dequeue(workout.getString("id"))   // never accepted: don't loop
                    else -> return Result.retry()
                }
            } catch (e: Exception) { return Result.retry() }
        }
        runCatching { Jobs.refreshToday(applicationContext) }                                             // burned calories changed
        return Result.success()
    }
}
