// TrackCal Premium, Premium+ and Premium for life (flag billing). Honest by design: price and renewal in plain words, the
// trial end date before anyone pays, cancelling and refunds as easy as subscribing, no ads on any plan, and the core habit
// tools always free.
import { t, msg } from "@/lib/i18n";
import { useEffect, useRef, useState } from "react";
import Link from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { billingRequest, CURRENCIES, dateText, GST_STATES, GSTIN_PATTERN, guessCurrency, money, paymentCheck, planName, priceLabel, subscribe,
  type BillingDetails, type BillingStatus, type Currency, type Payment, type PlanKey, type Plans } from "@/lib/billing";

export const metadata = { title:msg("TrackCal Premium") };
const CURRENCY_KEY = "trackcal:currency";
const SUBSCRIPTIONS: PlanKey[] = ["premium_monthly", "premium_annual", "plus_monthly", "plus_annual"];
const SYMBOLS: Record<Currency, string> = { INR: "₹ INR", USD: "$ USD", EUR: "€ EUR", GBP: "£ GBP" };

function savedCurrency(): Currency {
  try { const saved = localStorage.getItem(CURRENCY_KEY); if (saved && (CURRENCIES as string[]).includes(saved)) return saved as Currency; } catch { /* storage off */ }
  return guessCurrency();
}
const failed = (e: unknown, fallback: string) => e instanceof Error ? e.message : fallback;

