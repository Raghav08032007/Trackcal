// "Small habits, week 1" (Phase 7): seven five-minute lessons, one a day, each with three short cards, one quiz question,
// a line from your own last 7 days (GET /api/personalization/habits, services/habits.py) and one small habit for today.
// Written for Indian homes first; the advice is general, not medical.
import { msg, t, number } from "@/lib/i18n";
import { personalRequest } from "@/lib/personalization";

export type Insights = {
  today: string; days_logged: number; meals: number; meal_share: Record<string, number>; biggest_meal: string | null; biggest_share: number | null;
  snacks: number; late_meals: number; sleep_nights: number; sleep_avg_h: number | null; protein_avg_g: number | null; protein_target_g: number | null;
  water_today_ml: number; water_goal_ml: number; water_expected_ml: number; weight_known: boolean;
};
export const habitData = () => personalRequest<Insights>("habits");

export type Lesson = { id: string; title: string; minutes: number; cards: string[]; question: string; options: string[]; answer: number; why: string; action: string };

export const LESSONS: Lesson[] = [
  { id: "portions", title: msg("Portions with your hand"), minutes: 5, cards: [
    msg("Your hand is a portion guide you always carry. A palm-sized piece of paneer, chicken or fish, or a bowl of dal, is one portion of protein."),
    msg("A cupped hand of rice, or two rotis, is one portion of grains. Two fists of vegetables fill half the plate."),
    msg("A thumb of ghee, oil or butter is one portion of fat. Fats are good for you, but small amounts add up quickly.")],
    question: msg("Which is about one portion of cooked rice?"), options: [msg("A cupped hand"), msg("A full plate"), msg("A thumb")], answer: 0,
    why: msg("A cupped hand is about half a cup of cooked rice. Bigger hands mean bigger portions, so the guide fits you."),
    action: msg("At one meal today, check your portions against your hand before you eat.") },
  { id: "hunger", title: msg("Hunger or habit?"), minutes: 5, cards: [
    msg("Real hunger builds slowly, and almost any food would do. A craving comes suddenly and wants one particular food."),
    msg("Before a snack, pause for one minute and rate your hunger from 1 (not hungry) to 5 (very hungry)."),
    msg("At 1 or 2, try water, a short walk or a call to a friend. At 4 or 5, eat a proper snack or meal.")],
    question: msg("A sudden wish for one particular food is usually…"), options: [msg("Real hunger"), msg("A craving"), msg("Always thirst")], answer: 1,
    why: msg("Cravings come on fast and are specific. They often pass in 10 to 20 minutes."),
    action: msg("Before your next snack, rate your hunger from 1 to 5.") },
  { id: "stress", title: msg("Stress eating"), minutes: 5, cards: [
    msg("Stress can make sweet and fried food more tempting. That's your body reacting, not a lack of willpower."),
    msg("Notice the trigger: a hard day at work, exams, a deadline or tiredness late in the evening. Naming it makes it easier to choose."),
    msg("Have a stress plan: five slow breaths, a glass of water, a short walk. Then decide if you still want the food.")],
    question: msg("What helps most when stress makes you want to eat?"), options: [msg("Skipping your next meal"), msg("A short pause and a plan"), msg("Eating faster")], answer: 1,
    why: msg("A pause gives you a choice. Skipping meals later usually makes cravings stronger."),
    action: msg("Write down one thing that makes you stress-eat, and what you'll do instead.") },
  { id: "sleep", title: msg("Sleep and appetite"), minutes: 5, cards: [
    msg("After a short night, the hormones that control hunger shift, and most people feel hungrier the next day."),
    msg("Most adults need 7 to 9 hours. Going to bed at a regular time helps more than catching up at the weekend."),
    msg("Put screens away 30 minutes before bed, keep the room cool and dark, and avoid a heavy meal late at night.")],
    question: msg("How does a short night usually change your appetite the next day?"), options: [msg("You feel hungrier"), msg("You feel less hungry"), msg("No change")], answer: 0,
    why: msg("Studies find people eat more after too little sleep, mostly snacks."),
    action: msg("Set a reminder 30 minutes before the time you want to sleep tonight.") },
  { id: "protein", title: msg("Protein keeps you full"), minutes: 5, cards: [
    msg("Protein keeps you full for longer than most foods, and it protects your muscle while you lose weight."),
    msg("Spread it out: some protein at every meal works better than a lot at dinner."),
    msg("Easy Indian sources: dal, curd, paneer, eggs, chana, rajma, soya chunks, chicken and fish.")],
    question: msg("Which keeps you full the longest?"), options: [msg("Two biscuits"), msg("A bowl of curd with chana"), msg("A glass of juice")], answer: 1,
    why: msg("Protein and fibre slow down digestion, so you stay full for longer."),
    action: msg("Add one protein food to your breakfast tomorrow.") },
  { id: "eating-out", title: msg("Festivals and eating out"), minutes: 5, cards: [
    msg("Festivals, weddings and meals out are part of life. Plan for them instead of avoiding them."),
    msg("Eat normally earlier in the day so you don't arrive starving. Start with salad, dal or a protein dish."),
    msg("Choose the sweets you love most and enjoy a small portion slowly. Then go back to normal at the next meal.")],
    question: msg("Before a wedding dinner, it's best to…"), options: [msg("Skip all meals that day"), msg("Eat normally earlier"), msg("Eat double the next day")], answer: 1,
    why: msg("Arriving very hungry makes it hard to choose well. A normal day keeps you in control."),
    action: msg("Look up your favourite restaurant dish in TrackCal before you next eat out.") },
  { id: "water", title: msg("Water and small wins"), minutes: 5, cards: [
    msg("Thirst can feel like hunger. A glass of water before each meal is an easy habit to start with."),
    msg("Your water goal comes from your weight. Hot weather, exercise and fasting days need more."),
    msg("Small habits add up. Pick the habit from this week that felt easiest and keep doing it.")],
    question: msg("What is the best way to build a new habit?"), options: [msg("Change everything at once"), msg("Start small and repeat it daily"), msg("Wait until you feel motivated")], answer: 1,
    why: msg("Small actions repeated every day become habits. Big changes are hard to keep up."),
    action: msg("Drink a glass of water before each meal today.") },
];

