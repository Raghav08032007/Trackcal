import { locale, number, t } from "@/lib/i18n";
// Premium in the browser. The server decides entitlements; this only shows them and runs Razorpay Checkout.
export type PlanKey = "premium_monthly" | "premium_annual" | "plus_monthly" | "plus_annual" | "premium_lifetime" | "coach_monthly" | "coach_annual" | "family_monthly" | "family_annual";
export type Currency = "INR" | "USD" | "EUR" | "GBP";
export const CURRENCIES: Currency[] = ["INR", "USD", "EUR", "GBP"];
export type Plan = { name: string; tier?: "premium" | "plus" | "coach" | "family"; kind?: "subscription" | "lifetime"; label?: string; amount_paise?: number; period?: string; prices?: Partial<Record<Currency, number>> };
export type Plans = {
  billing_enabled: boolean; currency: string; currencies?: Currency[]; trial_days?: number; refund_days?: number; premium_features?: string[]; plus_features?: string[]; family_features?: string[];
  always_free?: string[]; no_ads?: string; note?: string; plans: Record<string, Plan>;
};
export type BillingStatus = {
  billing_enabled: boolean; premium: boolean; plus?: boolean; lifetime?: boolean; coach?: boolean; family_covered?: boolean; coach_clients?: number; plan: string; status: string; ai_daily_limit: number;
  priority_booking: boolean; premium_accessories: string[]; trial_ends_at: string | null; current_period_end: string | null; cancelled_at: string | null;
  trial_available: boolean; checkout_configured: boolean; scheduled_plan?: PlanKey | null; currency?: Currency | null; operator?: boolean;
  refund?: { amount: number; currency: Currency; until: string } | null;
};
export type Payment = { id: string; amount: number; amount_minor?: number; currency: string; status: string; kind?: string; plan?: string | null; refunded?: number;
  created_at: string; invoice_id?: string | null; credit_note_id?: string | null };
export type Invoice = { id: string; number: string; kind: "invoice" | "credit_note"; issued_at: string; description: string; currency: Currency; total: number; taxable: number;
  cgst: number; sgst: number; igst: number; gst_rate: number; tax_mode: "intra" | "inter" | "export" | "unregistered"; original_id: string | null; original_number?: string;
  seller: { name: string; address: string | null; state_code: string | null; gstin: string | null; sac: string; lut: string | null; email: string | null };
  buyer: { name: string; email: string | null; address: string | null; state_code: string | null; gstin: string | null; country: string | null } };
export type BillingDetails = { legal_name: string | null; address: string | null; state_code: string | null; gstin: string | null };
export type Checkout = { subscription_id?: string; order_id?: string; amount?: number; currency?: string; key_id: string; trial_days?: number; name: string; description: string; prefill: { email: string } };
export type RazorpayResponse = { razorpay_payment_id: string; razorpay_subscription_id?: string; razorpay_order_id?: string; razorpay_signature: string };
type RazorpayInstance = { open: () => void; on: (event: string, handler: (response: { error?: { description?: string } }) => void) => void };
declare global { interface Window { Razorpay?: new (options: Record<string, unknown>) => RazorpayInstance } }

export async function billingRequest<T>(action: string, body?: unknown): Promise<T> {
  const response = await fetch("/api/billing/" + action, { method: body === undefined ? "GET" : "POST", headers: body === undefined ? {} : { "Content-Type": "application/json" }, ...(body === undefined ? {} : { body: JSON.stringify(body) }), signal: AbortSignal.timeout(20000) });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || t("Premium is unavailable right now. You haven't been charged."));
  return data as T;
}

const CHECKOUT_SCRIPT = "https://checkout.razorpay.com/v1/checkout.js";
/** Razorpay's checkout script is loaded only when someone taps a buy button, never on page load. */
function loadCheckout(): Promise<void> {
  if (window.Razorpay) return Promise.resolve();
  return new Promise((resolve, reject) => {
    const script = document.createElement("script"); script.src = CHECKOUT_SCRIPT; script.async = true;
    script.onload = () => resolve(); script.onerror = () => reject(new Error(t("Couldn't reach Razorpay. Check your connection; you haven't been charged.")));
    document.head.appendChild(script);
  });
}

/** Opens Razorpay Checkout for a plan (a subscription, or a one-time order for the lifetime plan). Resolves with the new
 *  status after the server verifies the payment signature, or null if the person closed the window. */
export async function subscribe(plan: PlanKey, currency?: Currency): Promise<BillingStatus | null> {
  return pay(await billingRequest<Checkout>("checkout", currency ? { plan, currency } : { plan }));
}

/** The operator's ₹1 live check: a real order through checkout, verify, the webhook and an invoice. Grants nothing. */
export async function paymentCheck(): Promise<BillingStatus | null> {
  return pay(await billingRequest<Checkout>("admin/payment-check", {}));
}

function pay(session: Checkout): Promise<BillingStatus | null> {
  return openCheckout(session, response => billingRequest<BillingStatus>("verify", response));
}

