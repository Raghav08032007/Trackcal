// Makes the photo-reading fixtures (tests/photo-look-accuracy.test.ts): the studio's own 3D character, rendered with known skin,
// hair and clothes, read by the pose model exactly as "Start from a photo of me" reads a photo (scaled to 640 px), then cropped to
// the person and the space around them, so the stored pixels are the ones the reader sees. No real people.
//
//   PLAYWRIGHT_CORE=<path to playwright-core> CHROME=<path to chrome> BASE_URL=http://127.0.0.1:3019 node tests/fixtures/photo-look/generate.mjs
//
// BASE_URL serves a production build with the API behind /api (the studio needs it), e.g. the Caddyfile with a test API.
import { writeFileSync } from "node:fs";
import { fileURLToPath, pathToFileURL } from "node:url";
import { gzipSync } from "node:zlib";
const { chromium } = (await import(process.env.PLAYWRIGHT_CORE ? pathToFileURL(`${process.env.PLAYWRIGHT_CORE}/index.js`).href : "playwright-core")).default;
const HERE = fileURLToPath(new URL(".", import.meta.url));
const BASE = process.env.BASE_URL || "http://127.0.0.1:3019";

const SKIN = ["#efc6a8", "#e4b08c", "#e0a982", "#c98e66", "#b0744e", "#8d5a3b", "#6b4129", "#4a2c1c"];
const HAIR = ["#1b1512", "#3b2418", "#5e3a22", "#8a5a33", "#b8864e", "#d9b77a", "#a33a2a", "#9a9a9a", "#e8e3da"];
const C = { Violet: "#3a1ed8", Black: "#111827", White: "#f4f4f5", Blue: "#2563eb", Navy: "#1f2f5c", Grey: "#6b7280", Beige: "#d6c6a5", Brown: "#6b4423", Maroon: "#7a1f2b" };
// [top, shorts, shoes]: the starting colours in many combinations, each skin tone and both characters.
const OUTFITS = [["Navy", "Beige", "White"], ["Maroon", "Black", "White"], ["White", "Blue", "Black"], ["Grey", "Navy", "Grey"], ["Black", "Grey", "White"],
  ["Blue", "Black", "Brown"], ["Violet", "White", "Black"], ["Brown", "Beige", "Black"], ["Grey", "Maroon", "White"], ["Beige", "Navy", "Brown"], ["Black", "Beige", "White"],
  ["Maroon", "Grey", "Black"], ["White", "Black", "White"], ["Navy", "Grey", "Black"], ["Brown", "Blue", "White"], ["Blue", "White", "Grey"]];
const looks = OUTFITS.map(([top, shorts, shoes], i) => ({
  name: `character-${String(i + 1).padStart(2, "0")}`, model: i % 2 ? "m" : "f",
  skin: i < 8 ? SKIN[i] : SKIN[15 - i], hair: i < 8 ? HAIR[i % 9] : HAIR[((i - 8) * 3 + 2) % 9], top: C[top], shorts: C[shorts], shoes: C[shoes],
}));
// What counts as right: the colour itself; black may read as charcoal and hair as a neighbouring shade (the render's lighting).
const dark = c => c === C.Black ? [C.Black, "#374151"] : [c];
const want = l => ({ top: dark(l.top), shorts: dark(l.shorts), shoes: dark(l.shoes),
  hair: [HAIR[HAIR.indexOf(l.hair) - 1], l.hair, HAIR[HAIR.indexOf(l.hair) + 1]].filter(Boolean) });

{
  const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
  for (const look of looks) {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 1100 }, reducedMotion: "reduce" });
    await ctx.addInitScript(l => { localStorage.setItem("trackcal:explore", "1"); localStorage.setItem("trackcal:avatar-look", JSON.stringify({ ...l, accessory: "none", onDemos: true })); },
      { model: look.model, skin: look.skin, hair: look.hair, top: look.top, shorts: look.shorts, shoes: look.shoes });
    const page = await ctx.newPage();
    await page.goto(`${BASE}/me/character`, { waitUntil: "networkidle", timeout: 90000 });
    await page.locator(".studio-preview canvas").waitFor({ timeout: 60000 });
    await page.waitForTimeout(7000);
    const shot = (await page.locator(".studio-preview").screenshot()).toString("base64");
    const read = await page.evaluate(async ({ shot }) => {
      const source = await createImageBitmap(new Blob([Uint8Array.from(atob(shot), c => c.charCodeAt(0))]));
      const canvas = (w, h) => { const c = document.createElement("canvas"); c.width = w; c.height = h; const x = c.getContext("2d", { willReadFrequently: true }); x.imageSmoothingQuality = "high"; return [c, x]; };
      const scale = Math.min(1, 640 / Math.max(source.width, source.height)), [big, bx] = canvas(Math.round(source.width * scale), Math.round(source.height * scale));
      bx.drawImage(source, 0, 0, big.width, big.height);
      const bitmap = await createImageBitmap(big), worker = new Worker("/pose-worker.js");
      const landmarks = await new Promise(done => { worker.onmessage = ({ data }) => { if (data.type === "ready") worker.postMessage({ type: "frame", bitmap, timestamp: 1, width: big.width, height: big.height }, [bitmap]); else if (data.type === "pose") done(data.landmarks?.[0] ?? null); else if (data.type === "error" || data.type === "skip") done(null); }; worker.postMessage({ type: "init", variant: "lite" }); });
      worker.terminate();
      if (!landmarks) return { landmarks: null };
      // The person, with room above the head for hair and beside it for the wall (the reader looks there), in the reader's pixels.
      const xs = landmarks.map(l => l.x * big.width), ys = landmarks.map(l => l.y * big.height), tall = Math.max(...ys) - Math.min(...ys);
      const x0 = Math.max(0, Math.floor(Math.min(...xs) - tall * .22)), x1 = Math.min(big.width, Math.ceil(Math.max(...xs) + tall * .22));
      const y0 = Math.max(0, Math.floor(Math.min(...ys) - tall * .16)), y1 = Math.min(big.height, Math.ceil(Math.max(...ys) + tall * .05));
      // Stored small: each value rounded to the middle of its step of 4 (at most 2 off, far below what tells colours apart), then
      // as the change from the pixel to its left (above, for the first of a row), which the test undoes.
      const w = x1 - x0, d = bx.getImageData(x0, y0, w, y1 - y0).data, q = [];
      for (let i = 0; i < d.length; i += 4) q.push(...[d[i], d[i + 1], d[i + 2]].map(v => Math.min(255, (v >> 2) * 4 + 2)));
      let delta = "";
      for (let i = 0; i < q.length; i++) delta += String.fromCharCode((q[i] - (i % (w * 3) >= 3 ? q[i - 3] : i >= w * 3 ? q[i - w * 3] : 0)) & 255);
      return { width: w, height: y1 - y0, rgbDelta: btoa(delta),
        landmarks: landmarks.map(l => ({ x: +((l.x * big.width - x0) / (x1 - x0)).toFixed(4), y: +((l.y * big.height - y0) / (y1 - y0)).toFixed(4), visibility: +(l.visibility ?? 1).toFixed(3) })) };
    }, { shot });
    if (!read.landmarks) throw Error(`${look.name}: the pose model found nobody`);
    writeFileSync(`${HERE}${look.name}.json.gz`, gzipSync(JSON.stringify({ name: look.name, set: look, want: want(look), ...read }), { level: 9 }));
    console.log(look.name, look.model, look.skin, `${read.width}x${read.height}`);
    await ctx.close();
  }
  await browser.close();
}
