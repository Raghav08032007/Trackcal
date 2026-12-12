// Calm mind (Phase 22): the multi-day courses, the sleep stories and the sounds. Every text here is original and short, so
// it reads well aloud in each language through the phone's own voice (lib/workout-coach.say); recorded voices are a later
// step (voice artists or licensed audio). Course ids and day counts match the server (services/mind.COURSES).
import { msg } from "./i18n";

export type CourseDay = { title: string; minutes: number; lines: string[] };
export type Course = { id: "calm-basics" | "sleep-better" | "stress-less"; title: string; about: string; tone: string; days: CourseDay[] };
export type Story = { id: "lighthouse" | "night-train" | "tea-garden"; title: string; about: string; sound: SoundId; tone: string; lines: string[] };
export type SoundId = "rain" | "ocean" | "wind" | "stream" | "fire" | "fan" | "brown" | "pink" | "white";

export const COURSES: Course[] = [
  { id: "calm-basics", title: msg("Calm basics"), about: msg("Five short days to learn to settle your mind."), tone: "teal", days: [
    { title: msg("Arriving"), minutes: 4, lines: [msg("Sit comfortably and let your eyes close, or rest them on the floor."), msg("Notice the weight of your body where it touches the chair or floor."),
      msg("Now notice your breath, just as it is. There is nothing to change."), msg("When your mind wanders, that is normal. Gently come back to the breath."), msg("Take one deeper breath, and slowly open your eyes.")] },
    { title: msg("Body scan"), minutes: 5, lines: [msg("Close your eyes and take three slow breaths."), msg("Bring your attention to your feet. Notice any warmth, coolness or tingling."),
      msg("Move slowly up through your legs, your belly and your chest."), msg("Notice your shoulders. Let them drop a little."), msg("Finally, soften your face: your jaw, your eyes, your forehead.")] },
    { title: msg("Counting breaths"), minutes: 5, lines: [msg("Breathe in, and silently count one as you breathe out."), msg("Count each out-breath, up to ten, then start again at one."),
      msg("If you lose count, smile and start again at one. That is the practice."), msg("Let the counting go now, and just rest with the breath.")] },
    { title: msg("Noticing thoughts"), minutes: 6, lines: [msg("Settle into your breath for a few moments."), msg("When a thought comes, quietly say to yourself: thinking."),
      msg("Picture each thought as a cloud passing across the sky."), msg("You don't have to follow the thought. Let it pass, and come back to the breath.")] },
    { title: msg("Kindness to yourself"), minutes: 6, lines: [msg("Place a hand on your chest and feel it rise and fall."), msg("Silently say: may I be calm. May I be kind to myself."),
      msg("Think of someone you care about, and wish them the same."), msg("Notice how you feel now. Carry a little of this into your day.")] } ] },
  { id: "sleep-better", title: msg("Sleep better"), about: msg("Five nights of gentle practices to wind down for sleep."), tone: "indigo", days: [
    { title: msg("Slow breathing"), minutes: 5, lines: [msg("Lie down and get comfortable. Let the bed hold you."), msg("Breathe in through your nose for a count of four."),
      msg("Breathe out slowly for a count of six."), msg("Keep this gentle rhythm. Longer out-breaths tell your body it is safe to rest.")] },
    { title: msg("Relax from toes to head"), minutes: 6, lines: [msg("Curl your toes tightly for a moment, then let them go."), msg("Tense your legs, hold, and release. Feel them grow heavy."),
      msg("Squeeze your hands into fists, then let them open."), msg("Lift your shoulders to your ears, then let them fall. Let your whole body sink.")] },
    { title: msg("Let the day go"), minutes: 5, lines: [msg("Think of one thing from today that went well, however small."), msg("If worries come, imagine writing each one on a note and putting it in a drawer until morning."),
      msg("The drawer is closed. Tomorrow you can open it. For now, there is only rest."), msg("Let your breath slow down by itself.")] },
    { title: msg("Counting down"), minutes: 5, lines: [msg("Imagine you are at the top of a gentle staircase with ten steps."), msg("With each out-breath, step down one step, and feel yourself sink deeper."),
      msg("Ten... nine... eight... each step softer and slower."), msg("At the bottom is a quiet, warm room, made just for sleep.")] },
    { title: msg("Your calm place"), minutes: 6, lines: [msg("Picture a place where you feel completely safe and calm."), msg("Notice what you can see there: the colours and the light."),
      msg("Notice the sounds, and the air on your skin."), msg("Stay here as long as you like. You can drift off whenever you are ready.")] } ] },
  { id: "stress-less", title: msg("Stress less"), about: msg("Three quick tools for busy, stressful days."), tone: "amber", days: [
    { title: msg("Box breathing"), minutes: 4, lines: [msg("Breathe in for four counts."), msg("Hold for four counts."), msg("Breathe out for four counts, then hold for four."),
      msg("Keep going round the box. Your heart rate will settle.")] },
    { title: msg("Five things"), minutes: 4, lines: [msg("Look around and name five things you can see."), msg("Now four things you can feel, like your feet on the floor."),
      msg("Three things you can hear, and two things you can smell."), msg("One slow breath. You are here, right now.")] },
    { title: msg("One thing at a time"), minutes: 5, lines: [msg("Think of everything on your mind, and choose just one thing that matters most."), msg("Picture yourself doing the first small step of it."),
      msg("The rest can wait. You only need to do one thing at a time."), msg("Breathe out slowly, and begin when you're ready.")] } ] },
];
export const COURSE_BY_ID = Object.fromEntries(COURSES.map(c => [c.id, c])) as Record<Course["id"], Course>;

