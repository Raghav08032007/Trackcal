// "Make my character from a photo" (src/lib/photo-look.ts): from the pose model's landmarks and the photo's pixels, skin and hair
// come from the face and, in a photo from head to toe, the top, shorts or trousers and shoes from the body. Each part needs its own
// landmarks clearly seen, and clothes only take colours this person has unlocked.
import { describe, expect, it } from "vitest";
import { HAIR, OUTFIT, SKIN, nearest, unlocked } from "@/lib/avatar-look";
import { dominant, readLook } from "@/lib/photo-look";

type Rgb = [number, number, number];
const W = 100, H = 200;
const NAVY: Rgb = [31, 47, 92], STRIPE: Rgb = [230, 180, 40], BEIGE: Rgb = [214, 198, 165], WHITE: Rgb = [245, 245, 245], SKIN_RGB: Rgb = [200, 150, 110], HAIR_RGB: Rgb = [30, 25, 20];

/** A drawn person: hair, face, a navy shirt with a yellow stripe, beige trousers and white shoes on a green wall. */
function photo(wallAboveHair = false) {
  const data = new Uint8ClampedArray(W * H * 4);
  const fill = (x0: number, y0: number, x1: number, y1: number, [r, g, b]: Rgb) => { for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { const i = (y * W + x) * 4; data[i] = r; data[i + 1] = g; data[i + 2] = b; data[i + 3] = 255; } };
  fill(0, 0, W, H, [120, 160, 120]);
  fill(40, 0, 60, 10, HAIR_RGB); fill(40, 10, 60, 28, SKIN_RGB);
  if (wallAboveHair) fill(0, 0, W, 6, [235, 235, 240]);   // a small head in a full-length photo: little hair, then the wall
  fill(30, 30, 70, 100, NAVY); fill(30, 50, 70, 55, STRIPE);
  fill(35, 100, 65, 185, BEIGE); fill(35, 185, 65, 200, WHITE);
  return { width: W, height: H, data };
}

/** The pose model's 33 landmarks (normalised); any not placed here are unseen. */
function pose(placed: Record<number, [number, number]>) {
  return Array.from({ length: 33 }, (_, i) => placed[i] ? { x: placed[i][0], y: placed[i][1], visibility: .99 } : { x: 0, y: 0, visibility: 0 });
}
const FACE = { 0: [.5, .1], 2: [.47, .09], 5: [.53, .09], 7: [.42, .1], 8: [.58, .1], 9: [.48, .12], 10: [.52, .12] } as Record<number, [number, number]>;
const BODY = { 11: [.35, .17], 12: [.65, .17], 23: [.4, .48], 24: [.6, .48], 25: [.41, .7], 26: [.59, .7], 29: [.4, .95], 30: [.6, .95], 31: [.45, .97], 32: [.55, .97] } as Record<number, [number, number]>;
const all = OUTFIT.map(o => o.color), atLevel = (level: number) => ({ all, open: OUTFIT.filter(o => unlocked(level, o.level)).map(o => o.color) });
const named = (color: string | null) => OUTFIT.find(o => o.color === color)?.name;

describe("making the character from a photo", () => {
  it("a photo from head to toe gives skin, hair, top, trousers and shoes", () => {
    const look = readLook(photo(), pose({ ...FACE, ...BODY }), atLevel(1))!;
    expect(look.skin).toBe(nearest(SKIN_RGB, SKIN));
    expect(look.hair).toBe(nearest(HAIR_RGB, HAIR));
    expect(named(look.top)).toBe("Navy");   // the stripe doesn't turn it yellow or green
    expect(named(look.shorts)).toBe("Beige");
    expect(named(look.shoes)).toBe("White");
    expect(look.later).toEqual([]);
  });

  it("takes the hair just above the forehead, not the wall behind a small head", () => {
    expect(readLook(photo(true), pose({ ...FACE, ...BODY }), atLevel(1))!.hair).toBe(nearest(HAIR_RGB, HAIR));
  });

  it("a selfie gives skin and hair only, never a guess at clothes", () => {
    expect(readLook(photo(), pose(FACE), atLevel(1))).toMatchObject({ top: null, shorts: null, shoes: null, skin: nearest(SKIN_RGB, SKIN) });
    expect(readLook(photo(), pose(FACE).slice(0, 11), atLevel(1))).toMatchObject({ top: null, skin: nearest(SKIN_RGB, SKIN) });
  });

  it("a half-length photo gives the top but not trousers or shoes", () => {
    const look = readLook(photo(), pose({ ...FACE, 11: BODY[11], 12: BODY[12], 23: BODY[23], 24: BODY[24] }), atLevel(1))!;
    expect(named(look.top)).toBe("Navy");
    expect([look.shorts, look.shoes]).toEqual([null, null]);
  });

  it("clothes still come through when the face isn't clear", () => {
    const look = readLook(photo(), pose(BODY), atLevel(1))!;
    expect([look.skin, look.hair]).toEqual([null, null]);
    expect(named(look.top)).toBe("Navy");
  });

  it("only picks colours already unlocked, and says when a closer one comes later", () => {
    const palette = { all, open: OUTFIT.filter(o => o.name !== "Navy").map(o => o.color) };
    const look = readLook(photo(), pose({ ...FACE, ...BODY }), palette)!;
    expect(palette.open).toContain(look.top);
    expect(look.later).toEqual(["top"]);
  });

  it("finds nobody in a photo without a face or shoulders", () => {
    expect(readLook(photo(), pose({}), atLevel(1))).toBeNull();
    expect(readLook(photo(), [], atLevel(1))).toBeNull();
  });

  it("everyday clothing colours are there from the start", () => {
    for (const name of ["Navy", "Grey", "Beige", "Brown", "Maroon"]) expect(OUTFIT.find(o => o.name === name)?.level, name).toBe(1);
  });
});

describe("the main colour of a patch", () => {
  it("is the colour most pixels share, not a mix", () => {
    const px: Rgb[] = [...Array(70).fill(NAVY), ...Array(30).fill(STRIPE)];
    expect(dominant(px)).toEqual(NAVY);
  });
  it("needs enough pixels to go on", () => expect(dominant([NAVY, NAVY])).toBeNull());
});
