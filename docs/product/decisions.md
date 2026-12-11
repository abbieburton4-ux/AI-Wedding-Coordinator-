# Product decisions

Settled and proposed product decisions, one entry per decision, newest at the bottom. The highest `PD-NNN` is current; superseding a decision takes a new entry, not an edit. Only the product lane edits this file, through the `product-call` skill, which also defines the format and statuses.

---

## PD-001 — This app plans one wedding, for the couple and their wedding party

**Date:** 2026-11-04 · **Status:** ratified (by the owner, one of the couple, 2026-11-04: "yes, just for our own wedding")
**Context:** This app is VenueFlow (AI Wedding Coordinator is the same app), built for the XPRIZE as a SaaS for many couples (paid checkout) and planners (subscriptions). A friend's agent-setup audit (2026-11-04) described this repo as meant for one wedding, used by the people planning it. The owner, who is one of the couple and makes decisions for the app (`wedding.md`), confirmed it on 2026-11-04.
**Options:** A: keep the multi-customer SaaS shape. B: run it as a private single-wedding app.
**Decision:** B. This is a private app for the couple's own wedding. Agents treat checkout, planner, admin, subscriptions and the marketing landing as legacy: they don't extend those surfaces and don't remove them either. Removing them is a separate decision (backlog B12).
**Rejected because:** A has no customers to serve here, and it adds payment, tenancy and marketing work that does nothing for this wedding.
**Note (2026-11-04):** the owner said who uses the app. For now: the couple and family of the couple, not wedding party members who aren't family ("no, just family for now but in the future yes"). The wedding party gets access later, when the owner adds them (backlog B22). This decision is unchanged. Current access levels are in `wedding.md`.

---

## PD-002 — Who can sign in, and how the owner manages access

