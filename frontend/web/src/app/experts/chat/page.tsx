// Messages between an expert and a member who booked them or shares progress with them. New messages are fetched every
// few seconds while the page is open and visible; nothing is fetched in the background.
import { t, msg } from "@/lib/i18n";
import { useEffect, useRef, useState } from "react";
import { ArrowLeft, SendHorizontal, ShieldAlert } from "lucide-react";
import Link, { useSearch } from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { ExpertAvatar } from "@/components/expert-bits";
import { dayText, expertsRequest, timeText, type Message } from "@/lib/experts";

export const metadata = { title: msg("TrackCal — Messages") };
const POLL_MS = 8000;

export default function Page() {
  const { ready, user } = useAccount();
  const query = new URLSearchParams(useSearch());
  const coach = query.get("coach") || "", client = query.get("client") || "";
  const path = `threads/${encodeURIComponent(coach)}/${encodeURIComponent(client)}`;
  const [thread, setThread] = useState<{ messages: Message[]; name: string; role: "expert" | "member" } | null>(null);
  const [text, setText] = useState(""), [busy, setBusy] = useState(false), [error, setError] = useState("");
  const end = useRef<HTMLDivElement>(null), count = useRef(0);
  useEffect(() => {
    if (!user || !coach || !client) return;
    let stop = false;
    const load = () => { if (document.visibilityState === "visible") expertsRequest<typeof thread>(path).then(v => { if (!stop && v) setThread(v); }).catch(e => { if (!stop) setError(e instanceof Error ? e.message : t("Unavailable.")); }); };
    load();
    const timer = window.setInterval(load, POLL_MS);
    document.addEventListener("visibilitychange", load);
    return () => { stop = true; window.clearInterval(timer); document.removeEventListener("visibilitychange", load); };
  }, [user, path]);   // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {   // keep the newest message in view when one arrives
    const n = thread?.messages.length ?? 0;
    if (n !== count.current) { count.current = n; end.current?.scrollIntoView?.({ block: "end", behavior: window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); }
  }, [thread]);

  async function send(ev: React.FormEvent) {
    ev.preventDefault();
    const body = text.trim();
    if (!body || busy) return;
    setBusy(true); setError("");
    try {
      const r = await expertsRequest<{ message: Message }>(path, { body });
      setThread(v => v ? { ...v, messages: [...v.messages, r.message] } : v); setText("");
    } catch (e) { setError(e instanceof Error ? e.message : t("Not sent. Please try again.")); } finally { setBusy(false); }
  }

  if (ready && !user) return <main className="account-page experts-page"><section className="account-card"><p>{t("Sign in to see your messages.")}</p><Link className="account-primary" href="/login">{t("Sign in")}</Link></section></main>;
  let lastDay = "";
  return <main className="account-page experts-page chat-page">
    <Link className="experts-back" href="/experts/sessions"><ArrowLeft size={16} aria-hidden="true" />{t("My sessions")}</Link>
    <section className="account-card chat-card">
      <header className="chat-head">
        {thread && <ExpertAvatar name={thread.name} kind="coach" size="sm" />}
        <div><h1>{thread?.name ?? t("Messages")}</h1>{thread && <p>{thread.role === "expert" ? t("Your expert") : t("Your client")}</p>}</div>
      </header>
      <p className="chat-safety"><ShieldAlert size={16} aria-hidden="true" />{t("Keep it to food, training and habits. Never share passwords or card numbers. In an emergency, call your local emergency number.")}</p>
      <div className="chat-log" role="log" aria-live="polite" aria-label={t("Messages")}>
        {!thread && !error && <p className="push-note">{t("Loading…")}</p>}
        {thread && thread.messages.length === 0 && <p className="chat-empty">{t("No messages yet. Say hello, and what you'd like help with.")}</p>}
        {thread?.messages.map(m => {
          const day = dayText(m.at), divider = day !== lastDay; lastDay = day;
          return <div key={m.id} className="chat-row-wrap">{divider && <p className="chat-day">{day}</p>}
            <div className={`chat-bubble ${m.mine ? "mine" : "theirs"}`}><p>{m.body}</p><small>{timeText(m.at)}{m.mine && m.read ? " · " + t("Seen") : ""}</small></div></div>;
        })}
        <div ref={end} />
      </div>
      {error && <p role="alert" className="account-error">{error}</p>}
      <form className="chat-compose" onSubmit={ev => void send(ev)}>
        <label className="sr-only" htmlFor="chat-text">{t("Message")}</label>
        <textarea id="chat-text" rows={2} maxLength={2000} value={text} placeholder={t("Write a message")} disabled={!thread}
          onChange={ev => setText(ev.target.value)} onKeyDown={ev => { if (ev.key === "Enter" && !ev.shiftKey) { ev.preventDefault(); void send(ev); } }} />
        <button className="account-primary" disabled={busy || !text.trim() || !thread} aria-label={t("Send")}><SendHorizontal size={20} aria-hidden="true" /></button>
      </form>
    </section>
  </main>;
}