/** Razorpay Checkout for any order or subscription; `verify` sends the signed result to the server. Resolves with what
 *  verify returns, or null if the person closed the window without paying. */
export async function openCheckout<T>(session: Checkout, verify: (response: RazorpayResponse) => Promise<T>): Promise<T | null> {
  await loadCheckout();
  return new Promise((resolve, reject) => {
    const target = session.order_id ? { order_id: session.order_id, amount: session.amount, currency: session.currency } : { subscription_id: session.subscription_id };
    const checkout = new window.Razorpay!({
      key: session.key_id, ...target, name: session.name, description: session.description,
      prefill: session.prefill, theme: { color: "#214c38" },
      handler: (response: RazorpayResponse) => { verify(response).then(resolve, reject); },
      modal: { ondismiss: () => resolve(null) },
    });
    checkout.on("payment.failed", event => reject(new Error(event.error?.description || t("The payment didn't go through. You haven't been charged."))));
    checkout.open();
  });
}

const EURO_ZONES = /^Europe\/(Amsterdam|Athens|Berlin|Bratislava|Brussels|Dublin|Helsinki|Lisbon|Ljubljana|Luxembourg|Madrid|Malta|Paris|Riga|Rome|Tallinn|Vienna|Vilnius|Zagreb|Nicosia)$/;
/** A first suggestion from the device's time zone; the person can pick another on the Premium page. */
export function guessCurrency(zone = Intl.DateTimeFormat().resolvedOptions().timeZone || ""): Currency {
  if (zone === "Asia/Kolkata" || zone === "Asia/Calcutta") return "INR";
  if (zone === "Europe/London") return "GBP";
  if (EURO_ZONES.test(zone) || zone === "Asia/Nicosia") return "EUR";
  return "USD";
}

/** Money in the person's language: whole amounts without decimals (₹99, $2.99, €24.99). */
export function money(minor = 0, currency = "INR") {
  const whole = minor % 100 === 0;
  try { return number(minor / 100, { style: "currency", currency, minimumFractionDigits: whole ? 0 : 2, maximumFractionDigits: whole ? 0 : 2 }); }
  catch { return `${(minor / 100).toFixed(whole ? 0 : 2)} ${currency}`; }
}
export const rupees = (paise = 0) => money(paise, "INR");
/** "₹99 a month", "$24.99 a year", "£74.99 once": the price of a plan in the chosen currency. */
export function priceLabel(plan: Plan, currency: Currency) {
  const price = money(plan.prices?.[currency] ?? plan.amount_paise ?? 0, currency);
  return plan.period === "yearly" ? t("{price} a year", { price }) : plan.period === "lifetime" ? t("{price} once", { price }) : t("{price} a month", { price });
}
export function planName(key: string) {
  return ({ premium_monthly: t("Premium, monthly"), premium_annual: t("Premium, yearly"), plus_monthly: t("Premium+, monthly"), plus_annual: t("Premium+, yearly"),
    premium_lifetime: t("Premium for life"), coach_monthly: t("Coach, monthly"), coach_annual: t("Coach, yearly"), payment_check: t("Payment check"), expert_session: t("Session with an expert"),
    family_monthly: t("Family, monthly"), family_annual: t("Family, yearly"), family_member: t("Premium through your family") } as Record<string, string>)[key] ?? key;
}
export const dateText = (iso: string | null) => iso ? new Date(iso).toLocaleDateString(locale(), { day: "numeric", month: "long", year: "numeric" }) : "";

/** India's GST state codes, for the invoice details form and the place of supply on invoices. */
export const GST_STATES: [string, string][] = [["01", "Jammu and Kashmir"], ["02", "Himachal Pradesh"], ["03", "Punjab"], ["04", "Chandigarh"], ["05", "Uttarakhand"],
  ["06", "Haryana"], ["07", "Delhi"], ["08", "Rajasthan"], ["09", "Uttar Pradesh"], ["10", "Bihar"], ["11", "Sikkim"], ["12", "Arunachal Pradesh"], ["13", "Nagaland"],
  ["14", "Manipur"], ["15", "Mizoram"], ["16", "Tripura"], ["17", "Meghalaya"], ["18", "Assam"], ["19", "West Bengal"], ["20", "Jharkhand"], ["21", "Odisha"],
  ["22", "Chhattisgarh"], ["23", "Madhya Pradesh"], ["24", "Gujarat"], ["26", "Dadra and Nagar Haveli and Daman and Diu"], ["27", "Maharashtra"], ["29", "Karnataka"],
  ["30", "Goa"], ["31", "Lakshadweep"], ["32", "Kerala"], ["33", "Tamil Nadu"], ["34", "Puducherry"], ["35", "Andaman and Nicobar Islands"], ["36", "Telangana"],
  ["37", "Andhra Pradesh"], ["38", "Ladakh"], ["97", "Other Territory"]];
export const stateName = (code: string | null) => GST_STATES.find(([c]) => c === code)?.[1] ?? "";
export const GSTIN_PATTERN = /^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/;
