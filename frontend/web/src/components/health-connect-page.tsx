// Health Connect (Phase 11): link the TrackCal Android app so steps, sleep, resting heart rate, weight, workouts and blood
// glucose arrive automatically, and meals and workouts go back. Linking only works inside the Android app, which holds the
// Health Connect permissions; this page shows the linked phones from anywhere and can unlink them.
import { msg, t } from "@/lib/i18n";
import { useEffect, useState } from "react";
import { ArrowDownToLine, ArrowUpFromLine, Smartphone, Watch } from "lucide-react";
import Link from "@/lib/navigation";
import { useAccount } from "./account-session";
import { inAndroidApp, openPhoneLink, syncStatus, unlinkDevice, type SyncStatus } from "@/lib/health-sync";

const IN = [msg("Steps"), msg("Sleep: bedtime, wake time and times woken"), msg("Resting heart rate"), msg("Weight"), msg("Workouts from other apps and watches"), msg("Blood glucose")];
const OUT = [msg("Meals, with calories, protein, carbs and fat"), msg("Workouts you log in TrackCal")];

export function HealthConnectPage() {
  const { user } = useAccount(), app = inAndroidApp();
  const [status, setStatus] = useState<SyncStatus | null>(null), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  const load = () => syncStatus().then(setStatus).catch(e => setError(e instanceof Error ? e.message : String(e)));
  useEffect(() => { if (user) void load(); }, [user]);   // eslint-disable-line react-hooks/exhaustive-deps -- load once per account
  const act = async (work: () => Promise<unknown>) => { setBusy(true); setError(""); try { await work(); await load(); } catch (e) { setError(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); } };
  const when = (iso: string | null) => iso ? new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) : t("not yet");

  return <main className="wellness-page health-connect-page">
    <section className="camera-intro"><span className="eyebrow">{t("PHONE AND WATCH")}</span><h1>{t("Health Connect")}</h1>
      <p>{t("Your steps, sleep and heart rate from your phone or watch fill in your days by themselves, and your meals and workouts show up in your other health apps.")}</p></section>

    <section className="account-card hc-flow">
      <div><h2><ArrowDownToLine size={20} aria-hidden="true" /> {t("Comes in")}</h2><ul>{IN.map(x => <li key={x}>{t(x)}</li>)}</ul></div>
      <div><h2><ArrowUpFromLine size={20} aria-hidden="true" /> {t("Goes out")}</h2><ul>{OUT.map(x => <li key={x}>{t(x)}</li>)}</ul></div>
      <p className="account-fine">{t("A value you type yourself always wins: the phone only fills what you haven't logged. You choose each kind of data in Health Connect, and can take any back.")}</p>
    </section>

    {!user ? <section className="account-card"><p>{t("Sign in to link your phone.")}</p><Link className="account-primary" href="/login">{t("Sign in")}</Link></section> : <>
      <section className="account-card">
        <h2><Smartphone size={20} aria-hidden="true" /> {t("Your phones")}</h2>
        {status === null && !error && <p className="account-loading">{t("Loading…")}</p>}
        {status && status.devices.length === 0 && <p>{t("No phone is linked yet.")}</p>}
        {status?.devices.map(d => <div className="wellness-entry hc-device" key={d.id}>
          <div><strong>{d.label || t("Android phone")}</strong>
            <p>{t("Last sync: {when}", { when: when(d.last_sync_at) })}</p>
            {d.last_sync_at && <small>{t("Last time: {days} days, {weights} weights, {workouts} workouts, {glucose} glucose readings", { days: d.last_counts.days ?? 0, weights: d.last_counts.weights ?? 0, workouts: d.last_counts.workouts ?? 0, glucose: d.last_counts.glucose ?? 0 })}</small>}</div>
          <button type="button" className="account-secondary" disabled={busy} onClick={() => void act(() => unlinkDevice(d.id))}>{t("Unlink")}</button>
        </div>)}
        {error && <p role="alert" className="account-error">{error}</p>}
        {app
          ? <button type="button" className="account-primary" disabled={busy} onClick={() => void act(openPhoneLink)}><Watch size={18} aria-hidden="true" /> {status?.devices.length ? t("Sync this phone now") : t("Connect Health Connect")}</button>
          : <p className="account-fine">{t("Open TrackCal from the Android app to connect Health Connect. On iPhone, Apple Health comes later.")}</p>}
      </section>
      <p className="account-fine">{t("Unlinking stops the phone's access at once. What it already brought in stays in your days; close your account to delete everything.")}</p>
    </>}
  </main>;
}
