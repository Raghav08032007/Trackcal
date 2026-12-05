// Family, people (Phase 17): who is in the family, the invite link for adults, child profiles (open here, or a code for
// the child's own phone), what each adult shows the others, and leaving. A child sees the people and nothing to manage.
import { number, t } from "@/lib/i18n";
import { useState } from "react";
import { Check, Copy, Crown, KeyRound, LogIn, Share2, ShieldCheck, Trash2, UserPlus, Users } from "lucide-react";
import { SHARE_KEYS, SHARE_LABELS, familyRequest, initials, inviteLink, type InFamily, type Invite, type Member, type Share } from "@/lib/family";

type Props = { data: InFamily; onChange: (next: InFamily) => void; onLeft: () => void };
const THIS_YEAR = new Date().getFullYear();
const errorText = (e: unknown) => e instanceof Error ? e.message : t("That didn't work. Please try again.");

export function FamilyAvatar({ name, index, child }: { name: string; index: number; child?: boolean }) {
  return <span className={`family-avatar family-tone-${index % 5}${child ? " family-avatar-child" : ""}`} aria-hidden="true">{initials(name)}</span>;
}

function roleText(m: Member) {
  if (m.child) return m.age ? t("Child, {age}", { age: m.age }) : t("Child");
  return m.role === "owner" ? t("Runs the family") : t("Adult");
}

