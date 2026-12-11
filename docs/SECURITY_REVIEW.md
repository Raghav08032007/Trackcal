# Security review record — 22 October 2026

This is an implementation review and dependency scan, not independent penetration testing or compliance certification.

## Remediated

- Recovery and verification links are random, time-limited, purpose-bound and stored only as SHA-256 hashes. Consumption locks the database row; expired/used/wrong-purpose links fail. Password resets invalidate other reset links and existing access/refresh tokens through a keyed credential fingerprint.
- Replaced python-jose/ECDSA dependencies with PyJWT 2.15.1 restricted to HS256. Updated FastAPI 0.159.1, Starlette 1.9.0, multipart 0.0.32, Pillow 13.0.0, dotenv 1.2.4 and pip 26.2.2; regression tests pass.
- Added shared atomic MySQL request buckets for production authentication/recovery and AI/media/tool use. AI requires verified email in production. Global signup/recovery limits reduce bulk abuse. Failed provider attempts count toward limits.
- Production startup rejects a weak/missing signing secret, mock inference, invalid daily limits and non-HTTPS/wildcard CORS origins. Public upload-file serving is disabled in production. API liveness/readiness are separate.
- Cookies remain HttpOnly, Secure in production and SameSite=Lax. Web mutations reject foreign origins; a configured public origin supports HTTPS reverse proxies without trusting arbitrary forwarded headers. Recovery tokens use URL fragments and are removed after hydration. Responses set no-referrer and content-type protection.
- Deployment isolates MySQL/API from published ports, runs application containers without root, makes the API filesystem read-only with explicit writable volumes and restricts body size at the HTTPS edge. Container runtime is not yet validated on this workstation.

## Audit results and exceptions

- `npm audit --omit=dev`: zero advisories at the time checked.
- Full npm audit: five high development-tool advisories trace to `braces <=3.0.3` through the Next ESLint plugin. Registry latest was 3.0.3; no compatible patched release was available. The linter uses trusted repository configuration, not public request input. No forced incompatible Next downgrade or audit suppression was applied. Recheck before release and do not lint untrusted generated glob patterns.
- Final installed-backend OSV audit: **one advisory**, `PYSEC-2026-3740`, NLTK 3.10.3 model-artifact APIs bypassing allowed-root checks; no fixed version listed. TrackCal accepts ingredient text only, loads fixed application model resources and does not expose model-artifact APIs or user-selected model paths. Downloads are a fixed build/setup operation; a missing resource fails with an explicit error instead of downloading on request. The production API image is read-only. This is a mitigation assessment, not proof of non-exploitability. A security reviewer must approve reachability/controls or replace/update the dependency before public launch.

Audit JSON is in ignored `backend/runtime/security-audit-final.json`; no keys or submitted meals are included. The installed-environment audit does not certify future Linux image transitive dependencies. Scan the built container and its OS packages on the actual deployment host before release. Re-run advisories after dependency changes.

## Phase 20 launch review — 11 December 2026

Scope: the new public and team endpoints (`/api/launch/*`), crash reporting, backups and the restore drill, and a fresh dependency scan. This is still a code review plus automated tests, not an independent penetration test.

**Public endpoints (no sign-in):**
- `POST /api/launch/beta`:
  - consent is required;
  - fields are length-limited;
  - rate limits are 10 per hour per IP and 500 per hour overall;
  - it never says a person was declined.
  - It does say "you already have an account" for a registered email. Sign-up already reveals that ("Email already registered") under its own limits, so this adds no new way to find accounts. We accept this; review it if sign-up ever stops revealing it.
- `POST /api/launch/errors`:
  - rate limits are 30 per hour per IP and 2,000 per hour overall;
  - reports are grouped by a fingerprint, so a flood grows a count and not the table;
  - emails, IDs, query strings, long tokens and 5+ digit numbers are removed before saving;
  - reports are deleted after 90 days.
- `GET /api/launch/accuracy`: shares only, and only after 30 samples. It shows no counts for any one person.

**Server crashes:** only the exception type, the code location and the route are stored. The exception message is never stored, because it can contain user data.

**Team-only endpoints:**
- These are the launch room, ratings, beta decisions and the error list. Each one checks `role == admin` on the server.
- The web gateway sends them through the signed-in path, with the same-origin check and a 20 KB body limit.
- Notes, comments and error text are shown as React text, never as HTML.

**Ratings:**
- Children are refused.
- Google Play forbids review gating, so every Android answer gets the same Store link, whatever the stars.
- Ratings are in the data export and are deleted with the account.

**Backups (`scripts/backup_db.py`):**
- `mysqldump --single-transaction`, gzipped, with a SHA-256 file and a table-count manifest. Uploads are archived too, and the newest 14 are kept.
- Passwords reach the MySQL tools through the environment, never the command line.
- The restore drill:
  - checks the hash first;
  - refuses to load into the live database unless a separate `RESTORE_DB_HOST` is set;
  - compares every table's row count, then drops the scratch database.
- First drill on the test database: 129 tables and 312,100 rows matched, on a separate throwaway MySQL server.
- Backups are not encrypted yet. Store them on encrypted storage off this machine.

**Release preflight** now blocks when any of these is missing:
- a backup from the last 26 hours;
- a passing restore drill from the last 31 days;
- migration 0044 (error monitoring);
- the closed-beta flag.

**Dependency scans (11 December 2026):**
- `pip-audit -r requirements.txt`: no known vulnerabilities.
- `npm audit --omit=dev`: one high advisory, for `react-router` 8.4.0.
  - GHSA-2rq8-3rm6-2w8f is a denial of service during server-side rendering. TrackCal is a browser-only app with no server-side rendering, so this path is not used.
  - GHSA-qhgm-jj2j-75wj is prototype pollution in the vendored turbo-stream decoder used by framework-mode data requests. TrackCal uses `createBrowserRouter` with lazy pages and no loaders reading turbo-stream responses, so this path is not used either.
  - Both are fixed in 8.5.4. Upgrading changes `package-lock.json`, which is held for the owner. **Upgrade to react-router 8.5.4 before public launch** and re-run the web tests.

## Remaining review

Confirm real HTTPS proxy behavior, SMTP delivery and abuse resistance, session handling across devices, account closure/retention policy, secret rotation, backup encryption/restoration, provider terms/data processing, private household ownership and alerts. Resolve the embedded frontend gitlink before relying on remote CI. Run real device and independent security tests. No healthcare/allergen-safety or accuracy claim is supported by these tests.
