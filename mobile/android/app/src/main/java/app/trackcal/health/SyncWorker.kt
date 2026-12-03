package app.trackcal.health

import android.content.Context
import androidx.health.connect.client.HealthConnectClient
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.NetworkType
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import java.time.LocalDate
import java.util.concurrent.TimeUnit

/** One sync: read the last days from Health Connect, send them, then write TrackCal's meals and workouts back. */
object Sync {
    data class Result(val days: Int, val weights: Int, val workouts: Int, val glucose: Int, val written: Int)

    suspend fun run(context: Context, days: Int): Result {
        val api = SyncApi(context); val store = HealthStore(context)
        val allowed = store.granted()
        val imported = api.upload(store.read(days, allowed))
        val since = LocalDate.now().minusDays(days.toLong() - 1).toString()
        val written = store.write(api.export(since), allowed)
        return Result(imported.optInt("days"), imported.optInt("weights"), imported.optInt("workouts"), imported.optInt("glucose"), written)
    }

    /** Every 6 hours with a connection, while the phone is linked. Health Connect lets apps read in the background only
     *  with the person's extra permission; without it the work does nothing until the app is next opened. */
    fun schedule(context: Context) {
        val work = PeriodicWorkRequestBuilder<SyncWorker>(6, TimeUnit.HOURS)
            .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()).build()
        WorkManager.getInstance(context).enqueueUniquePeriodicWork("health-sync", ExistingPeriodicWorkPolicy.UPDATE, work)
    }

    fun cancel(context: Context) = WorkManager.getInstance(context).cancelUniqueWork("health-sync")
}

class SyncWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        val api = SyncApi(applicationContext)
        if (api.key == null || HealthStore.status(applicationContext) != HealthConnectClient.SDK_AVAILABLE) return Result.success()
        val granted = HealthStore(applicationContext).granted()
        if (HealthStore.BACKGROUND !in granted) return Result.success()
        return try {
            Sync.run(applicationContext, 3); Result.success()
        } catch (failure: SyncApi.Failure) {
            if (failure.status == 401) { api.forget(); Sync.cancel(applicationContext); Result.success() }   // unlinked on the web: stop
            else Result.retry()
        } catch (failure: Exception) { Result.retry() }
    }
}
