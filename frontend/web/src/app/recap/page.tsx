// Your recap (Phase 23): a month or a year in rings, meals, movement and calm minutes, and a picture to share. The picture is
// drawn on this device and holds only the parts the person ticks; mood and favourite foods start unticked, because they
// are personal. Nothing is posted anywhere: the phone's share sheet or a download does the rest.
import { useEffect, useMemo, useRef, useState } from "react";
import { date, locale, number, t, msg } from "@/lib/i18n";
import Link from "@/lib/navigation";
import { useSearch, useRouter } from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { Download, Flame, Lock, Share2, Sparkles, Trophy, Utensils, Footprints, Brain, CalendarDays, Smile } from "lucide-react";
import { RingStack } from "@/components/rings";
import { RINGS, ringsApi, weekdayDate, type Recap, type RingId } from "@/lib/rings";
import { localeOf } from "@/lib/i18n/locales";

export const metadata = { title: msg("TrackCal — Your recap") };

type Part = "rings" | "move" | "food" | "mind" | "mood" | "foods";
const PARTS: [Part, string, boolean][] = [["rings", msg("Rings and streak"), true], ["move", msg("Movement"), true], ["food", msg("Meals logged"), true],
  ["mind", msg("Calm minutes"), true], ["foods", msg("Favourite foods"), false], ["mood", msg("Average mood"), false]];

const monthName = (ym: string, long = true) => date(ym + "-15T12:00:00Z", { month: long ? "long" : "short", year: "numeric" });
const label = (r: Recap) => r.period === "year" ? r.start.slice(0, 4) : monthName(r.start.slice(0, 7));

export default function Page() {
  const { ready, user } = useAccount();
  if (!ready) return <main className="account-loading">{t("Loading…")}</main>;
  if (!user) return <main className="account-page"><section className="account-card"><h1>{t("Your recap")}</h1><p>{t("Sign in to see your month and your year.")}</p><Link href="/login?next=/recap" className="account-primary">{t("Sign in")}</Link></section></main>;
  return <RecapPage />;
}

function RecapPage() {
  const search = new URLSearchParams(useSearch()), router = useRouter();
  const period = search.get("period") === "year" ? "year" : "month", at = search.get("at") || "";
  const [data, setData] = useState<Recap | null>(null), [error, setError] = useState("");
  useEffect(() => {
    let live = true; setError("");
    ringsApi<Recap>(`recap?period=${period}${at ? `&at=${encodeURIComponent(at)}` : ""}`).then(d => { if (live) setData(d); }).catch(e => { if (live) setError(e instanceof Error ? e.message : String(e)); });
    return () => { live = false; };
  }, [period, at]);
  const go = (p: "month" | "year", value?: string) => router.replace(`/recap?period=${p}${value ? `&at=${value}` : ""}`);
  const choices = useMemo(() => {
    if (!data) return [];
    const [ty, tm] = data.today.split("-").map(Number), out: string[] = [];
    if (period === "year") for (let y = ty; y >= Math.min(data.first_year, ty); y--) out.push(String(y));
    else for (let y = ty, m = tm; y > Math.min(data.first_year, ty) - 1 && out.length < 36; m--) { if (m === 0) { m = 12; y--; if (y < Math.min(data.first_year, ty)) break; } out.push(`${y}-${String(m).padStart(2, "0")}`); }
    return out;
  }, [data, period]);
  const current = data ? (period === "year" ? data.start.slice(0, 4) : data.start.slice(0, 7)) : at;
  return <main className="ds-page recap-page">
    <div className="recap-controls">
      <div className="recap-switch" role="group" aria-label={t("Recap period")}>
        <button type="button" aria-pressed={period === "month"} onClick={() => go("month")}>{t("Month")}</button>
        <button type="button" aria-pressed={period === "year"} onClick={() => go("year")}>{t("Year")}</button>
      </div>
      {choices.length > 1 && <label className="recap-pick"><span className="sr-only">{period === "year" ? t("Choose a year.") : t("Choose a month.")}</span>
        <select value={current} onChange={e => go(period, e.target.value)}>{choices.map(c => <option key={c} value={c}>{period === "year" ? c : monthName(c)}</option>)}</select></label>}
    </div>
    {error && <p role="alert" className="camera-alert">{error}</p>}
    {!data && !error && <div className="ds-skeleton recap-skeleton" aria-hidden="true" />}
    {data && <Story data={data} key={data.start + data.period} />}
  </main>;
}

