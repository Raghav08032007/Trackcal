// One invoice or credit note, laid out to print or save as a PDF. What it shows is fixed at the moment it was issued:
// the seller's and buyer's details are copies, so later changes to either never rewrite an issued invoice.
import { t, msg } from "@/lib/i18n";
import { useEffect, useState } from "react";
import Link, { useSearch } from "@/lib/navigation";
import { useAccount } from "@/components/account-session";
import { billingRequest, dateText, money, stateName, type Invoice } from "@/lib/billing";

export const metadata = { title:msg("Invoice") };

function heading(invoice: Invoice) {
  if (invoice.kind === "credit_note") return t("Credit note");
  return invoice.tax_mode === "intra" || invoice.tax_mode === "inter" ? t("Tax invoice") : t("Invoice");
}

function taxNote(invoice: Invoice) {
  if (invoice.tax_mode === "export") return invoice.seller.lut ? t("Export of services under LUT {lut}, without payment of IGST.", { lut: invoice.seller.lut }) : t("Export of services, without payment of IGST.");
  if (invoice.tax_mode === "unregistered") return t("The supplier isn't registered under GST, so no GST is charged.");
  return t("Prices include GST at {rate}%.", { rate: invoice.gst_rate });
}

export default function Page() {
  const { ready, user } = useAccount();
  const id = new URLSearchParams(useSearch()).get("id") || "";
  const [invoice, setInvoice] = useState<Invoice | null>(null), [error, setError] = useState("");
  useEffect(() => {
    if (!user || !id) return;
    billingRequest<Invoice>("invoices/" + encodeURIComponent(id)).then(setInvoice).catch(e => setError(e instanceof Error ? e.message : t("Invoice not found.")));
  }, [user, id]);
  if (ready && !user) return <main className="account-page"><section className="account-card"><p>{t("Sign in to see your invoices.")}</p><Link className="account-primary" href="/login">{t("Sign in")}</Link></section></main>;
  if (!id || error) return <main className="account-page"><section className="account-card"><p role="alert">{error || t("Invoice not found.")}</p><Link href="/premium">{t("Back to Premium")}</Link></section></main>;
  if (!invoice) return <main className="account-loading">{t("Opening the invoice…")}</main>;
  const { seller, buyer } = invoice, cur = invoice.currency;
  const place = invoice.tax_mode === "export" ? buyer.country || t("Outside India") : stateName(buyer.state_code || seller.state_code);
  const rate = invoice.gst_rate;
  return <main className="account-page invoice-page">
    <div className="invoice-actions"><Link href="/premium">{t("Back to Premium")}</Link><button className="account-primary" onClick={() => window.print()}>{t("Print or save as PDF")}</button></div>
    <article className="invoice-sheet" aria-label={heading(invoice)}>
      <header className="invoice-head">
        <div><h1>{heading(invoice)}</h1><p className="invoice-number">{invoice.number}</p></div>
        <dl><dt>{t("Date")}</dt><dd>{dateText(invoice.issued_at)}</dd>
          {invoice.original_number && <><dt>{t("Against invoice")}</dt><dd>{invoice.original_number}</dd></>}
          {place && <><dt>{t("Place of supply")}</dt><dd>{place}{(invoice.tax_mode !== "export") && (buyer.state_code || seller.state_code) ? ` (${buyer.state_code || seller.state_code})` : ""}</dd></>}</dl>
      </header>
      <div className="invoice-parties">
        <section><h2>{t("From")}</h2><p><strong>{seller.name}</strong></p>{seller.address && <p className="invoice-address">{seller.address}</p>}
          {seller.gstin ? <p>{t("GSTIN")}: {seller.gstin}</p> : <p>{t("Not registered under GST")}</p>}{seller.email && <p>{seller.email}</p>}</section>
        <section><h2>{t("To")}</h2><p><strong>{buyer.name}</strong></p>{buyer.address && <p className="invoice-address">{buyer.address}</p>}
          {buyer.gstin && <p>{t("GSTIN")}: {buyer.gstin}</p>}{buyer.email && <p>{buyer.email}</p>}</section>
      </div>
      <table className="invoice-lines">
        <thead><tr><th scope="col">{t("Description")}</th><th scope="col">{t("SAC")}</th><th scope="col">{t("Amount")}</th></tr></thead>
        <tbody><tr><td>{t(invoice.description)}</td><td>{seller.sac}</td><td>{money(invoice.taxable, cur)}</td></tr></tbody>
        <tfoot>
          {invoice.tax_mode === "intra" && <><tr><th scope="row" colSpan={2}>{t("CGST {rate}%", { rate: rate / 2 })}</th><td>{money(invoice.cgst, cur)}</td></tr>
            <tr><th scope="row" colSpan={2}>{t("SGST {rate}%", { rate: rate / 2 })}</th><td>{money(invoice.sgst, cur)}</td></tr></>}
          {invoice.tax_mode === "inter" && <tr><th scope="row" colSpan={2}>{t("IGST {rate}%", { rate })}</th><td>{money(invoice.igst, cur)}</td></tr>}
          <tr className="invoice-total"><th scope="row" colSpan={2}>{invoice.kind === "credit_note" ? t("Total refunded") : t("Total paid")}</th><td>{money(invoice.total, cur)}</td></tr>
        </tfoot>
      </table>
      <p className="invoice-note">{taxNote(invoice)}</p>
      <p className="invoice-note">{t("Paid through Razorpay. This is a computer-generated document and needs no signature.")}</p>
    </article>
  </main>;
}
