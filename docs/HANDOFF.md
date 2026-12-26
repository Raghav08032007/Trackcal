# Handoff: where the work stands (25 December 2026)

Read this first in a new session, then `docs/LANGUAGES.md`, `docs/RELEASE_CHECKLIST.md` and `docs/GO_LIVE_KEYS.md`.

## State

- All 24 phases in `docs/PHASE_PLAN.md` are built. The branch `bakeoff/version-b` is pushed to GitHub as `main`.
- 17 languages (English plus hi, bn, mr, te, ta, kn, ml, gu, pa, es, pt, id, fr, de, ar, ur), web app and server messages.
  Every translation is a draft until a native speaker has reviewed it.
- GitHub CI ("Verify TrackCal") still fails at two checks, both waiting on uncommitted work: the first-screen stylesheet
  is 113 kB against an 80 kB budget (a stylesheet split is in progress), and one free-account history test needs the
  owner's change in `backend/routers/workout_history.py`.

## Recent (December 2026)

- Signed-out visitors see a landing page at "/" (`src/components/landing-page.tsx`), in all 17 languages from its own
  text files. `src/components/home-gate.tsx` decides who gets it, so visitors never download the dashboard; the early
  script `scripts/locale-preload.ts` starts the landing page's files for first-time visitors.
- Link previews and search engines: `?lang=xx` addresses get a translated copy of the page header
  (`scripts/localized-shells.ts`, served by `frontend/web/Caddyfile`); the sitemap lists every public page per language.
- Per-screen text files: a screen whose texts can't go in the shared catalog keeps them in
  `src/lib/i18n/screens/<screen>/<code>.json`, written by `scripts/i18n/screens/<screen>.py` and loaded with
  `loadScreenTexts()`. Used by the landing page, the character studio and the tab titles (`titles`: the 30 titles the
  shared catalog lacks in kn, ml, gu, pa, fr, de and ur, plus the fallback title, the page header's words, in all 16; delete a row there once the shared catalog has it, the script says which).
- "Make the coach from my photo" (`src/lib/photo-look.ts`): skin and hair from the face and, in a photo from head to toe,
  top, bottoms and shoes. Read on the device and discarded.
- Fixed: the security policy blocked the 3D coach's textures in production, so its face rendered white
  (`connect-src` now allows `blob:`).
- Still to do, measured (26 December): the 3D character's skin doesn't follow the swatch. Rendered with swatches 1 (fairest)
  to 8, the photo reader saw 3 2 2 1 3 1 3 1 on the committed code: every tone looks light. The uncommitted
  `src/components/avatar-3d.tsx` gives 6 5 7 6 8 7 8 8: right direction, 4-5 steps too dark at the fair end and the
  darkest three alike. Aim for 1-8 in order (`applyLook` and the skin material set-up).
- Photo reading is measured: `tests/photo-look-accuracy.test.ts` reads 16 renders of our own character with known colours
  (`tests/fixtures/photo-look`, rebuilt by `generate.mjs` there) and must stay at 85% or better (57 of 64 now).
  When changing `photo-look.ts`, also try it on real photos and altered copies (smaller, darker, tilted, mirrored, JPEG),
  kept out of the repo.
- CSV import reads its own exports unchanged and European, 12-hour and tab files (`src/lib/food-history.ts`).
- Checked with sample files and histories (26 December), and fixed:
  - Glucose import (`backend/services/cgm_import.py`) refused every real LibreView mg/dL export (its Ketone mmol/L
    column made the file look mmol/L) and dropped Dexcom "Low"/"High" in mmol/L files. Tests now use the full column
    lists. Still open: a one-day export whose dates all have day numbers of 12 or less is read day-first.
  - Cycle (`backend/services/cycle.py`): a late period predicted a new fertile window and said "Follicular" or
    "Fertile window"; now it stays luteal with no window until the next period is logged.
  - Targets (`backend/services/targets.py`): numbers not set by hand now follow the ones that were (a manual 3,000 kcal
    kept the carbs and fat of 1,450). Still open: "You set calories yourself; the rest are calculated." is English
    only and names fields in English; translating it means rebuilding `backend/i18n/messages`.
- A sweep of all 91 pages against the production build (guest and signed in, every feature on) found no policy, script
  or request errors.

## House rules

- Secrets stay only in the git-ignored `backend/.env`. Never print, commit or put them in `VITE_` variables.
- Push to GitHub only when the owner asks. Use the test database `trackcal_phase3_test` for checks.
- Two Claude sessions may work in this folder at once: commit with explicit paths (`git commit -- <files>`), never
  `git add -u`, and leave files you didn't change alone. Also leave these alone: `backend/routers/workout_history.py`,
  `docs/bench/*`, `docs/p*.png`, `docs/phase*`, `frontend/web/AGENTS.md`.
- Check work on a clean copy of the branch (a separate worktree): the shared folder holds other uncommitted edits.
- Report scores out of 100 per area.

## Only the owner can do

Commit or finish the stylesheet split and the history-limit change (CI goes green); run `alembic upgrade head` and
`seed_standard_recipes.py`; add the SMTP and Razorpay keys; set `APP_DOMAIN` when deploying (link previews and the
sitemap need it); schedule backups; set real prices; decide GST, terms of sale and refunds; get native and legal review
of the translations.

## Repository

One git repository since 17 November 2026: `frontend/web` used to be a separate repo inside this one, and its history is
now merged in (its older commits show paths without the `frontend/web/` prefix). GitHub: a private repository.
