# Work items: roles, credits, music and store apps

Breakdown of [`roadmap.md`](roadmap.md) into work items. As of 2026-12-18.

## How to use this list

- Work in feature order: **F1 → F2 → F5 → F4 → F3 → F6**. Each feature is **one branch and one pull request** into `main`.
- Each feature starts with its design item, shown in the design canvas and approved before any code.
- After each merge, check the GitHub Actions run and report it.
- Estimates are developer-days (low–high). Each feature's items add up to the estimate in the roadmap.
- Update the **Status** column as work moves: `To do` · `In progress` · `In review` · `Done`.
- IDs are stable. Reference them in commit messages and PR titles, for example `F2-03`.

## Track 0 · Owner setup (not code, runs in parallel from week 1)

| ID | Work item | Done when | Gates | Status |
|---|---|---|---|---|
| O-01 | Answer the open decisions in the roadmap | Every checkbox under "Decisions needed" is answered | F1 | To do |
| O-02 | Register a business in Serbia (get local legal and tax advice) | Business is registered and has a bank account for payouts | O-03, O-05 | To do |
| O-03 | Apply to Paddle as a seller | Paddle account approved; sandbox available | F3 | To do |
| O-04 | Write the privacy policy and terms of sale | Both texts are final and hosted on the site | F3, F6 | To do |
| O-05 | Enroll in the Apple Developer Program (99 USD a year; as an organization this needs a D-U-N-S number) | Account active; App Store Connect reachable | F6 | To do |
| O-06 | Open a Google Play Console account (25 USD once). If it's a personal account, recruit 12+ testers for the 14-day closed test | Account active; testers listed, or an organization account is used | F6 | To do |

## F1 · Three roles and an upgraded admin console (4–5 days)

Branch `feature/f1-roles-admin`

| ID | Work item | Done when | Est. | Depends | Status |
|---|---|---|---|---|---|
| F1-01 | Design: admin console (role picker, suspend, usage) and role badge in Settings | Boards approved in the design canvas | 0.5 | O-01 | To do |
| F1-02 | D1 migration: allow role `super`, add `suspended` flag, add `audit_log` table | Migration runs on a copy of prod data; existing users unchanged | 0.5 | F1-01 | To do |
| F1-03 | Worker: one role-check helper on every route; super daily plan allowance (`PLAN_DAILY_LIMIT_SUPER`); suspended accounts blocked | Users, super users and admins each get the right access and limits | 0.5–1 | F1-02 | To do |
| F1-04 | Worker admin API: set role (user / super / admin), suspend / reactivate, per-user usage; every change written to `audit_log` | Each admin action appears in the audit log with who, what and when | 1 | F1-03 | To do |
| F1-05 | Admin screen: role picker, suspend button, plans used, credits (placeholder until F2), last activity | Admin can manage a user end to end from the phone | 0.5 | F1-04 | To do |
| F1-06 | App: role badge on the Settings profile card; super-only parts hidden for users | A user never sees super-only controls | 0.5 | F1-03 | To do |
| F1-07 | Tests: Worker unit tests for roles and limits; Playwright pass over the admin screen | All tests green in CI | 0.5–1 | F1-04..06 | To do |

## F2 · Credit wallet and ledger (4–6 days)

Branch `feature/f2-credits`

