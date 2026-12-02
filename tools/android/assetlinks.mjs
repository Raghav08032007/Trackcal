// Writes frontend/web/public/.well-known/assetlinks.json: the website's half of the Digital Asset Link that lets the Android app
// (mobile/android, a Trusted Web Activity) show TrackCal full screen without a browser bar.
//
//   node tools/android/assetlinks.mjs <SHA-256 fingerprint> [<another fingerprint> ...]
//
// Use the "App signing key certificate" SHA-256 from Play Console > Setup > App signing (Google re-signs the app), and add the
// upload key's fingerprint too if you also install builds you signed yourself. A fingerprint looks like 14:6D:E9:...:2B (32 pairs).
import {mkdirSync, writeFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const PACKAGE = 'app.trackcal';
const prints = process.argv.slice(2).map(s => s.trim().toUpperCase());
const bad = prints.filter(p => !/^([0-9A-F]{2}:){31}[0-9A-F]{2}$/.test(p));
if (!prints.length || bad.length) {
  console.error(bad.length ? `Not a SHA-256 fingerprint: ${bad.join(', ')}` : 'Usage: node tools/android/assetlinks.mjs <SHA-256 fingerprint> [...]');
  process.exit(1);
}
const out = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../frontend/web/public/.well-known/assetlinks.json');
mkdirSync(path.dirname(out), {recursive: true});
writeFileSync(out, JSON.stringify([{relation: ['delegate_permission/common.handle_all_urls'],
  target: {namespace: 'android_app', package_name: PACKAGE, sha256_cert_fingerprints: prints}}], null, 2) + '\n');
console.log(`Wrote ${out} for ${PACKAGE} with ${prints.length} fingerprint(s). Deploy the website, then check https://<your domain>/.well-known/assetlinks.json`);
