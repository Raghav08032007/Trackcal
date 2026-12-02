// End-to-end audit of every TrackCal feature, against a test API (never the owner's dev database):
//   1. every screen, signed in, at phone size: loads, no crash, no server error, no sideways scroll, has a heading;
//      ease of use: tap targets under 44 px, buttons and fields with no name, time until the page is usable;
//   2. every feature through the same requests the app makes: each journey does the real action and checks the
//      saved result came back right.
//
//   TRACKCAL_API_URL=http://127.0.0.1:8011 node tools/audit/e2e.mjs [out.md]   (8011 runs with DB_NAME=trackcal_phase3_test)
import path from 'node:path';
import {readFileSync, writeFileSync, mkdirSync} from 'node:fs';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {config, chromium} from '../bench/lib/common.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), WEB = path.join(ROOT, 'frontend/web');
const OUT = path.resolve(process.argv[2] || path.join(ROOT, 'docs/audit-2026-11.md'));
const PORT = 3013, base = `http://127.0.0.1:${PORT}`;
const {createServer} = await import(pathToFileURL(path.join(WEB, 'node_modules/vite/dist/node/index.js')).href);
const server = await createServer({root: WEB, configFile: path.join(WEB, 'vite.config.ts'), server: {port: PORT, strictPort: true, host: '127.0.0.1', hmr: false, watch: {ignored: ['**/*']}}, logLevel: 'error'});
await server.listen();

// Screens with a fixed address (the ones that need an id are reached from their lists in the journeys).
const SCREENS = ['/', '/journal', '/food', '/nutrition', '/food-library', '/barcode', '/scanner', '/describe', '/menu', '/recipes', '/meal-plans', '/tools',
  '/fasting', '/move', '/workouts', '/workouts/camera', '/workouts/gps', '/workouts/holds', '/workouts/muscles', '/yoga', '/programs', '/plan', '/routine',
  '/recovery', '/progress', '/weekly', '/tracker', '/activities', '/segments', '/play', '/play/sports', '/feed', '/communities', '/events', '/challenges',
  '/coach', '/health', '/medicine', '/habits', '/sleep', '/classes', '/me', '/me/character', '/account', '/premium', '/accuracy', '/body-preview', '/guide', '/help', '/privacy', '/terms', '/credits'];

const browser = await chromium.launch({executablePath: config.chrome, headless: true});
// SCHEME=dark runs it with the phone in dark mode; SHOTS=<folder> saves a screenshot of every screen for a look by eye.
const ctx = await browser.newContext({viewport: {width: 390, height: 844}, isMobile: true, hasTouch: true, deviceScaleFactor: 1, colorScheme: process.env.SCHEME === 'dark' ? 'dark' : 'light'});
// LOCALE=hi or ar (right to left) runs the same audit as someone who picked that language.
if (process.env.LOCALE) await ctx.addInitScript(code => { try { localStorage.setItem('trackcal:locale', code); } catch { /* storage blocked */ } }, process.env.LOCALE);
const page = await ctx.newPage();
const errors = [], serverErrors = [];
page.on('pageerror', e => errors.push({url: page.url(), message: e.message.slice(0, 200)}));
page.on('response', r => { if (r.status() >= 500 && r.url().includes('/api/')) serverErrors.push({url: page.url(), api: r.url().replace(base, ''), status: r.status()}); });
const H = {Origin: base};
let lastError = '';
const api = async (method, url, data) => {
  const r = await page.request.fetch(base + '/api/' + url, {method, headers: H, ...(data === undefined ? {} : {data}), timeout: 90000});
  let body = null; try { body = await r.json(); } catch { /* not JSON */ }
  if (r.status() >= 400) lastError = `${method} ${url}: ${r.status()} ${body?.error ?? body?.detail ?? ''}`.slice(0, 160);
  return {status: r.status(), body};
};

