// Rest between sets (Phase 9, as Hevy and Strong do it): pick 30 s to 2 min, add 15 s while resting, skip any time, and a
// soft chime and buzz when it's time for the next set (sound can be switched off, and is remembered).
import { t } from "@/lib/i18n";
import { useEffect, useRef, useState } from "react";
import { Timer } from "lucide-react";
import { useLocalState } from "@/lib/use-local-state";

export const REST_CHOICES = [30, 60, 90, 120] as const;
const clock = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

export function RestTimer() {
  const [length, setLength] = useLocalState<number>("trackcal:rest-seconds", 60), [sound, setSound] = useLocalState<boolean>("trackcal:rest-sound", true);
  const [left, setLeft] = useState<number | null>(null), [total, setTotal] = useState(0), audio = useRef<AudioContext | null>(null);
  useEffect(() => {
    if (left === null) return;
    if (left <= 0) {
      if (sound && audio.current) { const ctx = audio.current, o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.value = 660;
        g.gain.setValueAtTime(0.0001, ctx.currentTime); g.gain.exponentialRampToValueAtTime(0.3, ctx.currentTime + .05); g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + .8);
        o.connect(g).connect(ctx.destination); o.start(); o.stop(ctx.currentTime + .9); }
      navigator.vibrate?.([200, 100, 200]); setLeft(null); return;
    }
    const id = setTimeout(() => setLeft(l => l === null ? null : l - 1), 1000); return () => clearTimeout(id);
  }, [left, sound]);
  const start = (s: number) => { setLength(s); setTotal(s); setLeft(s); try { audio.current = audio.current ?? new AudioContext(); void audio.current.resume(); } catch { audio.current = null; } };
  return <div className="rest-timer" role="group" aria-label={t("Rest timer")}>
    <strong><Timer size={18} aria-hidden="true" /> {t("Rest timer")}</strong>
    {left === null ? <div className="rest-choices">{REST_CHOICES.map(s => <button key={s} type="button" aria-pressed={length === s} onClick={() => start(s)}>{clock(s)}</button>)}</div>
      : <>
        <p className="rest-left" role="timer" aria-live="off">{clock(left)}</p>
        <div className="rest-bar" aria-hidden="true"><span style={{ width: `${total ? 100 * left / total : 0}%` }} /></div>
        <div className="account-actions"><button type="button" className="account-secondary" onClick={() => { setLeft(left + 15); setTotal(total + 15); }}>{t("+15 s")}</button>
          <button type="button" className="account-secondary" onClick={() => setLeft(null)}>{t("Skip rest")}</button></div></>}
    <label className="sleep-check"><input type="checkbox" checked={sound} onChange={e => setSound(e.target.checked)} /> {t("Chime when rest is over")}</label>
  </div>;
}