function Story({ data }: { data: Recap }) {
  const days = Math.max(1, data.days_in_period);
  const share = Object.fromEntries(RINGS.map(r => [r.id, { value: data.closed[r.id], goal: days, pct: Math.round(100 * data.closed[r.id] / days), closed: data.closed[r.id] >= days }])) as Record<RingId, { value: number; goal: number; pct: number; closed: boolean }>;
  const empty = data.days_logged === 0;
  const tiles: { icon: typeof Flame; value: string; text: string; tone: string; private?: boolean }[] = [
    { icon: CalendarDays, value: number(data.days_logged), text: t("days with something logged"), tone: "teal" },
    { icon: Sparkles, value: number(data.perfect_days), text: t("days with all three rings closed"), tone: "violet" },
    { icon: Flame, value: number(data.longest_streak), text: t("days in a row, your longest run"), tone: "orange" },
    { icon: Utensils, value: number(data.meals), text: t("meals and snacks logged"), tone: "amber" },
    { icon: Footprints, value: number(data.move_minutes), text: data.km ? t("active minutes, and {km} km by GPS", { km: number(data.km) }) : t("active minutes"), tone: "green" },
    { icon: Trophy, value: number(data.workouts), text: t("workouts and activities"), tone: "blue" },
    { icon: Brain, value: number(data.mind_minutes), text: t("calm minutes; mood check-ins: {n}", { n: data.checkins }), tone: "pink" },
  ];
  if (data.mood_average !== null) tiles.push({ icon: Smile, value: number(data.mood_average, { maximumFractionDigits: 1 }), text: t("average mood, out of 5"), tone: "indigo", private: true });
  return <>
    <section className="recap-hero" aria-labelledby="h-recap">
      <div className="recap-hero-copy"><span className="eyebrow">{data.period === "year" ? t("YOUR YEAR") : t("YOUR MONTH")}</span>
        <h1 id="h-recap">{label(data)}</h1>
        <p>{empty ? t("Nothing logged in this period yet. Your recap fills in as you go.") : t("{closed} rings closed over {days} days.", { closed: number(data.closed.eat + data.closed.move + data.closed.mind), days: number(data.days_in_period) })}</p>
        {data.best_weekday !== null && <p className="recap-hero-note">{t("Your most active day: {day}.", { day: date(weekdayDate(data.best_weekday), { weekday: "long" }) })}</p>}
        {data.best_month && <p className="recap-hero-note">{t("Your best month was {month}.", { month: monthName(data.best_month) })}</p>}
      </div>
      <div className="recap-hero-art"><RingStack rings={share} size={170} label={RINGS.map(r => t("{ring}: days closed: {n}", { ring: t(r.name), n: data.closed[r.id] })).join(", ")} />
        <ul className="recap-ring-key">{RINGS.map(r => <li key={r.id} style={{ ["--ring" as string]: r.colour }}><span aria-hidden="true" />{t(r.name)} <strong>{number(data.closed[r.id])}</strong></li>)}</ul></div>
    </section>
    {!empty && <ul className="recap-tiles">{tiles.map((tile, i) => <li key={tile.text} className="recap-tile" data-tone={tile.tone} style={{ animationDelay: `${i * 70}ms` }}>
      <tile.icon size={22} aria-hidden="true" /><strong>{tile.value}</strong><span>{tile.text}</span>
      {tile.private && <small className="recap-private"><Lock size={12} aria-hidden="true" />{t("Only you see this")}</small>}
    </li>)}</ul>}
    {!empty && <Chart data={data} />}
    {data.top_foods.length > 0 && <section className="ds-card recap-foods" aria-labelledby="h-foods"><h2 id="h-foods"><Utensils size={18} aria-hidden="true" /> {t("Your most logged foods")}</h2>
      <ol>{data.top_foods.map(f => <li key={f.name}><span className="recap-food-name">{f.name}</span><span className="ds-sub">{t("{count} times", { count: f.times })}</span></li>)}</ol></section>}
    {!empty && <ShareCard data={data} />}
  </>;
}

