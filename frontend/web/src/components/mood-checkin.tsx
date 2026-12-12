// The 10-second mood check-in (Phase 22): one tap on a face saves today's mood; feelings and a note are optional and can be
// added after. Used on the Calm mind page and the Today card. A note with words about self-harm brings up the helplines.
import { t } from "@/lib/i18n";
import { useState } from "react";
import { FEELINGS, FEELING_TEXT, FIND_A_HELPLINE, HELPLINES, MOODS, mindApi, type Checkin, type Feeling } from "@/lib/mind";
import { Check, LifeBuoy, Phone } from "lucide-react";

export function MoodFace({ mood, size = 44 }: { mood: number; size?: number }) {
  const m = MOODS[mood - 1], curve = (mood - 3) * 4;
  return <svg viewBox="0 0 40 40" width={size} height={size} aria-hidden="true" className="mind-face">
    <circle cx="20" cy="20" r="18" fill={m.colour} />
    <circle cx="14" cy="16" r="2.2" fill="#1f2937" /><circle cx="26" cy="16" r="2.2" fill="#1f2937" />
    <path d={`M12 ${25 - curve / 2} Q20 ${25 + curve} 28 ${25 - curve / 2}`} stroke="#1f2937" strokeWidth="2.6" fill="none" strokeLinecap="round" />
  </svg>;
}

export function Helplines({ title }: { title?: string }) {
  return <section className="mind-help" aria-labelledby="h-help">
    <h3 id="h-help"><LifeBuoy size={18} aria-hidden="true" /> {title ?? t("Talk to someone now")}</h3>
    <p>{t("Free and confidential, any time. If you are in danger, call your local emergency number (112 in India and Europe, 911 in the US).")}</p>
    <ul>{HELPLINES.map(h => <li key={h.tel}><span>{t(h.where)}</span><a href={`tel:${h.tel}`}><Phone size={15} aria-hidden="true" /> {h.name} · <strong dir="ltr">{h.number}</strong></a></li>)}</ul>
    <p className="mind-help-more">{t("Somewhere else?")} <a href={FIND_A_HELPLINE} target="_blank" rel="noreferrer">findahelpline.com</a></p>
  </section>;
}

export function MoodCheckin({ initial, compact = false, onSaved }: { initial: Checkin | null; compact?: boolean; onSaved?: (c: Checkin) => void }) {
  const [mood, setMood] = useState<number | null>(initial?.mood ?? null), [feelings, setFeelings] = useState<Feeling[]>(initial?.feelings ?? []);
  const [note, setNote] = useState(initial?.note ?? ""), [more, setMore] = useState(false), [status, setStatus] = useState(initial ? t("Checked in today.") : "");
  const [problem, setProblem] = useState(""), [support, setSupport] = useState(false), [busy, setBusy] = useState(false);
  async function save(next: number, f = feelings, n = note) {
    setBusy(true); setProblem("");
    try {
      const r = await mindApi<{ checkin: Checkin; support: boolean }>("checkins", "POST", { mood: next, feelings: f, note: n.trim() || null });
      setStatus(t("Saved for today.")); setSupport(r.support); onSaved?.(r.checkin);
    } catch (e) { setProblem(e instanceof Error ? e.message : t("Could not save. Please try again.")); }
    finally { setBusy(false); }
  }
  const pick = (value: number) => { setMood(value); void save(value); };
  const toggle = (f: Feeling) => setFeelings(cur => cur.includes(f) ? cur.filter(x => x !== f) : cur.length >= 3 ? cur : [...cur, f]);
  return <div className={`mind-checkin${compact ? " is-compact" : ""}`}>
    <div className="mind-faces" role="radiogroup" aria-label={t("How are you feeling?")}>
      {MOODS.map(m => <button key={m.value} type="button" role="radio" aria-checked={mood === m.value} className="mind-face-btn" disabled={busy} onClick={() => pick(m.value)}>
        <MoodFace mood={m.value} size={compact ? 38 : 48} /><span>{t(m.label)}</span></button>)}
    </div>
    {status && <p className="mind-saved" role="status"><Check size={16} aria-hidden="true" /> {status}</p>}
    {problem && <p role="alert" className="camera-alert">{problem}</p>}
    {mood !== null && !compact && (more ? <form className="mind-more" onSubmit={e => { e.preventDefault(); void save(mood); }}>
      <fieldset><legend>{t("Any of these? Pick up to 3.")}</legend>
        <div className="mind-chips">{FEELINGS.map(f => <button key={f} type="button" className="ds-chip" aria-pressed={feelings.includes(f)} disabled={!feelings.includes(f) && feelings.length >= 3} onClick={() => toggle(f)}>{t(FEELING_TEXT[f])}</button>)}</div></fieldset>
      <label className="mind-note">{t("A note for yourself (only you can read it)")}<textarea value={note} maxLength={300} rows={2} onChange={e => setNote(e.target.value)} /></label>
      <button type="submit" className="ds-btn ds-btn-primary" disabled={busy}>{busy ? t("Saving…") : t("Save")}</button>
    </form> : <button type="button" className="ds-btn ds-btn-quiet mind-add" onClick={() => setMore(true)}>{t("Add feelings or a note")}</button>)}
    {support && <Helplines title={t("You don’t have to carry this alone")} />}
  </div>;
}