function ChildWeekView({ m }: { m: Member }) {
  const w = m.week!;
  const tiles: [string, string][] = [
    [t("Days with meals"), t("{n} of 7", { n: w.days_with_meals })],
    [t("Active minutes"), number(w.active_minutes)],
    [t("Water a day"), w.water_average_ml ? t("{ml} ml", { ml: number(w.water_average_ml) }) : "—"],
    [t("Sleep a night"), w.sleep.average_hours ? t("{h} h", { h: number(w.sleep.average_hours) }) : "—"]];
  return <div className="family-week"><p className="family-week-title">{t("{name}'s last 7 days", { name: m.name })}</p>
    <dl>{tiles.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
    <p className="account-fine">{t("Children never see calorie numbers, and neither do you here: only habits.")}</p></div>;
}

function SharedView({ m }: { m: Member }) {
  const s = m.shared!;
  const rows: string[] = [];
  if (s.diary) rows.push(s.diary.days_logged ? t("Food diary: {n} of 7 days logged, about {kcal} kcal a day", { n: s.diary.days_logged, kcal: number(s.diary.average_kcal ?? 0) }) : t("Food diary: nothing logged this week"));
  if (s.workouts) rows.push(t("{count} workouts, {m} min", { count: s.workouts.count, m: number(s.workouts.minutes) }));
  if (s.weight) rows.push(s.weight.latest_kg ? (s.weight.change_kg ? t("Weight: {kg} kg ({change} kg this week)", { kg: number(s.weight.latest_kg), change: (s.weight.change_kg > 0 ? "+" : "") + number(s.weight.change_kg) })
    : t("Weight: {kg} kg", { kg: number(s.weight.latest_kg) })) : t("Weight: not measured yet"));
  if (s.sleep) rows.push(s.sleep.average_hours ? t("Sleep: {h} h a night over {n} nights", { h: number(s.sleep.average_hours), n: s.sleep.nights }) : t("Sleep: no nights recorded this week"));
  return <div className="family-shared"><p className="family-week-title">{t("What {name} shares with you", { name: m.name })}</p><ul>{rows.map(r => <li key={r}>{r}</li>)}</ul></div>;
}

export function FamilyPeople({ data, onChange, onLeft }: Props) {
  const adult = !data.me.child, owner = data.family.owner;
  const [busy, setBusy] = useState(""), [error, setError] = useState(""), [notice, setNotice] = useState("");
  const [invite, setInvite] = useState<Invite | null>(null), [copied, setCopied] = useState(false);
  const [codes, setCodes] = useState<Record<string, { code: string; expires_at: string }>>({});
  const [confirm, setConfirm] = useState(""), [adding, setAdding] = useState(false);
  const [childName, setChildName] = useState(""), [birthYear, setBirthYear] = useState(String(THIS_YEAR - 8)), [consent, setConsent] = useState(false);
  const [renaming, setRenaming] = useState(""), [newName, setNewName] = useState("");

  async function run<T>(key: string, work: () => Promise<T>, done?: (r: T) => void) {
    if (busy) return; setBusy(key); setError(""); setNotice("");
    try { const r = await work(); done?.(r); } catch (e) { setError(errorText(e)); } finally { setBusy(""); }
  }
  const update = (path: string, body?: unknown, method?: "POST" | "PUT" | "DELETE", after?: () => void) =>
    run(path, () => familyRequest<InFamily>(path, body, method), next => { onChange(next); after?.(); });

  const link = invite ? inviteLink(invite.path) : "";
  const shareInvite = async () => {
    const text = t("Join our family on TrackCal: {link}", { link });
    try { if (navigator.share) { await navigator.share({ text }); return; } } catch { return; }
    window.open("https://wa.me/?text=" + encodeURIComponent(text), "_blank", "noopener,noreferrer");
  };
  const copy = async () => { try { await navigator.clipboard.writeText(link); setCopied(true); setTimeout(() => setCopied(false), 2000); } catch { setCopied(false); } };
  // A switch moves at once; it goes back only if the server says no.
  const setShare = async (m: Member, key: keyof Share, value: boolean) => {
    const share = { ...(m.i_share ?? { diary: false, workouts: false, weight: false, sleep: false }), [key]: value };
    onChange({ ...data, members: data.members.map(x => x.id === m.id ? { ...x, i_share: share } : x) }); setError("");
    try { onChange(await familyRequest<InFamily>(`shares/${m.id}`, share, "PUT")); } catch (e) { setError(errorText(e)); onChange(data); }
  };
  const openChild = (m: Member) => run("open:" + m.id, () => familyRequest(`children/${m.id}/open`, {}), () => window.location.assign("/"));
  const childCode = (m: Member) => run("code:" + m.id, () => familyRequest<{ code: string; expires_at: string }>(`children/${m.id}/code`, {}), r => setCodes({ ...codes, [m.id]: r }));
  const addChild = () => update("children", { name: childName.trim(), birth_year: Number(birthYear), consent }, "POST", () => {
    setNotice(t("{name}'s profile is ready. Open it here, or give them a code for their own phone.", { name: childName.trim() })); setAdding(false); setChildName(""); setConsent(false); });

  return <div className="family-people">
    {error && <p className="account-error" role="alert">{error}</p>}
    {notice && <p className="family-notice" role="status"><Check size={16} aria-hidden="true" />{notice}</p>}

    <ul className="family-members">{data.members.map((m, i) => <li key={m.id} className={`account-card family-member${m.child ? " family-member-child" : ""}`} style={{ animationDelay: `${i * 50}ms` }}>
      <div className="family-member-head">
        <FamilyAvatar name={m.name} index={i} child={m.child} />
        <div><h3>{m.name}{m.you && <span className="family-you">{t("You")}</span>}</h3>
          <p>{m.role === "owner" && <Crown size={14} aria-hidden="true" />}{roleText(m)}</p></div>
      </div>

      {m.child && m.week && <ChildWeekView m={m} />}
      {m.child && m.manage && <>
        {codes[m.id] && <div className="family-code" role="status"><p>{t("On {name}'s phone, open TrackCal, choose “Sign in with a code from my parent” and type:", { name: m.name })}</p>
          <strong aria-label={t("Code {code}", { code: codes[m.id].code.split("").join(" ") })}>{codes[m.id].code.slice(0, 3)} {codes[m.id].code.slice(3)}</strong>
          <p className="account-fine">{t("It works once, for 10 minutes. They also type their name: {name}.", { name: m.name })}</p></div>}
        {renaming === m.id && <form className="family-inline-form" onSubmit={e => { e.preventDefault(); void update(`children/${m.id}`, { name: newName.trim() }, "PUT", () => setRenaming("")); }}>
          <label>{t("Name")}<input value={newName} maxLength={40} onChange={e => setNewName(e.target.value)} required /></label>
          <button className="account-primary" disabled={!!busy}>{t("Save")}</button></form>}
        {confirm === m.id && <div className="family-confirm" role="alert"><p>{t("Remove {name}'s profile? Their diary, workouts and progress are deleted after 30 days. This can't be undone after that.", { name: m.name })}</p>
          <div className="account-actions"><button className="account-danger" disabled={!!busy} onClick={() => void update(`members/${m.id}`, undefined, "DELETE", () => setConfirm(""))}>{t("Yes, remove")}</button>
            <button className="account-secondary" onClick={() => setConfirm("")}>{t("Keep")}</button></div></div>}
        <div className="account-actions family-actions">
          <button className="account-primary" disabled={!!busy} onClick={() => void openChild(m)}><LogIn size={16} aria-hidden="true" />{t("Open {name}'s profile here", { name: m.name })}</button>
          <button className="account-secondary" disabled={!!busy} onClick={() => void childCode(m)}><KeyRound size={16} aria-hidden="true" />{t("Code for their phone")}</button>
          <button className="account-secondary" onClick={() => { setRenaming(renaming === m.id ? "" : m.id); setNewName(m.name); }}>{t("Rename")}</button>
          <button className="account-secondary family-quiet-danger" aria-label={t("Remove {name}", { name: m.name })} onClick={() => setConfirm(confirm === m.id ? "" : m.id)}><Trash2 size={16} aria-hidden="true" /></button>
        </div></>}

      {!m.child && !m.you && adult && <>
        {m.shared && <SharedView m={m} />}
        <fieldset className="family-share"><legend>{t("What you share with {name}", { name: m.name })}</legend>
          {SHARE_KEYS.map(key => <label key={key} className="family-toggle"><input type="checkbox" checked={!!m.i_share?.[key]} onChange={e => void setShare(m, key, e.target.checked)} />
            <span>{t(SHARE_LABELS[key])}</span></label>)}
          <p className="account-fine">{t("Nothing is shared until you switch it on. {name} sees a weekly summary, never single meals.", { name: m.name })}</p>
        </fieldset>
        {owner && (confirm === m.id ? <div className="family-confirm" role="alert"><p>{t("Take {name} out of the family? They keep their own account; their Premium from the family plan ends.", { name: m.name })}</p>
          <div className="account-actions"><button className="account-danger" disabled={!!busy} onClick={() => void update(`members/${m.id}`, undefined, "DELETE", () => setConfirm(""))}>{t("Yes, take them out")}</button>
            <button className="account-secondary" onClick={() => setConfirm("")}>{t("Keep")}</button></div></div>
          : <button className="family-text-button" onClick={() => setConfirm(m.id)}>{t("Take {name} out of the family", { name: m.name })}</button>)}
      </>}
    </li>)}</ul>

    {adult && <section className="account-card family-grow">
      <h2><Users size={20} aria-hidden="true" />{t("{size} of {max} places used", { size: data.family.size, max: data.family.max })}</h2>
      <div className="family-places" aria-hidden="true">{Array.from({ length: data.family.max }, (_, i) => <span key={i} className={i < data.family.size ? "taken" : ""} />)}</div>
      {data.can_invite ? <>
        {invite ? <div className="family-invite">
          <label>{t("Invite link for an adult")}<input readOnly value={link} onFocus={e => e.currentTarget.select()} /></label>
          <div className="account-actions"><button className="account-primary" onClick={() => void shareInvite()}><Share2 size={16} aria-hidden="true" />{t("Send on WhatsApp or a message")}</button>
            <button className="account-secondary" onClick={() => void copy()}>{copied ? <Check size={16} aria-hidden="true" /> : <Copy size={16} aria-hidden="true" />}{copied ? t("Copied") : t("Copy link")}</button></div>
          <p className="account-fine">{t("Works once, for 7 days. The person signs in or creates their own account, then joins.")}</p></div>
          : <button className="account-primary" disabled={!!busy} onClick={() => void run("invite", () => familyRequest<Invite>("invites", {}), setInvite)}><UserPlus size={16} aria-hidden="true" />{t("Invite an adult")}</button>}
        {!adding ? <button className="account-secondary" onClick={() => setAdding(true)}><UserPlus size={16} aria-hidden="true" />{t("Add a child")}</button>
          : <form className="family-child-form" onSubmit={e => { e.preventDefault(); void addChild(); }}>
            <h3>{t("Add a child")}</h3>
            <label>{t("Their first name")}<input value={childName} maxLength={40} autoComplete="off" onChange={e => setChildName(e.target.value)} required /></label>
            <label>{t("Year they were born")}<select value={birthYear} onChange={e => setBirthYear(e.target.value)}>
              {Array.from({ length: 15 }, (_, i) => THIS_YEAR - 3 - i).map(y => <option key={y} value={y}>{y}</option>)}</select></label>
            <ul className="family-child-promises"><li><ShieldCheck size={16} aria-hidden="true" />{t("No email or password: you open it, or give a one-time code.")}</li>
              <li><ShieldCheck size={16} aria-hidden="true" />{t("Calorie numbers are hidden. The feed, communities, events, challenges and experts are closed.")}</li>
              <li><ShieldCheck size={16} aria-hidden="true" />{t("No ads and no payments. You can remove the profile at any time.")}</li></ul>
            <label className="family-toggle family-consent"><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} required />
              <span>{t("I'm their parent or guardian, and I agree to TrackCal keeping this profile for them.")}</span></label>
            <div className="account-actions"><button className="account-primary" disabled={!!busy || !consent || !childName.trim()}>{t("Make the profile")}</button>
              <button type="button" className="account-secondary" onClick={() => setAdding(false)}>{t("Cancel")}</button></div>
          </form>}
      </> : <p className="push-note">{t("Your family is full (5 people).")}</p>}
    </section>}

    {adult && (confirm === "leave" ? <div className="account-card family-confirm" role="alert">
      <p>{owner && data.members.some(m => !m.child && !m.you) ? t("The family passes to the adult who joined first. Your own account and history stay as they are.")
        : data.members.some(m => !m.child && !m.you) ? t("You keep your own account and history. Premium from the family plan ends for you.")
        : t("You're the only adult, so the family ends and the child profiles in it are closed.")}</p>
      <div className="account-actions"><button className="account-danger" disabled={!!busy} onClick={() => void run("leave", () => familyRequest("leave", {}), onLeft)}>{t("Leave the family")}</button>
        <button className="account-secondary" onClick={() => setConfirm("")}>{t("Stay")}</button></div></div>
      : <button className="family-text-button family-leave" onClick={() => setConfirm("leave")}>{t("Leave the family")}</button>)}
  </div>;
}
