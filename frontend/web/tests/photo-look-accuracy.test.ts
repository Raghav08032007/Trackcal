// How well "Start from a photo of me" reads clothes and hair, measured on 16 renders of the studio's own 3D character whose colours
// are known (tests/fixtures/photo-look, made by generate.mjs there; no real people): every skin tone, both characters, the starting
// colours in many combinations. The pose model's landmarks were recorded with each picture, so this runs without a browser.
// Skin isn't scored here: the 3D character's skin renders lighter than the swatch chosen, so its picture is not a fair answer.
import { describe, expect, it } from "vitest";
import fs from "node:fs";
import zlib from "node:zlib";
import { OUTFIT } from "@/lib/avatar-look";
import { readLook } from "@/lib/photo-look";

type Part = "hair" | "top" | "shorts" | "shoes";
type Fixture = { name: string; width: number; height: number; rgbDelta: string; landmarks: { x: number; y: number; visibility: number }[]; want: Record<Part, string[]> };
const DIR = "tests/fixtures/photo-look";
const fixtures: Fixture[] = fs.readdirSync(DIR).filter(f => f.endsWith(".json.gz")).sort().map(f => JSON.parse(zlib.gunzipSync(fs.readFileSync(`${DIR}/${f}`)).toString()));
const starting = OUTFIT.filter(o => o.level === 1).map(o => o.color), palette = { all: OUTFIT.map(o => o.color), open: starting };

function read(f: Fixture) {
  // Stored as the change from the pixel to the left (above, for the first of a row): see generate.mjs.
  const delta = Buffer.from(f.rgbDelta, "base64"), rgb = new Uint8Array(delta.length), row = f.width * 3;
  for (let i = 0; i < delta.length; i++) rgb[i] = (delta[i] + (i % row >= 3 ? rgb[i - 3] : i >= row ? rgb[i - row] : 0)) & 255;
  const data = new Uint8ClampedArray(f.width * f.height * 4);
  for (let i = 0, j = 0; i < rgb.length; i += 3) { data[j++] = rgb[i]; data[j++] = rgb[i + 1]; data[j++] = rgb[i + 2]; data[j++] = 255; }
  return readLook({ width: f.width, height: f.height, data }, f.landmarks, palette);
}

describe("reading a photo, measured", () => {
  const parts: Part[] = ["hair", "top", "shorts", "shoes"], right: Record<Part, number> = { hair: 0, top: 0, shorts: 0, shoes: 0 }, misses: string[] = [];
  for (const f of fixtures) {
    const look = read(f);
    for (const part of parts) {
      if (look?.[part] && f.want[part].includes(look[part]!)) right[part]++;
      else misses.push(`${f.name} ${part}: ${OUTFIT.find(o => o.color === look?.[part])?.name ?? look?.[part] ?? "none"}`);
    }
  }

  it("has its 16 characters, each with every part to find", () => {
    expect(fixtures).toHaveLength(16);
    for (const f of fixtures) expect(f.landmarks, f.name).toHaveLength(33);
  });

  it("gets at least 85% of hair and clothes right, and at least 3 in 4 of each part", () => {
    const total = parts.reduce((n, part) => n + right[part], 0);
    // Today: 57 of 64 (89%). The version before these renders were measured got 51 (80%).
    expect(total / (fixtures.length * parts.length), misses.join("; ")).toBeGreaterThanOrEqual(.85);
    for (const part of parts) expect(right[part] / fixtures.length, `${part}: ${misses.filter(m => m.includes(` ${part}:`)).join("; ")}`).toBeGreaterThanOrEqual(.75);
  });

  it("reads the same picture the same way every time", () => {
    for (const f of fixtures.slice(0, 3)) expect(read(f)).toEqual(read(f));
  });
});