const MEAL: Record<string, string> = { breakfast: msg("breakfast"), lunch: msg("lunch"), dinner: msg("dinner"), snack: msg("snacks") };

/** The lesson's line from your own last 7 days, or what to log to see one. */
export function yourData(id: string, d: Insights | null): string {
  if (!d) return t("Sign in and log a few days to see your own numbers here.");
  switch (id) {
    case "portions": return d.biggest_meal && d.biggest_share !== null
      ? t("In the last 7 days, {meal} gave you {share}% of your calories.", { meal: t(MEAL[d.biggest_meal]), share: d.biggest_share })
      : t("Log a few meals and this lesson will show which meal gives you the most calories.");
    case "hunger": return d.meals ? t("You logged {count} snacks in the last 7 days.", { count: d.snacks }) : t("Log your snacks this week to see how often hunger, or habit, comes calling.");
    case "stress": return d.meals ? t("{late} of your {meals} meals in the last 7 days were after 9 pm.", { late: d.late_meals, meals: d.meals }) : t("Log your meals as you eat them to see how often you eat late.");
    case "sleep": return d.sleep_avg_h !== null ? t("You slept {hours} hours on average over the {nights} nights you logged.", { hours: number(d.sleep_avg_h), nights: d.sleep_nights }) : t("Log your sleep on the Me page to see your own pattern.");
    case "protein": return d.protein_avg_g !== null && d.protein_target_g ? t("You averaged {avg} g of protein a day; your target is {target} g.", { avg: d.protein_avg_g, target: d.protein_target_g })
      : t("Log a few days of meals to compare your protein with your target.");
    case "eating-out": return t("Restaurant versions of a dish often have far more ghee, cream and oil than home cooking. TrackCal has both.");
    case "water": return t("Today you've had {today} of your {goal} ml water goal.", { today: number(d.water_today_ml), goal: number(d.water_goal_ml) });
    default: return "";
  }
}

/** Progress, saved with the account (lib/sync.ts): lesson id → the day it was finished and whether the quiz was right first time. */
export type CourseProgress = Record<string, { done: string; right: boolean }>;
export const COURSE_KEY = "trackcal:habit-course";

/** The lesson to do next: the first one not finished. Lessons open in order; one a day is suggested, not enforced. */
export function nextLesson(progress: CourseProgress): number {
  const i = LESSONS.findIndex(l => !progress[l.id]);
  return i === -1 ? LESSONS.length : i;
}
/** Finished today already? Then the next lesson is suggested for tomorrow. */
export const doneToday = (progress: CourseProgress, today: string) => Object.values(progress).some(p => p.done === today);
export const courseScore = (progress: CourseProgress) => Math.round(100 * LESSONS.filter(l => progress[l.id]).length / LESSONS.length);
