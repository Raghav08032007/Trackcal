// The app's structure in one place: five sections, each with a few main pages (shown as the section's page links)
// and, for Food, Move and Me, an overview page with every destination in clear groups. Every page belongs to a
// section, so the right tab is always marked, including detail pages such as one activity or one challenge.
import { Activity, Brain, Building2, Gift, BookOpen, CalendarHeart, Flower2, Sun, Wind, CalendarDays, Camera, ChefHat, ClipboardList, Dumbbell, FileHeart, Flag, Footprints, Gem, HeartPulse, House,
  LifeBuoy, ListChecks, MapPin, MessageSquare, Moon, Bell, ScanBarcode, Search, ShieldCheck, ShoppingBasket, Sparkles, Timer,
  BadgeCheck, BedDouble, Users, Droplets, Play, Pill, Trophy, UserRound, Utensils, Wand2, Watch, Route, Flame, Target, Smartphone, type LucideIcon } from "lucide-react";

export type Destination = { href: string; title: string; text: string; icon: LucideIcon };
export type Group = { title: string; items: Destination[] };
export type Section = { id: "today" | "food" | "move" | "play" | "me"; label: string; href: string; icon: LucideIcon;
  pages: [string, string][];          // the main pages, shown as the section's page links
  also: string[];                     // other pages in this section; "/x/*" means every page under /x/
  groups?: Group[] };                 // the overview page, when the section has one