export const STORIES: Story[] = [
  { id: "lighthouse", title: msg("The lighthouse keeper"), about: msg("A keeper and her light, by the sea."), sound: "ocean", tone: "indigo", lines: [
    msg("On a small island, far from any town, there stands an old white lighthouse."), msg("Every evening, the keeper climbs the winding stairs, one slow step at a time."),
    msg("At the top, she lights the great lamp, and its warm beam sweeps across the sea."), msg("The waves roll in, and roll out, and roll in again, never in a hurry."),
    msg("She makes a cup of tea and sits by the window, watching the light turn."), msg("Far away, a little boat sees the beam and knows the way home."),
    msg("The wind hums softly around the tower, like someone singing under their breath."), msg("Stars appear one by one, until the whole sky is full of them."),
    msg("The keeper wraps a blanket around her shoulders. Everything is as it should be."), msg("The light turns, and turns, keeping watch so that no one else has to."),
    msg("Her eyes grow heavy. The sea whispers. The lamp keeps its slow, steady rhythm."), msg("And you can rest too, knowing the light will shine all night long.")] },
  { id: "night-train", title: msg("The night train"), about: msg("Rocking gently through a rainy night."), sound: "rain", tone: "violet", lines: [
    msg("The night train leaves the city just after dark, with a long, soft whistle."), msg("You have a small cabin of your own, with a warm bed and a window."),
    msg("Rain taps gently on the glass as the lights of the city slide away."), msg("The carriage rocks from side to side, slowly, like a cradle."),
    msg("Outside, dark fields and sleeping villages pass by."), msg("Somewhere a station bell rings, far off, and then it is quiet again."),
    msg("The wheels keep their rhythm on the rails, steady and slow."), msg("The conductor walks softly down the corridor, dimming the lights."),
    msg("There is nowhere you need to be until morning. The train is doing all the work."), msg("Your pillow is cool, and the blanket is heavy and warm."),
    msg("The rain softens. The rocking slows. Each breath is a little longer."), msg("And the train carries you on through the night, towards a bright new morning.")] },
  { id: "tea-garden", title: msg("The tea garden"), about: msg("Mist, a stream and green hills at dusk."), sound: "stream", tone: "teal", lines: [
    msg("High in the hills, the evening mist settles over a quiet tea garden."), msg("Rows of green bushes curve along the slopes like soft waves."),
    msg("A small stream runs past the path, cool and clear over smooth stones."), msg("The pickers have gone home, and the last birds are calling goodnight."),
    msg("You walk slowly along the path, with nowhere in particular to go."), msg("The air smells of wet leaves and earth, fresh and clean."),
    msg("You find a wooden bench beside the stream and sit down."), msg("The water sings its gentle song, the same song it has sung for a hundred years."),
    msg("The mist wraps around the hills like a blanket being pulled up for the night."), msg("A lamp glows in a cottage window far below, small and golden."),
    msg("Your shoulders soften. Your hands rest in your lap. Your breathing slows."), msg("And the garden sleeps, and the stream flows on, and you can let go.")] },
];
export const STORY_BY_ID = Object.fromEntries(STORIES.map(s => [s.id, s])) as Record<Story["id"], Story>;

export const SOUNDS: { id: SoundId; name: string }[] = [
  { id: "rain", name: msg("Rain") }, { id: "ocean", name: msg("Ocean waves") }, { id: "wind", name: msg("Wind") }, { id: "stream", name: msg("Stream") },
  { id: "fire", name: msg("Fireplace") }, { id: "fan", name: msg("Fan") }, { id: "brown", name: msg("Brown noise") }, { id: "pink", name: msg("Pink noise") }, { id: "white", name: msg("White noise") },
];
export const SOUND_NAME = Object.fromEntries(SOUNDS.map(s => [s.id, s.name])) as Record<SoundId, string>;
export const FOCUS_SOUNDS: SoundId[] = ["brown", "pink", "rain", "stream", "fan", "white"];

/** When each line of a guided session is spoken: the first at once, the rest spread evenly, ending a minute before the close. */
export function lineTimes(day: CourseDay): number[] {
  const total = day.minutes * 60, span = Math.max(30, total - 60), step = day.lines.length > 1 ? span / (day.lines.length - 1) : 0;
  return day.lines.map((_, i) => Math.round(i * step));
}
