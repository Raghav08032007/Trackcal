import { expect, it } from "vitest";
import { MEAL_SHARE, fill, mealGoal } from "@/lib/meal-split";

it("shares the day's targets across meals and adds up to the whole day", () => {
  expect(Object.values(MEAL_SHARE).reduce((a, b) => a + b, 0)).toBeCloseTo(1);
  expect(mealGoal("lunch", { calories: 1800, protein: 80 })).toEqual({ calories: 630, protein: 28 });
  expect(mealGoal("snack", { calories: 1800, protein: null })).toEqual({ calories: 180, protein: null });
  expect(mealGoal("drink", { calories: 1800, protein: 80 })).toBeNull();
  expect(mealGoal("lunch", null)).toBeNull();
  expect([fill(315, 630), fill(1000, 630), fill(10, null)]).toEqual([.5, 1.5, 0]);
});