**Date:** 2026-11-04 · **Status:** ratified (by the owner, one of the couple, 2026-11-04: "approve, yes to (a) and (b). for c, not yet")
**Context:** Backlog B10 and B22. No real wedding details have been entered into a running copy of the app yet (answer to call (c): "not yet", owner, 2026-11-04), so there's no existing data to carry over. Migrations still come before the new tables, so that data entered later is safe (rule 6). The owner wants three access levels (`wedding.md`): the partner (the groom) edits everything; family (4 parents, 2 siblings) view only, including the budget and dietary notes; wedding party members who aren't family get no access for now, but will later. The owner wants to add people and change permissions later, with several people per role. What the code does today:
- **Open sign-in.** A `mock-<id>` token signs in as anyone and creates the account if it doesn't exist (`auth.py:49`, flags default on in `config.py:21-22`). A second path accepts HS256 tokens signed with a default secret that's committed in the repo (`config.py:11`, `auth.py:73`). It also takes the user's role from the token and auto-creates the user, so turning the mock flags off doesn't close it. Real Firebase sign-in (email and password, or Google, `frontend/src/app/auth/AuthProvider.tsx`) auto-registers any new account as a couple (`auth.py:117-124`).
- **One owner per wedding.** A wedding has one `couple_user_id` and an optional `planner_user_id` (`models.py:40-41`). Every wedding endpoint checks one of those two (11 places in `weddings.py`, plus `payments.py:60`). So the partner and family can't be given access without a schema change. `User.role` is a single legacy value (couple, planner or admin, `models.py:19`) with no view-only level.
- **Firebase.** `FIREBASE_PROJECT_ID` defaults to `venueflow-dev` (`config.py:12`). [ASSUMPTION] That's the upstream VenueFlow project, not one the couple own.
**Options:**
- **A: Personal sign-in plus a list of who's allowed in, managed by the owner in the app.** Each person signs in with their own account through a Firebase project created under the owner's Google account. Google sign-in is the main way in, with email and password as a fallback. The app keeps a list per wedding of allowed email addresses, each with a level (owner, can edit, view only). Anyone not on the list is refused; there's no self sign-up. The owner adds or removes an email and changes its level on a settings screen, and any number of people can share a level. The app never emails invitations (hard rule 1). The owner tells people themselves.
  - *Couple's cost:* the owner sets up the free Google sign-in service (Firebase) under their own Google account themselves, following a step-by-step guide the team writes for them ([ASSUMPTION] about an hour). Each family member uses their Google account, or an email and password if they don't have one. Firebase sign-in is free at this size (about 50,000 monthly users on the free plan, per [Firebase pricing](https://firebase.google.com/pricing); verify before relying on it).
  - *Build:* a new membership table, which means introducing migrations first (rule 6). Rewrite the wedding access checks to use membership and level. Block every edit, and every agent run, for view-only users in the backend, not just by hiding buttons. Add the settings screen. Turn mock sign-in off by default, remove the default-secret HS256 path, and stop auto-creating unknown users. This is the largest build of the three.
- **B: Personal sign-in, but the allowed list is in server config that engineering edits.** Same sign-in as A. The list of emails and levels sits in a backend setting, not a screen.
  - *Couple's cost:* the same Firebase setup as A. Every change of access means asking whoever maintains the app and waiting for a redeploy.
  - *Build:* smaller. The level checks and the lock-down are the same as A. No settings screen. It probably still needs a membership link, or something like it, for the partner and family to reach the wedding.
- **C: Shared logins per level.** One login for "can edit" and one shared "family" login.
  - *Couple's cost:* the least setup.
  - *Build:* small.
  - *But:* nobody can be removed without changing the password for everyone. There's no record of who changed what. A forwarded family password exposes guests' dietary notes (health data, rule 3).
**Decision:** A, built in two steps.
- *Step 1:* lock down sign-in (mock off by default, the HS256 default-secret path removed, no auto-created accounts). Add migrations, then the membership list, seeded with the owner and the groom.
- *Step 2:* the settings screen to add people and change levels.
- *Who manages access:* the owner and the groom can both add people and change access (call (a)). The groom is also a second owner of the Firebase project.
- *The owner's own level:* edit everything (call (b)).
- *Guide:* the team writes the owner a step-by-step guide to set up Firebase.
**Technical choices settled by the team** (the owner asked not to be given technical questions, `wedding.md`, 2026-11-04; they approve the recommendation as a whole):
- *Sign-in method:* Google sign-in is the main way in. It matches the owner's preference for a user-friendly app with Google suite integrations, and it's already supported by the frontend (`AuthProvider.tsx`, `signInGoogle`).
- *Fallback:* email and password stays available but secondary. We don't know whether all six family members have Google accounts, and asking them would be a technical question. It costs little: Firebase supports it and the frontend already has it (`signInEmail`). Password-reset emails are sent only when the person themselves asks, so no agent sends anything (hard rule 1).
- *Who owns the Firebase project:* the owner's own Google account, so the couple control sign-in and it isn't the upstream `venueflow-dev`. [ASSUMPTION] This is the owner's preference. They confirmed it by approving this PD.
**Couple's calls, answered 2026-11-04:**
- (a) Can the groom also add people and change access, so nobody gets locked out? *Recommended: yes.* **Answer: yes.**
- (b) Does the owner get edit-everything access, like the groom? *Recommended: yes.* **Answer: yes.**
- (c) Has anyone already put real wedding details into a running copy of the app? **Answer: "not yet".** There's no existing data to carry over.
**Rejected because:**
- B fails the owner's explicit requirement to add people and edit permissions themselves.
- C can't remove one person, can't say who did what, and puts health data behind a shareable password.
**Adversarial pass on A:**
- *Lockout:* if only the owner can manage access and they lose their account, nobody can fix it without engineering. Call (a) addresses this.
- *Family friction:* family without Google accounts fall back to email and password. That means one more password for them to remember, which the fallback accepts as the price of not excluding anyone.
- *Google dependency:* if the owner's Google account is lost or suspended, the Firebase project goes with it. Call (a) reduces the risk to who can manage access, but not to project ownership. With (a) answered yes, the groom is added as a second owner of the Firebase project during setup.
- *Depends on hosting:* Firebase's allowed sign-in domains have to match where the app runs (B14), so A can be set up locally first but not finished until hosting is decided.
- *Levels are fixed:* this covers owner, edit and view only. Finer levels, such as budget hidden for some people, aren't covered and would need a new PD.
- *Who's out of scope:* guests signing in to RSVP aren't covered.
- *Who owns sign-in:* until the couple's own Firebase project replaces `venueflow-dev`, real sign-ins would land in a project they don't control.
**Note (2026-11-04), email confirmation:** email and password sign-in (the fallback) needs a "confirm your email" step. When someone signs up with a password, Google's sign-in service (Firebase) sends them one confirmation email, and only when they ask for it. The owner approved allowing it so family without a Google account can get in: "yes, and allow the email confirmation" (owner, one of the couple, 2026-11-04). This is a couple's call because it's an email to a family member. The person triggers it themselves and Firebase sends it, so no agent sends anything (hard rule 1).
**Note (2026-11-05), the settings screen (B22, PR #14):** owner (one of the couple), 2026-11-05: "block it, keep no".
- *Can one of the couple remove the other's power to manage access?* **No: blocked on the screen.** Neither owner can remove or demote the other. If it's ever really needed, the team does it on the owner's request.
- *Can the screen make anyone else an access manager?* **No.** Only the owner and the groom manage access. Everyone else is "can edit" or "view only".
**Note (2026-11-05), look-alike emails (B39):** the security review of PR #18 found that sign-in might treat an address with a look-alike letter (for example, from another alphabet) as one of the couple's or as one on the access list. Owner (one of the couple), 2026-11-05, asked "Shall I get a fix approved and built?": "sure".
- *Decision:* an address only matches the couple's or an access-list entry if it's the same address, letter for letter. Capital letters and spaces at either end don't matter; look-alike letters never count as a match.
- *Left to the team:* how the comparison is done, and the checks that prove it.
- *Guard:* no one already on the access list may lose access because of the change. If an address can't be matched safely, sign-in refuses it with a clear message rather than guessing.

---

## PD-003 — Remove the old business screens and the payment gate

**Date:** 2026-11-04 · **Status:** ratified (by the owner, one of the couple, 2026-11-04: "approve, nothing to keep")
**Context:** Backlog B12. PD-001 makes this a private app for one wedding but left the leftover VenueFlow business features in place until the couple decide. What the code does today:
- **Payment gate.** `REQUIRE_PAYMENT` defaults to `True` (`config.py:61`).
  - After setup, the planner builds a free "preview" of the budget and timeline (`planner.py:170-172`).
  - Venue and supplier matching only runs after checkout (`weddings.py:53-59`, `payments.py:19-31`). The dashboard shows a teaser with a button to `/wedding/checkout` (`Dashboard.tsx:306-407`).
  - With the default mock provider, checkout records a €299 "succeeded" coordinator-fee `Payment` row in the couple's data (`payments.py:59-75`, `COUPLE_PRICE_EUR`). That's a payment nobody made (rules 4 and 10).
  - The Stripe path, a signed `/webhooks/stripe` webhook, and a dev-only `/webhooks/debug/stripe-mock` endpoint (`webhooks.py:19-81`) could take real money if they were configured.
- **Planner area** (`/planner`: overview, clients, tasks, subscriptions, analytics, concierge) and **admin console** (`/admin`: overview, planners, agent log) are routed in `App.tsx:67-88` for the `planner` and `admin` roles. Several views are hard-coded (`admin/views/Overview.tsx`, `AgentLog.tsx` [B9], `planner/views/Subscriptions.tsx`). They're backed by `/auth/planner` (dev-only since PR #7, `auth.py:187-225`), `/metrics` (planner and admin only, `metrics.py:16`) and `seed_pilot.py` (3 pilot planner accounts).
- **Marketing landing.** `/`, `/experience` and every unknown path show the public VenueFlow marketing site (`App.tsx:39-44`).
- **Dependants.** `verify_endpoints.py` exercises `/auth/planner`, checkout, the Stripe webhook and `/metrics` (lines 43-303). It also includes the viewer checks from PD-002. The docs that describe the gate or these screens are `RUNBOOK.md`, `README.md`, `docs/architecture.md`, `docs/ERD.md`, `docs/user-stories.md`, `backend/.env.example:37` and `.agents/AGENTS.md`. The `Payment` and `Subscription` tables are in the baseline migration.
**Options:**
- **A: Remove them.** Delete checkout and the payment gate, the Stripe and mock-payment code, the planner area, the admin console, subscriptions and the marketing landing. Opening the app goes straight to sign-in, then to the wedding.
  - *Couple's cost:* nothing to do. They lose nothing they use.
  - *Build:* medium, in two steps.
    - Step 1: turn the gate off and unroute the screens.
    - Step 2: delete the dead frontend views, backend endpoints and `seed_pilot.py`. Remove the verify checks for removed endpoints, as an explicit, reviewed part of the removal (rule 8). Update the docs.
    - Git keeps everything, so it can be brought back.
- **B: Hide them, keep the code.** Turn the gate off and unroute the screens, but leave the code and endpoints in place.
  - *Couple's cost:* nothing to do.
  - *Build:* small.
  - *But:* the checkout and Stripe endpoints stay callable. Future agents keep tripping over code that no longer matches the app, which is how the €299 fake payment and the planner auto-sign-up got this far.
- **C: Only turn the payment gate off.** Leave the screens routed.
  - *Couple's cost:* they'd still see the old checkout button and marketing pages.
  - *Build:* smallest.
**Decision:** A, in two steps.
- *Step 1:* turn the payment gate off and unroute checkout, the planner area, the admin console, subscriptions and the marketing landing, so the app opens on sign-in.
- *Step 2:* delete the dead code, `seed_pilot.py`, the verify checks for removed endpoints only (reviewed, rule 8), and update the docs.
**Technical choices settled by the team** (the owner asked not to be given technical questions, `wedding.md`):
- *No automatic vendor matching at setup.* With the gate off, setup would otherwise run venue and supplier matching straight away (`weddings.py:84`, `with_cascade`). Today that can only suggest Irish vendors (B11). Matching runs only when the couple ask for it (the existing match endpoints, `weddings.py:433`, `460`) until B11 is settled.
- *Keep the `Payment` and `Subscription` tables for now.* Dropping them is a migration with no benefit while they're empty. A later clean-up can drop them.
- *The couple's own spending is a separate thing.* Their payments to vendors belong to budgeting (B23), not to this checkout.
- *Remove the planner and admin roles* from routing and sign-in. `/metrics` goes with them, so B9 and B18 close as moot. B8 (token counts) still applies to the decision log.
**Couple's calls, answered 2026-11-04:**
- (a) Is there anything in the old screens (the planner area, the admin console, the public homepage) that you use or want to keep? *Suggested: no.* **Answer: "nothing to keep".**
**Rejected because:**
- B leaves the money-taking code reachable, and the confusion that caused real bugs.
- C leaves the couple looking at a checkout and a sales site in their own wedding app.
**Adversarial pass on A:**
- *Losing something useful:* the admin agent log was meant to show what the AI decided. It's hard-coded today (B9), so nothing real is lost. A real "what the AI did" view for the couple could be a later PD if they want one.
- *Losing the ability to sell the app:* PD-001 already rules that out. Git keeps the code if that ever changes.
- *Tests shrinking:* removing verify checks could hide a regression. Only checks for removed endpoints go, and the PD-002 access checks stay.
- *Hosting and the domain:* the marketing site lives at `venueflow.ie` (B14). Removing the landing doesn't decide hosting or the domain; that's the next PD.

## PD-004 — What "in depth budgeting" covers (must-have 1)

**Date:** 2026-11-04 · **Status:** ratified (by the owner, one of the couple, 2026-11-04: "option c"; call (b): "yes")
**Context:** Backlog B23. Budgeting is the couple's first must-have (`wedding.md`). Today the planner creates budget categories with a planned and a spent amount, but nobody can add, edit or record anything (the only budget endpoint is read-only). Live amounts show in euros, though the couple want US dollars (B11). With no live lines, the screen shows made-up dollar figures that look real (B28). The total budget is still [GAP] ("still being determined", owner, 2026-11-04). Family (view only) can see the budget.
**Options:**
- **A: Planned vs actual, plus vendor payments.** The couple add, rename and remove categories, and set a planned amount for each. Under each category they record vendor costs: the quoted price, the deposit, and the remaining payments with due dates. Each payment is ticked as paid by a person; the app never marks anything paid (hard rule 4). The screen shows totals, what's left, and the next payments due. The total budget can stay blank until the couple set it.
  - *Couple's cost:* entering each vendor's price and payment dates as they book.
  - *Build:* medium. New tables with a migration, edit screens, amounts in dollars, stored as whole cents.
- **B: Planned vs actual only.** Editable categories with a planned and a spent amount each, and totals. No payments or due dates.
  - *Couple's cost:* less typing, but payment due dates live somewhere else.
  - *Build:* small.
- **C: A, plus who's contributing.** Everything in A, and a record of who is paying for what (for example, a parent covering a category).
  - *Couple's cost:* the same as A, plus agreeing contribution amounts with family. Family can see the budget, so they'd see each other's contributions.
  - *Build:* medium-plus.
**Recommendation:** A. It covers what usually goes wrong with wedding money (missed deposit dates and creeping totals) without asking the couple to put family contributions on a screen family can see. C can be added later.
**Technical choices settled by the team:** amounts in US dollars, stored as whole cents (rule 4). A Google Sheets export is a later step, in a separate PD on Google integrations.
**Decision:** C. Planned vs actual per category, vendor prices, deposits and payment due dates, plus a record of who is contributing to what. Family (view only) can see contributions, as with the rest of the budget. The couple tick payments as paid; the app never does (rule 4). Once the couple set a total, the AI suggests a starting split across categories. It's labelled as a suggestion and the couple edit it (call (b)).
**Couple's calls:**
- (a) A, B or C? *Recommended: A.* **Answer: "option c".**
- (b) Should the AI suggest a starting split across categories once you set a total? It would be labelled as a suggestion, and you'd edit it. *Recommended: yes.* **Answer: "yes".**
**Rejected because:**
- A leaves out who is contributing, which the couple want.
- B has no payments or due dates, so deposits would be tracked somewhere else.

## PD-005 — Delete the old sales list and the real-looking contacts in the prototype

**Date:** 2026-11-05 · **Status:** ratified (by the owner, one of the couple, 2026-11-05: "yes, you can delete the contact details and ols sales spreadsheet")
**Context:** Backlog B6 and B13. `planner-targets.xlsx` is VenueFlow's old sales prospect list: named people at real planning businesses, with their contact details. `streamlit_mock/` (the first prototype) holds demo emails and Irish mobile numbers that look real (found in PR #13). Both are in this public repo, and both may be other people's personal data (rule 3).
**Options:** A: delete them. B: keep them.
**Decision:** A. Delete `planner-targets.xlsx`. Remove or replace the real-looking emails and phone numbers in `streamlit_mock/` with obviously fictional ones (for example `@example.com`, no phone numbers). The rest of the prototype folder stays: whether to archive it all is still the owner's call (B13).
**Technical choices settled by the team:** deleting a file doesn't remove it from git history, so old copies stay visible in the repo's past commits. Erasing them from history needs a force-push, which the guardrails block, and it would be a separate owner decision. It isn't part of this decision.
**Rejected because:** B keeps other people's contact details published.
**Extended (2026-11-05):** also delete `outreach-list.xlsx` (another old sales list: about 43 named people at planning businesses, with social media handles) and the whole first prototype, `streamlit_mock/`. Owner (one of the couple), 2026-11-05: "Delete the second old outreach list and the whole first prototype". This settles the prototype part of B13. Git history still keeps old copies, as above.
**Extended again (2026-11-05), past prospects' first names (B40):** PR #20 found four first names of past sales prospects, one linked to a business, in `docs/runway.md`, `scripts/build_tracker.py` and probably `runway-tracker.xlsx`. Owner (one of the couple), 2026-11-05, asked "Shall we remove those too?": "yes". Remove them or replace them with roles (for example "a planner in Dublin"), wherever they appear in the repo's current files. Git history still keeps old copies, as above.

## PD-006 — Where the app and its data live, and what that costs

**Date:** 2026-11-05 · **Status:** superseded by PD-008 (the owner chose Replit, 2026-11-05)
**Context:** Backlog B14. The app runs only on a developer's computer, so nobody can use it for real yet, and real guest details (including dietary notes, which are health data) shouldn't go in until it has a proper home. The old deploy workflow would publish only the screens, with no database, to `venueflow.ie`, the original VenueFlow author's web address. The owner wants a user-friendly setup that works with Google's tools (`wedding.md`), and sign-in is already Google's (Firebase, PD-002). The app needs four things hosted: the screens, the backend with its background worker, a database, and the Gemini AI. About 8 people use it (the couple and 6 family members). Prices below were checked on 2026-11-05. They're estimates, not quotes, and Google can change them.
**Options:**
- **A: Google Cloud, under the owner's Google account (the same account as sign-in).** Screens on Firebase Hosting. Backend and worker on Cloud Run. A small Postgres database on Cloud SQL in Google's Iowa region (`us-central1`, the nearest to Chicago) with daily automatic backups. Background jobs on Cloud Tasks. Gemini on the paid tier.
  - *Monthly cost, estimated:* database about $8–10. Google's own example for the smallest database is $9.37 a month ([Cloud SQL pricing examples](https://cloud.google.com/sql/docs/postgres/pricing-examples?hl=en)). Backend: $0 expected, because 2 million requests a month are free ([Cloud Run pricing](https://cloud.google.com/run/pricing)). Background jobs: $0, because the first million a month are free ([Cloud Tasks pricing](https://cloud.google.com/tasks/pricing)). Screens: $0, inside Firebase Hosting's free 10 GB of storage and 360 MB a day of traffic ([Firebase pricing](https://firebase.google.com/pricing)). Gemini: [ASSUMPTION] a few dollars a month or less at this use, to be measured once it runs. **Total about $10–15 a month**, plus the web address. That's roughly $120–180 from now to an October 2027 wedding.
  - *Couple's cost:* about an hour following a step-by-step guide the team writes. Turning on billing on the owner's Google account with a payment card. Setting a spending alert. The groom is added as a second owner, as with sign-in.
  - *Build:* small to medium. The app was built for Google Cloud (it already uses Cloud Tasks), so the team mostly writes deployment settings and the guide.
- **B: An all-in-one hosting service (for example Render), with Google sign-in kept.** Roughly $7 a month for the backend and $6 a month for the smallest database ([Render pricing](https://render.com/pricing)), so about $13 a month, which is about the same as A.
  - *Couple's cost:* a second account and a second bill outside Google, and the data lives with a company the couple don't otherwise use.
  - *Build:* medium. The background jobs would need reworking, because Cloud Tasks is a Google service.
- **C: Don't host yet.** $0.
  - *Couple's cost:* nobody can use the app for real, and the budget and guest lists live somewhere else until it's hosted.
**Recommendation:** A. It keeps everything in one Google account the couple already control. It's the closest fit to how the app was built, so it's the least rework. It costs about the same as B.
**Technical choices settled by the team (if A):** the database is a managed Postgres with automatic daily backups. Secrets (the Gemini key, the worker and webhook secrets) are kept in Google's secret storage, never in git or in the screens (rule 5). Dev-only settings stay off (RUNBOOK). Firebase's allowed sign-in addresses are set to match the web address (PD-002). The old deploy workflow and the `venueflow.ie` address are retired. The team writes the guide; the owner presses the buttons.
**Couple's calls:**
- (a) A, B or C? *Recommended: A.*
- (b) Where the data is stored: Google's Iowa region, in the US. *Recommended: yes.*
- (c) Gemini AI on the paid tier, so Google doesn't use your wedding details to improve its products. On the free tier Google uses what you send it to improve its products, and "human reviewers may read" it. On the paid tier Google says it doesn't use your prompts or responses for that ([Gemini API terms](https://aistudio.google.com/docs/terms)). Costs a few dollars a month at most [ASSUMPTION]. *Recommended: paid.*
- (d) A spending alert on the Google account, emailed to the owner by Google. An alert warns you; it doesn't stop spending. *Recommended: alert at $25 a month.*
- (e) The web address. The owner asked for one based on the couple's first names, "if available" (2026-11-05). A `+` isn't allowed in web addresses, so the choices are spelled with "and", a hyphen or "plus". All three `.com` versions were unregistered on 2026-11-05 (registry lookup, which doesn't guarantee a purchase will go through). A `.com` costs $12 a year through Google ([Cloud Domains pricing](https://cloud.google.com/domains/pricing)) and renews automatically. The exact address isn't written here because this repo is public: [GAP] which spelling, and whether it's fine to record it here. *Recommended: the "and" spelling, in `.com`.*
- (f) What happens after the wedding: keep it running, or export everything and shut it down. *Can wait until after the wedding.*
**Decision:** awaiting couple.
**Rejected because:** awaiting couple.

## PD-007 — What the overall planning checklist covers (must-have 2)

**Date:** 2026-11-05 · **Status:** ratified (by the owner, one of the couple, 2026-11-05; calls (a)–(e) answered the same day: "select August 21 2027, and show a 'dates are provisional' but give me the option to change it. you can combine the ones that are overdue and put it in the longest month from now. dont lable them yet as overdue, but catch up. you can draft up an intiail jewish traditions list for me to review/add to")
**Context:** Backlog B24. The checklist is the couple's second must-have (`wedding.md`). Today the AI planner makes a short timeline of tasks, but nobody can tick them off, add or edit them, and it has no Jewish ceremony rules. On 2026-11-05 the owner brought their own checklist: 19 stages from "12 months before" to "post-wedding", with about 100 tasks, plus how the screen should work. The list stays in the owner's own file for now, pending call (e) ([checklist-list.md](checklist-list.md), part 1). The wedding date isn't fixed, and counting back from August 2027, the first three stages are already past.
**Decision:**
- **The list.** The checklist starts from the owner's list ([checklist-list.md](checklist-list.md), part 1), in the order given. The couple can tick tasks done, add their own tasks to any stage, rename tasks and delete any task.
- **The date.** Due dates are counted back from a provisional wedding date of 21 August 2027. The screen says the dates are provisional, and the couple can change the date; every due date then moves with it.
- **Stages already past.** Stages whose date has already passed are combined into one "Catch up" group. Its tasks are labelled "catch up", never "overdue".
- **Jewish traditions.** The product lane drafts a list for the couple to review and add to ([checklist-list.md](checklist-list.md), part 2). It isn't added to the checklist until they approve it.
- **The screen** (from the owner's spec): stages in order with a count each ("3 / 5"), an overall progress bar, a tick box per task, stages that fold away with the current one open, and a filter for All / Not done / Overdue. It works on a phone and with a keyboard.
**Couple's calls:**
- (a) When the "Catch up" group is due. I read "put it in the longest month from now" as: the catch-up tasks join the next stage still ahead, "9 months before", due 21 Nov 2026. The other reading is a separate group due one month from today (5 Dec 2026). *Recommended: the first reading, so nothing gets a made-up date of its own.* **Answer (2026-11-05): "21 november".** Catch-up tasks join the "9 months before" stage, due 21 Nov 2026 with the provisional date.
- (b) One shared checklist for the wedding: when you or the groom tick something, you both see it. Family can see it but not change it, as with the rest of the app. The owner's spec said each person's progress is saved separately. *Recommended: shared.* **Answer (2026-11-05): "One shared checklist? yes".**
- (c) This list replaces the AI planner's generated timeline on the checklist screen. Nothing is deleted; the AI's tasks just stop showing. *Recommended: yes. The AI timeline has no Jewish rules, and two lists would be confusing.* **Answer (2026-11-05): "you can combine the AI checklist with the one uploaded and then delete the AI".** So: the AI planner's tasks that aren't already on the owner's list are added to the checklist, as ordinary tasks the couple can edit or delete. Then the AI's separate timeline is deleted, and the planner stops making one.
- (d) Which draft Jewish traditions to add ([checklist-list.md](checklist-list.md), part 2). *Doesn't block the build: they can be added after the checklist works.* **Answer (2026-11-05): "cut J6, J14, J15, J16, J19, J22, J25 but keep the rest. combine find rabbi with find officiant".** 18 of the 25 draft tasks are added (J1–J5, J7–J13, J17, J18, J20, J21, J23, J24). J2 and the owner's list's "find the right person to officiate" task become one task.
- (e) Where the list came from. This project is public. If the list is copied from a wedding website, its wording goes only into the app's own database, not into this project's files. *Question for the owner: did you write it, or is it from a website?* **Answer (2026-11-05): "i got the checklist from loverly.com".** So the list's wording stays out of git. It goes only into the app's own database, loaded from the owner's file.
**Technical choices settled by the team:** when merging, an AI task goes into the stage nearest its due date, and a task that says the same as one on the owner's list is skipped, not duplicated; the merge is checked on a copy before anything is deleted. The checklist is saved in the app's database through the backend, not in the browser (rule 11), with a migration (rule 6). Owners and editors can tick and edit; viewers can only read (PD-002). If the date changes, stages move into or out of "Catch up" to match. A stage that passes from now on, with tasks not done, shows as "overdue" ("dont lable them yet as overdue" covers the stages already past). The loverly.com list is loaded into the database by a one-off import from the owner's file, kept outside git. Seeds and tests use fictional placeholder tasks. Ticking a task never marks a payment paid or a booking confirmed (rule 4).
**Rejected because:** a separate catch-up deadline would be a date nobody chose; separate checklists per person would split what the couple share; keeping the AI timeline would mean two lists. Call (c) chose merge-then-delete over keeping the AI timeline hidden. An earlier draft of this PD (options A: the owner's list with estimated dates, B: no dates until the date is fixed, C: a plain list) was replaced by this entry the same day, after the owner chose estimated dates from a provisional date.

**Update (2026-11-09):** the owner set the date to 23 October 2027 and said it is final ("yes, 2027. date is final"). See `wedding.md`. The setup form follows in B54 (#46).

## PD-008 — Host the app on Replit (supersedes PD-006)

**Date:** 2026-11-05 · **Status:** ratified (by the owner, one of the couple, 2026-11-05: "i am choosing replit"; calls (a)–(d) answered the same day)
**Context:** Backlog B14. PD-006 proposed Google Cloud. The owner has since set the app up in Replit and pushed the changes to `agent/fix-firebase-sign-in` (latest `ea21e16c`): one Replit app serves the screens and the backend, with Replit's managed PostgreSQL database, Firebase sign-in kept (PD-002), and the AI agents run inside each request instead of Google's task queue. Prices were checked on 2026-11-05 and are estimates, not quotes. Replit's own page lists the Core plan at $20 a month, or $18 billed yearly ([Replit pricing](https://replit.com/pricing)); it doesn't publish usage rates there. Third-party guides say Replit cut its publishing and database rates on 1 August 2026, and that the database is billed by the hours it's active ([SuperApp guide](https://superapp.dev/blog/replit-pricing), [Superblocks guide](https://www.superblocks.com/blog/replit-pricing)). Replit's production databases run on Neon, with a region set per database ([Replit docs](https://docs.replit.com/references/data-and-storage/production-databases)); which region this one uses is [GAP].
**Options:** A: Google Cloud (PD-006). D: Replit. (B, a separate host such as Render, and C, don't host yet, as in PD-006.)
**Decision:** D. The app is hosted on Replit. Estimated cost: the Core plan ($20 a month) plus usage, roughly $25–40 a month in total [ASSUMPTION], to be measured once it's running.
**Technical choices settled by the team:** before the app goes live: the Replit branch passes an independent review (sign-in, secrets, data), goes through a PR with the automatic checks, and its clashes with the checklist work are fixed (B46). Real data only goes in after that. Secrets live in Replit's secret storage, never in git or the screens (rule 5). Dev-only settings stay off (the run script forces them off). Schema changes still go through Alembic migrations (rule 6). The old GitHub Pages deploy workflow and the `venueflow.ie` address are retired. Because the agents run inside each request, a long AI task makes the screen wait (up to about 90 seconds); that's fine at this size.
**Couple's calls:**
- (a) The AI on Google's paid tier, so Google doesn't use your wedding details to improve its products ([Gemini API terms](https://aistudio.google.com/docs/terms)). A few dollars a month at most [ASSUMPTION]. *Recommended: paid.* **Answer (2026-11-05): "dont use Paid version of Google's AI".** The free tier is used.
- (b) A spending limit or alert on your Replit account. *Recommended: an alert at $50 a month.* **Answer (2026-11-05): "ok about the replit spending amount".**
- (c) Where the data is stored: the database's region, which the team will read from Replit's settings and report back [GAP]. *Recommended: a US region.* **Answer (2026-11-05): "here the data is stored: us location".** The team confirms the region is in the US before real data goes in.
- (d) The web address: Replit's free `.replit.app` address, or your own address from your first names (about $12 a year). *Recommended: your own address, with the "and" spelling, from PD-006.* **Answer (2026-11-05): "use  Replit's free address".** The app uses Replit's free `.replit.app` address; no domain is bought.
**Follow-up, ratified (owner, 2026-11-05, asked "Do you want to keep guest details away from the free AI? Yes or no?": "yes"):** on Gemini's free tier, Google may use what the app sends to improve its products, and human reviewers may read it ([Gemini API terms](https://aistudio.google.com/docs/terms)). Guest names, contact details and dietary notes (health data, rule 3) are the most sensitive things the app holds. **Decision:** the AI features never send guest names, contact details or dietary notes to Gemini. They work from counts and categories instead (for example "225 invited, 12 vegetarian"). [GAP] whether any agent sends them today; the engineer checks and fixes it (B49).
**Follow-up 2, ratified (owner, 2026-11-09, asked about names the privacy filter doesn't know yet, typed into chat, a task or a pasted vendor email: (1) show the cleaned text to check before sending, (2) send automatically, (3) turn off AI quote reading): "for guest privacy, I choose option 1".** **Decision:** before any AI call that carries free text the couple or a vendor wrote, the app shows the person the cleaned text that would go to Gemini, and nothing is sent until they click to send. Known names are still removed automatically. Applies to PR #44 (B49).
**Rejected because:** A means a second set-up when the owner already works in Replit; the owner chose Replit. The paid AI tier was declined by the owner.

## PD-009 — A setup form that fits this wedding (Chicago, dollars, Jewish ceremony)

**Date:** 2026-11-05 · **Status:** ratified (by the owner, one of the couple, 2026-11-05: "yes, write it up but it can go next/now")
**Context:** Backlog B51. On the Replit copy, signing in opens the setup form, because the new database has no wedding yet; the form creates the wedding record. The form was never removed (PD-003 removed checkout, the planner and admin areas and the marketing landing, not setup). It was built for Irish couples: only Irish counties, a required budget in euros, ceremony types that include "Irish Catholic" and no Jewish option, and generic defaults (Dublin, 120 guests, €35,000). Saving it as it is would record this wedding as being in an Irish county with a euro budget.
**Options:**
- **A: Fit the form to this wedding.** Fill it in from `wedding.md`; the couple check it and save. *Couple's cost:* one check-and-save. *Build:* small.
- **B: Skip the form; the team creates the wedding from `wedding.md`.** *Couple's cost:* nothing. *But:* agents don't write to the live database directly (AGENTS.md rule 6), so the owner would have to run a script, and the form would still be wrong if it's ever needed again.
- **C: Leave it, wait for B11** (Chicago vendors and regions). *But:* the couple can't start using the live app until then, or they start with a wrong record.
**Decision:** A, as the next item.
- The form is filled in from what the couple told us: Chicago, IL, United States; US dollars; Jewish ceremony; 225 invited; wedding date 21 August 2027, shown as provisional. Every field can still be changed.
- The budget can be left blank, because it's still being decided (`wedding.md`). A blank budget shows as "not set yet", never as $0 or an invented amount, and can be added later.
- No Irish counties, euros or "Irish Catholic" anywhere on the form. The ceremony choices include Jewish.
- Saving the form still never contacts a vendor and never starts vendor matching (PD-003).
**Technical choices settled by the team:** how the place and a blank budget are stored; the AI planner must not fail or leave the dashboard stuck on "building" when the budget is blank; the couple's names aren't sent to the AI (minimum context, rule 3). Vendor matching for Chicago stays with B11.
**Rejected because:** B needs the owner to run a script and leaves a broken form behind; C blocks the couple or starts them on a wrong record.

**Update (2026-11-09):** the owner set the date to 23 October 2027 and said it is final ("yes, 2027. date is final"). See `wedding.md`. The setup form follows in B54 (#46).

## PD-010 — Turn off Aurelia, the in-app assistant (typed chat and voice)

**Date:** 2026-11-09 · **Status:** ratified (by the owner, one of the couple, 2026-11-09: "you can turn off all of aurelia")
**Context:** Backlog B57. After B49 (#44), every AI feature shows the cleaned text and sends only on a click (PD-008 follow-up 2), but voice calls with Aurelia send what is said to ElevenLabs, a different AI company, without a preview. Asked whether to apply the same check, keep voice as is, or switch voice off until the guest list exists, the owner said "turn off Aurelia"; asked whether that meant voice only or the typed chat too, she chose all of it.
**Options:** A: turn off voice only. B: turn off all of Aurelia, typed chat and voice. C: keep both.
**Decision:** B. Aurelia is switched off: nobody in the wedding party can open the typed chat or start a voice call, and the app sends nothing to ElevenLabs or to Gemini through the assistant. The other AI features (budget split, venue and supplier matching, pasted vendor emails, plan updates) stay on, with the check-before-sending rule.
**Technical choices settled by the team:** turned off so it can come back with a small change (a setting, not deleting the code); the screens don't show a dead button or link; the backend refuses assistant calls too, not only the screens; past assistant records are kept, not deleted.
**Reversible:** yes. The couple can ask for it back later, for example once the guest list exists (B19).
**Rejected because:** A leaves a feature the owner doesn't want; C sends speech to a second AI company with no check.

## PD-011 — Load the owner's checklist from inside the app

**Date:** 2026-11-09 · **Status:** ratified (by the owner, one of the couple, 2026-11-09, answering who can use it: "everyone can see the checklist, doesnt have to be just me and the groom")
**Context:** Backlog B53. PD-007 loads the owner's list once with `manage_checklist.py`, run by the owner. On Replit the Shell reaches only the development database, but the couple's wedding is on the published app (`abbie-ai-wedding-planner.replit.app`, owner, 2026-11-09), which has its own production database. Reaching it from the Shell means pasting a database secret, which a non-technical owner shouldn't have to handle (B58).
**Options:**
- A: an owner-only "Load my checklist" step in the app. The owner picks her file in the browser; the app shows the practice-run counts (97 of her tasks, 18 Jewish-tradition tasks) and saves only when she clicks. It works once, like the script. The file's wording goes only into the app's database, never into git (PD-007 call (e)).
- B: copy the development database into production when republishing, after running the script there. That could overwrite anything already entered on the published app.
- C: the team gives Shell steps that use the production database secret.
**Recommendation:** A. No secrets, no Shell, and the same checks as the script.
**Decision:** A. Everyone with access sees the loaded checklist, as today (PD-007, PD-002). The load step follows the app's normal edit rights: owners and editors can run it (today that is the couple); viewers, including family, can't change anything, as PD-002 already sets. [ASSUMPTION] The owner's answer is read as approving A, with no extra restriction beyond normal edit rights.
**Technical choices settled by the team:** same checks as the script (refuses a second run, a changed or reordered file, a bad date); the practice run saves nothing; nothing from the file goes into git, logs or the AI; the file is not kept after loading.
**Also loaded (owner, 2026-11-09: "you can add the wildman deposit to the checklist that we will load"):** the Wildman BT payment tasks V1–V3 ([checklist-list.md](checklist-list.md), part 3) are added by the same load, alongside the Jewish-tradition tasks, with their fixed dates in the task wording (B56). Nothing is marked paid (rule 4).

## PD-012 — The Vendors screen: the couple's own vendor sections, no AI suggestions

**Date:** 2026-11-09 · **Status:** ratified (by the owner, one of the couple, 2026-11-09: "in the vendors page remove all of the suggested/curated vendors. create sections Venue - Wildmant BT https://www.wildmanbt.com/. create a section for food/drink, flowers/decoration, photographer/videographer, entertainment, hair/makeup, transportation. we will add details later. can remove the \"re-run venue matcher\" button")
**Context:** Backlog B61. The Vendors screen shows "Curated Vendors" from the AI venue and supplier matchers, which draw on an Ireland-only catalogue (B11), so none of them fit a Chicago wedding. The couple have chosen their venue (Wildman BT, `wedding.md`) and will pick the other vendors themselves.
**Decision:**
- The screen no longer shows suggested or curated vendors, and the "Run / Re-run venue matcher" button is gone.
- It shows the couple's own sections, in this order: **Venue**, with Wildman BT and a link to https://www.wildmanbt.com/ (owner-given); **Food & drink**; **Flowers & decoration**; **Photographer & videographer**; **Entertainment**; **Hair & makeup**; **Transportation**. All but Venue start empty; the couple add details later.
- Nothing says Wildman BT is booked or paid: the contract isn't signed yet (`wedding.md`), and the app never marks a booking confirmed (rule 4).
**Technical choices settled by the team:** the old suggestions are hidden, not deleted, so nothing is lost; the matcher code stays in the backend but nothing on screen starts it (B11 decides its future). Pasting a vendor's emailed reply (the AI quote reading, with the check-before-sending rule from PD-008) needs a vendor to attach to, so it returns when the couple can add vendors (call (a)).
**Couple's call:**
- (a) How you add details later. *Recommended:* in each section, you or the groom can add a vendor with a name, website, contact person, email or phone, a status (looking, contacted, booked) and notes. Family can see them but not change them. The status is only what you set; the app never changes it. **Answer (2026-11-09): "me and the groom be able to add a vendor to each section ourselves. your proposal sounds good".** So owners and editors (today the couple) add, edit and remove vendors in any section, with those fields; viewers, including family, only see them (PD-002). Pasting a vendor's emailed reply returns on each vendor.
**Follow-up, ratified (owner, 2026-11-09: "make each vendor its own tile with the status as a different color. and make a status for each category at the top so we know what still needs to be done"):**
- Each vendor is its own tile, with its status shown in a colour of its own: looking grey, contacted blue, booked green (owner, 2026-11-09: "make  Contacted: blue and not amber"), always with the word too, so it doesn't rely on colour alone.
- A summary at the top shows each of the seven categories with its status. *Decided-by-agent, reversible:* a category takes the furthest status of its vendors (booked if any vendor is booked; otherwise contacted; otherwise looking), and a category with no vendors shows "Still to do". Categories still to do or looking stand out, so the couple can see what's left. The summary only reflects what the couple set; the app never changes a status.
**Reversible:** yes. The suggestions and matcher can return once a Chicago catalogue exists (B11).

**Follow-up 2 (owner, 2026-11-09: "add a status option of Not Selected. what color do you recommend for this status?"), ratified (owner, 2026-11-09, on the recommended colour and summary rule: "yes, that sounds good").** A fourth status, **Not selected**, for vendors the couple have ruled out.
- *Recommended colour:* a muted red, with the tile faded and moved to the bottom of its section, so ruled-out vendors stay on record without crowding the ones still in play. Red reads as "no"; fading keeps it from looking urgent. Alternative: a darker grey, but that is easy to confuse with Looking.
- *Recommended summary rule:* Not selected vendors don't count toward a category's status. A category whose vendors are all Not selected shows "Still to do", because it still needs a vendor.
- As with the other statuses, only the couple set it; the app never changes it.


## PD-013 — The full wedding budget tracker (must-have 1, second round)

**Date:** 2026-11-09 · **Status:** ratified (by the owner, one of the couple, 2026-11-09: "Receipts and contracts: link to google drive is fine / b. sounds good / c. which team enters it? if its the engineering team then yes please / d. sounds good. lets get started")
**Context:** Backlog B65–B69. On 2026-11-09 the owner shared a detailed brief for a premium budget tracker (dashboard, categories, expenses, multiple payments, allocation, charts, upcoming payments, vendor links, sharing, export) and asked the product lane to inspect the app first and bring a proposal and a split into steps before any database change or build.
**What the app already has (PD-004, B23, inspected 2026-11-09):** a Budget screen with a total budget (can stay blank), editable categories with a planned amount, vendor costs under each category (free-text vendor name and quoted price), several payments per cost (deposit or payment, amount, due date, ticked paid by a person, with who and when), totals for planned, committed, paid and remaining, an overpaid warning, the next payments due, who's contributing, and an AI-suggested starting split. All amounts are whole US cents. Owners and editors edit; family can view. Missing: estimated vs final cost, payment method and reference, contract status, notes, archive and duplicate, category order and groups, default categories, a link to the Vendors page, payment status labels (partly paid, overdue), refundable deposits, search and filters, charts, the 7- and 30-day views, export, and attachments.
**Approach:** extend the existing budget, don't rebuild it. Every database change only adds tables or columns (no deletions), so existing data is kept and each publish shows additions only (B60). Totals are worked out when read, never stored. Money stays in whole cents. The couple record and tick payments; the app never marks anything paid (rule 4). Upcoming payments show inside the app; nothing emails or texts anyone (rule 1).
**Proposed steps (one PR and one publish each):**
1. **Expenses and payments that add up** (B65; database change). Each expense gets an estimated cost, a quoted cost, a final cost, contract status (none, sent, signed), payment method and notes, plus a link to a vendor on the Vendors page and archive. Each payment gets a method, a reference number, notes, the date paid, and a "refundable" mark (a refundable security deposit is tracked but isn't a cost). Status per expense: unpaid, partly paid, paid, overdue, using Chicago's date (folds in B45). A warning before payments exceed the cost. The parts of the app still reading the old budget move to it (folds in B44).
2. **The budget dashboard and allocation** (B66). Cards that answer: what can we spend, what have we committed, what have we paid, what do we still owe, what's coming up, are we within budget. Progress bars; each category's target, share of the total and what's left; warnings when a category or the whole budget goes over, or a new expense would; moving money between categories; an adjustable contingency category; short explanations of each figure.
3. **Categories and the expense list** (B67; small database change for order and groups). The default categories, add, rename, delete and reorder, duplicate an expense, and one list of all expenses with sorting, filters (category, paid / partly paid / unpaid / overdue, vendor, due date) and search.
4. **Charts and upcoming payments** (B68). Spending by category, target vs actual by category, payment progress, and an upcoming-payments timeline with due in 7 days, due in 30 days and overdue. Clicking a category opens its expenses. Uses the chart tool already in the app; no new dependency.
5. **Export** (B69). A CSV download of the summary, categories, expenses, payments and what's due, and a print-friendly page you can save as a PDF from the browser. A Google Sheets export stays a later step (PD-004). *(Changed 2026-11-12: the CSV is replaced by an Excel download, PD-019 and B91.)*
**Couple's calls:**
- (a) **Receipts and contracts.** The app can't store files today, and adding file storage is a storage decision with its own cost and privacy questions. *Recommended:* a link field on each expense and payment, so you can paste a link to the file in your Google Drive. Alternative: store files in the app (a separate decision later). **Answer: "link to google drive is fine".**
- (b) **Default categories.** *Recommended:* the nine groups from your brief become the categories (Venue & Catering, Photography & Entertainment, Attire & Beauty, Flowers & Decor, Planning & Stationery, Transportation & Accommodation, Ceremony & Legal, Additional Events, Other), plus Contingency (the brief's "Emergency expenses"), ten in all, each with a target. The items listed under each group (for example Photographer, DJ, Invitations) become one-tap suggestions when you add an expense, not empty rows that clutter the screen. Add Jewish-ceremony items to Ceremony & Legal: ketubah, chuppah, rabbi's fee. Anything you've already entered stays as it is. **Answer: "sounds good".**
- (c) **Wildman BT.** *Recommended:* the team enters the venue from your contract in step 1: $12,000 cost; payments of $6,000 due 11 Nov 2026 and $6,000 due 23 Sep 2027; and the $2,000 refundable security deposit due 23 Sep 2027. All start unpaid; you tick what you've paid. This finishes B56. **Answer: "if its the engineering team then yes please".** The engineering team builds the entries into the step 1 update, as a one-time data step that runs when it's published (no one types into the live app, rule 6); it skips anything already there, and never marks a payment paid.
- (d) **Order.** *Recommended:* steps 1 to 5 in that order, one at a time, each reviewed and published before the next. **Answer: "sounds good. lets get started".**
**Out of scope here:** emails or texts about payments (rule 1); an AI price check (switched off until it has US prices, B51); Google Sheets (later PD).

## PD-014 — The published app is Public on Replit; the app's own sign-in is the gate

**Date:** 2026-11-09 · **Status:** ratified (by the owner, one of the couple, 2026-11-09: "option A sounds good")
**Context:** The owner added three family members as View only on the "Who has access" screen. When they opened the app, Replit stopped them with "You don't have access to this published app. Switch to an account with access." The published app was set to private on Replit, so Replit turned them away before they reached the app's own sign-in. Their access-list entries were never checked. Replit's private options ("Workspace only", "Invite only") only admit people Replit itself knows ([Replit: private deployments](https://docs.replit.com/features/publishing/private-deployments), checked 2026-11-09).
**Options:**
- A: set the published app to Public on Replit. Anyone with the link sees only the sign-in page. Only the couple and people on the wedding's access list get past it (PD-002).
- B: keep it private on Replit and also invite each person inside Replit. Each person needs a Replit account, the couple keep two lists in step, and Replit may charge for it [GAP: not checked].
**Recommendation:** A. The access list was built for this. One list to manage, and nothing past sign-in is visible without being on it.
**Decision:** A. The owner switched the app to Public on 2026-11-09. Republishing alone kept it private, because Replit only changes access after the app is unpublished ([Replit: private deployments](https://docs.replit.com/features/publishing/private-deployments)). So the owner unpublished it, chose Public and published it again. Checked the same day: the address now opens the app, not Replit's sign-in. Who sees what stays as PD-002 and `wedding.md` set it.
**Reversible:** yes: unpublish, change Replit's Sharing setting, publish again. Production data has Replit's 7-day rewind ([Replit: data recovery](https://docs.replit.com/features/data-and-storage/data-recovery)).


## PD-015 — Budget page enhancements: catering, adding expenses, jump-to tabs, folding sections

**Date:** 2026-11-10 · **Status:** ratified (by the owner, one of the couple, 2026-11-10: "a. food & drink / b. rename to venue only or add the button for me to do it. but then the button disappears")
**Context:** Backlog B74. The owner, 2026-11-10: "add catering as a budget category, food & drink and anything related to that / I dont see how to add an expense, so we need to be able to add expenses to each category / I want tabs or buttons at the top of the page so we can click and go directly to that section / I want to be able to minimize/expand each section of the page". Inspected 2026-11-10: catering sits inside the suggested "Venue & Catering" category (PD-013 call (b)); a category's "Add expense" form is only reachable after clicking "Show expenses (0)", which is easy to miss; the page has no section navigation and no folding.
**Proposed:**
1. **Catering as its own category.** A new suggested category, **Food & Drink** (call (a)), for food and drink, with one-tap ideas: Catering, Bar and beverages, Wedding cake and desserts, Cocktail hour, Late-night food, Service charge and gratuity, Catering rentals. The suggested "Venue & Catering" becomes **Venue** (Ceremony venue, Reception venue, Rentals, Tables, chairs and linens), so catering isn't in two places. It matches the Vendors page's "Food & drink" section.
2. **Adding an expense is obvious.** Every category shows an **Add expense** button at all times, even with no expenses yet. A main **Add expense** button near the top asks which category. If there are no categories yet, it points to "Add the suggested categories" first.
3. **Jump-to tabs at the top:** Overview, Categories, All expenses, Upcoming payments, Charts, Who's contributing, Export. They stay at the top while scrolling, scroll sideways on a phone, and work with a keyboard.
4. **Fold and unfold each section,** with "Expand all" and "Collapse all". Each device remembers which sections are folded (a screen preference, not wedding data). Clicking a tab opens its section if it's folded.
**Technical choices settled by the team:** no database change; one PR and a routine publish.
**Couple's calls:**
- (a) The new category's name. *Recommended:* "Catering". Alternative: "Food & Drink", to match the Vendors page. **Answer: "food & drink".**
- (b) Your existing "Venue & Catering" category, if you added it. *Recommended:* the app offers a one-click "Rename to Venue" next to it, and moves nothing by itself. Your Wildman BT entry stays where it is. Alternative: leave it as it is, and only add Catering. **Answer: the button, "but then the button disappears".** So a "Rename to Venue" button shows next to an existing "Venue & Catering" category for owners and editors; one click renames it to "Venue", and the button is gone for good (it only shows while a category has that name). Nothing else moves.
**Follow-up, ratified (owner, 2026-11-10: "also the ability to minimize and expand the vendor categories"):** the seven sections on the Vendors page fold and unfold the same way, with "Expand all" and "Collapse all", remembered per device. Clicking a category in "Where each section stands" opens that section if it's folded (B75).

## PD-016 — More detail when adding an expense, and a "who paid" chart

**Date:** 2026-11-12 · **Status:** ratified (by the owner, one of the couple, 2026-11-12: "yes to all and type can be a drop down")
**Context:** Backlog B76. The owner, 2026-11-12: "when adding an expense, we need do include additional information. type: deposit, payment. line item name. due date. who paid (dropdown: …), estimated/quoted can be combined. actual costs to be updated later. comments (optional). also add a graph for who paid". The dropdown lists five payers: each of the couple, the two of them together, and two family names. The names aren't written here because this repo is public (AGENTS.md rule 3). Inspected 2026-11-12: Add expense asks only for a name, an estimate and a quote. Type (deposit or payment) and due date sit on each payment, added after the expense. Final cost and notes are only on the edit form. Nothing records who paid; the payment edit form has a box called "Paid by" that is really the payment method (card, check).
**Proposed:**
1. **One Add expense form** with: line item name; estimate or quote (one box); type (a dropdown: deposit or payment, as the owner asked); amount of this payment (filled in with the full cost to start, change it for a deposit); due date; who paid (dropdown); comments (optional). Saving creates the expense and its first payment together. More payments (say, the balance after a deposit) are added under the expense as today, and the payer you picked carries over to the next one.
2. **Actual cost** replaces "Final cost": empty when you add the expense, filled in later on edit. The budget counts the actual cost once it's there, otherwise the estimate or quote, as it does now.
3. **Who paid** is recorded on each payment, since a deposit and the balance may come from different people. Nothing is marked paid by choosing a payer; you still tick a payment paid yourself (rule 4).
4. **A "Who paid" chart** in the Charts section: one bar per payer showing what they've paid (ticked payments) and what's still to come from them, with a "show as a table" view like the other charts.
5. The payment-method box gets relabelled "How it was paid" so it isn't confused with who paid. *(decided-by-agent; reversible)*
**Technical choices settled by the team:** a small database change that only adds things (who paid on each payment, and the list of payers), so the next publish shows additions only. Existing expenses keep their numbers: an estimate and a quote already entered stay saved, and the one box shows the quote if both exist.
**Couple's calls:**
- (a) **Where the five names live.** **Answer: recommended.** *Recommended:* inside the app only. The first time, you type the five names into a short "People who pay" list on the Budget page (and can add or rename later), so they never go into the public code. Alternative: the team builds the five names into the app, which puts them in the public repo.
- (b) **Who paid for the expenses already in the app** (Wildman BT and anything else). **Answer: recommended.** *Recommended:* left blank, with a "Who paid?" prompt for you to fill in. The team won't guess.
- (c) **"Who paid" and the existing "Who's contributing" section.** **Answer: recommended.** *Recommended:* keep both. Contributing is what someone has promised; who paid is what actually happened. The new chart shows paid only. Alternative: the chart also shows each family's promise next to what they've paid (needs the contribution names to match the payer names).
**Decision:** all three recommendations, plus type as a dropdown. The couple type the five payer names into the app themselves; existing payments start with no payer and a "Who paid?" prompt; "Who's contributing" stays separate and the chart shows payments only.
**Out of scope:** emails or reminders to anyone about payments (rule 1); splitting one payment between two payers (the joint option covers that).

## PD-017 — Tips as their own expense lines, by percentage or amount

**Date:** 2026-11-12 · **Status:** ratified (by the owner, one of the couple, 2026-11-12: "1. keep the tip in teh same category as the expense / 2. when the cost changes, the tip would also change if there is a % associated with it / 3. sounds good about asking to remove it")
**Context:** Backlog B79. The owner, 2026-11-12: "I want to add a tip expense line item. so you can choose what line item it is for, then put in the % or you can just type the amount in. and it will show up as a new line item". Today a tip can only be typed in as an ordinary expense, with no link to what it's for and no percentage. (Food & Drink's "Service charge and gratuity" idea is a contracted charge, a separate thing.)
**Proposed:**
1. An **Add tip** action: pick the expense it's for (for example the caterer), then type a percentage (for example 20%) or an amount in dollars.
2. The tip saves as **its own expense line**, named "Tip: <expense name>", marked as a tip and linked to that expense. It counts in every total, and can have payments, a due date, who paid and comments like any other expense (PD-016).
3. With a percentage, the line shows "20% of $8,000 = $1,600". Amounts are worked out in whole cents, rounded to the nearest cent.
4. The All expenses list can filter to tips only, and the Overview shows the total of all tips.
**Technical choices settled by the team:** a small database change that only adds things (a link to the expense, and the percentage if one is used). Nothing is sent to anyone (rule 1) and nothing is marked paid (rule 4).
**Couple's calls:**
- (a) **Which category the tip goes in.** **Answer: same category.** *Recommended:* the same category as the expense it's for (a caterer's tip sits under Food & Drink), so each category shows its full cost. Alternative: a separate "Tips" category, so all tips sit together, but each category then looks cheaper than it really is.
- (b) **When the expense's cost changes** (say the quote becomes a higher actual cost). **Answer: a percentage tip changes with the cost.** *Recommended:* a tip entered as a percentage updates by itself and shows the new figure. A tip typed in dollars stays as typed. Once a payment on the tip is ticked paid, the tip amount stops changing, so a paid figure never moves. Alternative: a percentage tip is worked out once and never changes.
- (c) **Deleting or archiving the expense a tip is for.** **Answer: ask.** *Recommended:* the app asks whether to remove the tip as well, or keep it as a plain line. Alternative: the tip always goes with it.
**Decision:** (a) the tip sits in the same category as its expense; (b) a percentage tip follows the expense's cost, a dollar tip stays as typed; (c) the app asks whether to remove the tip or keep it as a plain line. *(decided-by-agent, reversible:* once a payment on the tip is ticked paid, the tip amount stops following the cost, so a paid figure never moves by itself. The owner's answer to (b) didn't mention this; she can overturn it.)
**Out of scope:** reminders to tip on the day (rule 1); splitting one tip between several vendors (add one tip per vendor).

## PD-018 — A percentage tip's unpaid payment follows the tip

**Date:** 2026-11-12 · **Status:** ratified (by the owner, one of the couple, 2026-11-12: "yes")
**Context:** Backlog B81, found while building B79 (#94). When an expense's cost changes, a percentage tip changes with it (PD-017), but a payment already added to the tip keeps its old amount, so the two stop matching.
**Options:**
- A: when the tip has exactly one unpaid payment, and that payment was for the tip's full amount, the payment changes with the tip. Otherwise (several payments, or a part payment) payments stay as typed and the tip shows that its payments don't add up.
- B: payments always stay as typed.
**Decision:** A. Paid payments never change (rule 4), and a dollar tip's payments never change.
**Rejected because:** B leaves the couple to spot and fix the mismatch by hand.

## PD-019 — A proper Excel download for the budget, with tabs

**Date:** 2026-11-12 · **Status:** ratified (by the owner, one of the couple, 2026-11-12: "a for now and maybe c later")
**Context:** Backlog B88. The owner, 2026-11-12: "lets next work on the excel export". Today the Budget page's Export section has "Download CSV" (B69, PD-013 step 5): one plain sheet with the summary, categories, expenses, payments and what's due stacked one after another, and no formatting. Archived expenses and vendor contacts are included only if ticked.
**Options:**
- A: a real Excel file (.xlsx) with tabs (Summary, Categories, Expenses, Payments, Upcoming, Who paid, Tips), dollar formatting, bold headings and column widths. It opens in Excel, and Google Sheets keeps the tabs when the file is uploaded to Drive. A snapshot, downloaded fresh each time.
- B: improve the CSV only (new columns). Smallest change, still one plain sheet.
- C: send it straight to the couple's Google Drive as a Google Sheet. Needs the app to get permission to write to their Drive: an access and data-location decision of its own.
**Decision:** A now. C may follow later, under its own PD (B89).
**Settled by the team (reversible):** the same two ticks (archived expenses, vendor contacts) apply to the Excel file; the formula guard from B69 applies to every cell; amounts come from whole cents and show as dollars. A new library to write the file is allowed, with a one-line reason in the commit (rule 9).
**Rejected because:** B doesn't give the tabs and formatting; C is a bigger access decision, left for later at the owner's word.
**Follow-up, ratified (owner, 2026-11-12: "we can remove the download .csv button when we have the download excel"):** once the Excel download is live, the "Download CSV" button is removed (B91). "Print / save as PDF" stays.

## PD-020 — Add expense and Add payment forms stay closed until you ask for them

**Date:** 2026-11-13 · **Status:** ratified (by the owner, one of the couple, 2026-11-13: "a")
**Context:** Backlog B92. The owner, 2026-11-13: "why do when I add an expense all of this still shows up? i feel like i should only see this when i click add expense or add payment". Inspected 2026-11-13: once a category is open, the full Add expense form always sits at the bottom of it, and every expense always shows a full Add payment form under its payments. After saving, the category stays open, so both forms stay on screen. With several expenses the page becomes mostly empty forms.
**Proposed:**
1. **Add expense** is a button only. Clicking it (on the category, or the main one at the top) opens the form; a **Cancel** closes it. Saving closes it and shows the new expense.
2. **Add payment** is a small button under each expense's payments. Clicking it opens the payment form for that expense only; Cancel or saving closes it.
3. Only one add form is open at a time, so opening another closes the first (anything half-typed in it is lost, so it asks first if something was typed). *(decided-by-agent; reversible)*
4. Viewers still see no add buttons. Nothing about what's saved changes; no database change.
**Couple's calls:**
- (a) **After saving an expense.** *Recommended:* the form closes and the new expense shows, with a small "Add another" link if you want to keep going. Alternative: the form stays open, emptied, ready for the next one. **Answer: "a".**
**Decision:** all four points, and after saving an expense the form closes, the new expense shows, and a small "Add another" link reopens the form.
**Out of scope:** the Edit forms on existing expenses and payments, which already open only when you click Edit.

## PD-021 — Checklist categories to filter by, and the owner's Chicago list merged in

**Date:** 2026-11-13 · **Status:** ratified (by the owner, one of the couple, 2026-11-13: "yes approve and start building")
**Context:** Backlog B98. The owner, 2026-11-13: "in the checklist add categories that we can filter by (buttons on top) in addition to not done and over due. add these to the checklist if they are not already there and consolidate the dates for Oct 23, 2027", with a pasted 42-task Chicago planning list ("Months 12-13" to "Wedding Day", each with a category and a Chicago note). The product lane compared it, task by task, with what's already on the checklist: the owner's loverly.com list (PD-007, part 1, 97 tasks), the 18 Jewish-tradition tasks (part 2) and the Wildman BT payment tasks V1–V3 (part 3). Most are already there; 12 new tasks cover the rest. The new tasks below are reworded by the product lane, so they can live in this public project. Every date is counted back from Sat 23 Oct 2027 with the app's existing stages, so nothing gets a date of its own.

**Proposed:**
1. **Category buttons** across the top of the checklist: **All · Budget · Venue & vendors · Guests · Stationery · Attire & beauty · Ceremony · Events & honeymoon · Day-of**, plus **Other** when a task has none. Each shows its count. They work together with the existing All / Not done / Overdue filter (for example "Venue & vendors" + "Not done"). Each task has one category. The couple can change a task's category when editing it, and pick one when adding a task; family (viewers) can filter but not change anything.
2. **Categories for the tasks already there**, by item id (wording stays out of git, PD-007 call (e)):
   - Budget: 12m-1, 12m-2, 12m-3, 11m-4, 6m-1, 3w-1, day-3, and V1–V3.
   - Venue & vendors: 12m-4, 11m-1, 10m-2, 8m-1, 7m-1, 7m-5, 6m-2, 6m-4, 2m-7, 3w-3, 2w-1, post-3.
   - Guests (guest list, wedding party, RSVPs, seating, hotel blocks, welcome bags): 12m-5, 11m-2, 9m-4, 6m-5, 4m-2, 2m-2, 2m-3, 2m-4, 1m-4, 3w-2, 3w-4, 3w-5, 2w-2, 2-3d-3.
   - Stationery (and the website): 10m-3, 10m-4, 8m-2, 7m-2, 5m-3, 5m-4, 3m-6, 2m-5, 1m-5, 1w-6, post-2.
   - Attire & beauty (and rings): 11m-5, 10m-1, 7m-3, 7m-4, 5m-1, 5m-2, 4m-1, 3m-3, 3m-5, 2m-1, 1m-1, 1w-4, 1w-5, 2-3d-5, 1d-3, post-1.
   - Ceremony (officiant, vows, marriage license, name change): 11m-3, 2m-6, 1m-2, 1m-3, 1w-2, 2-3d-2, 1d-2, post-4, and all 18 Jewish-tradition tasks.
   - Events & honeymoon (engagement, registry, bach parties, rehearsal dinner, honeymoon): 10m-5, 9m-1, 9m-2, 9m-3, 6m-3, 4m-3, 4m-4, 3m-1, 3m-2, 2m-8, 1m-7, 2w-3, 1w-1, 1w-7, 1d-4, post-5.
   - Day-of: 3m-4, 1m-6, 1w-3, 2-3d-1, 2-3d-4, 1d-1, day-1, day-2, day-4 to day-8.
   - Other: post-6, the old AI-planner tasks merged in under PD-007 call (c), and any task the couple added themselves, until they pick a category. *(decided-by-agent: the team doesn't guess categories for tasks it can't see)*
3. **12 new tasks**, added once, each into the stage nearest the pasted timing:

| # | Stage (due) | Task | Category |
| :- | :- | :- | :- |
| C1 | Catch up (Mon 23 Nov 2026) | Decide whether to hire a wedding planner or day-of coordinator. Wildman BT offers a $1,500 day-of package, and the contract asks for a named day-of contact either way | Venue & vendors |
| C2 | 10 Months Before (Wed 23 Dec 2026) | Choose your caterer from Wildman BT's preferred list | Venue & vendors |
| C3 | 8 Months Before (Tue 23 Feb 2027) | Reserve rentals (tables, chairs, linens, tableware) if the venue or caterer doesn't supply them | Venue & vendors |
| C4 | 3 Months Before (Fri 23 Jul 2027) | First fittings for the dress and suits (bring your wedding shoes and undergarments) | Attire & beauty |
| C5 | 2 Months Before (Mon 23 Aug 2027) | Give your DJ or band the music plan: processional, recessional, first dance, must-play and do-not-play songs | Venue & vendors |
| C6 | 2 Months Before (Mon 23 Aug 2027) | Keep track of meal choices and dietary needs from the RSVPs, for the caterer | Guests |
| C7 | 1 Month Before (Thu 23 Sep 2027) | Hair and makeup trial | Attire & beauty |
| C8 | 1 Month Before (Thu 23 Sep 2027) | Give Wildman BT your estimated guest count. Due Thu 23 Sep 2027 | Guests |
| C9 | 1 Month Before (Thu 23 Sep 2027) | Final walkthrough at Wildman BT with your planner and caterer | Venue & vendors |
| C10 | 1 Week Before (Sat 16 Oct 2027) | Give Wildman BT your final guest count. Due Sat 16 Oct 2027 | Guests |
| C11 | 1 Week Before (Sat 16 Oct 2027) | Put vendor tips in labelled envelopes and choose who hands them out on the day | Budget |
| C12 | 1 Week Before (Sat 16 Oct 2027) | Pack a wedding-day emergency kit | Day-of |

   C8 and C10 come from the Wildman BT contract (estimated count 30 days before, final count 7 days before; `wedding.md`), so their dates are in the wording, like V1–V3.
4. **One task made Chicago-specific:** the marriage-license task (1m-3, due Thu 23 Sep 2027) becomes "Get your marriage license from the Cook County Clerk. It's valid for 60 days and only for a ceremony in Chicago or suburban Cook County, so don't get it before late August 2027" ([Cook County Clerk](https://cookcountyclerkil.gov/service/marriage-licenses), checked 2026-11-13). Only if the couple haven't already renamed it. The pasted list's "Months 2-3" timing would have been too early: a license from late July would expire before the wedding.
5. **Already there, so not added:** budget, guest list, venue research and booking, date, photographer, hotel blocks, dress shopping, DJ or band, florist, engagement shoot, wedding party, save-the-dates, website, wedding-party attire, registry, menu tasting (covered by confirming the menus), cake, transport, invitations (ordering and mailing), officiant and ceremony (J2, J3), rehearsal dinner, rings, booking hair and makeup, playlists, picking up the license, RSVPs, seating chart and signage, final head count, final payments, welcome bags, picking up attire, rehearsal, and the day itself. Where the two lists' timings differ (transport, invitations, booking hair and makeup), the existing timing stays. The pasted list's Chicago notes aren't added, apart from point 4, because most are general tips and some state figures we haven't checked.
**Technical choices settled by the team:** the new tasks and the category labels go in once, safely, on the live app: a task already there is never added twice, nothing already ticked, renamed or added by the couple is changed, and the change needs a database migration (rule 6). Ticking a task never marks a payment paid (rule 4).
**Couple's call:**
- (a) Are the nine category buttons, the 12 new tasks and the license wording right? *Recommended: yes, as written.* The couple can rename or move any task afterwards. **Answer (2026-11-13): "yes approve and start building".**
**Decision:** points 1–5 as written.
**Rejected because:** adding all 42 would put most of them on the list twice; letting the AI sort the couple's own and old AI tasks into categories would mean guessing.

## PD-022 — Vendor tiles fold down to name and status; Not selected ones start folded

**Date:** 2026-11-16 · **Status:** ratified (by the owner, one of the couple, 2026-11-16: "a, yes")
**Context:** Backlog B99. The owner, 2026-11-16: "when you choose \"not selected\" for a vendor I dont want to see all of the details, so can it automatically be minimized? and have the ability to minimize/maximize vendors (only show name and status)". Today (PD-012, follow-up 2) a Not selected tile is faded and moved to the bottom of its section, but still shows everything: website, contact, email, phone, notes and any pasted reply. Whole sections already fold, with Expand all / Collapse all at the top; single vendors don't.
**Proposed:**
1. Every vendor tile gets a small **Minimise / Expand** button. Minimised, it shows only the vendor's name and status badge, keeping its colour. Expanded, it shows everything, as today.
2. A vendor marked **Not selected** minimises itself as soon as it's saved, and Not selected vendors show minimised when the page opens. The faded look and place at the bottom of the section stay.
3. Other vendors start expanded.
4. Nothing is deleted or hidden from the record; Edit is still there once a tile is expanded. Viewers, including family, can minimise and expand too, since it changes only their own view. No database change.
5. The section summary at the top, and Expand all / Collapse all for sections, stay as they are. *(decided-by-agent; reversible)*
**Couple's call:**
- (a) **Remembering what you opened.** *Recommended:* the app remembers which tiles you minimised or expanded on that phone or computer, the same way the "Move money" panel on the Budget page does (B95). Each person's choice is their own, and nothing else changes. Alternative: every tile goes back to its default (Not selected minimised, others expanded) each time the page opens. **Answer: "a, yes".**
**Decision:** points 1–5 as written, and each tile's minimised or expanded state is remembered per device (a display preference only, not shared data, so rule 11 doesn't apply). Marking a vendor Not selected always minimises it, even if it was expanded before.
**Rejected because:** B would make the couple re-open or re-close the same tiles every visit.

## PD-023 — A confirmed date shows a countdown instead of the date controls

**Date:** 2026-11-16 · **Status:** ratified (by the owner, one of the couple, 2026-11-16: "a, a. b, a")
**Context:** Backlog B100. The owner, 2026-11-16: "on the checklist since the date is set we can hide \"Your date is confirmed. If it ever changes, every due date moves with it.\", this date is confirmed button and the change the date. lets also add a countdown of number of days untul the date". The date is final, Sat 23 Oct 2027 (`wedding.md`), and the "This date is confirmed" switch is on (B48). Today the date box on the Checklist shows the date, that sentence, the switch and a "Change the date" link. "Change the date" is the only place in the app to change the date once the wedding exists.
**Proposed:**
1. Once the date is confirmed, the date box shows only the date and a countdown, for example "Saturday, October 23, 2027 · 341 days to go". The sentence, the switch and "Change the date" no longer show there, for everyone.
2. The countdown counts whole days from today in Chicago, the same "today" the checklist already uses for due dates. One day before reads "1 day to go"; on the day, "Today's the day"; after the date, the countdown goes. *(decided-by-agent; reversible)*
3. While the date isn't confirmed, the box stays as it is today. No database change.
**Couple's calls:**
- (a) **If the date ever has to change.** *Recommended:* a small, quiet "Need to change the date?" link at the very bottom of the Checklist page, for you and the groom only. It opens the same date form, and also lets you turn "confirmed" off. Alternative: no way in the app; you ask the team and we change it for you. **Answer: A.**
- (b) **Where the countdown shows.** *Recommended:* on the Checklist date box and on the home page, so it's the first thing you see when you open the app. Alternative: on the Checklist only, as you asked. **Answer: A.**
**Decision:** points 1–3; a quiet "Need to change the date?" link at the bottom of the Checklist page, for owners and editors only, opening the date form and the confirmed switch; and the countdown on both the Checklist date box and the home page.
**Rejected because:** (a) B leaves the couple unable to fix the date themselves; (b) B hides the countdown from the first screen they see.

## PD-024 — Checklist moves to second in the menu, after Overview

**Date:** 2026-11-16 · **Status:** ratified (by the owner, one of the couple, 2026-11-16: "after this, move the checklist menu item to #2, after overview")
**Context:** Backlog B101. The menu runs Overview, Vendors, Budget, Guests & Seating, Seating Plan, Checklist; on phones the bottom bar runs Home, Vendors, Budget, Guests, Checklist.
**Decision:** the menu becomes Overview, Checklist, Vendors, Budget, Guests & Seating, Seating Plan (then "Who has access" for owners, as now). The phone bar follows the same order: Home, Checklist, Vendors, Budget, Guests. The phone bar too (owner, 2026-11-16: "yes, phone bar too"). Nothing else changes. Built after B100.

## PD-025 — Payments get their own title

**Date:** 2026-11-18 · **Status:** ratified (by the owner, one of the couple, 2026-11-18: "its optional")
**Context:** Backlog B102. The owner, 2026-11-18: "when adding a payment in an expense category, there is no title option". Inspected 2026-11-18: a payment has a type (deposit or payment), amount, due date, who paid, how it was paid, a reference, notes, a link and a refundable mark, but no name. In lists it shows only as "Deposit" or "Payment", so a second deposit or a mid-way installment can't be told apart at a glance.
**Proposed:**
1. An optional **Title** box on the Add payment and Edit payment forms, and on the first payment in the Add expense form (PD-016), for example "Second installment" or "Final balance".
2. Where a payment has a title, it shows in place of "Deposit"/"Payment", with the type still shown small beside it. Without a title, it shows as today. *(decided-by-agent; reversible)*
3. The title also shows in "Next payments due" and in the Excel download (Payments and Upcoming tabs, PD-019).
4. Existing payments start with no title; nothing is renamed or guessed.
**Technical choices settled by the team:** a small database change that only adds things (one optional text field), so the next publish shows additions only. Nothing is sent to anyone (rule 1) and nothing is marked paid (rule 4).
**Couple's calls:**
- (a) **Title required or optional.** *Recommended:* optional, so a quick single payment needs no extra typing. Alternative: required on every new payment. **Answer: optional.**
**Decision:** points 1–4, with the title optional.
**Out of scope:** titles on expenses (they already have a line item name).

## PD-026 — Move a checklist task to another month from its edit form

**Date:** 2026-12-07 · **Status:** ratified (by the owner, one of the couple, 2026-12-07: "A")
**Context:** Backlog B108. The owner, 2026-12-07: "when I am editing an item in the checklist, I want to be able to change the due date and move it to another month instead of copying, manually adding and then deleting the old item". Checked 2026-12-07: editing a task changes only its name, notes and category. A task's due date comes from the stage it sits in (PD-007), counted back from Sat 23 Oct 2027, so today the only way to move one is to re-add it and delete the old one, which loses its tick, notes and category.
**Options:**
- **A. Pick a different stage.** The edit form gets a "When" list showing every stage with its due date (for example "10 Months Before · Wed 23 Dec 2026"). Choosing one moves the task there, and it takes that stage's due date. No database change; small build.
- **B. Pick any exact date.** The task gets its own date and sits in the stage that date falls in. Needs a database change, and a rule for what happens to that date if the wedding date ever changes. Bigger build.
- **C. Both:** stage list, plus an optional exact date. Biggest build.
**Recommended: A.** It matches "move it to another month", and the wedding date is final. Tasks that need an exact day (the Wildman BT payments, the guest counts) already carry it in their wording.
**Settled by the team, reversible (decided-by-agent):** a moved task keeps its name, tick, notes and category, and goes to the bottom of its new stage. A stage already past still works: a task moved there shows "overdue" if not done, as any task there would. Stages folded into "Catch up" appear once as "Catch up". Owners and editors can move tasks; family (viewers) can't. Nothing else changes.
**Couple's call:** (a) A, B or C? **Answer (2026-12-07): "A".**
**Decision:** option A, with the team's settled points above.
**Rejected because:** B and C need a database change and a rule for exact dates if the wedding date moves, for flexibility the couple didn't ask for.

## PD-027 — An "Other" section on the Vendors page

**Date:** 2026-12-11 · **Status:** ratified (by the owner, one of the couple, 2026-12-11: "I want to add another vendor category called other")
**Context:** Backlog B109. The Vendors page has seven fixed sections (PD-012): Venue, Food & drink, Flowers & decoration, Photographer & videographer, Entertainment, Hair & makeup, Transportation. A vendor that fits none of them (for example an officiant, rentals or a stationer) has nowhere to go.
**Decision:** add an eighth section, **Other**.
**Settled by the team, reversible (decided-by-agent):**
1. Other comes last, after Transportation, in the page, the "Where each section stands" summary and anywhere else the sections are listed.
2. It works like every other section: the same vendor fields, the four statuses and colours, folding, Expand all / Collapse all, and Not selected vendors folded at the bottom (PD-012, PD-022). Owners and editors add, edit and remove; family (viewers) only see.
3. In the summary, an empty Other shows **"Nothing added"** in a quiet style, not "Still to do", because not every wedding needs a vendor there. Once it has vendors, it follows the same status rule as the other sections.
4. On the Budget page, a vendor in Other can be linked to an expense like any other vendor, and shows as "(Other)" in the vendor list.
5. Nothing existing is renamed, moved or deleted.
**Follow-up, ratified (owner, 2026-12-11: "B"):** the engineer found that the allowed sections are a database rule, and widening it makes Replit's publish screen show a DROP (the old rule replaced by a new one), which the couple never approve on their own (RUNBOOK). Options: (A) accept that one DROP, with the product lane guiding the publish; (B) the same one DROP, but the database stops checking the section list and the app checks it instead, as for checklist categories, so a future section never needs a DROP again; (C) store Other as a separate marker to avoid the DROP (advised against: a vendor's section becomes unreliable). *Recommended:* B. **Answer: B.** So: the app, not the database, checks the section list; this release's one DROP removes only that rule, deletes no vendor, and is approved once, knowingly, with the product lane guiding the owner through that publish and a check of the Vendors page straight after. replit.md names that one DROP for this release.
**Out of scope:** letting the couple create, rename or delete their own sections. If one vendor type keeps landing in Other, it can get its own section later.
