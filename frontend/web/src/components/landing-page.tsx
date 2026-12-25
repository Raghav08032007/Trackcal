// What a signed-out visitor sees first at "/": what TrackCal is, in their language, with two ways in: an account, or trying the app
// as a guest (home-gate.tsx remembers that choice). Loaded only for visitors, with its own stylesheet (app/landing.css), so the
// app's first-screen download is unchanged. Example numbers in the preview are labelled as an example; nothing here claims users,
// ratings or reviews TrackCal doesn't have.
import "@/app/landing.css";
import { useEffect, useSyncExternalStore } from "react";
import { loadScreenTexts, locale, subscribe, t, textsVersion, type LocaleCode } from "@/lib/i18n";
import { LOCALES } from "@/lib/i18n/locales";
import Link from "@/lib/navigation";
import { ArrowRight, Camera, Check, Flame, Gauge, HeartHandshake, Leaf, Moon, ShieldCheck, Sparkles } from "lucide-react";

type Props = { onTry: () => void };

// This page's texts in each language (lib/i18n/screens/landing, built by scripts/i18n/screens/landing.py): only visitors download them.
const TEXTS = import.meta.glob<{ default: Record<string, string> }>("../lib/i18n/screens/landing/*.json");
export const loadLandingTexts = (code?: LocaleCode) => loadScreenTexts(TEXTS, code);

const FEATURES = [
  { who: "pip", tone: "food", title: "Food that looks like your plate", text: "Snap a photo, scan a barcode or just describe it. Dosa, ramen, feijoada or a home-cooked thali, with estimates you can check and correct." },
  { who: "rio", tone: "move", title: "A coach that counts with you", text: "Point your camera and TrackCal counts your reps and checks your form, with a 3D coach to follow. Counting happens on your device." },
  { who: "luna", tone: "sleep", title: "Sleep and recovery", text: "Note how you slept and how you feel, and get gentle advice on when to push and when to rest." },
  { who: "sage", tone: "calm", title: "Habits that stick", text: "Small daily steps and reminders at your pace. No perfect days required." },
  { who: "nova", tone: "play", title: "Rewards that keep you going", text: "Make a 3D character from one photo of you, earn XP as you show up and unlock new outfits and companions." },
  { who: "milo", tone: "people", title: "Never on your own", text: "Join clubs, events and friendly challenges with people like you." },
] as const;

const STEPS = [
  { title: "Tell us your goal", text: "A one-minute setup gives you daily targets that fit your body and your routine." },
  { title: "Log in seconds", text: "Photo, barcode or a few words. Fix anything with a tap." },
  { title: "See your week", text: "Clear progress, honest estimates and a nudge when it helps." },
] as const;

function Actions({ onTry, where }: Props & { where: string }) {
  return <div className="lp-actions">
    <Link href="/signup" className="lp-primary" data-where={where}>{t("Start free")}<ArrowRight aria-hidden="true" size={20} /></Link>
    <button type="button" className="lp-secondary" onClick={onTry}>{t("Try it first, no account")}</button>
  </div>;
}

function Preview() {
  const eaten = 1240, goal = 1900, ring = 2 * Math.PI * 52;
  return <div className="lp-preview" role="img" aria-label={t("An example day in TrackCal: meals, a workout and sleep")}>
    <div className="lp-phone">
      <div className="lp-phone-top"><span>{t("Today")}</span><small>{t("Example day")}</small></div>
      <div className="lp-ring-row">
        <svg viewBox="0 0 120 120" className="lp-ring" aria-hidden="true">
          <circle cx="60" cy="60" r="52" className="lp-ring-track" />
          <circle cx="60" cy="60" r="52" className="lp-ring-fill" strokeDasharray={ring} strokeDashoffset={ring * (1 - eaten / goal)} />
        </svg>
        <div><b>{eaten.toLocaleString()}</b><span>{t("of {goal} kcal", { goal: goal.toLocaleString() })}</span></div>
      </div>
      <ul className="lp-meals">
        <li><i className="lp-dot food" />{t("Poha with peanuts")}<em>250</em></li>
        <li><i className="lp-dot people" />{t("Chicken rice bowl")}<em>610</em></li>
        <li><i className="lp-dot play" />{t("Mango lassi")}<em>230</em></li>
      </ul>
      <div className="lp-move"><Camera aria-hidden="true" size={18} />{t("Squats: 3 × 12 counted")}<Check aria-hidden="true" size={18} /></div>
    </div>
    <div className="lp-chip lp-chip-a"><Flame aria-hidden="true" size={18} />{t("7-day streak")}</div>
    <div className="lp-chip lp-chip-b"><Moon aria-hidden="true" size={18} />{t("Slept 7 h 40 min")}</div>
    <img className="lp-hero-pip" src="/characters/pip-256.webp" srcSet="/characters/pip-256.webp 1x, /characters/pip-v2.webp 2x" width={208} height={256} alt="" />
  </div>;
}