| ID | Work item | Done when | Est. | Depends | Status |
|---|---|---|---|---|---|
| F2-01 | Design: Credits row and history screen in Settings, cost hint on the plan card, out-of-credits state | Boards approved | 0.5 | F1 | To do |
| F2-02 | D1 migration: `credit_ledger` (user, delta, reason, ref, created_at), unique `ref` for idempotency | Balance equals the sum of a user's rows | 0.5 | F2-01 | To do |
| F2-03 | Worker: reserve a credit atomically before an AI plan beyond the free ones; refund if the AI call fails; prices from config | Two parallel requests can't spend the same credit; a failed call gives it back | 0.5–1 | F2-02 | To do |
| F2-04 | Worker API: `GET /api/credits` (balance + history); admin grant / remove with a reason, written to the audit log | Admin can grant credits and the user sees them at once | 1–1.5 | F2-02, F1-04 | To do |
| F2-05 | App: Credits row and history screen in Settings; plan card shows the cost once free plans are used; out-of-credits message; admin grant control | User always knows what a plan will cost before tapping | 1–1.5 | F2-03, F2-04 | To do |
| F2-06 | Tests: ledger maths, parallel spend, refund on failure; Playwright over the credit screens | All tests green in CI | 0.5–1 | F2-03..05 | To do |

## F5 · Music: playlist shortcuts (2–3 days)

Branch `feature/f5-playlist-shortcuts`. No Spotify API, login or Premium.

| ID | Work item | Done when | Est. | Depends | Status |
|---|---|---|---|---|---|
| F5-01 | Design: "Playlist links" in the Settings Music row, and an "Open playlist" button on the plan card and Train bar | Boards approved | 0.5 | F1 | To do |
| F5-02 | Settings: save one Spotify playlist link per session type (Push, Pull, Legs, Upper, Lower, Full body, Cardio); only `open.spotify.com` playlist links accepted | Bad links are rejected with a clear message | 0.5–1 | F5-01 | To do |
| F5-03 | Plan card and Train bar: "Open playlist" for the session's type; opens the Spotify app, or the web player if the app isn't installed; super users only | Tapping opens the right playlist on iPhone | 0.5–1 | F5-02, F1-06 | To do |
| F5-04 | Replace the "Connect Spotify · Soon" look from PRs #6, #9 and #10; tests | No "Soon" music controls left; tests green | 0.5 | F5-03 | To do |

## F4 · Super-user AI features (8–12 days)

Branch `feature/f4-ai-coach`

| ID | Work item | Done when | Est. | Depends | Status |
|---|---|---|---|---|---|
| F4-01 | Design: AI coach chat screen, and "swap this exercise" inside a plan | Boards approved | 0.5–1 | F2 | To do |
| F4-02 | Worker: `/api/coach` chat with the current plan and recent history as context, streamed answers, one credit per question, safety system prompt | Answers reference the user's real plan; each question is charged once | 2–3 | F4-01, F2-03 | To do |
| F4-03 | App: chat screen (messages, streaming, input, suggested prompts); replaces "Ask coach · Soon" on Train and the Coach tab | Chat works on iPhone, including after closing and reopening | 2–3 | F4-02 | To do |
| F4-04 | Swap an exercise inside a plan (Worker + UI), charged as one question | Swapped exercise keeps sets and reps sensible for the session | 1.5–2 | F4-02 | To do |
| F4-05 | Extra plans beyond the free daily ones, paid with credits | A super user can plan again after the free plans run out | 0.5–1 | F2-03 | To do |
| F4-06 | Cost limits: daily question cap per user, token budget per answer; tests | Costs stay under the credit price in a load test | 1–1.5 | F4-02 | To do |
| F4-07 | Safety: "not medical advice" wording, pain and injury questions point to a professional; review pass | Injury prompts get safe, consistent answers | 0.5 | F4-03 | To do |

## F3 · Buying credits on the web (5–7 days, after Gate 1)

Branch `feature/f3-paddle`. **Gate 1:** O-02 and O-03 done, credit prices decided.

