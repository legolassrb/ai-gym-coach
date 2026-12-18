# AI Gym Coach: roles, credits, music and store apps (development plan)

As of 2026-12-18 · Owner: Lazar · Prepared in the PM / senior mobile developer role ([`.claude/agents/mobile-app-pm.md`](../../.claude/agents/mobile-app-pm.md)).
Work items for this plan: [`work-items.md`](work-items.md). The same plan with the roadmap drawing lives in the review doc on Claude.

## Summary

Five of the six features are viable on the current stack (GitHub Pages + Cloudflare Worker + D1):

- three roles
- a credit wallet
- buying credits
- paid super-user AI features
- iPhone and Android apps in the stores

The plan is 41–58 developer-days, about 8–12 weeks for one developer. Business, payment-provider and store-account setup run in parallel. The sixth feature as originally asked, "super users pay to connect Spotify", is **not viable**.

- **Why Spotify is blocked:** an app that controls Spotify playback is a "Streaming SDA" in Spotify's terms. For those, Spotify forbids in-app payment or monetization, and forbids selling access to Spotify ([Developer Policy §IV](https://developer.spotify.com/business/documentation/policy.md)).
- **Recommended path:**
  - Super users pay for AI features.
  - Music becomes **playlist shortcuts** that open the Spotify app without using Spotify's API.
  - Remote playback control stays parked unless Spotify approves it in writing.
- **Payments:**
  - Stripe does not accept businesses based in Serbia. Paddle, a merchant of record that also handles VAT, does. A registered business is needed first.
  - Inside the store apps, credits must be sold through Apple's and Google's own billing.

### Already done (merged to `main`)

| PR | What |
|---|---|
| #6, #9, #10 | Spotify music look in Settings, the plan card and the Train screen (shown as "Soon") |
| #11 | Settings redesign: grouped list, sub-screens, saves as you go |

## Roles

The app already has **user** and **admin** roles, an admin screen, and a cap of 20 AI plans a day for users (admins have no cap). The plan adds **super user** between them.

| Capability | User | Super user | Admin |
|---|---|---|---|
| Create and plan workouts | Yes, free daily plans | Yes, plus plans paid with credits | Unlimited |
| Run the workout flow, history, progress | Yes | Yes | Yes |
| Themes, sketches, exercise guides | Yes | Yes | Yes |
| Buy and spend credits | Can buy; buying makes them super | Yes | Can grant credits to anyone |
| AI coach chat ("Ask coach") | No | Yes, paid with credits | Yes |
| Music: playlist shortcuts | No | Yes | Yes |
| Manage users, roles, credits, usage | No | No | Yes |
| See every user's workouts | Own only | Own only | All |

- **Becoming a super user:** automatically on the first credit purchase, or when an admin grants it. They stay super while they hold credits, or for 30 days after the last purchase. *Assumption to confirm.*
- **Admin vs source code:** the admin role controls people and usage inside the app only. Rights over the source code are set in GitHub, where Lazar owns the repository and adds collaborators.

## Features

Effort is in developer-days for one developer working with Claude Code, tests and review included.

### F1 · Three roles and an upgraded admin console

- **Backend:**
  - a role check used by every route
  - `super` gets its own daily plan allowance
  - an audit table records every role and credit change an admin makes
- **Admin screen:** change role (user / super / admin), suspend or reactivate an account, see each user's plans used, credits and last activity.
- **App:** a role badge in Settings; super-only parts are hidden for users.
- **Effort** 4–5 · **Viability: high.** It extends the existing roles, admin routes and usage table.

### F2 · Credit wallet and ledger

- **Ledger:** every credit movement is one row, and the balance is the sum. Nothing is edited in place.
- **What credits pay for:** an AI plan beyond the free daily plans, and an AI coach question. Prices are an open decision.
- **Spending:**
  - reserved atomically, like the current daily limit
  - refunded automatically if the AI call fails
- **User view:**
  - balance and history in Settings
  - the cost is shown before "Plan my workout" once the free plans are used up
- **Admin:** grant or remove credits with a reason, which goes into the audit log.
- **Effort** 4–6 · **Viability: high.** No outside approval is needed.

### F3 · Buying credits (web)

