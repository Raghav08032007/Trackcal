// Macro goals per meal (Phase 6, as MyFitnessPal Premium): the day's targets shared across meals, so each meal shows how
// it is going. Drinks and "other" count toward the day but have no goal of their own.
export const MEAL_SHARE: Record<string, number> = { breakfast: .25, lunch: .35, dinner: .30, snack: .10 };

export type MealGoal = { calories: number | null; protein: number | null };
/** The goal for one meal from the day's targets, rounded to 10 kcal and 1 g; null where the day has no target. */
export function mealGoal(type: string, targets: { calories?: number | null; protein?: number | null } | null): MealGoal | null {
  const share = MEAL_SHARE[type];
  if (!share || !targets) return null;
  const kcal = targets.calories && targets.calories > 0 ? Math.round(targets.calories * share / 10) * 10 : null;
  const protein = targets.protein && targets.protein > 0 ? Math.round(targets.protein * share) : null;
  return kcal === null && protein === null ? null : { calories: kcal, protein };
}

/** How full a meal is against its goal, 0-1.5 (a bar can show a little past full). */
export const fill = (eaten: number, goal: number | null) => (goal ? Math.min(1.5, Math.max(0, eaten / goal)) : 0);
