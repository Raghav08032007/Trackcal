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

## Phase 24 partners and work review — 12 December 2026

- **What is stored.**
  - Rewards: an opt-in row (`rewards_accounts`), a points ledger (`points_entries`, one row per paid day, sponsored challenge or redemption, unique per person and key), and partner codes (`offer_codes`, linked to the person who redeemed one).
  - Work: companies (`organisations`; the join code is kept only as a SHA-256 hash and shown once), teams, memberships (`org_members`, with the time consent was given) and team challenges.
  - Partner offers (`partner_offers`) hold no personal data.
- **Points cannot be typed in.**
  - Points come only from steps the phone filled in (`device_fields` contains `steps`), completed workouts of 10 minutes or more, and GPS activities. Steps typed by hand earn nothing.
  - There is a cap per source and a daily cap of 30. A day is paid only once it has ended. Late syncs can top a day up for 7 days, but it is never paid twice and never lowered.
  - Settling locks the person's rewards row, so two tabs cannot pay the same day twice. A unique key backs this up.
- **Redeeming.**
  - The person's row is locked while their balance is checked.
  - A free code is taken with `SKIP LOCKED`, so two people never get the same code.
  - The same offer can be taken again only after 30 days.
  - Sample offers give a `SAMPLE-` code that is plainly marked for testing.
  - Partners are never told who took a code or opened a link. Partner links are https only, with no credentials, and are opened with `rel="sponsored noopener noreferrer"`.
- **No ad tracking.**
  - Offers are the same for everyone and appear only on the Rewards page.
  - No health data selects them, and no third-party script or pixel is loaded.
  - The no-ads promise on the plans page was reworded to say exactly this.
- **What a company sees.**
  - The admin view lists only each member's name, team, role and join date.
  - Every company and team figure is `null` when fewer than 5 people are behind it. Figures are rounded (minutes to 5, steps to 100, workouts to 0.1).
  - Team standings are per-person averages. Teams under 5 are hidden and only counted.
  - No answer to an admin carries anyone's own numbers. The pilot benchmark checks every admin response for this.
  - A member sees their own share in a challenge; nobody else does.
- **Joining a company.**
  - Joining needs an explicit consent flag (`consent: true`, checked by the schema) after a preview of the company name and teams.
  - Under-18s are refused (403).
  - Seats are counted under a lock, and a person can be in only one company.
  - Join codes are 10 random characters, hashed. A new code stops the old one working. Preview and join are rate-limited.
- **Admin actions.**
  - Only admins can manage a company (403 otherwise).
  - The last admin cannot step down, and cannot leave while others remain (409). Admins cannot remove themselves.
  - Challenges must be 3–60 days long and start between 7 days ago and 90 days ahead, with at most 5 running.
  - Closing a company deletes its teams, challenges and memberships. Each person's own records are untouched.
- **Partner desk and sponsors.**
  - Admin only.
  - Sponsorship is refused for private communities (409).
  - Bonus points are capped at 500 and paid once, only to people who opted in to rewards and finished the challenge.
  - Everyone sees "Sponsored" and the sponsor's name.
- **Gateway.**
  - Only the listed paths and methods are allowed, and the origin is checked on writes.
  - Bodies are limited to 4 KB (64 KB for a code upload). Answers are `no-store`.
  - Both features stay behind the `rewards` and `work` flags, which are off by default.
- **Export and erasure.** Points, codes and company membership are in the data export. The person's rows cascade on account erasure; redeemed codes keep the code but lose the link to the person (`SET NULL`).
- **Still needed before real use:** legal review of the partner and company terms (data processing agreement with each company, partner agreements), and a real pilot.

## Phase 23 rings, streaks and recap review — 12 December 2026

- **What is stored.** Only ring goals (`ring_settings`) and league opt-ins (`league_members`). Rings, streaks and recaps are worked out on request from records the person already owns. Mood check-ins are never unsealed for rings: only the existence of the day's row is read. The recap unseals moods only for the person's own average, and only on their own request.
- **League exposure.** A league shows a member's handle, display name, character, weekly ring points and rings closed. It never shows meals, minutes, moods or weight. Showing anything needs all of these:
  - the person opted in, per club;
  - they are an active member of that club;
  - the viewer can read the club (private clubs: members only);
  - neither person has blocked the other.
- **League gating.** Joining needs active membership. Someone who leaves or is removed drops out of the table at once (the query joins active memberships), and banned members are excluded. Communities stay behind the `communities` and `social_feed` flags.
- **Gaming the points.** Each ring gives at most 100 points a day, so logging huge minutes cannot win. All numbers come from records the server already checks.
- **Inputs.**
  - Goals are bounded integers.
  - "Rest today" is limited to 2 a week and applies only to the person's own local today.
  - The recap period is checked against a fixed pattern and no later than today.
  - Every writing endpoint is rate-limited (`ring-goals`, `ring-rest`, `league-join`).
  - The gateway allows only the listed paths and methods, checks the origin on writes, and limits bodies to 2 KB. Answers are `no-store`.
- **The recap picture** is drawn in the browser. Nothing is uploaded or posted. Mood and favourite foods start unticked.
- **Export and erasure.** Goals and league memberships are in the export. Both tables cascade on account erasure.

## Phase 22 calm mind review — 12 December 2026

Scope: `/api/mind/*` (overview, check-ins, sessions, erase) and `/api/mind/companion`. Mood notes are mental-health data, so they get the same protection as cycle data. This is a code review plus automated tests (`tests/test_mind.py`, 28 tests) and an end-to-end run, not a penetration test.