| ID | Work item | Done when | Est. | Depends | Status |
|---|---|---|---|---|---|
| F3-01 | Design: "Buy credits" sheet, receipts link, out-of-credits upsell | Boards approved | 0.5 | F2 | To do |
| F3-02 | Paddle setup: products and prices for the packs, sandbox, client token in config | Sandbox checkout opens with the right prices | 0.5 | O-03, F3-01 | To do |
| F3-03 | App: Paddle checkout overlay from Settings and from the out-of-credits message | A sandbox purchase completes inside the app | 1–1.5 | F3-02 | To do |
| F3-04 | Worker: webhook with signature check, one ledger row per transaction id, buyer becomes super user | A replayed webhook adds no extra credits | 1.5–2 | F3-02, F2-02 | To do |
| F3-05 | Refunds and chargebacks as negative rows; super-user expiry by rule (Cloudflare cron trigger) | A refund removes the credits; expiry follows the chosen rule | 1–1.5 | F3-04 | To do |
| F3-06 | Terms of sale and privacy policy linked at checkout; end-to-end sandbox tests | Full buy → spend → refund passes in sandbox | 0.5–1 | O-04, F3-05 | To do |

## F6 · iPhone and Android store apps (18–25 days, after Gate 2)

Branch `feature/f6-store-apps`. **Gate 2:** O-05 and O-06 done; Google closed test passed, or an organization account is used. This one is large, so split it into the three sub-PRs marked below.

| ID | Work item | Done when | Est. | Depends | Status |
|---|---|---|---|---|---|
| F6-01 | Design: native notification and permission screens, store screenshots | Boards approved | 0.5 | F3 | To do |
| F6-02 | **PR 1:** Capacitor project (`ios/`, `android/`), web build bundled in the app, API base config, opens offline | App runs on a real iPhone and Android phone from TestFlight / internal track | 2–3 | F6-01 | To do |
| F6-03 | **PR 1:** Native features: rest-timer notification with the screen locked, haptics, sign-in token in Keychain / Keystore | Rest timer alerts with the phone locked | 2–2.5 | F6-02 | To do |
| F6-04 | **PR 1:** Optional: export workouts to Apple Health / Health Connect (only if decided) | Finished workouts appear in Health | 1.5–2 | F6-02, O-01 | To do |
| F6-05 | **PR 2:** Apple in-app purchase: credit packs as consumable products, purchase flow | Sandbox purchase works on iPhone | 2–2.5 | O-05, F6-02 | To do |
| F6-06 | **PR 2:** Google Play billing: credit packs, purchase flow; billing choice only where required | Test purchase works on Android | 2–2.5 | O-06, F6-02 | To do |
| F6-07 | **PR 2:** Worker: verify Apple purchases (App Store Server API / notifications) and write to the ledger | Apple purchase adds credits once, refund removes them | 2–2.5 | F6-05, F2-02 | To do |
| F6-08 | **PR 2:** Worker: verify Google purchases (Play Developer API / RTDN) and write to the ledger | Google purchase adds credits once, refund removes them | 2–2.5 | F6-06, F2-02 | To do |
| F6-09 | **PR 3:** In-app account deletion (Worker + UI), as Apple 5.1.1(v) requires | A user can delete their account from Settings | 1–2 | F6-02 | To do |
| F6-10 | **PR 3:** CI: GitHub Actions macOS job builds and uploads to TestFlight; Android job uploads to the Play internal track; signing secrets in GitHub | A merge to `main` produces both test builds | 1.5–2 | F6-02 | To do |
| F6-11 | **PR 3:** Store listings, Apple privacy labels, Google Data safety form, screenshots; answer review rounds | Both apps approved and live | 1.5–3 | O-04, F6-09, F6-10 | To do |

## Totals

| Feature | Items | Estimate (dev-days) |
|---|---|---|
| F1 Three roles + admin console | 7 | 4–5 |
| F2 Credit wallet and ledger | 6 | 4–6 |
| F5 Playlist shortcuts | 4 | 2–3 |
| F4 Super-user AI features | 7 | 8–12 |
| F3 Buying credits on the web | 6 | 5–7 |
| F6 iPhone and Android store apps | 11 | 18–25 |
| **Total** | **41** | **41–58** (about 8–12 weeks) |

Not included: owner setup (Track 0), Paddle and store review waiting time, and Spotify playback control, which stays parked (see the roadmap, F5).