export function LandingPage({ onTry }: Props) {
  useSyncExternalStore(subscribe, textsVersion, textsVersion);   // redraw when this page's texts arrive
  const code = locale();
  useEffect(() => { loadLandingTexts(code).catch(() => { /* offline: English until the file arrives */ }); }, [code]);   // after a language switch
  const languages = LOCALES.map(l => l.native);
  return <main className="lp">
    <header className="lp-bar">
      <Link href="/" className="lp-brand"><span className="lp-brand-mark"><Leaf aria-hidden="true" size={22} /></span><span>trackcal<span className="lp-brand-dot">.</span></span></Link>
      <nav className="lp-bar-links" aria-label={t("Account")}>
        <Link href="/login" className="lp-signin">{t("Sign in")}</Link>
        <Link href="/signup" className="lp-primary lp-small">{t("Start free")}</Link>
      </nav>
    </header>

    <section className="lp-hero" aria-labelledby="lp-title">
      <div className="lp-hero-copy">
        <p className="lp-eyebrow"><Sparkles aria-hidden="true" size={16} />{t("Food · Movement · Sleep · Habits")}</p>
        <h1 id="lp-title">{t("Feel better,")} <span>{t("one small win at a time.")}</span></h1>
        <p className="lp-lede">{t("Log Indian and international meals in a tap, train with a coach that counts your reps through the camera, and build habits that last, in your own language.")}</p>
        <Actions onTry={onTry} where="hero" />
        <ul className="lp-assure">
          <li><Check aria-hidden="true" size={16} />{t("Free to start")}</li>
          <li><Check aria-hidden="true" size={16} />{t("No card needed")}</li>
          <li><Check aria-hidden="true" size={16} />{t("{count} languages", { count: languages.length })}</li>
        </ul>
      </div>
      <Preview />
    </section>

    <section className="lp-langs" aria-label={t("Languages TrackCal speaks")}>
      <p>{t("Speaks your language")}</p>
      <div className="lp-marquee"><div className="lp-marquee-track">
        <ul>{languages.map(name => <li key={name}>{name}</li>)}</ul>
        <ul aria-hidden="true">{languages.map(name => <li key={name}>{name}</li>)}</ul>
      </div></div>
    </section>

    <section className="lp-section" aria-labelledby="lp-features">
      <p className="lp-kicker">{t("Everything in one friendly place")}</p>
      <h2 id="lp-features">{t("Six companions, one simple app")}</h2>
      <ul className="lp-features">
        {FEATURES.map(f => <li key={f.who} className={`lp-feature tone-${f.tone}`}>
          <img src={`/characters/${f.who}-256.webp`} width={104} height={128} alt="" loading="lazy" decoding="async" />
          <h3>{t(f.title)}</h3>
          <p>{t(f.text)}</p>
        </li>)}
      </ul>
    </section>

    <section className="lp-section lp-how" aria-labelledby="lp-how">
      <p className="lp-kicker">{t("How it works")}</p>
      <h2 id="lp-how">{t("Up and running in three steps")}</h2>
      <ol className="lp-steps">
        {STEPS.map((s, i) => <li key={s.title}><span className="lp-step-n" aria-hidden="true">{i + 1}</span><h3>{t(s.title)}</h3><p>{t(s.text)}</p></li>)}
      </ol>
    </section>

    <section className="lp-section" aria-labelledby="lp-trust">
      <h2 id="lp-trust" className="lp-center">{t("Built to be trusted")}</h2>
      <ul className="lp-trust">
        <li><ShieldCheck aria-hidden="true" size={26} /><h3>{t("Your data, your choice")}</h3><p>{t("Export or delete everything at any time.")}</p></li>
        <li><Gauge aria-hidden="true" size={26} /><h3>{t("Honest estimates")}</h3><p>{t("We publish how close our numbers are.")} <Link href="/how-accurate">{t("See how accurate")}</Link></p></li>
        <li><HeartHandshake aria-hidden="true" size={26} /><h3>{t("Kind, not strict")}</h3><p>{t("Progress at your own pace, never shaming. Estimates to help you, never a medical assessment.")}</p></li>
      </ul>
    </section>

    <section className="lp-final" aria-labelledby="lp-final">
      <img src="/characters/milo-256.webp" width={104} height={128} alt="" loading="lazy" decoding="async" className="lp-final-a" />
      <img src="/characters/nova-256.webp" width={104} height={128} alt="" loading="lazy" decoding="async" className="lp-final-b" />
      <h2 id="lp-final">{t("Your first small win is one tap away.")}</h2>
      <p>{t("Free to start. Set up in a minute.")}</p>
      <Actions onTry={onTry} where="final" />
    </section>
  </main>;
}