**Encryption at rest:**
- Each check-in (mood, up to 3 feelings, a note of up to 300 characters) is sealed with AES-256-GCM. The key is derived per person with HKDF-SHA256 (salt `trackcal-mind-v1`) from the same master key as cycle tracking (`CYCLE_DATA_KEY`, falling back to `APP_SECRET_KEY`), with the person's id as associated data. A sealed row copied to another account will not open.
- The database shows only that a date has a check-in. The end-to-end test checks the stored rows for plain words (none found).
- Sessions (course, story, sleep, focus, breathing) store only the kind, the item, the minutes and the date. Items are checked against a fixed pattern and the app's own lists, so free text can't be stored there.
- As with cycle data: this protects against a stolen database or backup, not against someone with both the database and the key. Back the key up with the backups.

**Companion:**
- Nothing is stored. The browser sends the last 6 turns with each message; the server keeps no copy.
- Crisis words never reach the AI: the chat's self-harm screen and a crisis word list send a fixed reply with helplines. Urgent symptoms get a fixed "see a doctor now" reply, and under-18 accounts get a fixed reply pointing to a trusted adult. These fixed replies work without an AI key and don't count against the AI limit.
- Once the AI answers, the reply is checked before it is shown: no diagnosis, no medicine names or doses, no advice to stop treatment, under 110 words, in the right language. A broken reply is retried once, then replaced with a safe fallback. The AI is told it is not a therapist.
- Same-origin check, signed in only, 500-character messages, a 12 KB body limit and the shared daily AI allowance.
- A check-in note with crisis words returns `support: true`, and the page shows helplines. No moderator ever sees the note.

**Limits and other checks:**
- 60 check-ins an hour per person; course days must be done in order; request bodies over 4,000 bytes are refused; responses are `Cache-Control: no-store`.
- Erase needs `{"confirm": "DELETE"}` and removes every check-in and session. Both tables are in the data export and are erased with the account.
- Sounds are made in the browser (Web Audio). There are no audio files, third-party players or network requests.

**Residual risks:**
- The crisis word list is a safety net, not a classifier. It will miss some ways of saying it, and it needs native and clinical review in every language. French in particular has few terms, because two common phrases caused false alarms and were removed.
- Helpline numbers are hard-coded for 4 regions plus findahelpline.com. They must be re-checked before launch and kept up to date.

## Phase 21 cycle tracking review — 12 December 2026

Scope: `/api/cycle/*` (records, settings, PIN, partner sharing, erase). Cycle and fertility data is special-category health data, so it gets more protection than the rest of the app. This is a code review plus automated tests (`tests/test_cycle.py`, 21 tests), not a penetration test.

**Encryption at rest:**
- Every day's entry (flow, symptoms, mood, tests, temperature, note) and the cycle settings (mode, due date, birth date, contraception, goal) are sealed with AES-256-GCM before storing.
- The key is derived per person with HKDF-SHA256 from `CYCLE_DATA_KEY`, and the person's id is bound in as associated data. A sealed row copied to another account will not open.
- The database shows only that a date has an entry, never what it is. The end-to-end test checks the stored rows for plain words.
- **This protects against a stolen database or backup. It does not protect against someone who has both the database and the server's key.** Staff with server access could read the data, so access to the key must be limited.
- `CYCLE_DATA_KEY` falls back to a value derived from `APP_SECRET_KEY` so existing deployments keep working. The release preflight fails until a separate key of at least 32 characters is set.
- **Back the key up with the database backups.** Without it, sealed records cannot be read again. Rotating it needs a re-seal script, which is not written yet.

**PIN (for a shared phone):**
- 4–8 digits, stored with PBKDF2-SHA256 at 200,000 rounds.
- While a PIN is set, every cycle request except the unlock needs an `X-Cycle-Unlock` token. Without one the API returns 423 and nothing else.
- The token is an HMAC bound to the person and the current PIN hash: changing or removing the PIN ends every token. It lasts 15 minutes and is kept in the tab's session storage only.
- After 5 wrong PINs the PIN locks. It can then be removed only with the account password, or the data can be erased. Unlock attempts are also limited to 20 an hour.
- A 4-digit PIN is a privacy screen, not strong authentication. The account sign-in remains the real protection.

**Partner sharing:**
- Codes are random, single use, valid for 7 days and stored only as a hash. Accepting a code is limited to 10 tries an hour; at most 5 shares per owner.
- Adults only, on both sides.
- The partner view returns only the parts the owner ticked (next period, fertile window, phase, mood). It never returns symptoms, notes, tests or pregnancy details.
- It shows nothing while the owner is in pregnancy or postpartum mode.
- Either side can end a share at any time.

**Children:**
- Period tracking only.
- The server forces cycle mode and the "just track" goal. No fertility goal, no pregnancy mode, no sharing.

**Other protections:**
- Request bodies are capped at 4,000 bytes; every value is checked and length-limited.
- Every response carries `Cache-Control: no-store`.
- Rate limits on logging, PIN changes, sharing and erasing.
- Cycle data is never used for ads or the AI features.
- It is in the data export (unsealed for the person themselves) and is erased with the account.
- "Erase my cycle data" asks for confirmation (the API needs `{"confirm": "DELETE"}`) and also removes the PIN and all shares.

**Before launch:**
- Set and back up `CYCLE_DATA_KEY` (the preflight checks it).
- Medical review of the health notices' wording.
- Decide the retention policy if someone stops using cycle tracking. Today, records stay until the person erases them or their account.
- Check cycle-data rules for each launch country (for example, US state health-data laws).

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