export default function Page() {
  const { ready, user } = useAccount();
  const [plans, setPlans] = useState<Plans | null>(null), [status, setStatus] = useState<BillingStatus | null>(null), [payments, setPayments] = useState<Payment[]>([]);
  const [busy, setBusy] = useState(false), [notice, setNotice] = useState(""), [error, setError] = useState("");
  const [confirm, setConfirm] = useState<"" | "cancel" | "refund" | PlanKey>("");
  const [chosen, setChosen] = useState<Currency>(savedCurrency), [yearly, setYearly] = useState(false);
  const acted = useRef(false);  // a checkout, switch, refund or cancel result is newer than the page-load status: never overwrite it
  useEffect(() => { billingRequest<Plans>("plans").then(setPlans).catch(e => setError(failed(e, t("Unavailable.")))); }, []);
  function loadHistory() { billingRequest<{ payments: Payment[] }>("history").then(v => setPayments(v.payments)).catch(() => {}); }
  useEffect(() => {
    if (!user) return;
    billingRequest<BillingStatus>("status").then(value => { if (!acted.current) setStatus(value); }).catch(() => {});
    loadHistory();
  }, [user]);
  function choose(next: Currency) { setChosen(next); try { localStorage.setItem(CURRENCY_KEY, next); } catch { /* storage off */ } }
  async function act(run: () => Promise<BillingStatus | null>, done: (s: BillingStatus) => string, fallback: string) {
    if (busy) return; setBusy(true); setError(""); setNotice("");
    try { const result = await run(); if (result) { acted.current = true; setStatus(result); setConfirm(""); setNotice(done(result)); loadHistory(); } }
    catch (e) { setError(failed(e, fallback)); } finally { setBusy(false); }
  }
  const start = (plan: PlanKey) => act(() => subscribe(plan, currency), result => result.lifetime ? t("Premium for life is yours. Thank you!")
    : result.status === "trialing" ? t("Premium is on. Your free trial runs until {n}.", { n: dateText(result.trial_ends_at) }) : t("Premium is on. Thank you!"), t("Checkout failed. You haven't been charged."));
  const cancel = () => act(() => billingRequest<BillingStatus>("cancel", { reason: "" }),
    result => t("Cancelled. You keep Premium until {n}, and you won't be charged again.", { n: dateText(result.current_period_end || result.trial_ends_at) }), t("Couldn't cancel. Nothing changed; please retry."));
  const switchTo = (plan: PlanKey) => act(() => billingRequest<BillingStatus>("switch", { plan }),
    result => result.scheduled_plan ? t("Done. From {date} your plan is {plan}.", { date: dateText(result.current_period_end), plan: planName(result.scheduled_plan) }) : t("Done. Your plan stays as it is."),
    t("Couldn't change the plan. Nothing changed; please retry."));
  const refund = () => act(() => billingRequest<BillingStatus>("refund", { reason: "" }),
    () => t("Refunded. The money is on its way back to you (usually 5–7 working days), and your plan has ended."), t("Couldn't refund. Nothing changed; please retry."));

  if (!ready || !plans) return <main className="account-loading">{error || t("Opening Premium…")}</main>;
  if (!plans.billing_enabled) return <main className="account-page"><section className="account-card"><h1>{t("Premium isn't available yet")}</h1><p>{t("Everything in TrackCal is free to use right now.")}</p><Link href="/account">{t("Back to your account")}</Link></section></main>;
  const currency: Currency = status?.currency || chosen, locked = Boolean(status?.currency);
  const price = (key: PlanKey) => plans.plans[key]?.prices?.[currency] ?? 0;
  const saving = price("premium_monthly") && price("premium_annual") ? Math.round((1 - price("premium_annual") / (price("premium_monthly") * 12)) * 100) : 0;
  const trial = !status || status.trial_available, endsAt = status?.current_period_end || status?.trial_ends_at || null;
  const cancelled = status?.status === "cancelled", lifetime = Boolean(status?.lifetime), familyPlan = Boolean(status?.plan?.startsWith("family_") && !status?.family_covered);
  const label = (key: PlanKey) => plans.plans[key] ? priceLabel(plans.plans[key], currency) : "";
  const blocked = !user ? <section className="account-card"><p>{t("Sign in to start Premium.")}</p><Link className="account-primary" href="/login">{t("Sign in")}</Link></section>
    : user.is_minor ? <section className="account-card"><p>{t("Ask a parent: plans are bought by adults.")}</p></section>
    : status && !status.checkout_configured ? <section className="account-card"><p>{t("Payments aren't set up yet. Nothing can be charged.")}</p></section> : null;
  const buy = (key: PlanKey, text: string) => <button className="account-primary" disabled={busy} onClick={() => void start(key)}>{busy ? t("Opening Razorpay…") : text}</button>;
  const lifetimeCard = plans.plans.premium_lifetime && <section className="account-card premium-plan premium-lifetime" key="premium_lifetime">
    <span className="premium-badge">{t("Pay once")}</span>
    <h2>{money(price("premium_lifetime"), currency)}<small> {t("once")}</small></h2>
    <p className="premium-tier">{t("Premium for life")}</p>
    <p>{t("Everything in Premium, for as long as TrackCal runs. No renewals, nothing to cancel.")}</p>
    {status?.premium && !lifetime && <p className="push-note">{t("Your current plan stops renewing straight away; nothing more is charged for it.")}</p>}
    {buy("premium_lifetime", t("Buy Premium for life"))}
  </section>;
  const tax = <p className="push-note premium-tax">{currency === "INR" ? t("Prices include GST. You get a GST invoice for every payment.") : t("Paid by card (UPI is for payments in rupees). You get an invoice for every payment.")}</p>;
  const refundOffer = status?.refund;

  return <main className="account-page premium-page">
    <div className="account-title"><span className="eyebrow">{t("TRACKCAL PREMIUM")}</span><h1>{t("A little extra, if you want it.")}</h1><p>{t("Premium adds a few extras. Everything you need for the daily habit stays free.")}</p></div>
    <div className="wellness-feedback"><p role="status">{notice}</p>{error && <p role="alert">{error}</p>}</div>
    {status?.family_covered ? <section className="account-card premium-current premium-family-current">
      <h2>{t("You have Premium through your family")}</h2>
      <p>{t("Your family's Family plan covers you. There's nothing for you to pay or cancel.")}</p>
      <ul>{plans.premium_features?.map(f => <li key={f}>{t(f)}</li>)}</ul>
      <Link className="account-secondary" href="/family">{t("Go to Family")}</Link>
    </section> : status?.premium ? <section className="account-card premium-current">
      <h2>{familyPlan ? t("You have the Family plan") : lifetime ? t("You have Premium for life") : status.status === "trialing" ? t("You're on the free trial") : cancelled ? t("Premium (cancelled)") : status.plus ? t("You have Premium+") : t("You have Premium")}</h2>
      {status.status === "trialing" && !cancelled && <p className="premium-trial">{t("Your trial ends on")}{" "}<strong>{dateText(status.trial_ends_at)}</strong>{t(". After that you'll be charged {n} unless you cancel before then.", { n: label(status.plan as PlanKey) })}</p>}
      {status.status === "active" && !lifetime && <p>{t("Renews on")}{" "}<strong>{dateText(endsAt)}</strong>.</p>}
      {lifetime && <p>{t("Paid once. It never renews and there's nothing to cancel.")}</p>}
      {cancelled && <p>{t("You keep Premium until")}{" "}<strong>{dateText(endsAt)}</strong>{t(". You won't be charged again.")}</p>}
      {status.scheduled_plan && <p className="premium-trial">{t("From {date} your plan is {plan} ({price}).", { date: dateText(endsAt), plan: planName(status.scheduled_plan), price: label(status.scheduled_plan) })}</p>}
      <ul>{(familyPlan ? plans.family_features : status.plus ? plans.plus_features : plans.premium_features)?.map(f => <li key={f}>{t(f)}</li>)}</ul>
      {familyPlan && <Link className="account-secondary" href="/family">{t("Invite your family")}</Link>}
      {status.status === "active" && !lifetime && !status.coach && !familyPlan && !cancelled && <div className="premium-switch">
        <h3>{t("Change plan")}</h3><p className="push-note">{t("The change starts at your next renewal; this period stays as it is. Plans paid by UPI can't be changed.")}</p>
        <div className="premium-switch-options">{SUBSCRIPTIONS.filter(key => key !== (status.scheduled_plan || status.plan)).map(key =>
          <button key={key} disabled={busy} aria-pressed={confirm === key} onClick={() => setConfirm(key)}>{planName(key)} · {label(key)}</button>)}</div>
        {SUBSCRIPTIONS.includes(confirm as PlanKey) && <div className="premium-confirm" role="group" aria-label={t("Confirm the change")}>
          <p>{t("From {date} you'll pay {price} for {plan}. Change it?", { date: dateText(endsAt), price: label(confirm as PlanKey), plan: planName(confirm as PlanKey) })}</p>
          <button className="account-primary" disabled={busy} onClick={() => void switchTo(confirm as PlanKey)}>{t("Yes, change it")}</button><button disabled={busy} onClick={() => setConfirm("")}>{t("Keep my plan")}</button></div>}
      </div>}
      {refundOffer && <div className="premium-refund">
        <h3>{t("Changed your mind?")}</h3>
        <p>{t("You can have all {amount} back until {date}. Your plan ends straight away.", { amount: money(refundOffer.amount, refundOffer.currency), date: dateText(refundOffer.until) })}</p>
        {confirm === "refund" ? <div className="premium-confirm" role="group" aria-label={t("Confirm the refund")}><p>{t("Refund {amount} and end your plan now?", { amount: money(refundOffer.amount, refundOffer.currency) })}</p>
          <button className="account-primary" disabled={busy} onClick={() => void refund()}>{t("Yes, refund me")}</button><button disabled={busy} onClick={() => setConfirm("")}>{t("Keep my plan")}</button></div>
          : <button className="account-secondary" onClick={() => setConfirm("refund")}>{t("Get a refund")}</button>}
      </div>}
      {!cancelled && !lifetime && (confirm === "cancel"
        ? <div className="premium-confirm" role="group" aria-label={t("Confirm cancellation")}><p>{t("Cancel Premium? You keep it until {n} and won't be charged again.", { n: dateText(endsAt) })}</p><button className="account-primary" disabled={busy} onClick={() => void cancel()}>{t("Yes, cancel Premium")}</button><button disabled={busy} onClick={() => setConfirm("")}>{t("Keep Premium")}</button></div>
        : <button className="account-secondary" onClick={() => setConfirm("cancel")}>{t("Cancel Premium")}</button>)}
    </section> : null}

    {!status?.premium && (blocked || <>
      <div className="premium-controls">
        <label className="premium-currency"><span>{t("Currency")}</span>
          <select value={currency} disabled={locked} onChange={e => choose(e.target.value as Currency)}>{(plans.currencies || CURRENCIES).map(c => <option key={c} value={c}>{SYMBOLS[c]}</option>)}</select></label>
        <div className="premium-period" role="group" aria-label={t("Billing period")}>
          <button aria-pressed={!yearly} onClick={() => setYearly(false)}>{t("Monthly")}</button>
          <button aria-pressed={yearly} onClick={() => setYearly(true)}>{t("Yearly")}{saving > 0 && <span className="premium-save">{t("Save {n}%", { n: saving })}</span>}</button>
        </div>
      </div>
      <div className="premium-plans">
        {([["premium", plans.premium_features], ["plus", plans.plus_features], ["family", plans.family_features]] as const).map(([tier, features]) => {
          const key = `${tier}_${yearly ? "annual" : "monthly"}` as PlanKey, plan = plans.plans[key];
          if (!plan) return null;
          return <section className={`account-card premium-plan premium-${tier}`} key={key} id={tier === "family" ? "family" : undefined}>
            {tier === "plus" && <span className="premium-badge">{t("Most AI")}</span>}
            {tier === "family" && <span className="premium-badge premium-badge-family">{t("Up to 5 people")}</span>}
            <h2>{money(price(key), currency)}<small> / {yearly ? t("year") : t("month")}</small></h2>
            <p className="premium-tier">{planName(key)}</p>
            <ul>{features?.map(f => <li key={f}>{t(f)}</li>)}</ul>
            <p>{trial ? t("{trial_days} days free, then {label}. Cancel any time before the trial ends and you won't be charged.", { trial_days: plans.trial_days, label: label(key) }) : t("{label}, renews automatically. Cancel any time.", { label: label(key) })}</p>
            {buy(key, trial ? t("Start free trial") : t("Subscribe"))}
          </section>;
        })}
        {lifetimeCard}
      </div>
      {tax}
      {trial && <p className="push-note">{t("Razorpay may place a small, refundable authorisation to set up the payment mandate. Your first charge happens when the trial ends.")}</p>}
      {plans.refund_days ? <p className="push-note">{t("Changed your mind? Ask for a full refund within {n} days of paying, right here on this page.", { n: plans.refund_days })}</p> : null}
    </>)}
    {status?.premium && !lifetime && !status.coach && !familyPlan && !status.family_covered && !blocked && <div className="premium-plans">{lifetimeCard}</div>}

    {plans.no_ads && <section className="account-card premium-no-ads"><svg aria-hidden="true" viewBox="0 0 24 24" width="40" height="40" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 3 4 6v6c0 4.5 3.4 8.3 8 9 4.6-.7 8-4.5 8-9V6l-8-3Z"/><path d="m9 12 2 2 4-4"/></svg><div><h2>{t("Our no-ads promise")}</h2><p>{t(plans.no_ads)}</p></div></section>}
    <section className="account-card"><h2>{t("Always free")}</h2><ul>{plans.always_free?.map(f => <li key={f}>{t(f)}</li>)}</ul><p className="push-note">{plans.note && t(plans.note)}</p></section>
    {payments.length > 0 && <section className="account-card premium-payments"><h2>{t("Payments")}</h2><ul>{payments.map(p => <li key={p.id}>
      <span>{dateText(p.created_at)}</span><strong>{money(p.amount_minor ?? Math.round(p.amount * 100), p.currency)}</strong>
      <span>{p.plan ? planName(p.plan as PlanKey) : ""}</span>
      <span className={`premium-status premium-status-${p.status}`}>{p.refunded ? t("Refunded {amount}", { amount: money(p.refunded, p.currency) }) : paymentStatus(p.status)}</span>
      {p.invoice_id && <Link href={`/invoice?id=${p.invoice_id}`}>{t("Invoice")}</Link>}
      {p.credit_note_id && <Link href={`/invoice?id=${p.credit_note_id}`}>{t("Credit note")}</Link>}
      {status?.operator && <code className="premium-id">{p.id}</code>}
    </li>)}</ul></section>}
    {user && <InvoiceDetails />}
    {status?.operator && <OperatorTools onDone={loadHistory} />}
  </main>;
}

/** For the operator only (the server checks the role): the ₹1 live payment check, and a refund of any payment, in full or in part. */
function OperatorTools({ onDone }: { onDone: () => void }) {
  const [busy, setBusy] = useState(false), [note, setNote] = useState(""), [problem, setProblem] = useState("");
  const [paymentId, setPaymentId] = useState(""), [amount, setAmount] = useState(""), [endAccess, setEndAccess] = useState(false), [sure, setSure] = useState(false);
  async function run(task: () => Promise<string>) {
    if (busy) return; setBusy(true); setNote(""); setProblem("");
    try { const done = await task(); if (done) { setNote(done); onDone(); } } catch (e) { setProblem(failed(e, t("Something went wrong. Nothing changed; please retry."))); }
    finally { setBusy(false); setSure(false); }
  }
  const check = () => run(async () => (await paymentCheck()) ? t("Paid ₹1. The payment and its invoice are in Payments; refund it below.") : "");
  const refund = () => run(async () => {
    const minor = amount.trim() ? Math.round(Number(amount) * 100) : undefined;
    const result = await billingRequest<{ refunded: number; currency: string }>("admin/refund", { payment_id: paymentId.trim(), amount: minor, end_access: endAccess, reason: "operator refund" });
    return t("Refunded {amount}.", { amount: money(result.refunded, result.currency) });
  });
  const valid = /^[0-9a-f-]{36}$/.test(paymentId.trim()) && (!amount.trim() || Number(amount) > 0);
  return <section className="account-card premium-operator"><h2>{t("Operator tools")}</h2>
    <p className="push-note">{t("Only you see this. The ₹1 check runs a real payment through Razorpay, the server check, the webhook and an invoice; it gives no Premium.")}</p>
    <button className="account-primary" disabled={busy} onClick={() => void check()}>{t("Run the ₹1 payment check")}</button>
    <h3>{t("Refund a payment")}</h3>
    <label>{t("Payment ID")}<input value={paymentId} onChange={e => setPaymentId(e.target.value)} spellCheck={false} placeholder="00000000-0000-0000-0000-000000000000" /></label>
    <label>{t("Amount (empty for all of it)")}<input value={amount} onChange={e => setAmount(e.target.value)} inputMode="decimal" /></label>
    <label className="premium-check"><input type="checkbox" checked={endAccess} onChange={e => setEndAccess(e.target.checked)} />{t("Also end their plan now")}</label>
    {sure ? <div className="premium-confirm" role="group" aria-label={t("Confirm the refund")}><p>{t("Refund this payment through Razorpay? This can't be undone.")}</p>
      <button className="account-primary" disabled={busy} onClick={() => void refund()}>{t("Yes, refund it")}</button><button disabled={busy} onClick={() => setSure(false)}>{t("Cancel")}</button></div>
      : <button disabled={busy || !valid} onClick={() => setSure(true)}>{t("Refund")}</button>}
    <p role="status">{note}</p>{problem && <p role="alert">{problem}</p>}
  </section>;
}

function paymentStatus(status: string) {
  return status === "succeeded" ? t("Paid") : status === "refunded" ? t("Refunded") : status === "failed" ? t("Failed") : status;
}

/** Name, address, state and GSTIN for invoices from now on (issued invoices never change). */
function InvoiceDetails() {
  const [details, setDetails] = useState<BillingDetails>({ legal_name: "", address: "", state_code: "", gstin: "" });
  const [saved, setSaved] = useState(""), [problem, setProblem] = useState(""), [saving, setSaving] = useState(false);
  useEffect(() => { billingRequest<BillingDetails>("billing-details").then(d => setDetails({ legal_name: d.legal_name || "", address: d.address || "", state_code: d.state_code || "", gstin: d.gstin || "" })).catch(() => {}); }, []);
  const field = (name: keyof BillingDetails) => ({ value: details[name] || "", onChange: (e: { target: { value: string } }) => { setSaved(""); setDetails({ ...details, [name]: e.target.value }); } });
  async function save(e: React.FormEvent) {
    e.preventDefault(); setProblem(""); setSaved("");
    const gstin = (details.gstin || "").trim().toUpperCase();
    if (gstin && !GSTIN_PATTERN.test(gstin)) { setProblem(t("A GSTIN is 15 characters, like 29ABCDE1234F1Z5.")); return; }
    setSaving(true);
    try { const next = await billingRequest<BillingDetails>("billing-details", { ...details, gstin: gstin || null, state_code: details.state_code || null });
      setDetails({ legal_name: next.legal_name || "", address: next.address || "", state_code: next.state_code || "", gstin: next.gstin || "" }); setSaved(t("Saved. Your next invoices use these details.")); }
    catch (err) { setProblem(failed(err, t("Couldn't save. Please retry."))); } finally { setSaving(false); }
  }
  return <details className="account-card premium-details"><summary><h2>{t("Details for your invoices")}</h2></summary>
    <p className="push-note">{t("Optional. Add a business name and GSTIN to claim GST back. Invoices already issued don't change.")}</p>
    <form onSubmit={e => void save(e)}>
      <label>{t("Name on invoices")}<input maxLength={120} autoComplete="organization" {...field("legal_name")} /></label>
      <label>{t("Address")}<textarea maxLength={300} rows={3} autoComplete="street-address" {...field("address")} /></label>
      <label>{t("State (for GST)")}<select {...field("state_code")}><option value="">{t("Outside India, or not saying")}</option>{GST_STATES.map(([code, name]) => <option key={code} value={code}>{code} · {name}</option>)}</select></label>
      <label>{t("GSTIN (if you have one)")}<input maxLength={15} autoCapitalize="characters" spellCheck={false} placeholder="29ABCDE1234F1Z5" {...field("gstin")} /></label>
      <button className="account-primary" disabled={saving}>{saving ? t("Saving…") : t("Save details")}</button>
      <p role="status">{saved}</p>{problem && <p role="alert">{problem}</p>}
    </form>
  </details>;
}