export const SECTIONS: Section[] = [
  { id: "today", label: "Today", href: "/", icon: House, pages: [["/", "Today"], ["/tracker", "Journal"], ["/coach", "Coach"], ["/experts", "Experts"]], also: ["/expert", "/experts/*"] },
  { id: "food", label: "Food", href: "/food", icon: Utensils,
    pages: [["/food", "Overview"], ["/nutrition", "Diary"], ["/scanner", "Log food"], ["/meal-plans", "Meal plans"], ["/recipes", "Recipes"]],
    also: ["/barcode", "/describe", "/food-library", "/fasting", "/habits", "/journal", "/tools", "/menu"],
    groups: [
      { title: "Log food", items: [
        { href: "/scanner", title: "Snap a photo", text: "Take a picture of your plate and check what it found.", icon: Camera },
        { href: "/barcode", title: "Scan a barcode", text: "Packaged food, with the label's own values.", icon: ScanBarcode },
        { href: "/describe", title: "Describe a meal", text: "Type or say what you ate, in your own words.", icon: MessageSquare },
        { href: "/food-library", title: "Search foods", text: "Find a food by name, including regional names.", icon: Search } ] },
      { title: "Your diary", items: [
        { href: "/nutrition", title: "Today's diary", text: "Your meals, targets and how the day is going.", icon: BookOpen },
        { href: "/fasting", title: "Fasting timer", text: "Start, pause and see your fasting window.", icon: Timer },
        { href: "/habits", title: "Habits and water", text: "Five-minute lessons on hunger, sleep and portions, and your water goal.", icon: Droplets } ] },
      { title: "Plan and cook", items: [
        { href: "/meal-plans", title: "Meal plans", text: "Plan the week's meals within your targets and budget.", icon: CalendarDays },
        { href: "/menu", title: "Eating out", text: "Photograph a menu and see which dishes fit your day.", icon: Utensils },
        { href: "/recipes", title: "Recipes", text: "Build a recipe and see its nutrition per serving.", icon: ChefHat },
        { href: "/tools?tab=pantry", title: "Pantry and shopping", text: "What you have, what's expiring, what to buy.", icon: ShoppingBasket },
        { href: "/tools", title: "Recipe import and smart tools", text: "Bring in a recipe from a link, plan within a budget.", icon: Wand2 } ] } ] },
  { id: "move", label: "Move", href: "/move", icon: Activity,
    pages: [["/move", "Overview"], ["/workouts/muscles", "By muscle"], ["/workouts/camera", "Camera"], ["/workouts/gps", "Record"], ["/workouts", "Workouts"]],
    also: ["/mind", "/yoga", "/workouts/*", "/activities", "/activities/*", "/segments", "/segments/*", "/weekly", "/programs", "/recovery", "/plan", "/sleep", "/classes", "/run-plan", "/routes", "/heatmap", "/live/*"],
    groups: [
      { title: "Train", items: [
        { href: "/classes", title: "Classes", text: "Follow your 3D coach: strength, HIIT, mobility and yoga, with every rep counted.", icon: Play },
        { href: "/workouts/muscles", title: "Plan by muscle", text: "Pick the muscles to train; get a plan that leaves out anything not suitable for your injuries.", icon: Search },
        { href: "/workouts/camera", title: "Camera workout and posture check", text: "Counts your reps and tells you, as you move, how to keep good posture.", icon: Camera },
        { href: "/workouts", title: "Your workouts", text: "Your sessions, sets and every workout you've done.", icon: Dumbbell },
        { href: "/tracker", title: "Journal", text: "Every workout and meal by day, month and year; add gym sessions and plan ahead.", icon: CalendarDays },
        { href: "/programs", title: "Programs", text: "Step-by-step plans that grow with you.", icon: ListChecks } ] },
      { title: "Mind and body", items: [
        { href: "/mind", title: "Calm mind", text: "A 10-second mood check-in, meditation courses, sleep stories and sounds, focus sounds and a kind companion.", icon: Brain },
        { href: "/yoga", title: "Yoga with posture score", text: "40 asanas step by step; the camera scores your pose out of 100 and helps you correct it.", icon: Flower2 },
        { href: "/yoga?tab=surya", title: "Surya Namaskar", text: "The 12-step sun salutation, guided or followed by the camera.", icon: Sun },
        { href: "/yoga?tab=breathing", title: "Breathing (pranayama)", text: "Anulom vilom, bhramari, box breathing and more, with a guide circle.", icon: Wind },
        { href: "/yoga?tab=meditation", title: "Meditation", text: "Guided or silent sessions of 3 to 20 minutes, in your language.", icon: Moon } ] },
      { title: "Outdoors", items: [
        { href: "/workouts/gps", title: "Record a route", text: "Run, walk, hike or ride with GPS.", icon: MapPin },
        { href: "/run-plan", title: "Running plans", text: "5 km to marathon, with pace targets and a voice that guides each run. It adapts to how your runs go.", icon: Target },
        { href: "/routes", title: "Route builder", text: "Draw a route on the map, see how far it is, and follow it on your next run.", icon: Route },
        { href: "/heatmap", title: "Your heatmap", text: "Every route you've recorded on one map: the streets you love light up.", icon: Flame },
        { href: "/activities", title: "Your activities", text: "Routes, splits and personal records.", icon: Footprints },
        { href: "/weekly", title: "Your weeks", text: "Weekly effort against the WHO guideline, and your fitness trend.", icon: CalendarDays },
        { href: "/segments", title: "Segments", text: "Your favourite stretches, timed on every run and ride.", icon: Flag } ] },
      { title: "Plan and recover", items: [
        { href: "/plan", title: "My 7-day plan", text: "A week of workouts that protects any injuries.", icon: CalendarDays },
        { href: "/recovery", title: "Recovery", text: "Which muscles are rested and ready.", icon: Moon },
        { href: "/sleep", title: "Sleep and readiness", text: "Your sleep score, today's readiness and a smart alarm.", icon: BedDouble } ] } ] },
  { id: "play", label: "Play", href: "/play", icon: Sparkles,
    pages: [["/play", "Quests"], ["/communities", "Community"], ["/feed", "Feed"], ["/events", "Events"], ["/challenges", "Challenges"]],
    also: ["/play/sports", "/challenges/*", "/events/*", "/c/*", "/u/*", "/moderation", "/accuracy", "/launch"] },
  { id: "me", label: "Me", href: "/me", icon: UserRound,
    pages: [["/me", "Overview"], ["/progress", "Progress"], ["/account", "Account"], ["/health", "My report"], ["/routine", "Reminders"]],
    also: ["/medicine", "/glucose", "/cycle", "/rings", "/recap", "/rewards", "/work", "/work/admin", "/partners", "/cycle/partner", "/health-connect", "/watch", "/premium", "/invoice", "/help", "/onboarding", "/guide", "/privacy", "/terms", "/credits", "/how-accurate", "/beta", "/body-preview", "/design", "/coach/clients", "/me/character", "/family", "/family/*"],
    groups: [
      { title: "You", items: [
        { href: "/account", title: "Account and profile", text: "Your name, password and what's saved to your account.", icon: UserRound },
        { href: "/health", title: "My report", text: "Your blood report, turned into food and exercise advice.", icon: FileHeart },
        { href: "/glucose", title: "Glucose and meals", text: "Readings from your sensor or meter next to your meals: see which foods spike you.", icon: Activity },
        { href: "/cycle", title: "Cycle", text: "Periods, symptoms and mood; your next period, fertile window and ideas for each phase. Private, with an optional PIN.", icon: CalendarHeart },
        { href: "/medicine", title: "Weight-loss medicine", text: "Doses, side effects and keeping muscle on Ozempic, Wegovy, Mounjaro and similar.", icon: Pill },
        { href: "/family", title: "Family", text: "Up to 5 people: Premium on one plan, a shared shopping list, the week's meals and safe child profiles.", icon: Users },
        { href: "/experts", title: "Coaches and dietitians", text: "Book a real expert whose qualifications we've checked. Chat, and share your progress if you choose.", icon: BadgeCheck },
        { href: "/rings", title: "Rings and streak", text: "Eat, Move and Mind rings that fill from what you log, a streak with freezes and rest days, and club leagues.", icon: Target },
        { href: "/recap", title: "Your recap", text: "Your month and your year in rings, meals and minutes, ready to share.", icon: CalendarHeart },
        { href: "/rewards", title: "Rewards", text: "Points from steps your phone counts, workouts and GPS walks, to spend on partner rewards.", icon: Gift },
        { href: "/work", title: "TrackCal at work", text: "Team challenges with your company. It sees group averages, never your own numbers.", icon: Building2 },
        { href: "/progress", title: "Progress", text: "Habits, training load and how each exercise is going.", icon: Trophy },
        { href: "/tracker", title: "Journal", text: "Every workout and meal by day, month and year, with your best days.", icon: CalendarDays },
        { href: "/me/character", title: "Your character", text: "Dress your 3D character, or start from a photo. New kit unlocks as you train.", icon: Sparkles },
        { href: "/onboarding", title: "About you", text: "Age, goals, injuries and food you eat. Change any time.", icon: ClipboardList } ] },
      { title: "Settings", items: [
        { href: "/routine", title: "Reminders", text: "Gentle nudges for water, meals, workouts and sleep.", icon: Bell },
        { href: "/watch", title: "Watch", text: "Today's calories on your wrist, workouts with heart rate and reps.", icon: Watch },
        { href: "/health-connect", title: "Health Connect", text: "Steps, sleep, heart rate, weight and glucose from your phone or watch, automatically.", icon: Smartphone },
        { href: "/premium", title: "Premium", text: "Longer history and extra coaching.", icon: Gem },
        { href: "/tools?tab=device", title: "This device and offline", text: "What works offline and what's stored here.", icon: HeartPulse } ] },
      { title: "Help", items: [
        { href: "/help", title: "Help", text: "How each feature works, in plain words.", icon: LifeBuoy },
        { href: "/guide", title: "Guided test drive", text: "Six small steps to try the app.", icon: Flag },
        { href: "/privacy", title: "Privacy", text: "What is stored, where, and how to delete it.", icon: ShieldCheck } ] } ] },
];