function Chart({ data }: { data: Recap }) {
  if (data.period === "year") {
    const most = Math.max(1, ...data.series.map(s => s.closed));
    return <section className="ds-card recap-chart" aria-labelledby="h-chart"><h2 id="h-chart">{t("Rings closed each month")}</h2>
      <ol className="recap-bars">{data.series.map(s => <li key={s.label} title={`${monthName(s.label)}: ${t("Rings closed: {n}", { n: s.closed })}`}>
        <span className="recap-bar" style={{ height: `${Math.max(s.closed ? 4 : 0, Math.round(100 * s.closed / most))}%` }} />
        {s.closed > 0 && <span className="recap-bar-value">{number(s.closed)}</span>}
        <span className="recap-bar-label">{date(s.label + "-15T12:00:00Z", { month: "narrow" })}</span>
        <span className="sr-only">{monthName(s.label)}: {t("Rings closed: {n}", { n: s.closed })}</span></li>)}</ol>
    </section>;
  }
  const pad = (new Date(data.start + "T12:00:00Z").getUTCDay() + 6) % 7;
  return <section className="ds-card recap-chart" aria-labelledby="h-chart"><h2 id="h-chart">{t("Each day's rings")}</h2>
    <div className="recap-month" role="list">
      {Array.from({ length: pad }, (_, i) => <span key={`p${i}`} aria-hidden="true" />)}
      {data.series.map(s => <span key={s.label} role="listitem" className="recap-day" data-closed={s.closed}>
        <span className="recap-day-num" aria-hidden="true">{Number(s.label.slice(8))}</span>
        <span className="recap-day-dots" aria-hidden="true">{RINGS.map(r => <i key={r.id} style={{ background: s.rings?.[r.id] ? r.colour : undefined }} />)}</span>
        <span className="sr-only">{date(s.label + "T12:00:00Z", { day: "numeric", month: "long" })}: {t("{n} of 3 rings closed", { n: s.closed })}</span>
      </span>)}
    </div>
    <ul className="recap-ring-key inline">{RINGS.map(r => <li key={r.id} style={{ ["--ring" as string]: r.colour }}><span aria-hidden="true" />{t(r.name)}</li>)}</ul>
  </section>;
}

function ShareCard({ data }: { data: Recap }) {
  const [parts, setParts] = useState<Record<Part, boolean>>(() => Object.fromEntries(PARTS.map(([id, , on]) => [id, on])) as Record<Part, boolean>);
  const [url, setUrl] = useState(""), [note, setNote] = useState(""), canvas = useRef<HTMLCanvasElement | null>(null);
  useEffect(() => {
    const c = canvas.current; if (!c) return;
    if (!draw(c, data, parts)) return;
    let gone = false, made = "";
    c.toBlob(b => { if (b && !gone) { made = URL.createObjectURL(b); setUrl(made); } }, "image/png");
    return () => { gone = true; if (made) URL.revokeObjectURL(made); };
  }, [data, parts]);
  const file = `trackcal-${data.period === "year" ? data.start.slice(0, 4) : data.start.slice(0, 7)}.png`;
  const share = async () => {
    setNote("");
    const blob = await new Promise<Blob | null>(res => canvas.current?.toBlob(res, "image/png"));
    if (!blob) return;
    const picture = new File([blob], file, { type: "image/png" });
    if (navigator.canShare?.({ files: [picture] })) {
      try { await navigator.share({ files: [picture], title: t("My {period} on TrackCal", { period: label(data) }) }); } catch { /* closed the share sheet */ }
    } else setNote(t("Sharing isn't available in this browser. Download the picture instead."));
  };
  return <section className="ds-card recap-share" aria-labelledby="h-share">
    <h2 id="h-share"><Share2 size={18} aria-hidden="true" /> {t("Share your recap")}</h2>
    <p className="ds-sub">{t("The picture is made on your phone and holds only what you tick. Nothing is posted for you.")}</p>
    <fieldset className="recap-parts"><legend className="sr-only">{t("What to show")}</legend>
      {PARTS.filter(([id]) => id !== "mood" || data.mood_average !== null).filter(([id]) => id !== "foods" || data.top_foods.length).map(([id, name]) =>
        <label key={id} className="ds-chip recap-part"><input type="checkbox" checked={parts[id]} onChange={e => setParts(p => ({ ...p, [id]: e.target.checked }))} />{t(name)}{id === "mood" && <Lock size={12} aria-hidden="true" />}</label>)}
    </fieldset>
    <div className="recap-share-body">
      <canvas ref={canvas} width={1080} height={1350} className="recap-canvas" role="img" aria-label={t("Preview of the picture to share")} />
      <div className="recap-share-actions">
        <button type="button" className="ds-btn ds-btn-primary" onClick={() => void share()}><Share2 size={18} aria-hidden="true" />{t("Share")}</button>
        {url && <a className="ds-btn ds-btn-quiet" href={url} download={file}><Download size={18} aria-hidden="true" />{t("Download")}</a>}
        {note && <p role="status" className="ds-sub">{note}</p>}
      </div>
    </div>
  </section>;
}

