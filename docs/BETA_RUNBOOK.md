# Closed beta runbook

How to run TrackCal for a small group of invited testers, and what must be true before it starts.

## Go / no-go checklist

| # | Gate | Status on 29 Oct 2026 | Owner |
|---|---|---|---|
| 1 | Off-machine copy of the code (private remote, e.g. GitHub private repo) | **Missing**: all work is local commits (KI-00) | You |
| 2 | HTTPS deployment with the edge Caddyfile (security headers, CSP, `/internal/*`) | Config ready, not deployed | You |
| 3 | Production secrets in a secret store (DB, `APP_SECRET_KEY`, `CYCLE_DATA_KEY` (backed up with the database: without it, cycle records can't be read), OpenRouter, VAPID, `TICK_SECRET`, Razorpay) | `.env` on this machine only | You |
| 4 | Rotate the OpenRouter key that was pasted in chat | Not done | You |
| 5 | Database backups + a restore drill on the deployed database | Script ready (`scripts/backup_db.py`); drill passed on the test database on 11 Dec 2026 (129 tables, 312,100 rows) | You: schedule it on the server |
| 6 | Daily jobs scheduled: `scripts/maintain_security.py` (retention), `account-purge`; tick every minute if push is on | Scripts ready | You |
| 7 | Operator identity, support contact and hosting region on the privacy page and terms | Placeholders | You |
| 8 | AI provider choice for real users: free OpenRouter models may log or train on prompts (KI-07) | Decision pending | You |
| 9 | IFCT data: NIN permission needed before **public** launch; beta use is OK | Pending | You |
| 10 | Feature flags for beta (below) | Set per environment | You |

## Flags for the beta

| Flag | Beta setting | Why |
|---|---|---|
| `closed_beta` | **on** | Only invited people can sign up; existing accounts unaffected |
| `web_push` | on only after the real-device push check (KI-25) and the tick is running | Otherwise reminders silently don't arrive |
| `billing` | **off** until Razorpay Test Mode is verified (KI-30) and GST/terms are done (KI-31) | Never take money in a beta by accident |
| everything else | off | Not built yet |

Each flag is a kill switch: `FEATURE_<NAME>=false` (or the `feature_flags` row) turns a module off without a deploy.

## Backups and the restore drill (Phase 20)

```
cd backend
python scripts/backup_db.py                    # daily: dump + .sha256 + manifest (+ uploads), keeps the newest 14
python scripts/backup_db.py --restore-check    # monthly: load the newest into a scratch database, compare every table, drop it
```
- `BACKUP_DIR` (default `runtime/backups`) holds the files. Copy them **off the machine** (encrypted storage) every day.
- The drill needs a MySQL user that can create a database. The app user cannot, so set `RESTORE_DB_HOST`, `RESTORE_DB_PORT`,
  `RESTORE_DB_USER`, `RESTORE_DB_PASSWORD` (empty is allowed) for a separate server; `RESTORE_DB_NAME` defaults to
  `<db>_restore_check`. It refuses to load into the live database.
- Schedule both (cron or Task Scheduler). The launch room and `scripts/release_preflight.py` turn red without a backup
  from the last 26 hours or a passing drill from the last 31 days.

## Finding the 50 testers (Phase 20)

1. Share **/beta** (also linked in the footer and from **/how-accurate**). People give name, email, country, phone,
   what they would test and consent to be emailed.
2. On **/launch** (site admins), choose **Invite** or **Decline**. Invite makes a single-use code valid for 30 days and
   emails it; if email is not set up the code is shown once to copy. Declined people are never told.
3. The launch room counts testers who **joined** (used their code) against the target of 50, and shows the phone mix.
4. Ratings: after a week, three days of meals and no recent answer, Today asks "How is TrackCal for you so far?". Notes
   appear in the launch room. On Android every answer gets the same Google Play link (no review gating).
5. Crashes from browsers and the server appear in the launch room, grouped, with personal data removed. Mark them fixed
   when a fix ships; a repeat reopens them.

## Inviting testers

```
cd backend
python scripts/invites.py create --label "college group A" --uses 20 --days 30   # prints TC-XXXX-XXXX once
python scripts/invites.py list
python scripts/invites.py revoke --label "college group A"
```
Codes are stored only as hashes; if you lose one, revoke it and create a new one. Sign-up attempts are rate-limited
per address (20/hour) to slow guessing.

## Feedback and support

- Testers use **Send feedback** in the footer. It arrives as a support ticket with category `beta_feedback`, the
  message and the page path, and nothing else.
- Triage weekly. Note recurring issues in `docs/KNOWN_ISSUES.md`.
- Health or safety concerns in feedback: reply personally, never in bulk, and don't copy them elsewhere.

## Watching the beta

- Push guardrails: `GET /internal/notification-metrics` (opt-outs and failure rate should stay low).
- Errors: API logs are structured JSON with request ids (no meal content, no addresses).
- Don't optimise for streaks or opens. The success signals are people coming back of their own accord and
  low opt-out and uninstall rates.

## If something goes wrong

1. Turn the module's flag off (kill switch).
2. Suspected leak of a secret: rotate it (VAPID rotation needs everyone to re-subscribe, see `PUSH_NOTIFICATIONS.md`).
3. Bad deploy: redeploy the previous image; database migrations are reversible (`alembic downgrade -1`, dry-run
   first with `scripts/dry_run_migrations.py`).
4. Tell affected testers plainly what happened and what changed.