/** Pages a child profile never sees: the server refuses them too (services/family.adults_only). */
export const ADULT_ONLY = ["/feed", "/communities", "/events", "/challenges", "/experts", "/expert", "/coach/clients"];
export const adultOnly = (href: string) => ADULT_ONLY.some(p => href === p || href.startsWith(p + "/") || href.startsWith(p + "?"));

/** The section a page belongs to. */
export function sectionFor(path: string): Section | null {
  const match = (pattern: string) => pattern.endsWith("/*") ? path.startsWith(pattern.slice(0, -1)) : path === pattern;
  return SECTIONS.find(s => s.pages.some(([href]) => href === path)) ?? SECTIONS.find(s => s.also.some(match)) ?? null;
}

/** A friendly name for a page that is not one of its section's main pages, e.g. "Barcode". */
export function pageTitle(path: string): string | null {
  for (const s of SECTIONS) for (const g of s.groups ?? []) for (const d of g.items) if (d.href === path) return d.title;
  const named: Record<string, string> = { "/coach": "Coach", "/journal": "On this device", "/workouts/holds": "Holds", "/premium": "Premium", "/invoice": "Invoice", "/help": "Help",
    "/guide": "Test drive", "/terms": "Terms", "/credits": "Photo credits", "/body-preview": "Body preview", "/design": "Design", "/moderation": "Moderation", "/accuracy": "Accuracy", "/launch": "Launch room", "/how-accurate": "How accurate is TrackCal?", "/beta": "Become a beta tester", "/coach/clients": "Your clients", "/work/admin": "Run the company", "/partners": "Partner desk",
    "/expert": "Expert", "/experts/sessions": "My sessions", "/experts/chat": "Messages", "/experts/studio": "For experts", "/experts/admin": "Experts desk",
    "/family/join": "Join a family", "/family/code": "Sign in with a code" };
  return named[path] ?? null;
}