- **What users buy:** credit packs (for example 50 / 150 / 500) through a checkout that opens inside the web app. A confirmed payment adds the credits and makes the buyer a super user.
- **Provider:** [Paddle](https://www.paddle.com/help/start/account-verification/which-countries-are-supported-by-paddle) as merchant of record.
  - Serbia is not on its unsupported list.
  - It handles VAT and sales tax for every buyer country ([Paddle docs](https://developer.paddle.com/concepts/sell/supported-countries-locales)).
  - [Stripe is not available to businesses in Serbia](https://1office.co/blog/how-can-e-residents-apply-and-benefit-for-a-stripe-account/).
- **Backend:**
  - a Worker webhook route checks Paddle's signature and writes one ledger row per transaction id, so a repeated webhook can't add credits twice
  - refunds and chargebacks write a negative row
- **Effort** 5–7 plus business and Paddle setup · **Viability: medium.** The critical path is the registered business and Paddle approval.

### F4 · Super-user AI features

- **AI coach chat:** turns "Ask coach about this exercise" (now "Soon") into a real chat. The plan and recent history go in as context, and each answer costs credits.
- **More plans:** extra plans beyond the free ones, and "swap this exercise" inside a plan.
- **Effort** 8–12 · **Viability: high.** It uses the Claude API the app already calls.

### F5 · Music for super users

- **As asked, paying credits to connect Spotify and control playback: viability low, do not build.**
  - Playback control makes the app a Streaming SDA ([Developer Terms](https://developer.spotify.com/personal/documentation/terms.md)), and Spotify forbids in-app payment in those ([Developer Policy §IV](https://developer.spotify.com/business/documentation/policy.md)).
  - The Personal tier is non-commercial: the owner plus 5 added users ([access tiers](https://developer.spotify.com/business/documentation/web-api/concepts/access-tiers), [user management](https://developer.spotify.com/personal/documentation/web-api/concepts/user-management.md)).
  - The Business tier needs a registered business, KYB checks and approval ([December 2026 changelog](https://developer.spotify.com/personal/documentation/web-api/references/changes/december-2026)), and the commercial rules above still apply.
- **Proposed instead, playlist shortcuts: viability high.**
  - A super user saves a Spotify playlist link per session type.
  - The plan card and Train screen show a button that opens it in the Spotify app.
  - The already-merged Music look is reused.
  - **Effort** 2–3.

### F6 · iPhone and Android apps in the App Store and Google Play

- **Build:** the same code ships as a native app built with [Capacitor](https://capacitorjs.com/). The app files are bundled inside, so it opens offline.
- **Native features:** Apple rejects wrapped websites under guideline 4.2 ([example](https://developer.apple.com/forums/thread/812889)). Planned:
  - rest-timer notifications that fire with the screen locked
  - haptics
  - sign-in kept in Keychain / Keystore
  - optionally, export to Apple Health / Health Connect
- **Payments in the store apps:**
  - The iPhone app must sell credits through Apple's in-app purchase ([example rejection](https://developer.apple.com/forums/thread/835487)). The US storefront may also link to web checkout ([summary](https://daringfireball.net/linked/2025/05/02/updated-app-review-guidelines-us)).
  - Google Play allows a web link or alternative billing alongside its own billing in the EEA, UK and US ([billing choice](https://support.google.com/googleplay/android-developer/answer/17161464)). Elsewhere, Play billing is required.
- **Fees:**
  - Apple: 15% in the Small Business Program ([Apple](https://developer.apple.com/support/compare-memberships)).
  - Google: from 10%, plus a 5% billing fee for Play billing in the US, UK and EEA ([Android Developers blog](https://android-developers.googleblog.com/2026/06/play-expanded-billing.html)).
- **Backend:** Apple and Google purchases are verified on the server and written to the same ledger as Paddle.
- **Store requirements:**
  - in-app account deletion ([Apple 5.1.1(v)](https://developer.apple.com/help/app-review/guideline-reference/5-1-1-account-deletion))
  - privacy policy, Apple privacy labels, Google Play Data safety
- **Accounts:** Apple 99 USD a year; Google Play 25 USD once.
  - A new personal Google Play account needs a closed test with at least 12 testers for 14 days ([Play Console help](https://support.google.com/googleplay/android-developer/answer/14151465)).
  - An organization account avoids that.
- **Pipeline:** a GitHub Actions macOS runner (or Xcode Cloud) builds and uploads to TestFlight; an Android job uploads to the Play internal track.
- **Effort** 18–25 plus review · **Viability: medium.** The risks are Apple 4.2 review and three payment channels.

## Viability and delivery order

| Feature | Effort (dev-days) | Viability | Depends on | Main risk |
|---|---|---|---|---|
| F1 Three roles + admin console | 4–5 | High | Existing roles and admin screen | An admin mistake changes someone's access, so every change is audited |
| F2 Credit wallet and ledger | 4–6 | High | F1 | Pricing credits below the real Claude cost |
| F5 Playlist shortcuts | 2–3 | High | F1 | Low: links only |
| F4 Super-user AI features | 8–12 | High | F2 | AI chat cost; injury-related answers |
| F3 Buying credits (Paddle) | 5–7 + setup | Medium | F2, registered business, Paddle approval | Approval timing; refunds and chargebacks |
| F6 iPhone and Android store apps | 18–25 + review | Medium | F2, F3, developer accounts | Apple 4.2 rejection; three payment channels |
| ~~F5 Spotify playback control (as asked)~~ | — | Low | Spotify written permission | Breaks Spotify's terms if shipped with payments |

**Total:** 41–58 developer-days, about 8–12 weeks.

```mermaid
flowchart LR
  P1["1 · Foundations<br/>F1 roles + admin<br/>F2 credit wallet<br/>8–11 days"] --> P2["2 · Paid value<br/>F5 playlist shortcuts<br/>F4 AI coach + more plans<br/>10–15 days"]
  P2 --> G1{"Gate 1<br/>business registered,<br/>Paddle approved,<br/>prices set"}
  S1["Parallel from week 1:<br/>register business, apply to Paddle"] -.-> G1
  G1 --> P3["3 · Payments live<br/>F3 buy credits<br/>5–7 days"]
  P3 --> G2{"Gate 2<br/>developer accounts open,<br/>Google closed test passed<br/>or organization account"}
  S2["Parallel:<br/>Apple + Google accounts, store listings"] -.-> G2
  G2 --> P4["4 · iPhone + Android<br/>F6 store apps<br/>18–25 days + review"]
```

Each feature ships as its own pull request, in this order. From F2 onward, admins can grant credits, so F4 is tested end to end before real payments exist.

## Risks and constraints

- **Spotify terms change often:** Development Mode was cut in February 2026 and renamed the Personal tier in December 2026 ([Feb 2026](https://developer.spotify.com/blog/2026-02-06-update-on-developer-access-and-platform-security), [Dec 2026](https://developer.spotify.com/personal/documentation/web-api/references/changes/december-2026)). Nothing paid should depend on the Spotify API.
- **Selling needs a business:** Paddle pays out to a supplier, which means a registered business in Serbia with its own tax and bookkeeping duties. Get local advice; this plan is not legal or tax advice.
- **Privacy policy and terms of sale:** required once money and accounts mix.
- **AI cost vs credit price:** price credits from the real Claude cost recorded in the usage table, and review monthly.
- **Health answers:** the paid AI coach must state that it is not medical advice, and point to a professional for pain or injury.
- **Abuse:** sign-up is open. Free plans, credits and refunds need per-account limits, and webhooks must be signature-checked.
- **Store review:**
  - Apple can reject a build that feels like a website (4.2) or that sells credits outside its in-app purchase (3.1.1). Plan two review rounds for the first release.
  - Store fees come off every store sale.

## Decisions needed before the build

- [ ] Accept music as playlist shortcuts for super users, and park Spotify playback control?
- [ ] Free plans per day for users (today 20), and the super-user allowance.
- [ ] Credit packs and prices on the web, and store prices that keep the same margin after store fees.
- [ ] Super-user rule: super while holding credits, for 30 days after a purchase, or until an admin removes it?
- [ ] Register a business and apply to Paddle now, so F3 isn't waiting at the end?
- [ ] Open the Apple and Google developer accounts under the business (organization account on Google Play), or as a person?
- [ ] Which native features go in the first store release: rest-timer notifications and haptics only, or also Apple Health / Health Connect?
- [ ] Confirm the order F1 → F2 → F5 → F4 → F3 → F6, one pull request per feature.
