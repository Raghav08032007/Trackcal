// Family, meals (Phase 17): the week's meals for everyone. An adult adds a dish to a day, says who cooks, lists what it
// needs, and sends those ingredients to the shared shopping list. Children see the week; changing it is for adults.
import { t } from "@/lib/i18n";
import { useEffect, useState } from "react";
import { ChefHat, ChevronLeft, ChevronRight, Pencil, Plus, ShoppingCart, Trash2 } from "lucide-react";
import { SLOT_LABELS, dayName, familyRequest, ingredientsText, isoDay, parseIngredients, shiftWeek, type InFamily, type Meal, type Slot, type Week } from "@/lib/family";
import { FamilyAvatar } from "@/components/family-people";

type Draft = { id?: string; day: string; slot: Slot; title: string; cook: string; ingredients: string };
const errorText = (e: unknown) => e instanceof Error ? e.message : t("That didn't work. Please try again.");

export function FamilyMeals({ data, onListChanged }: { data: InFamily; onListChanged: () => void }) {
  const adult = !data.me.child;
  const [week, setWeek] = useState<Week | null>(null), [start, setStart] = useState(""), [draft, setDraft] = useState<Draft | null>(null);
  const [busy, setBusy] = useState(false), [error, setError] = useState(""), [notice, setNotice] = useState("");
  const today = isoDay(new Date());
  const people = data.members;
  const tone = (id: string) => Math.max(0, people.findIndex(p => p.id === id));

  useEffect(() => {
    let live = true;
    familyRequest<Week>("meals" + (start ? "?start=" + start : "")).then(w => { if (live) setWeek(w); }).catch(e => { if (live) setError(errorText(e)); });
    return () => { live = false; };
  }, [start]);

  async function act(work: () => Promise<Week | { added: number }>, after?: (r: Week | { added: number }) => void) {
    if (busy) return; setBusy(true); setError(""); setNotice("");
    try { const r = await work(); if ("meals" in r) setWeek(r); after?.(r); } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  }
  const save = () => {
    if (!draft) return;
    const body = { day: draft.day, slot: draft.slot, title: draft.title.trim(), cook_id: draft.cook || null, ingredients: parseIngredients(draft.ingredients) };
    void act(() => familyRequest<Week>(draft.id ? `meals/${draft.id}` : "meals", body, draft.id ? "PUT" : "POST"), () => setDraft(null));
  };
  const toList = (meal: Meal) => act(() => familyRequest<{ added: number }>(`meals/${meal.id}/to-list`, {}), r => {
    const added = (r as { added: number }).added;
    setNotice(added ? t("{count} things added to the shopping list.", { count: added }) : t("Everything for {dish} is already on the list.", { dish: meal.title })); onListChanged(); });
  const edit = (meal: Meal) => setDraft({ id: meal.id, day: meal.day, slot: meal.slot, title: meal.title, cook: meal.cook?.id ?? "", ingredients: ingredientsText(meal.ingredients) });

  const form = (day: string) => draft && draft.day === day && <form className="family-meal-form" onSubmit={e => { e.preventDefault(); save(); }}>
    <div className="family-meal-row">
      <label>{t("Meal")}<select value={draft.slot} onChange={e => setDraft({ ...draft, slot: e.target.value as Slot })}>
        {(week?.slots ?? []).map(s => <option key={s} value={s}>{t(SLOT_LABELS[s])}</option>)}</select></label>
      <label>{t("Who cooks")}<select value={draft.cook} onChange={e => setDraft({ ...draft, cook: e.target.value })}>
        <option value="">{t("Not decided")}</option>{people.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
    </div>
    <label>{t("Dish")}<input value={draft.title} maxLength={80} placeholder={t("e.g. Rajma chawal")} onChange={e => setDraft({ ...draft, title: e.target.value })} required autoFocus /></label>
    <label>{t("What it needs")}<textarea rows={2} value={draft.ingredients} placeholder={t("rajma 250 g, rice 2 cups, onions 2")} onChange={e => setDraft({ ...draft, ingredients: e.target.value })} />
      <small>{t("Separate with commas. An amount at the end, like “2 cups”, is kept as the amount.")}</small></label>
    <div className="account-actions"><button className="account-primary" disabled={busy || !draft.title.trim()}>{draft.id ? t("Save") : t("Add to {day}", { day: dayName(day, "long") })}</button>
      <button type="button" className="account-secondary" onClick={() => setDraft(null)}>{t("Cancel")}</button></div>
  </form>;

  if (!week) return error ? <p className="account-error" role="alert">{error}</p> : <div className="family-skeleton" aria-busy="true" aria-label={t("Loading…")}><span /><span /><span /></div>;
  const thisWeek = week.days.includes(today);
  return <div className="family-meals">
    <div className="family-week-nav">
      <button className="family-icon-button" aria-label={t("Previous week")} onClick={() => setStart(shiftWeek(week.start, -1))}><ChevronLeft size={20} aria-hidden="true" /></button>
      <h2>{thisWeek ? t("This week") : t("Week of {day}", { day: dayName(week.start, "long") })}</h2>
      <button className="family-icon-button" aria-label={t("Next week")} onClick={() => setStart(shiftWeek(week.start, 1))}><ChevronRight size={20} aria-hidden="true" /></button>
      {!thisWeek && <button className="family-text-button" onClick={() => setStart("")}>{t("Back to this week")}</button>}
    </div>
    {error && <p className="account-error" role="alert">{error}</p>}
    {notice && <p className="family-notice" role="status"><ShoppingCart size={16} aria-hidden="true" />{notice}</p>}
    <ol className="family-days">{week.days.map(day => {
      const meals = week.meals.filter(m => m.day === day).sort((a, b) => week.slots.indexOf(a.slot) - week.slots.indexOf(b.slot));
      return <li key={day} className={`account-card family-day${day === today ? " family-today" : ""}${day < today ? " family-past" : ""}`}>
        <div className="family-day-head"><h3>{dayName(day, "long")}{day === today && <span className="family-you">{t("Today")}</span>}</h3>
          {adult && !(draft && draft.day === day && !draft.id) && <button className="family-icon-button" aria-label={t("Add a meal on {day}", { day: dayName(day, "long") })}
            onClick={() => setDraft({ day, slot: "dinner", title: "", cook: "", ingredients: "" })}><Plus size={18} aria-hidden="true" /></button>}</div>
        {meals.length === 0 && !(draft && draft.day === day) && <p className="family-empty-day">{adult ? t("Nothing planned yet.") : t("Nothing planned yet. Ask a parent to add a meal.")}</p>}
        <ul className="family-meal-list">{meals.map(meal => draft?.id === meal.id ? null : <li key={meal.id} className={`family-meal family-slot-${meal.slot}`}>
          <span className="family-slot">{t(SLOT_LABELS[meal.slot])}</span>
          <div className="family-meal-main"><strong>{meal.title}</strong>
            {meal.ingredients.length > 0 && <small>{ingredientsText(meal.ingredients)}</small>}
            {meal.cook && <span className="family-cook"><FamilyAvatar name={meal.cook.name} index={tone(meal.cook.id)} /><ChefHat size={14} aria-hidden="true" />{meal.cook.id === data.me.id ? t("You cook") : t("{name} cooks", { name: meal.cook.name })}</span>}
          </div>
          {adult && <div className="family-meal-tools">
            {meal.ingredients.length > 0 && <button className="family-icon-button" disabled={busy} aria-label={t("Add what {dish} needs to the shopping list", { dish: meal.title })} title={t("Add to the shopping list")} onClick={() => void toList(meal)}><ShoppingCart size={17} aria-hidden="true" /></button>}
            <button className="family-icon-button" aria-label={t("Change {dish}", { dish: meal.title })} onClick={() => edit(meal)}><Pencil size={17} aria-hidden="true" /></button>
            <button className="family-icon-button" disabled={busy} aria-label={t("Remove {dish}", { dish: meal.title })} onClick={() => void act(() => familyRequest<Week>(`meals/${meal.id}`, undefined, "DELETE"))}><Trash2 size={17} aria-hidden="true" /></button>
          </div>}
        </li>)}</ul>
        {form(day)}
      </li>; })}</ol>
  </div>;
}