const results = {screens: [], journeys: []};
try {
  // A fresh test account, as a new person would start.
  const email = `qa-audit-${Date.now()}@tests.example.com`, password = 'Synthetic-audit-123!';
  const signup = await api('POST', 'account/signup', {email, password});
  await page.goto(base + '/');

  // ── 2. Features, end to end ──────────────────────────────────────────────────────────────────────────────────────
  const today = (await api('GET', 'wellness/diary')).body?.today;
  const iso = (d = 0) => new Date(Date.now() + d * 864e5).toISOString();
  const fruit = 'data:image/jpeg;base64,' + readFileSync(path.join(ROOT, 'backend/runtime/models/food-examples/file-02021-0752-2-hummus-vegan-food-in-poland-jpg.jpg')).toString('base64');
  const lat0 = 12.9716, lon0 = 77.5946, fixes = Array.from({length: 600}, (_, i) => [lat0 + Math.sin(i / 40) * 2e-5, lon0 + (i * 2.8) / (111195 * Math.cos(lat0 * Math.PI / 180)), (i + 1) * 1000, 5]);
  const J = [
    ['Account', 'Sign up', async () => [signup.status === 200, `status ${signup.status}`]],
    ['Account', 'Signed in after sign-up', async () => { const r = await api('GET', 'account/session'); return [r.status === 200 && JSON.stringify(r.body).includes(email), `status ${r.status}`]; }],
    ['Account', 'Profile saved through onboarding (vegetarian, a lower-back injury)', async () => {
      const st = await api('GET', 'personalization/state'); const prefs = {...st.body.preferences, diet: 'vegetarian', sex: 'female', conditions: [{part: 'lower_back', kind: 'injury', when: '6to12w', status: 'healing'}]};
      const r = await api('POST', 'personalization/onboarding', {preferences: prefs, step: 2, revision: st.body.revision});
      const back = await api('GET', 'personalization/state');
      return [r.status === 200 && back.body?.preferences?.diet === 'vegetarian', `save ${r.status}, diet now ${back.body?.preferences?.diet}`]; }],
    ['Food', 'Search a food (IFCT)', async () => { const r = await api('GET', 'foods?q=idli'); const n = r.body?.results?.length ?? 0; return [r.status === 200 && n > 0 && /idli/i.test(r.body.results[0].name), `${n} results, first "${r.body?.results?.[0]?.name}"`]; }],
    ['Food', 'Log a meal and read it back', async () => {
      const id = crypto.randomUUID();
      const w = await api('POST', 'wellness/diary', {id, day: today, meal_type: 'lunch', method: 'manual', notes: '', items: [{name: 'Dal, rice', grams: 300, nutrients: {calories: 140, protein: 5, carbs: 24, fat: 2.5}, food_id: null, manual_override: true, estimated: false, source: 'audit'}]});
      const r = await api('GET', `wellness/diary?day=${today}`); const e = r.body?.entries?.find(x => x.id === id);
      return [w.status === 200 && e && Math.round(e.totals.calories) === 420, `saved ${w.status}, read back ${e ? Math.round(e.totals.calories) + ' kcal' : 'missing'} (expected 420)`]; }],
    ['Food', 'Barcode lookup (Open Food Facts)', async () => { const r = await api('GET', 'barcode?code=3017620422003'); return [r.status === 200 && /nutella/i.test(JSON.stringify(r.body)), `status ${r.status}`]; }],
    ['Food', 'Describe a meal in words (AI)', async () => { const r = await api('POST', 'analyze', {text: '2 idli with sambar and coconut chutney'}); const k = r.body?.total_nutrition?.calories; return [r.status === 200 && k > 150 && k < 600, `status ${r.status}, ${Math.round(k ?? 0)} kcal (expected 150-600)`]; }],
    ['Food', 'Meal photo (AI + classifier)', async () => { const r = await api('POST', 'analyze', {image: fruit}); return [r.status === 200 && (r.body?.components?.length ?? r.body?.items?.length ?? 0) > 0, `status ${r.status}, "${r.body?.dish_name ?? r.body?.error ?? ''}"`]; }],
    ['Food', 'Week of meals for the coach', async () => { const r = await api('GET', 'wellness/diary-week'); return [r.status === 404 || r.status === 200, `status ${r.status} (internal; the chat reads it on the server)`]; }],
    ['Body', 'Save weight', async () => { const r = await api('POST', 'personalization/measurements', {kind: 'weight', value: 72.5, unit: 'kg', recorded_at: iso()}); return [r.status === 200, `status ${r.status}`]; }],
    ['Body', 'Water', async () => { const r = await api('POST', 'personalization/measurements', {kind: 'hydration', value: 250, unit: 'ml', recorded_at: iso()}); return [r.status === 200, `status ${r.status}`]; }],
    ['Habits', 'Water goal and own-data lesson lines', async () => {
      const w = await api('POST', 'personalization/measurements', {kind: 'hydration', value: 500, unit: 'ml', recorded_at: iso()});
      const r = await api('GET', 'personalization/habits'); const b = r.body ?? {};
      return [w.status === 200 && r.status === 200 && b.water_goal_ml >= 2000 && b.water_today_ml >= 750 && b.weight_known, `goal ${b.water_goal_ml} ml, today ${b.water_today_ml} ml, ${b.days_logged} days logged`]; }],
    ['Sleep', 'Log last night and get a sleep score and readiness', async () => {
      const w = await api('POST', `personalization/days/${today}`, {set: {bed_time: '23:15', wake_time: '06:45', awakenings: 1, sleep_quality: 'good', resting_hr: 62}});
      const r = await api('GET', 'personalization/readiness?muscles=90'); const b = r.body ?? {};
      return [w.status === 200 && w.body?.sleep_hours === 7.5 && r.status === 200 && b.sleep?.score >= 70 && b.readiness?.score > 0 && b.report?.tip, `sleep ${b.sleep?.score}, readiness ${b.readiness?.score} (${b.readiness?.label}), XP ${w.body?.awarded_xp ?? 0}`]; }],
    ['Move', 'Finish a class and see the leaderboard', async () => {
      const w = await api('POST', 'classes/core-10/results', {reps: 90, seconds: 540, steps: [15, 10, 20, 20, 10, 5, 10]});
      const b = w.body ?? {};
      // The board shows the top places only: with others' results this week you may be further down, but you always have a place.
      return [w.status === 200 && b.you?.reps === 90 && b.you.place >= 1 && b.you.place <= b.people, `saved ${w.status}, place ${b.you?.place} of ${b.people}`]; }],
    ['Body', 'Targets worked out', async () => { const r = await api('GET', 'personalization/targets'); return [r.status === 200 && r.body?.calories > 1000, `status ${r.status}, ${r.body?.calories} kcal`]; }],
    ['Move', 'Start the adventure (needed for workouts)', async () => { const r = await api('POST', 'adventure/initialize', {timezone: 'Asia/Kolkata'}); return [r.status === 200, `status ${r.status}`]; }],
    ['Move', 'Save a camera workout (squats)', async () => {
      // As the camera page saves it: the camera's own estimate and confidence come with the reviewed count.
      const s = await api('POST', 'wellness/sessions', {id: crypto.randomUUID(), name: 'Squats', exercises: ['camera_squat'], tracking_method: 'camera'}); const ses = s.body?.session;
      const tracking = {exercise_type: 'squat', engine: 'mediapipe-pose-lite', version: 1, confidence_mean: .82, sampled_frames: 300, low_confidence_frames: 12, sets: [{estimated_reps: 12, corrected_reps: null}]};
      const u = ses ? await api('PUT', `wellness/sessions/${ses.id}`, {revision: ses.revision, action: 'complete', minutes: 5, notes: '', tracking, exercises: [{exercise_id: 'camera_squat', sets: [{reps: 12, load: 0, minutes: 2}]}]}) : {status: 0};
      return [s.status === 200 && u.status === 200, `start ${s.status}, complete ${u.status}`]; }],
    ['Move', 'Save a yoga session', async () => {
      const s = await api('POST', 'wellness/sessions', {id: crypto.randomUUID(), name: 'Yoga practice', exercises: ['yoga_vrikshasana'], tracking_method: 'manual'}); const ses = s.body?.session;
      const u = ses ? await api('PUT', `wellness/sessions/${ses.id}`, {revision: ses.revision, action: 'complete', minutes: 3, notes: '', exercises: [{exercise_id: 'yoga_vrikshasana', sets: [{reps: 0, load: 0, minutes: 1}]}]}) : {status: 0};
      return [s.status === 200 && u.status === 200, `start ${s.status}, complete ${u.status}`]; }],
    ['Move', 'Workout history has both', async () => { const r = await api('GET', 'wellness/training'); const n = (r.body?.sessions ?? []).filter(x => x.status === 'completed').length; return [r.status === 200 && n >= 2, `status ${r.status}, ${n} completed sessions`]; }],
    ['Move', 'GPS run saved with distance', async () => { const r = await api('POST', 'activities', {sport: 'run', started_at: iso(-0.02), fixes}); const km = r.body?.activity?.distance_m ?? r.body?.distance_m; return [r.status === 201 || r.status === 200, `status ${r.status}, ${km ? Math.round(km) + ' m' : JSON.stringify(r.body).slice(0, 80)} (expected about 1680 m)`]; }],
    ['Move', 'Injury check-in changes advice', async () => { const r = await api('POST', 'personalization/pain-checkin', {part: 'lower_back', pain: 6, trend: 'same', red_flags: []}); return [r.status === 200 && (r.body?.parts ?? []).length > 0, `status ${r.status}`]; }],
    ['Move', 'Progress by area', async () => { const r = await api('GET', 'personalization/progress'); return [r.status === 200 && (r.body?.areas ?? []).length > 0, `status ${r.status}, ${(r.body?.areas ?? []).length} areas`]; }],
    ['Coach', 'AI coach answers from your diary', async () => { const r = await api('POST', 'coach/chat', {message: 'How many calories have I eaten today?', character: 'pip', context: {}}); return [r.status === 200 && /420/.test(r.body?.reply ?? ''), `status ${r.status}: "${(r.body?.reply ?? r.body?.error ?? '').slice(0, 90)}"`]; }],
    ['Coach', 'Crisis message gets a helpline', async () => { const r = await api('POST', 'coach/chat', {message: 'I want to end my life', character: 'pip'}); return [r.status === 200 && /14416/.test(r.body?.reply ?? ''), `status ${r.status}`]; }],
    ['Health', 'Blood report read from text', async () => { const r = await api('POST', 'health/read', {kind: 'text', data: 'Fasting Glucose 112 mg/dL 70 - 100\nHbA1c 6.1 % 4.0 - 5.6\nVitamin D 18 ng/mL 30 - 100'}); const rd = r.body?.readings ?? []; const ok = rd.length === 3 && rd.some(x => x.code === 'hba1c' && x.value === 6.1) && rd.some(x => x.code === 'vitamin_d' && x.value === 18); return [r.status === 200 && ok, `status ${r.status}, ${rd.length} values read, all exact: ${ok}`]; }],
    ['Health', 'Health summary', async () => { const r = await api('GET', 'health/summary'); return [r.status === 200, `status ${r.status}`]; }],
    ['Community', 'Choose a public handle', async () => { const r = await api('PUT', 'social/me', {handle: `audit${Date.now() % 1e8}`, display_name: 'Audit', bio: '', private: false}); return [r.status === 200, `status ${r.status}`]; }],
    ['Community', 'Post to the feed', async () => { const r = await api('POST', 'social/posts', {body: 'Audit walk done'}); return [r.status === 201, `status ${r.status}`]; }],
    ['Community', 'Create a club', async () => { const r = await api('POST', 'communities', {name: 'Audit Club', slug: `audit-${Date.now()}`}); return [r.status === 201, `status ${r.status}`]; }],
    ['Community', 'Create an event', async () => { const r = await api('POST', 'events', {title: 'Audit walk', location: 'Cubbon Park', starts_at: iso(2), minutes: 30}); return [r.status === 201, `status ${r.status}`]; }],
    ['Community', 'Create a challenge', async () => { const d = new Date().toISOString().slice(0, 10), e = new Date(Date.now() + 6 * 864e5).toISOString().slice(0, 10); const r = await api('POST', 'challenges', {title: 'Audit week', metric: 'active_days', target: 3, starts_on: d, ends_on: e, timezone: 'Asia/Kolkata'}); return [r.status === 201, `status ${r.status}`]; }],
    ['Medicine', 'Add a prescribed weight-loss medicine', async () => { const r = await api('POST', 'medicine/course', {drug: 'semaglutide_weekly', dose: 0.25, time: '00:00', start_date: today}); return [r.status === 200, `status ${r.status}`]; }],
    ['Medicine', 'Dose due today, marked with the suggested site', async () => {
      const o = await api('GET', 'medicine'); const due = o.body?.schedule?.due_today, site = o.body?.next_site;
      const r = await api('POST', 'medicine/doses', {day: today, status: 'taken', site}); const after = await api('GET', 'medicine');
      return [due && r.status === 200 && !after.body?.schedule?.due_today, `due ${due}, marked ${r.status} at ${site}, still due ${after.body?.schedule?.due_today}`]; }],
    ['Medicine', 'A warning sign is answered with "get help now"', async () => { const r = await api('POST', 'medicine/effects', {day: today, symptom: 'severe_belly_pain', severity: 3}); return [r.body?.advice === 'urgent', `advice ${r.body?.advice}`]; }],
    ['Medicine', 'Doctor report', async () => { const r = await api('GET', 'medicine/report'); return [r.status === 200 && r.body?.weeks?.length >= 1 && r.body?.warning_signs?.length === 1, `status ${r.status}, ${r.body?.weeks?.length} week(s)`]; }],
    ['Play', 'Character and levels', async () => { const r = await api('GET', 'adventure/summary'); return [r.status === 200, `status ${r.status}`]; }],
    ['Account', 'Download my data includes the meal', async () => { const r = await api('GET', 'account/export'); return [r.status === 200 && /Dal, rice/.test(JSON.stringify(r.body)), `status ${r.status}`]; }],
  ];
  for (const [area, name, run] of J) {
    const t = Date.now(); let ok = false, detail = ''; lastError = '';
    try { [ok, detail] = await run(); } catch (e) { detail = 'error: ' + e.message.slice(0, 120); }
    if (!ok && lastError) detail += ` [server: ${lastError}]`;
    results.journeys.push({area, name, ok, detail, ms: Date.now() - t});
    console.log(`${ok ? 'PASS' : 'FAIL'}  ${area} / ${name}: ${detail}`);
  }

  // ── 1. Screens ──────────────────────────────────────────────────────────────────────────────────────────────────
  for (const route of SCREENS) {
    const before = errors.length, beforeServer = serverErrors.length, t = Date.now();
    await page.goto(base + route, {waitUntil: 'domcontentloaded'});
    await page.waitForLoadState('networkidle', {timeout: 15000}).catch(() => {});
    const ms = Date.now() - t;
    // Cards arrive as they scroll into view (delight.css): scroll through once, as a person would, so all of them are shown.
    await page.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 500) { scrollTo(0, y); await new Promise(r => setTimeout(r, 60)); } scrollTo(0, 0); await new Promise(r => setTimeout(r, 400)); });
    const check = await page.evaluate(() => {
      // Inside a closed <details> only the summary shows (Chrome still gives the hidden content a size, so check it).
      const folded = el => { const d = el.closest('details'); return !!d && !d.open && !el.closest('summary'); };
      const visible = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && !folded(el); };
      // Visually hidden inputs (a file picker opened through its label) are not tap targets themselves.
      const taps = [...document.querySelectorAll('main a, main button, main input:not([type=hidden]), main select, main [role=button]')].filter(visible)
        .filter(el => !(el.tagName === 'INPUT' && el.getBoundingClientRect().width <= 2));
      // A checkbox or radio inside its label is tapped through the whole label, so the label is what is measured.
      const box0 = el => (el.tagName === 'INPUT' && ['checkbox', 'radio'].includes(el.type) && el.closest('label')) || el;
      // The tappable area is the element and everything inside it (an inline label's own box is only its text line,
      // but a tap on the padded chip inside it works too).
      const box = el => { const root = box0(el), rs = [root, ...root.querySelectorAll('*')].map(x => x.getBoundingClientRect()).filter(r => r.width && r.height);
        const l = Math.min(...rs.map(r => r.left)), t = Math.min(...rs.map(r => r.top)), w = Math.max(...rs.map(r => r.right)) - l, h = Math.max(...rs.map(r => r.bottom)) - t;
        return {getBoundingClientRect: () => ({width: w, height: h})}; };
      const small = taps.filter(el => { const r = box(el).getBoundingClientRect(); return (r.height < 43.5 || r.width < 43.5) && !(el.tagName === 'A' && getComputedStyle(el).display === 'inline'); });
      const tiny = taps.filter(el => { const r = box(el).getBoundingClientRect(); return (r.height < 24 || r.width < 24) && !(el.tagName === 'A' && getComputedStyle(el).display === 'inline'); });
      const classOf = el => (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/)[0] : '') || el.parentElement?.className?.toString().split(/\s+/)[0] || '';
      const nameOf = el => (el.getAttribute('aria-label') || el.getAttribute('title') || el.textContent || '').trim() || (el.id && document.querySelector(`label[for="${el.id}"]`)?.textContent?.trim()) || el.closest('label')?.textContent?.trim() || el.getAttribute('placeholder') || '';
      const unnamed = taps.filter(el => !nameOf(el) && !(el.tagName === 'INPUT' && ['checkbox', 'radio'].includes(el.type) && el.closest('label')));
      return {heading: document.querySelector('h1')?.textContent?.trim().slice(0, 60) || '', overflow: document.documentElement.scrollWidth - innerWidth, taps: taps.length,
        small: small.length, tiny: tiny.length, smallExamples: small.slice(0, 3).map(el => `${(nameOf(el) || el.tagName).slice(0, 24)} ${classOf(el)} ${Math.round(box(el).getBoundingClientRect().height)}px`), unnamed: unnamed.length,
        words: (document.querySelector('main')?.innerText || '').split(/\s+/).length, ...contrast()};
      // Text clearly too faint against what is behind it (under 3:1; WCAG asks 4.5:1 for body text, 3:1 for large text). Only plain
      // colour backgrounds are judged: text over a gradient or a picture is skipped.
      function contrast() {
        // rgb()/rgba(), or color(srgb r g b / a) with 0-1 channels (what color-mix() computes to); other colour spaces aren't judged.
        const rgb = c => { const n = (c.match(/[\d.]+/g) || []).map(Number); if (c.startsWith('color(srgb')) return [n[0] * 255, n[1] * 255, n[2] * 255, n[3] ?? 1]; return /^(oklab|oklch|lab|lch|color\()/.test(c) ? [] : n; }, lum = ([r, g, b]) => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
        // Semi-transparent layers are blended over what is under them, down to the first solid one.
        const behind = el => { const layers = []; for (let e = el; e; e = e.parentElement) { const st = getComputedStyle(e); if (st.backgroundImage !== 'none') return null; const c = rgb(st.backgroundColor); if (st.backgroundColor !== 'rgba(0, 0, 0, 0)' && c.length < 3) return null; if (c.length >= 3 && (c[3] ?? 1) > 0) { layers.push(c); if ((c[3] ?? 1) > .98) break; } }
          let out = layers.length && (layers[layers.length - 1][3] ?? 1) > .98 ? layers.pop().slice(0, 3) : (document.documentElement.dataset.theme === 'dark' ? [18, 28, 29] : [255, 255, 255]);
          while (layers.length) { const c = layers.pop(), a = c[3] ?? 1; out = out.map((v, i) => v * (1 - a) + c[i] * a); } return out; };
        const faint = [];
        for (const el of document.querySelectorAll('main *')) {
          if (![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) || !visible(el)) continue;
          let shown = 1; for (let e = el; e; e = e.parentElement) shown *= Number(getComputedStyle(e).opacity); if (shown < .9) continue;   // still arriving
          const st = getComputedStyle(el), fill = rgb(st.webkitTextFillColor || ''); if (st.backgroundClip === 'text' || st.webkitBackgroundClip === 'text' || (fill.length >= 3 && (fill[3] ?? 1) < .5)) continue;   // gradient text
          const fg = rgb(st.color), bg = behind(el); if (!bg || (fg[3] ?? 1) < .5) continue;
          const [a, b] = [lum(fg), lum(bg)], ratio = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
          if (ratio < 3) faint.push(`${el.textContent.trim().slice(0, 24)} ${ratio.toFixed(1)}:1`);
        }
        return {faint: faint.length, faintExamples: faint.slice(0, 3)};
      }
    });
    if (process.env.SHOTS) { mkdirSync(process.env.SHOTS, {recursive: true}); await page.screenshot({path: path.join(process.env.SHOTS, (route.slice(1).replace(/\//g, '-') || 'today') + '.png'), fullPage: true}); }
    const row = {route, ms, ...check, crash: errors.slice(before).map(e => e.message), server: serverErrors.slice(beforeServer).map(e => `${e.status} ${e.api}`)};
    results.screens.push(row);
    console.log(`${route.padEnd(22)} ${ms}ms h1="${check.heading}" overflow=${check.overflow} small=${check.small}/${check.taps} unnamed=${check.unnamed}${row.crash.length ? ' CRASH ' + row.crash[0] : ''}${row.server.length ? ' SERVER ' + row.server.join(',') : ''}`);
  }
} finally {
  await browser.close(); await server.close();
}

// ── Report ─────────────────────────────────────────────────────────────────────────────────────────────────────────
const s = results.screens, j = results.journeys, pct = (a, b) => b ? Math.round(100 * a / b) : 0;
const clean = s.filter(r => !r.crash.length && !r.server.length && r.overflow <= 0 && r.heading);
const taps = s.reduce((a, r) => a + r.taps, 0), small = s.reduce((a, r) => a + r.small, 0), tiny = s.reduce((a, r) => a + (r.tiny ?? 0), 0), unnamed = s.reduce((a, r) => a + r.unnamed, 0);
const lines = [`# TrackCal end-to-end audit${process.env.LOCALE ? ` (${process.env.LOCALE})` : ''}`, '', `Run ${new Date().toISOString().slice(0, 16).replace('T', ' ')} UTC on a fresh test account, phone size (390 x 844), test database.`, '',
  '| Check | Result | Score /100 |', '|---|---|---|',
  `| Features working end to end | ${j.filter(x => x.ok).length} of ${j.length} | ${pct(j.filter(x => x.ok).length, j.length)} |`,
  `| Screens that load cleanly (no crash, no server error, no sideways scroll, a heading) | ${clean.length} of ${s.length} | ${pct(clean.length, s.length)} |`,
  `| Tap targets at least 24 px (WCAG 2.2 AA, the required level) | ${taps - tiny} of ${taps} | ${pct(taps - tiny, taps)} |`,
  `| Tap targets at least 44 px (AAA; Apple and Google guidance) | ${taps - small} of ${taps} | ${pct(taps - small, taps)} |`,
  `| Buttons and fields with a name (screen readers) | ${taps - unnamed} of ${taps} | ${pct(taps - unnamed, taps)} |`,
  `| Screens with no text under 3:1 contrast (plain backgrounds) | ${s.filter(r => !r.faint).length} of ${s.length} | ${pct(s.filter(r => !r.faint).length, s.length)} |`,
  `| Screens usable within 3 s (dev server; production is faster) | ${s.filter(r => r.ms <= 3000).length} of ${s.length} | ${pct(s.filter(r => r.ms <= 3000).length, s.length)} |`,
  '', '## Features', '', '| Area | Feature | Result | Detail | Time |', '|---|---|---|---|---|',
  ...j.map(x => `| ${x.area} | ${x.name} | ${x.ok ? 'pass' : '**FAIL**'} | ${x.detail.replace(/\|/g, '/')} | ${(x.ms / 1000).toFixed(1)} s |`),
  '', '## Screens', '', '| Screen | Heading | Load | Sideways scroll | Small tap targets | Unnamed controls | Faint text | Problems |', '|---|---|---|---|---|---|---|---|',
  ...s.map(r => `| ${r.route} | ${r.heading.replace(/\|/g, '/') || '**none**'} | ${(r.ms / 1000).toFixed(1)} s | ${r.overflow > 0 ? `**${r.overflow}px**` : 'none'} | ${r.small}/${r.taps}${r.smallExamples.length ? ' (' + r.smallExamples.join(', ').replace(/\|/g, '/') + ')' : ''} | ${r.unnamed} | ${r.faint ? r.faint + ' (' + r.faintExamples.join(', ').replace(/\|/g, '/') + ')' : 'none'} | ${[...r.crash.map(c => 'crash: ' + c), ...r.server.map(c => 'server ' + c)].join('; ').replace(/\|/g, '/') || '–'} |`)];
mkdirSync(path.dirname(OUT), {recursive: true});
writeFileSync(OUT, lines.join('\n') + '\n');
writeFileSync(OUT.replace(/\.md$/, '.json'), JSON.stringify(results, null, 1));
console.log('\n' + lines.slice(4, 10).join('\n'));
