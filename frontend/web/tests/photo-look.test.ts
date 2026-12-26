// "Make my character from a photo" (src/lib/photo-look.ts): from the pose model's landmarks and the photo's pixels, skin and hair
// come from the face and, in a photo from head to toe, the top, shorts or trousers and shoes from the body. Each part needs its own
// landmarks clearly seen, and clothes only take colours this person has unlocked.
import { describe, expect, it } from "vitest";
import { HAIR, OUTFIT, SKIN, lab, nearest, unlocked } from "@/lib/avatar-look";
import { dominant, readLook } from "@/lib/photo-look";

type Rgb = [number, number, number];
const W = 100, H = 200;
const NAVY: Rgb = [31, 47, 92], STRIPE: Rgb = [230, 180, 40], BEIGE: Rgb = [214, 198, 165], WHITE: Rgb = [245, 245, 245], SKIN_RGB: Rgb = [200, 150, 110], HAIR_RGB: Rgb = [30, 25, 20];

const WALL: Rgb = [235, 235, 240];
type Drawn = { wallAboveHair?: boolean; wall?: Rgb; hair?: Rgb | null; skin?: Rgb; litForehead?: Rgb; armsAcross?: boolean };
/** A drawn person: hair, face, a navy shirt with a yellow stripe, beige trousers and white shoes on a green wall. */
function photo(wallAboveHair: boolean | Drawn = false) {
  const o: Drawn = typeof wallAboveHair === "boolean" ? { wallAboveHair } : wallAboveHair, skin = o.skin ?? SKIN_RGB;
  const data = new Uint8ClampedArray(W * H * 4);
  const fill = (x0: number, y0: number, x1: number, y1: number, [r, g, b]: Rgb) => { for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { const i = (y * W + x) * 4; data[i] = r; data[i + 1] = g; data[i + 2] = b; data[i + 3] = 255; } };
  fill(0, 0, W, H, o.wall ?? [120, 160, 120]);
  if (o.hair !== null) fill(40, 0, 60, 10, o.hair ?? HAIR_RGB);
  fill(40, 10, 60, 28, skin);
  if (o.litForehead) fill(40, 10, 60, 17, o.litForehead);   // sun or a flash on the forehead: much brighter than the cheeks
  if (o.wallAboveHair) fill(0, 0, W, 6, WALL);   // a small head in a full-length photo: little hair, then the wall
  fill(30, 30, 70, 100, NAVY); fill(30, 50, 70, 55, STRIPE);
  if (o.armsAcross) { fill(30, 40, 52, 100, skin); fill(54, 60, 70, 100, skin); }   // arms folded in front of most of the shirt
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
const hex = (h: string): Rgb => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)) as Rgb;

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

  it("doesn't take a brightly lit forehead for hair", () => {
    expect(readLook(photo({ litForehead: [240, 195, 155] }), pose({ ...FACE, ...BODY }), atLevel(1))!.hair).toBe(nearest(HAIR_RGB, HAIR));
  });

  it("doesn't take the wall for hair when none shows above the face", () => {
    const look = readLook(photo({ wall: WALL, hair: null }), pose({ ...FACE, ...BODY }), atLevel(1))!;
    expect(look.hair).toBeNull();
    expect(look.skin).toBe(nearest(SKIN_RGB, SKIN));
  });

  it("finds fair hair above fair skin, though the two are close", () => {
    const FAIR_SKIN: Rgb = [230, 187, 161], BLOND: Rgb = [209, 188, 143];
    expect(readLook(photo({ skin: FAIR_SKIN, hair: BLOND }), pose({ ...FACE, ...BODY }), atLevel(1))!.hair).toBe(nearest(BLOND, HAIR));
  });

  it("reads the shirt, not the arms folded in front of it", () => {
    expect(named(readLook(photo({ armsAcross: true }), pose({ ...FACE, ...BODY }), atLevel(1))!.top)).toBe("Navy");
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
    for (const name of ["Navy", "Grey", "Beige", "Brown", "Maroon", "Charcoal", "Light grey"]) expect(OUTFIT.find(o => o.name === name)?.level, name).toBe(1);
  });

  it("has greys evenly between black and white, so a dark or light grey isn't forced to the wrong end", () => {
    const L = (name: string) => lab(hex(OUTFIT.find(o => o.name === name)!.color))[0];
    const steps = ["Black", "Charcoal", "Grey", "Light grey", "White"].map(L);
    for (let i = 1; i < steps.length; i++) { expect(steps[i] - steps[i - 1]).toBeGreaterThan(15); expect(steps[i] - steps[i - 1]).toBeLessThan(30); }
  });
});

describe("the main colour of a patch", () => {
  it("is the colour most pixels share, not a mix", () => {
    const px: Rgb[] = [...Array(70).fill(NAVY), ...Array(30).fill(STRIPE)];
    expect(dominant(px)).toEqual(NAVY);
  });
  it("needs enough pixels to go on", () => expect(dominant([NAVY, NAVY])).toBeNull());
  it("reads dark fabric whole when its shades fall either side of a step, not as the lighter half", () => {
    // Black shorts in daylight: shades from 40 to 70, split by the coarse step at 64; the lighter group is a little bigger.
    const px: Rgb[] = [...Array(26).fill([66, 67, 74]), ...Array(10).fill([60, 61, 67]), ...Array(14).fill([48, 49, 55]), ...Array(10).fill([40, 41, 46])];
    expect(named(nearest(dominant(px)!, atLevel(1).open))).toBe("Charcoal");
  });
  it("isn't pulled by a highlight", () => {
    const px: Rgb[] = [...Array(40).fill(NAVY), ...Array(15).fill([70, 86, 131])];
    expect(dominant(px)).toEqual(NAVY);
  });
});
