// Brotli copies of the built files, made once at build time (npm "postbuild"), so Caddy can send them as-is (Caddyfile:
// file_server precompressed). Caddy's on-the-fly compression uses fast settings and skips some file types entirely, so this is smaller:
// a translation catalog 285 -> 202 kB, the pose engine 4.0 -> 2.8 MB, and the 3D avatars, sent uncompressed before, about a third
// of their size. Big files get a lower quality so the build stays quick. Unchanged files (the pose model, avatars) are reused from
// node_modules/.cache, so they are compressed only once on a machine.
import { availableParallelism } from "node:os";
process.env.UV_THREADPOOL_SIZE ??= String(Math.max(4, availableParallelism()));   // before the first zlib call: compress in parallel

const { createHash } = await import("node:crypto");
const { mkdir, readFile, readdir, writeFile, copyFile, access } = await import("node:fs/promises");
const { join } = await import("node:path");
const { fileURLToPath } = await import("node:url");
const { promisify } = await import("node:util");
const zlib = await import("node:zlib");

const brotli = promisify(zlib.brotliCompress);
const dist = fileURLToPath(new URL("../dist/", import.meta.url));
const cache = fileURLToPath(new URL("../node_modules/.cache/trackcal-brotli/", import.meta.url));
// Text and binaries that compress well. Images, fonts and archives are compressed already, so they are skipped.
const COMPRESSIBLE = /\.(js|mjs|css|html|svg|json|webmanifest|txt|csv|xml|wasm|glb|task)$/;
const quality = bytes => (bytes <= 2 * 1024 * 1024 ? 11 : bytes <= 20 * 1024 * 1024 ? 10 : 9);

async function* walk(dir) {
  for (const entry of await readdir(dir, { withFileTypes: true })) {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) yield* walk(path);
    else if (COMPRESSIBLE.test(entry.name)) yield path;
  }
}

async function compress(path) {
  const raw = await readFile(path);
  if (raw.length < 1024) return { raw: raw.length, br: raw.length, kept: false };   // too small to be worth a second file
  const q = quality(raw.length);
  const cached = join(cache, `${createHash("sha256").update(raw).digest("hex")}-q${q}.br`);
  const hit = await access(cached).then(() => true, () => false);
  const br = hit ? await readFile(cached) : await brotli(raw, { params: {
    [zlib.constants.BROTLI_PARAM_QUALITY]: q, [zlib.constants.BROTLI_PARAM_SIZE_HINT]: raw.length, [zlib.constants.BROTLI_PARAM_LGWIN]: 24,
  } });
  if (br.length > raw.length * 0.95) return { raw: raw.length, br: raw.length, kept: false };   // barely smaller: send the original
  if (hit) await copyFile(cached, `${path}.br`);
  else await Promise.all([writeFile(`${path}.br`, br), writeFile(cached, br)]);
  return { raw: raw.length, br: br.length, kept: true };
}

const started = Date.now();
await mkdir(cache, { recursive: true });
const files = [];
for await (const path of walk(dist)) files.push(path);
const results = await Promise.all(files.map(compress));
const kept = results.filter(r => r.kept);
const mb = bytes => (bytes / 1024 / 1024).toFixed(1);
console.log(`precompress: ${kept.length} brotli files, ${mb(kept.reduce((s, r) => s + r.raw, 0))} MB -> ${mb(kept.reduce((s, r) => s + r.br, 0))} MB, ${((Date.now() - started) / 1000).toFixed(1)} s`);