/** The picture: a colourful card with the rings and the ticked numbers. Right to left for Arabic and Urdu. */
function draw(c: HTMLCanvasElement, data: Recap, parts: Record<Part, boolean>): boolean {
  const g = c.getContext("2d"); if (!g) return false;
  const W = c.width, H = c.height, rtl = localeOf(locale()).dir === "rtl", x0 = rtl ? W - 90 : 90;
  const bg = g.createLinearGradient(0, 0, W, H); bg.addColorStop(0, "#0f766e"); bg.addColorStop(.55, "#4338ca"); bg.addColorStop(1, "#be185d");
  g.fillStyle = bg; g.fillRect(0, 0, W, H);
  g.globalAlpha = .14; g.fillStyle = "#fff"; g.beginPath(); g.arc(W * .85, H * .1, 260, 0, Math.PI * 2); g.fill(); g.beginPath(); g.arc(W * .1, H * .95, 200, 0, Math.PI * 2); g.fill(); g.globalAlpha = 1;
  g.direction = rtl ? "rtl" : "ltr"; g.textAlign = "start"; g.fillStyle = "#fff";
  const font = (size: number, weight = 700) => { g.font = `${weight} ${size}px system-ui, "Noto Sans", "Segoe UI", sans-serif`; };
  font(40, 800); g.fillText("trackcal.", x0, 110);
  font(84, 850); g.fillText(label(data), x0, 230);
  font(36, 600); g.globalAlpha = .85; g.fillText(data.period === "year" ? t("YOUR YEAR") : t("YOUR MONTH"), x0, 290); g.globalAlpha = 1;
  const lines: [string, string][] = [];
  if (parts.rings) {
    const days = Math.max(1, data.days_in_period), cx = rtl ? 250 : W - 250, cy = 470;
    RINGS.forEach((r, i) => {
      const radius = 150 - i * 44, pct = Math.min(1, data.closed[r.id] / days);
      g.lineWidth = 36; g.lineCap = "round"; g.strokeStyle = "rgba(255,255,255,.18)"; g.beginPath(); g.arc(cx, cy, radius, 0, Math.PI * 2); g.stroke();
      if (pct > 0) { const grad = g.createLinearGradient(cx - radius, cy - radius, cx + radius, cy + radius); grad.addColorStop(0, r.colour); grad.addColorStop(1, r.end);
        g.strokeStyle = grad; g.beginPath(); g.arc(cx, cy, radius, -Math.PI / 2, -Math.PI / 2 + pct * Math.PI * 2); g.stroke(); }
    });
    lines.push([number(data.closed.eat + data.closed.move + data.closed.mind), t("rings closed")], [number(data.perfect_days), t("days with all three rings closed")], [number(data.longest_streak), t("days in a row, your longest run")]);
  }
  if (parts.move) lines.push([number(data.move_minutes), data.km ? t("active minutes, and {km} km by GPS", { km: number(data.km) }) : t("active minutes")]);
  if (parts.food) lines.push([number(data.meals), t("meals and snacks logged")]);
  if (parts.mind) lines.push([number(data.mind_minutes), t("calm minutes")]);
  if (parts.mood && data.mood_average !== null) lines.push([number(data.mood_average, { maximumFractionDigits: 1 }), t("average mood, out of 5")]);
  let y = parts.rings ? 720 : 400;
  for (const [value, text] of lines.slice(0, 7)) {
    font(72, 850); g.fillText(value, x0, y);
    const w = g.measureText(value).width; font(34, 600); g.globalAlpha = .9; g.fillText(text, rtl ? x0 - w - 24 : x0 + w + 24, y - 6, W - 180 - w); g.globalAlpha = 1;
    y += 92;
  }
  if (parts.foods && data.top_foods.length && y < H - 200) {
    font(32, 600); g.globalAlpha = .85; g.fillText(t("Most logged: {foods}", { foods: data.top_foods.slice(0, 3).map(f => f.name).join(", ") }), x0, y + 10, W - 180); g.globalAlpha = 1;
  }
  font(28, 600); g.globalAlpha = .75; g.fillText(t("Made with TrackCal"), x0, H - 70); g.globalAlpha = 1;
  return true;
}
