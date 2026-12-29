# Masir (مسیر) — Career Path: From Skill Gap to Learning Roadmap

> "Step by step, on the path to the career you want."

| | |
|---|---|
| Side | Job Seeker |
| Users | Students and graduates, newcomers, career changers, professionals preparing for the next level, those returning after a break |
| Domain | `masir.resana.ai` |
| Repository | `resana-ai/masir` |
| Namespace | `masir` |
| Wave | 5 |
| Revenue model | freemium + "Masir Plus" subscription + organizational package for universities and bootcamps; affiliate commission only with explicit disclosure and only if an affiliate program is available |

---

## 1. Why It Stands Alone

**Problem:** Someone who wants to become a data analyst, front-end developer, or digital marketing specialist faces thousands of Persian and English courses, generic (and sometimes sales-driven) social media advice, and no link between "what is taught" and "what real job postings in the Iranian market want." Their time is limited, some English resources are hard to access from Iran or require foreign currency payment, and after a few weeks motivation and plan are lost.

### A User Story — With Only Masir and a Resana Account

1. **Maryam**, 25, an accounting specialist in Shiraz, wants to become a data analyst. She logs into `masir.resana.ai` with "Sign in with Resana." She has no Resana profile; she enters her skills with autocomplete (from the `skills` taxonomy): advanced Excel, financial accounting, some SQL.
2. She asks "What roles are closest to me?" Masir suggests three roles with reasons (Financial Analyst, Data Analyst, BI Analyst) and Maryam chooses "Junior Data Analyst — Tehran or remote."
3. **Market view:** "Based on 214 postings in the last six months: SQL in 81%, Excel in 74%, Power BI in 46%, Python in 39%" — with sample size, time window, and data source.
4. Using **"I can…" statements** ("I can build a monthly sales report with JOIN and GROUP BY") she determines her current level. Masir shows gaps in priority order: SQL, Power BI, introductory statistics, then Python.
5. Maryam has 7 hours per week. **Roadmap:** 5 milestones in **22–26 weeks** (a range, not a promise); each milestone has an "I can…" outcome, a portfolio-ready practice project, and 2–4 resources — free and Persian first, with labels "paid," "affiliate link," and "access from Iran."
6. Every Saturday morning the weekly plan (three specific tasks) arrives in Bale. She marks the master's exam week as a "busy week"; Masir reschedules and honestly says the goal slipped by two weeks.
7. In the third milestone she builds a sales dashboard with a public dataset, compares it against the self-assessment checklist, and records the link.
8. After five months, the "Readiness" view says her skills now cover 72% of the requirements of postings for this role — with no guarantee of employment. Maryam starts applying herself; Masir needed no other product.

### Competitors and Our Difference

| Competitor | What It Does | Masir's Difference |
|---|---|---|
| roadmap.sh and similar roadmaps | Fixed, generic roadmap for each role | Personalized (from your current skills and time), based on real Iranian market demand, Persian, with a weekly plan |
| LinkedIn Learning and Coursera career paths | A path inside their own catalog | Neutral between resources; Persian and free resources prioritized; access-from-Iran label |
| Iranian learning platform paths (like College and Quera bootcamp) | Structured program with their own content | Masir is not a replacement for learning; it builds a map across all resources and can refer to these very paths |
| Career counselor | Human advice | Cheap and always available; mentor sessions in Tajrobe are optional |

### What's Different for Iran
- **Iranian market demand** from Resana postings (and international remote), not US market data; with sample size and date.
- **Access label:** "Direct from Iran," "may be restricted from Iran," "requires foreign currency payment" — and an accessible alternative suggestion.
- **Persian-first** with English resources in the right place; Jalali week starting Saturday; considering Nowruz, exams, and Ramadan in the plan.
- **Reminders in Bale, Telegram, and SMS** from `comms`; Toman pricing from `billing`.

---

## 2. Users and Main Scenarios

| Persona | Who | What They Want |
|---|---|---|
| **Student / graduate** | Their field is far from the market | Know where to start and what is actually wanted |
| **Career changer** | Employed, with limited time | A realistic path with their free time |
| **Growing professional** | Wants to go from Junior to Mid | The precise gap to the next level |
| **Returning after a break** | Away from the market for years | Know what has changed |
| **University or bootcamp career counselor** (after MVP) | Recommends Masir to their students | Aggregate view; each student's personal data only with their own permission |

### Scenario 1: Choosing a Target and Seeing the Gap
1. User searches for a role (normalized title with `skills`) or gets an AI suggestion.
2. Masir shows the role's market view: high-demand skills, sample size, city/remote, salary range (only if Shafaf is enabled).
3. User determines their level with "I can…" statements (0 to 4) or imports from their Resana profile (with Grant).
4. Gap list is displayed with priority (demand × gap size × prerequisite).

### Scenario 2: Building a Roadmap
1. User enters weekly hours, start date, and preferences (free only, Persian, video or text).
2. `masir-planner` builds milestones with prerequisite order, practice project, and catalog resources.
3. User swaps or removes a milestone or resource; the roadmap is re-validated.

### Scenario 3: Weekly Plan and Adaptive Review
1. Every Saturday the weekly plan arrives via the chosen channel; user checks off tasks or marks "didn't happen."
2. If two consecutive weeks are under 50% complete, Masir suggests a review: reduce scope, extend time, or change resource type — with an honest new estimate.

### Scenario 4: Choosing a Resource with Full Disclosure
1. Next to each resource: language, format, duration, price, level, quality score, access label, and (if any) "affiliate link" label.
2. User swaps the resource with another option, rates it, or reports a broken link.

### Scenario 5: "Am I Ready?" and the Next Step
1. Readiness view shows the percentage of current postings for the target role whose requirements are covered by the user's skills.
2. Next step without another product: a ready search link in Resana postings; with Jooya or Jaryan (optional) automatic search and alerts.

---

## 3. Capabilities

### MVP
- **Target role:** Role search with normalized `skills` titles (ESCO/ISCO mapping) and level (intern, Junior, Mid, Senior); suggestion of 3 close roles with reasons.
- **Market view:** Share of each skill in postings for the role (from `search`), sample size, time window, city and remote filter. If sample is under 30 postings: core ESCO skills + role template edited by the content team, with "market data insufficient" label.
- **Current skills:** From Resana profile (with Grant), manual entry with autocomplete, 0-to-4 self-assessment with "I can…" statements.
- **Skill gap:** Prioritized list with reason for each priority.
- **Roadmap:** Milestones in prerequisite order, "I can…" outcome, practice project with self-assessment checklist, 2–4 resources **from the catalog only**, time estimate as a range.
- **Weekly plan:** Jalali week from Saturday, checking off, "busy week," adaptive review; reminders in Bale, Telegram, SMS, or email from `comms`.
- **Catalog:** Starting with 30 high-demand roles (tech, data, design, marketing, finance, support) and at least 3,000 reviewed resources with skill tag, quality score, access label, and affiliate disclosure.
- **Public role page:** `/roles/[slug]` with market summary, high-demand skills, and "Build my roadmap" button (no personal data, indexable).
- **Flexible execution:** Busy week and automatic suggestion for Nowruz, Ramadan, and exams; versions and roadmap comparison after each review; revert to previous version; calendar feed (iCal) for the week's tasks.
- **User control:** Add, remove, and reorder milestones with prerequisite validation; swap resource with a free or Persian alternative; save resource; "no affiliate links" preference.
- **Account and data:** Settings, quota and payment from `billing`, full export and data deletion; content team tool for catalog, role templates, providers, and affiliate audits.
- **MCP** with five README tools (→ Section 6).

### After MVP
- Assess each milestone with Tavan, mentor sessions in Tajrobe, handoff to Jooya when the user is ready, salary range from Shafaf (all optional).
- Compare two target roles, peer groups, AI feedback on project README, aggregate dashboard for universities and bootcamps.
- Check off tasks with a button inside Bale and Telegram messages (from `core.message.received`); organizational plan with cohorts and join code on `orgs`.

### Out of Scope
- Hosting or direct selling of courses, applying (Core and Jooya work), official skill assessment (Tavan work).
- **Paid placement in resource ranking**, employment or income guarantee, personality tests as the basis for role suggestion.
- Ranking or comparing users with each other (leaderboard); showing individual progress to an organization or employer without the user's explicit Grant.

### Capability Details

Each row is an implementable rule. Numbers match "Quotas and Limits" at the bottom of this section and Section 12. Common rule: the estimate is always a range, no guarantee is given, and every market data point has sample size and time window.

#### Target Role

| Capability | Behavior and Rules | Phase |
|---|---|---|
| Role search | Persian, English, or Finglish title with `skills` synonyms (ESCO/ISCO mapping); normalizing "ي/ك", ZWNJ, and digits; autocomplete from the second character; levels: intern, Junior, Mid, Senior. | MVP |
| Role suggestion | 3 close roles with reason ("you have 4 of the 6 core skills") from skills and preferences only; no age, gender, marital status, or birthplace in input; free 5 suggestions/month, Plus 30. | MVP |
| Goal from free text | "I want to become a data analyst" ← candidate roles for user selection; never automatic selection. | MVP |
| Multiple goals | Free 1 active goal, Plus 3; pause a goal with one click without losing progress; "I reached my goal" makes the goal `achieved`. | MVP |
| Compare two roles | Shared skills, gap for each role, demand, and (if Shafaf is enabled) salary range side by side; Plus only. | After MVP |

#### Market View

| Capability | Behavior and Rules | Phase |
|---|---|---|
| Skill shares | Share of each skill in postings from the last 180 days for the role with recency weighting, from the structured skill field of `search`; always with sample size, window, and source (`resana` or Jaryan mirror). | MVP |
| Small sample | Under 30 postings ← core ESCO skills + role template edited with "market data insufficient" label; no percentage from a sample under 30 is displayed. | MVP |
| City and remote filter | Free: nationwide summary; Plus: city, remote, and 12-month trend. Any slice with a sample under 30 is hidden with the same label. | MVP |
| Significant market change | If the share of a target skill changes by at least 10 percentage points in a month, one "Should I review the roadmap?" suggestion (at most once a month). | MVP |
| Role salary | Salary range from Shafaf only if enabled, with Shafaf's source and sample size. | After MVP |

#### Current Skills and Self-Assessment

| Capability | Behavior and Rules | Phase |
|---|---|---|
| Skill entry | Autocomplete from `skills` taxonomy; unknown skill saved as free text and re-mapped after taxonomy release. | MVP |
| 0-to-4 self-assessment | For each skill, 4 "I can…" statements (e.g., "I can build a monthly report with JOIN and GROUP BY"); statements versioned and reviewed by the content team; level = highest statement the user has confidently confirmed. | MVP |
| Import from Resana profile | Only with Grant; each skill gets source `profile` and user confirms the level; with Grant revocation, user chooses whether imported data stays or is deleted. | MVP |
| Skill evidence | Level from a completed project (`project`) or Tavan result (`tavan`, if connected) with source label; a revoked Tavan badge removes the evidence. | MVP |

#### Skill Gap

| Capability | Behavior and Rules | Phase |
|---|---|---|
| Priority | `priority = demand × (required − current) × prerequisite_boost` deterministically; each gap has a readable reason ("in 81% of postings; Power BI prerequisite"). | MVP |
| Essential vs. bonus | `essential` skills of the role template are shown separately from "bonus." | MVP |
| Update | On skill change, milestone completion, or market data refresh, gaps are recalculated (24-hour demand cache). | MVP |

#### Roadmap

| Capability | Behavior and Rules | Phase |
|---|---|---|
| Build | Weekly hours 2 to 40, start date, and preferences (free only, Persian first, video/text/interactive); asynchronous work with p95 ≤ 30 seconds; validator: each resource in catalog and active, prerequisite order, total hours within time budget. | MVP |
| Estimate | Always a range ("22 to 26 weeks"); if estimate exceeds 104 weeks, `plan-infeasible` and suggestion to reduce scope or increase time — not an unrealistic roadmap. | MVP |
| User editing | Add milestone from taxonomy skills, remove, reorder, and swap resource; each change is re-validated and prerequisite violations are rejected with explanation (`prerequisite-violation`). | MVP |
| Versions | Each review creates a new version; "what changed" (moved milestones, before and after estimates, reason); revert to previous version; completed progress is never lost in a review. | MVP |
| Review | Manual (change of hours, preference, or goal) or suggested (two weeks under 50%, market change, broken resource); free 2 reviews/month, Plus unlimited. Automatic suggestion is never applied without user acceptance. | MVP |
| Busy week | Mark one or more weeks (exams, travel, holidays) with capacity 0, 25, or 50 percent; dates shift and estimate is honestly updated. | MVP |
| Occasions | Automatic busy-week suggestion for Nowruz and (at user's choice) Ramadan from Jalali and Hijri calendars; user accepts or rejects. | MVP |

#### Weekly Plan and Reminders

| Capability | Behavior and Rules | Phase |
|---|---|---|
| Week plan | Jalali week from Saturday (`1405-W28`); 3 to 6 tasks with estimated duration; check off, "didn't happen," and "another resource"; unfinished task doesn't automatically move to next week unless the user wants it. | MVP |
| Reminders | Saturday plan at chosen time (default 8:00), one midweek reminder (default Tuesday 19:00), and end-of-week summary (default Friday 20:00) from `comms` in Bale, Telegram, email, Push, or SMS; quiet hours. | MVP |
| Anti-spam | After 3 unresponded weeks, only a monthly "Do you want to continue?" message; any response or login restores the normal routine; reminder pause with one click. | MVP |
| Week reflection | At the end of the week "hard / normal / easy" and optional note; three consecutive "hard" weeks suggests reducing scope. | MVP |
| Calendar feed | Hidden iCal link for the week's tasks (rotatable and revocable); only task title and duration, no other data. | MVP |
| Check from inside message | "Done" button in Bale and Telegram messages (response from `core.message.received`). | After MVP |

#### Projects and Evidence of Progress

| Capability | Behavior and Rules | Phase |
|---|---|---|
| Practice project | Each milestone has one project with brief, dataset or public starter, and self-assessment checklist; Plus 3 project options to choose from. | MVP |
| Evidence recording | Public link (repo, dashboard, portfolio) + checklist; Masir does not read the link content and only records it. | MVP |
| Milestone completion | Only with user's own action in the interface; evidence `self_check`, `project_link`, or Tavan result; the agent cannot mark a milestone as complete. | MVP |
| AI feedback on README | Only text the user pastes (not reading the repo); feedback based on project checklist; Plus 10/month. | After MVP |

#### Resource Catalog and Disclosure

| Capability | Behavior and Rules | Phase |
|---|---|---|
| Resource card | Language, format, duration, price (Toman and USD), level, quality score, access label (`direct`/`limited`/`fx_payment`), "affiliate link" label, and free or Persian alternative wherever available. | MVP |
| Neutral ranking | Skill and level fit, quality, language, and user preference; affiliate and commission are never ranking features (automatic audit on each release and weekly). | MVP |
| No-affiliate preference | "Prefer non-affiliate link" setting shows the non-affiliate version from two equivalent resources. | MVP |
| Save and feedback | Save resource (free 50, Plus 500), 1-to-5 rating, "useful for which skill," report broken or blocked link. | MVP |
| Resource suggestion | User suggests address and skill; after content team review (and AI preprocessing) it enters the catalog; result is announced to the suggester. | MVP |
| Broken resource | On link check failure or three user reports, the resource is removed from new roadmaps and an alternative is suggested in existing roadmaps. | MVP |
| "Our Method" | Public page `/methodology`: resource entry, ranking, disclosure, and audit. | MVP |

#### Readiness and Next Step

| Capability | Behavior and Rules | Phase |
|---|---|---|
| Readiness view | Percentage of current postings for the role whose essential requirements are covered by the user's skills, with sample size and list of missing skills; never "probability of employment." | MVP |
| Threshold | Default 70% (changeable 50 to 90); crossing the threshold generates a notification and event `masir.goal.readiness_reached`. | MVP |
| History | Readiness chart over time (weekly). | MVP |
| Next step | Ready search link in Resana postings; with Jooya or Jaryan (optional) search and alerts; with Tajrobe (optional) mentor session. | MVP |

#### Organizational Package

| Capability | Behavior and Rules | Phase |
|---|---|---|
| Program and group | Organization (university, bootcamp) on `orgs`; program with capacity (e.g., 500 people), groups, and join code or email domain. | After MVP |
| Aggregate dashboard | Target roles, adherence, and milestones only for groups of at least 10 people; no names and no individual data. | After MVP |
| Counselor individual view | Only with the student's explicit Grant (`org_share`), revocable at any moment; counselor only sees goal, milestones, and readiness. | After MVP |

#### Accessibility, Low-Bandwidth, and Mobile

| Capability | Behavior and Rules | Phase |
|---|---|---|
| Mobile and PWA | Stepped roadmap and week view on mobile; weekly plan cache for offline reading; offline check that syncs when network returns. | MVP |
| Low-bandwidth | `Save-Data` header or slow connection ← no images and heavy charts; assets from domestic CDN; no third-party scripts. | MVP |
| Calendar and time | Jalali date with Persian digits (changeable), week from Saturday, user's IANA timezone, stored in UTC. | MVP |
| Accessibility | WCAG 2.2 AA; stepped view with list structure for screen readers; full keyboard control. | MVP |

#### Settings

| Setting | Level | Default | Description |
|---|---|---|---|
| Interface language | User | `fa` | `fa`/`en` |
| Calendar | User | Jalali, week from Saturday | Jalali/Gregorian |
| Timezone | User | `Asia/Tehran` | |
| Resource preference | User | Free first, Persian first, all formats | |
| Only resources with direct access from Iran | User | Off (labels always shown) | |
| Prefer non-affiliate link | User | Off | |
| Readiness threshold | User | 70% | 50 to 90 |
| Weekly plan channel | User | Bale if connected, otherwise email | Bale/Telegram/email/Push/SMS |
| Plan day and time · Midweek reminder · Summary | User | Saturday 8:00 · Tuesday 19:00 · Friday 20:00 | Each can be disabled |
| Quiet hours | User (`comms` preference) | 22:30 to 7:30 | |
| Busy-week suggestion for occasions | User | Nowruz on, Ramadan off | |
| Resana profile read | User (Grant) | Off | |
| Share progress with Jooya | User (Grant) | Off | |
| Organization counselor individual view | User (Grant `org_share`) | Off | Aggregate only without it |
| Dashboard group minimum size | Organization | 10 | Can only be increased |
| Program suggested roles | Organization | — | List of roles suggested on the join page |

#### Notifications

All from `POST /platform/v1/notifications` in `comms` with fa/en template, quiet hours, and anti-spam; no message has fake urgency or blame.

| Trigger | Recipient | Channel | Content |
|---|---|---|---|
| Saturday at chosen time | User | Plan channel | Week's tasks with link; `masir-weekly-plan` |
| Midweek | User | Plan channel | "2 tasks left; if it's a busy week, mark it"; `masir-midweek` |
| End of week | User | Plan channel | Done and hours, without blame; `masir-week-summary` |
| Roadmap or review ready | User | In-app (+ email if over 2 minutes) | Range estimate and link; `masir-roadmap-ready` |
| Two weeks under 50% or three "hard" weeks | User | In-app + plan channel | Review options with fresh estimate; `masir-replan-suggested` |
| Milestone completed | User | In-app | Next step; mentor suggestion if Tajrobe is enabled |
| Readiness threshold crossed | User | In-app + plan channel | "You cover the requirements of 72% of postings — no guarantee"; `masir-readiness` |
| Plan resource broken or blocked | User | In-app | Suggested alternative |
| Significant market change for target role | User | In-app (at most once a month) | "Power BI share went from 46% to 58%; should I review?" |
| 3 unresponded weeks | User | Plan channel, monthly | "Do you want to continue?" with one-click pause; `masir-check-in` |
| 30 days to inactive account deletion | User | Email | Way to stay or export data |
| Plan downgrade | User | Email + in-app | Extra goals paused (not deleted) |
| Resource suggestion reviewed | Suggester | In-app | Accepted or rejected with reason |
| Program monthly report | Organization manager | Email | Aggregate statistics only (after MVP) |

#### Pages and Routes

**`masir-web`** (`masir.resana.ai`) — Masir has no separate bot, Mini App, or extension; reminders go through `comms` channels.

| Route | Purpose | Access |
|---|---|---|
| `/` | Intro and role search | Public |
| `/roles` · `/roles/[slug]` | Role list and public role page with market summary (SEO) | Public |
| `/methodology` · `/plus` | "Our Method" · Plans and payment | Public |
| `/start` | Start: goal, skills, weekly hours | User |
| `/app` | Dashboard: current week, current milestone, readiness | User |
| `/app/goals/[id]` · `/app/goals/[id]/gaps` · `/app/goals/[id]/market` | Goal, gaps, market view | User |
| `/app/roadmaps/[id]` · `/app/roadmaps/[id]/history` | Stepped roadmap · Versions and changes | User |
| `/app/milestones/[id]` | Milestone with project, resources, and evidence | User |
| `/app/week` · `/app/week/[week]` | Jalali week plan | User |
| `/app/skills` | Skills and self-assessment | User |
| `/app/resources` · `/resources/[id]` | Catalog and saves · Resource page | User · Public |
| `/app/readiness` | Readiness and history | User |
| `/app/settings` · `/app/settings/notifications` · `/app/settings/connections` · `/app/settings/data` | Settings, reminders, Grants, export and deletion | User |
| `/join/[code]` | Join organizational program (after MVP) | User |
| `/org` · `/org/cohorts/[id]` | Organization aggregate dashboard (after MVP) | Organization manager or counselor |
| `/ops/catalog` · `/ops/roles` · `/ops/providers` · `/ops/audits` | Content team tool | Operator |

#### Quotas and Limits

| Limit | Free | Masir Plus | Organizational Package |
|---|---|---|---|
| Active goal | 1 | 3 | 1 + program goal per member |
| Roadmap review (manual or accepted suggestion) | 2/month | unlimited (fair 30) | like Plus |
| Role suggestion | 5/month | 30/month | like Plus |
| Market view | Nationwide summary | City, remote, 12-month trend | like Plus |
| Role comparison | — | ✓ (after MVP) | ✓ |
| Project options per milestone | 1 | 3 | 3 |
| AI feedback on README | — | 10/month (after MVP) | 10/month |
| Resource saves | 50 | 500 | 500 |
| Reminder SMS | 4/month | 12/month | 4/month |
| Calendar feed | ✓ | ✓ | ✓ |
| Program capacity | — | — | 500 people, 20 groups, 10 managers or counselors |

MCP tools consume from these same quotas. **Plan downgrade deletes no data:** goals over 1 are paused (user chooses which stays active), market view returns to summary, and selected projects remain.

---

## 4. Independent Product Structure

```mermaid
flowchart LR
  L["Learner<br/>web / mobile PWA"]

  subgraph PL["namespace: masir"]
    WEB["masir-web<br/>Next.js"]
    API["masir-api<br/>FastAPI · Python 3.14 · REST · MCP host"]
    NUD["masir-nudges<br/>module in masir-api"]
    PLAN["masir-planner<br/>Python"]
    CAT["masir-catalog<br/>module in masir-planner"]
    PG[("Postgres<br/>schemas: api · planner · catalog")]
    RD[("Valkey<br/>nudge schedule")]
    KF{{"Kafka · outbox"}}
  end

  subgraph CORE["Resana Core: resana-backend"]
    ID["identity · OIDC"]
    BIL["billing"]
    AIG["ai · LLM / embeddings / rerank"]
    SK["skills · taxonomy"]
    PR["profiles · with grant"]
    SE["search · market demand"]
    COM["comms · Bale / Telegram / SMS / email"]
    CON["consent · grants / DSR"]
  end

  SRC["Resource providers<br/>public catalogs · affiliate feeds if available"]
  OPT["Optional: Tavan · Jaryan · Shafaf · Tajrobe · Jooya"]

  L --> WEB
  WEB --> API
  API --> PG
  API --- NUD
  NUD --> RD
  NUD --> COM
  API --> KF
  KF --> PLAN
  PLAN --- CAT
  PLAN --> PG
  PLAN --> AIG
  PLAN --> SK
  PLAN --> SE
  API --> PR
  API --> CON
  API --> ID
  API --> BIL
  CAT --> SRC
  CAT --> SK
  KF -.->|"masir.* events"| OPT
```

| Service | Type | Language | Start | Responsibility | Data |
|---|---|---|---|---|---|
| `masir-web` | web | TS | deploy | Goal selection, roadmap, weekly plan, progress | — |
| `masir-api` | api | Python 3.14 · FastAPI | deploy | Goals, roadmaps, milestones, progress, resources; MCP host | Postgres |
| `masir-planner` | worker | Python | deploy | Skill gap analysis (profile vs. market need for target role), roadmap build and adaptive review | Postgres |
| `masir-catalog` | worker | Python | module ← `masir-planner` | Learning resource catalog with skill tag and quality score | Postgres |
| `masir-nudges` | worker | Python | module ← `masir-api` | Weekly plan and reminders from `comms` | Valkey |

**`masir-web`** — Next.js with `@resana/ui`, mobile-first and PWA; "stepped" roadmap view, Jalali week view, resource card with all disclosure labels, market view with sample size. Only talks to `masir-api`.
- Routes ← "Pages and Routes" in Section 3; server-side BFF with token in httpOnly cookie; public role pages with Server Components and ISR (daily refresh with market data).
- Service worker: weekly plan cache for offline reading and queue of checks until network returns; low-bandwidth mode with `Save-Data`; Jalali calendar and Persian digits from `@resana/ui`.

**`masir-api`** — Owns goals, self-reported skills, roadmaps, milestones, tasks, and progress; serves the catalog read-only from the `catalog` schema read model. Grant check for profile read before `GET /platform/v1/profiles/{id}`; delegates roadmap build and review as an async job to planner; events with Outbox; MCP host. Stateless with HPA.
- **Owner of fresh data:** `UserSettings`, `BusyWeek`, `RoadmapChange`, `ReadinessSnapshot`, `ResourceBookmark`, `ResourceSuggestion`, `CalendarFeed`, and in the organizational package `OrgProgram`, `Cohort`, and `CohortMember` (→ Section 5).
- **Private queues:** Producer `masir-int.plan-requests` (build, review, gaps, readiness; key `goal_id`) and consumer `masir-int.plan-results` (planner result, idempotent on `job_id`); neither is a public event.
- **Quota and payment:** Entitlement check before goal creation, review, and role suggestion; `POST /platform/v1/checkout-sessions` for "Masir Plus"; organizational package usage reporting with `POST /platform/v1/usage`.
- **Organization (after MVP):** Manager and counselor role with `POST /platform/v1/authz/check` on `orgs`; dashboard only from aggregate table with 10-person threshold; individual view only with `GET /platform/v1/grants/check` for `org_share` Grant.
- **Consumers:** ← "Event Content" in Section 9; all idempotent with `processed_events`.

**`masir-planner`** — Three tasks: (1) **Market demand:** Every night for each active role, gets postings from the last 180 days from `search` and computes the share of each skill (from the structured skill field of the posting) with recency weighting. (2) **Gap:** Deterministic computation `priority = demand × (required − current) × prerequisite_boost`. (3) **Roadmap:** Deterministic skeleton (topological order from skill relations in `skills`, divided by weekly hours) + LLM for title, outcome, and project description + resource selection with retrieval and rerank from the catalog + validator. Kafka queue with KEDA and concurrency cap and budget from `ai`.
- **Jobs:** `build_roadmap`, `replan`, `compute_gaps`, `compute_readiness`, `suggest_roles`, `parse_goal` from `masir-int.plan-requests`; result to `masir-int.plan-results`; each job has a 60-second deadline and at most two attempts.
- **Readiness:** After each market demand computation or skill change, fresh `ReadinessSnapshot`; crossing the user's threshold produces a result that `masir-api` publishes `masir.goal.readiness_reached` with.
- **Neutrality audit:** Before each model or prompt release and weekly, resource ranking for 20 roles is run with `affiliate` flag on and off; any shift ← release failure and alert.
- **In absence of AI:** ← "Behavior in Absence of AI" in Section 7.

**`masir-catalog`** (module inside planner) — Resource entry from (a) content team editing, (b) public catalog, feed, or provider API wherever terms of use allow, (c) affiliate feed or official partnership **if available**, (d) user suggestions after review. Skill tag with `skills/extract` and embedding; metadata only (title, duration, price, level, language) — not content copy. Weekly link check and **access check from a point inside Iran**; price normalization to Toman and USD.
- High-use resources (in roadmaps of over 100 users) are checked daily; result in `LinkCheck` with HTTP status and access from Iran (`ok`/`blocked`/`timeout`).
- "I can…" statements for each skill (`CanDoStatement`) with AI draft and content team review are versioned and published; after `core.taxonomy.released`, resources and statements are re-tagged.
- User resource suggestions are preprocessed (metadata, skill tag, duplication, spam) and then queued for content team review.

**`masir-nudges`** (module inside API) — Builds the weekly plan every Saturday at the user's chosen time (default 8 AM), one midweek reminder, end-of-week summary; quiet hours; after 3 unresponded weeks, only the monthly "Do you want to continue?" message (anti-spam). Scheduling in Valkey.
- Scheduling is based on each user's timezone in a sorted set keyed by send time; lock `nudge:{user}:{week}:{kind}` prevents duplicate sends; SMS only within plan quota and only for the weekly plan.
- `core.contact.unsubscribed` disables that channel for this user; after MVP, "Done" buttons in Bale and Telegram are read from `core.message.received`.

### Background and Scheduled Jobs

| Job | Service | Trigger/Schedule | What It Does |
|---|---|---|---|
| Market demand | `masir-planner` | Every night at 02:00 | Postings from last 180 days for each active role from `search` ← `MarketDemand` with recency weighting |
| Readiness and gap | `masir-planner` | After market demand; skill change or milestone completion | Fresh `ReadinessSnapshot` and gaps; crossing threshold ← `masir.goal.readiness_reached` |
| Market change detection | `masir-planner` | Weekly | 10 percentage point change in target skill share ← review suggestion (at most once a month) |
| Link and access-from-Iran check | `masir-catalog` | Weekly; high-use resources daily | `LinkCheck`; broken resource removed from new roadmaps |
| Resource re-tagging | `masir-catalog` | `core.taxonomy.released` · `core.skill.merged` | Re-mapping of resource skills, "I can…" statements, and role templates |
| Affiliate audit | `masir-planner` | Every model or prompt release + weekly | Rank shift test with `affiliate` flag; result in `AffiliateAudit` |
| Weekly plan | `masir-nudges` | Saturday, at each user's chosen time | Build `WeeklyPlan` and send from `comms` |
| Midweek reminder and summary | `masir-nudges` | Tuesday and Friday, at chosen time | Reminder and blameless summary |
| Reminder reduction | `masir-nudges` | End of each week | 3 unresponded weeks ← only monthly message |
| Adaptive review suggestion | `masir-api` | Monday | Two weeks under 50% or three "hard" weeks ← suggestion |
| Occasions | `masir-api` | 30 days before Nowruz and Ramadan | Busy-week suggestion per user setting |
| Inactive account deletion | `masir-api` | Monthly | 24 months of inactivity; notification 30 days before deletion |
| Organizational aggregation | `masir-api` | Nightly (after MVP) | Aggregate group table with 10-person threshold |
| DSR | `masir-api` | `core.dsr.requested` · `core.user.deleted` | Export or full deletion within 72 hours and report to `consent` |
| Monthly Eval | `masir-planner` | Monthly | 20 sample roadmaps with fresh market data to monitor drift |

---

## 5. Data Model

| Entity | Description | Key Fields |
|---|---|---|
| `Goal` | Career goal | `id`, `user_id`, `role_id` (from `skills`), `level`, `region` (city or remote), `target_date?`, `status` (active/paused/achieved/abandoned), `source` (chosen/suggested), `readiness_threshold`, `paused_at`, `achieved_at`, `cohort_id?` |
| `UserSkill` | Current skill | `user_id`, `skill_id`, `level` (0–4), `source` (profile/self/project/tavan), `confidence`, `updated_at` |
| `RoleTemplate` | Role template edited by content team | `role_id`, `level`, `skills[]` (skill_id, required_level, essential), `editor_id`, `version` |
| `MarketDemand` | Market demand for a role | `role_id`, `level`, `region`, `window_start`, `window_end`, `sample_size`, `skill_shares{}`, `sources` (resana/jaryan_mirror), `computed_at` |
| `SkillGap` | Gap | `goal_id`, `skill_id`, `required_level`, `current_level`, `demand_share`, `priority`, `reason` |
| `Roadmap` | Versioned roadmap | `id`, `goal_id`, `version`, `weekly_hours`, `start_week`, `est_weeks_min`, `est_weeks_max`, `status` (draft/active/superseded/archived), `prompt_version`, `catalog_snapshot_id`, `prefs{free_first,persian_first,formats[]}`, `mode` (full/simple) |
| `Milestone` | One step of the roadmap | `roadmap_id`, `order`, `title`, `outcome` ("I can…"), `skills[]`, `est_hours_min/max`, `status` (todo/in_progress/done/skipped), `completed_at`, `evidence` (self_check/project_link/tavan_badge/tavan_attempt), `origin` (planner/user) |
| `Task` | Weekly task | `milestone_id`, `type` (learn/practice/project/check), `resource_id?`, `est_minutes`, `week` (e.g., `1405-W28`), `status` (todo/done/skipped), `done_at`, `carried_over` |
| `Project` | Practice project | `milestone_id`, `brief`, `self_check[]`, `starter_url`, `submission_url` |
| `Resource` | Learning resource | `id`, `provider_id`, `url`, `title`, `language`, `format`, `level`, `duration_min`, `price_toman`, `price_usd`, `skills[]`, `quality_score`, `access_iran` (direct/limited/fx_payment), `affiliate`, `last_checked_at`, `status` (pending_review/active/broken/retired/rejected) |
| `Provider` | Provider | `id`, `name`, `source_type` (editorial/public_catalog/affiliate/partnership), `disclosure_text`, `terms_reviewed_at` |
| `ResourceFeedback` | User feedback | `resource_id`, `user_id`, `rating`, `useful_for_skill_id`, `broken_link` |
| `WeeklyPlan` | Week plan | `user_id`, `week`, `planned_minutes`, `done_minutes`, `busy_week`, `difficulty` (easy/ok/hard), `note` |
| `NudgeSettings` | Reminder settings | `user_id`, `channel`, `weekday`, `local_time`, `quiet_hours`, `paused`, `midweek{enabled,weekday,time}`, `summary{enabled,time}`, `sms_enabled`, `last_response_at`, `backoff` (normal/monthly) |
| `UserSettings` | User settings (← "Settings" in Section 3) | `user_id`, `locale`, `calendar` (jalali/gregorian), `timezone`, `resource_prefs{free_first,persian_first,formats[],direct_access_only,prefer_non_affiliate}`, `readiness_threshold` (50–90), `occasions{nowruz,ramadan}`, `version` |
| `BusyWeek` | Busy week | `user_id`, `roadmap_id`, `week`, `capacity_pct` (0/25/50), `reason` (exams/travel/holiday/other), `source` (user/occasion_suggestion) |
| `RoadmapChange` | Change between two roadmap versions | `roadmap_id`, `from_version`, `to_version`, `reason` (initial/behind/busy_week/hours_changed/prefs_changed/manual_edit/market_shift/resource_broken), `summary`, `est_weeks_before{min,max}`, `est_weeks_after{min,max}`, `created_at` |
| `ReadinessSnapshot` | Readiness at a moment | `goal_id`, `computed_at`, `coverage_pct`, `sample_size`, `window_start`, `window_end`, `covered_skill_ids[]`, `missing_skill_ids[]`, `threshold_crossed` |
| `CanDoStatement` | "I can…" statement for each level | `skill_id`, `level` (1–4), `text_fa`, `text_en`, `version`, `editor_id`, `status` (draft/published) |
| `ResourceBookmark` | Saved resource | `user_id`, `resource_id`, `created_at` |
| `ResourceSuggestion` | User resource suggestion | `id`, `user_id`, `url`, `skill_ids[]`, `note`, `status` (pending/accepted/rejected/duplicate), `reviewed_by`, `reviewed_at` |
| `LinkCheck` | Link check result | `resource_id`, `checked_at`, `http_status`, `from_iran` (ok/blocked/timeout), `result` (ok/broken/moved) |
| `AffiliateAudit` | Ranking neutrality audit run | `id`, `run_at`, `trigger` (release/weekly), `roles_tested`, `max_rank_shift`, `passed` |
| `CalendarFeed` | iCal feed of week's tasks | `user_id`, `token_hash`, `created_at`, `revoked_at` |
| `OrgProgram` | Organizational program (after MVP) | `id`, `org_id`, `name`, `seats`, `suggested_role_ids[]`, `min_group_size`, `starts_at`, `ends_at` |
| `Cohort` | Group of a program (after MVP) | `id`, `program_id`, `name`, `join_code_hash`, `email_domain?`, `expires_at` |
| `CohortMember` | Group member (after MVP) | `cohort_id`, `user_id`, `share_level` (aggregate_only/individual), `joined_at`, `left_at` |

### State Lifecycle

**Goal (`Goal`)**

```mermaid
stateDiagram-v2
  [*] --> active: chosen, or suggestion accepted
  active --> paused: user pause or plan downgrade
  paused --> active: user resume
  active --> achieved: user marks achieved
  active --> abandoned: user gives up
  paused --> abandoned: inactive 24 months
  achieved --> [*]
  abandoned --> [*]
```

**Roadmap (`Roadmap`)** — Each review is a new version; at any moment at most one `active` version per goal.

```mermaid
stateDiagram-v2
  [*] --> draft: generated, validator passed
  draft --> active: user accepts
  draft --> archived: user discards
  active --> superseded: replan accepted
  superseded --> active: user restores this version
  active --> archived: goal achieved, paused or abandoned
  archived --> [*]
```

**Resource (`Resource`)** — Access from Iran (`access_iran`) is a separate label, not a status.

```mermaid
stateDiagram-v2
  [*] --> pending_review: editorial, feed or user suggestion
  pending_review --> active: content team approves
  pending_review --> rejected
  active --> broken: link check fails or 3 user reports
  broken --> active: fixed on recheck
  broken --> retired: broken for 30 days
  active --> retired: content team retires
  retired --> [*]
  rejected --> [*]
```

### Data Retention and Deletion

| Entity | Retention | On DSR/Account Deletion |
|---|---|---|
| `Goal`, `UserSkill`, `SkillGap` | Until user deletion; inactive account after 24 months with prior notification | Export; delete |
| `Roadmap`, `Milestone`, `Task`, `Project`, `RoadmapChange` | Until deletion; `superseded` versions 12 months | Export; delete |
| `WeeklyPlan`, `BusyWeek`, `ReadinessSnapshot` | 24 months | Export; delete |
| `NudgeSettings`, `UserSettings`, `CalendarFeed` | Until account deletion | Export; delete |
| Skills imported from profile | Until Grant revocation and user choice | Delete |
| `ResourceFeedback`, `ResourceBookmark` | Until user deletion | `user_id` deleted; aggregate resource rating remains |
| `ResourceSuggestion` | 2 years | `user_id` deleted; accepted resource remains |
| `MarketDemand`, `RoleTemplate`, `Resource`, `Provider`, `CanDoStatement`, `AffiliateAudit` · `LinkCheck` | Versioned and without user data · 12 months | — |
| `OrgProgram`, `Cohort` | Contract duration + 1 year | Organization data |
| `CohortMember` | Until leaving the group + 90 days | Delete; aggregate table remains without identifiers |

### Indexes and Unique Constraints

- `Goal(user_id, status)`; `UserSkill(user_id, skill_id)` unique.
- `Roadmap(goal_id, version)` unique and partial unique `Roadmap(goal_id) WHERE status = 'active'`.
- `Milestone(roadmap_id, order)` unique; `Task(milestone_id, week)`; `WeeklyPlan(user_id, week)` and `BusyWeek(user_id, week)` unique.
- `MarketDemand(role_id, level, region, window_end)` unique; `ReadinessSnapshot(goal_id, computed_at)`.
- `Resource(url_normalized)` unique and pgvector index for retrieval; `ResourceBookmark(user_id, resource_id)` and `CanDoStatement(skill_id, level, version)` unique.
- `CalendarFeed(token_hash)`, `Cohort(join_code_hash)`, and `CohortMember(cohort_id, user_id)` unique; `processed_events(event_id)` unique with 7-day TTL.

---

## 6. API and MCP

API base: `https://masir.resana.ai/api` and all routes under `/v1/...` (e.g., `https://masir.resana.ai/api/v1/goals`); OpenAPI 3.1, cursor pagination, `Idempotency-Key` for effectful POSTs, and RFC 9457 errors. Other shared contracts — auth with `Authorization: Bearer`, `X-Resana-Org` on organizational routes, `ETag`/`If-Match`, `RateLimit-*` headers, identifiers, time, and money — are per [README §7](../README.md). Weeks in the API are in Jalali format `1405-W28` and dates are RFC 3339. ID prefixes: `gol_`, `rdm_`, `mst_`, `tsk_`, `prj_`, `rsc_`, `prv_`, `pjb_`, `prg_`, `coh_`.

### Public API

#### Authentication and Scopes

Access in the tables below: `public` (no token), `user` (user token, own data only), `token` (hidden calendar feed token), `org:admin` and `org:viewer` (organization manager or counselor with `X-Resana-Org` and `authz` check), `ops` (Resana content team).

| Scope | Allows | Who |
|---|---|---|
| `masir.roles:read` | Roles, market, "I can…" statements, resources | Any client; MCP `get_market_demand` |
| `masir.goals:read` · `masir.goals:write` | Goal, skills, gaps, readiness, roadmap, week, and tasks | User; MCP `get_skill_gaps` and `get_next_steps` (read), `create_career_plan` and `log_progress` (write) |
| `masir.resources:write` | Resource feedback, suggestion, and save | User |
| `masir.settings:write` | Settings, reminders, Grants, calendar feed, export and data deletion | Only the user themselves; not given to agents |
| `masir.org:read` · `masir.org:write` | Organization program, group, and dashboard | Organization manager or counselor |
| `masir.ops:read` · `masir.ops:write` | Catalog, role templates, providers, audit | Resana content team |

#### Roles and Market API

| Method | Route | Description | Access |
|---|---|---|---|
| GET | `/v1/roles?q=` | Role search (Persian, English, or Finglish title) | `public` |
| GET | `/v1/roles/{id}` | Role details: fa/en title, levels, ESCO mapping, and related roles | `public` |
| GET | `/v1/roles/{id}/template?level=` | Edited role template: skills, required level, and essentiality | `public` |
| GET | `/v1/roles/{id}/demand?level=&region=` | Market view with sample size (city and remote slice Plus only) | `public` · `user` |
| GET | `/v1/roles/{id}/demand/trend` | 12-month monthly trend (Plus) | `user` |
| GET | `/v1/roles/{id}/salary` | Salary range from Shafaf; `404` if Shafaf is not enabled (after MVP) | `user` |
| GET | `/v1/roles/compare` | Compare two roles (`ids`), Plus only (after MVP) | `user` |
| POST | `/v1/role-suggestions` | 3 close roles with reason | `user` |
| GET | `/v1/skills/suggest` | Skill autocomplete from `skills` taxonomy | `public` |
| GET | `/v1/skills/{id}/can-do` | "I can…" statements level 1 to 4 of a skill | `public` |

#### My Skills API

| Method | Route | Description | Access |
|---|---|---|---|
| GET · PUT | `/v1/me/skills` · `/v1/me/skills/{skill_id}` | Current skills and self-assessment | `user` |
| DELETE | `/v1/me/skills/{skill_id}` | Delete a skill | `user` |
| POST | `/v1/me/skills/self-assessment` | Batch record "I can…" responses and compute level | `user` |
| POST | `/v1/me/skills/import-profile` | Import from Resana profile (requires Grant) | `user` |
| DELETE | `/v1/me/skills/imported` | Delete all skills imported from profile | `user` |

#### Goals, Gap, and Readiness API

| Method | Route | Description | Access |
|---|---|---|---|
| POST · GET · PATCH | `/v1/goals` · `/v1/goals/{id}` | Goal management | `user` |
| DELETE | `/v1/goals/{id}` | Delete goal with its roadmaps and progress | `user` |
| POST | `/v1/goals/parse` | Free text ("I want to become a data analyst") ← candidate roles for selection | `user` |
| GET | `/v1/goals/{id}/gaps` | Gaps with priority and reason | `user` |
| GET | `/v1/me/readiness?goal_id=` | Readiness view (percentage of postings covered) | `user` |
| GET | `/v1/goals/{id}/readiness/history` | Weekly readiness history | `user` |

#### Roadmap and Milestones API

| Method | Route | Description | Access |
|---|---|---|---|
| POST | `/v1/goals/{id}/roadmaps` | Build roadmap (async: `202` + job id) | `user` |
| GET | `/v1/goals/{id}/roadmaps` | Roadmap versions of a goal | `user` |
| GET | `/v1/roadmaps/{id}` | Roadmap with milestones and projects | `user` |
| PATCH | `/v1/roadmaps/{id}` | Accept draft (`draft` ← `active`), archive, or change preferences, with `If-Match` | `user` |
| POST | `/v1/roadmaps/{id}/replan` | Review (falling behind, weekly hours change, preferences change) | `user` |
| GET | `/v1/roadmaps/{id}/changes` | Changes of each version (`RoadmapChange`) and diff of two versions | `user` |
| POST | `/v1/roadmaps/{id}/restore` | Reactivate a `superseded` version | `user` |
| GET · POST | `/v1/roadmaps/{id}/busy-weeks` | Busy weeks / mark with capacity 0, 25, or 50 percent | `user` |
| DELETE | `/v1/roadmaps/{id}/busy-weeks/{week}` | Remove mark | `user` |
| POST | `/v1/roadmaps/{id}/milestones` | Add milestone from taxonomy skills, with validation | `user` |
| POST | `/v1/roadmaps/{id}/milestones/reorder` | New order with prerequisite check | `user` |
| PATCH | `/v1/milestones/{id}` | Complete with evidence | `user` |
| DELETE | `/v1/milestones/{id}` | Delete milestone if not a prerequisite of another milestone | `user` |
| GET · PUT | `/v1/milestones/{id}/project` | Project brief / record link and self-assessment checklist | `user` |
| POST | `/v1/milestones/{id}/project/feedback` | AI feedback on pasted README (Plus, after MVP) | `user` |

#### Week and Tasks API

| Method | Route | Description | Access |
|---|---|---|---|
| GET | `/v1/weeks/current` · `/v1/weeks/{week}` | Week plan | `user` |
| POST | `/v1/weeks/{week}/review` | Week reflection: difficulty and note | `user` |
| PATCH | `/v1/tasks/{id}` | Done, skip, swap resource | `user` |
| GET | `/v1/tasks/{id}/alternatives` | Alternative resources (free, Persian, or other format) | `user` |
| POST | `/v1/tasks/bulk` | Batch check or "didn't happen" (max 50) | `user` |
| POST · DELETE | `/v1/me/calendar-feed` | Create or rotate / revoke iCal feed | `user` |
| GET | `/v1/calendar/{token}.ics` | iCal feed of week's tasks (title and duration only) | `token` |

#### Resources API

| Method | Route | Description | Access |
|---|---|---|---|
| GET | `/v1/resources?skill=&lang=&free=&access=` · `/v1/resources/{id}` | Catalog with all labels | `public` |
| GET | `/v1/resources/{id}/alternatives` | Free or Persian alternative | `public` |
| POST | `/v1/resources/{id}/feedback` · `/v1/resource-suggestions` | Rating or broken link report · Resource suggestion | `user` |
| GET | `/v1/providers/{id}` | Provider with source type and disclosure text | `public` |
| GET | `/v1/me/bookmarks` | Saved resources | `user` |
| PUT · DELETE | `/v1/me/bookmarks/{resource_id}` | Save / delete | `user` |
| GET | `/v1/me/resource-suggestions` | My suggestions and review result | `user` |

#### User, Plan, and Data API

| Method | Route | Description | Access |
|---|---|---|---|
| GET · PUT | `/v1/me/nudges` | Reminder settings | `user` |
| GET · PATCH | `/v1/me/settings` | User settings with `If-Match` | `user` |
| GET | `/v1/me/progress` | Progress summary: weekly hours, milestones, and adherence | `user` |
| GET | `/v1/me/entitlements` | Plan, quotas, and usage | `user` |
| POST | `/v1/me/checkout` | "Masir Plus" payment from `billing` and gateway link | `user` |
| GET | `/v1/me/connections` | Grant status: `profile_read`, `jooya_share`, `org_share` | `user` |
| PUT · DELETE | `/v1/me/connections/{kind}` | Turn on (`consent_url`) / revoke | `user` |
| GET | `/v1/me/export` | Full export of user's Masir data | `user` |
| DELETE | `/v1/me` | Delete all Masir data (Resana account remains); login newer than 10 minutes | `user` |

#### Organization API (after MVP)

| Method | Route | Description | Access |
|---|---|---|---|
| POST | `/v1/join/{code}` | Join group with choice of share level (`aggregate_only`/`individual`) | `user` |
| DELETE | `/v1/me/cohorts/{id}` | Leave group | `user` |
| GET · POST | `/v1/org/programs` | Programs / create program within contract capacity | `org:admin` |
| GET · POST | `/v1/org/programs/{id}/cohorts` | Groups / create group with join code or email domain | `org:admin` |
| GET | `/v1/org/cohorts/{id}/dashboard` | Aggregate statistics (minimum group size) | `org:admin` · `org:viewer` |
| GET | `/v1/org/cohorts/{id}/members/{user_id}` | Individual view, only with the member's `org_share` Grant | `org:viewer` |

#### Content Team and Operator API

| Method | Route | Description | Access |
|---|---|---|---|
| GET · POST | `/v1/ops/resources` | Resources filtered by status and health / add | `ops` |
| PATCH | `/v1/ops/resources/{id}` | Approve, edit metadata, or retire | `ops` |
| GET | `/v1/ops/resource-suggestions` | Queue of user suggestions | `ops` |
| POST | `/v1/ops/resource-suggestions/{id}/decision` | Accept, reject, or duplicate | `ops` |
| GET · POST | `/v1/ops/providers` | Providers | `ops` |
| PATCH | `/v1/ops/providers/{id}` | Review terms of use and disclosure text | `ops` |
| GET · PUT | `/v1/ops/role-templates/{role_id}` | Role template for each level | `ops` |
| POST | `/v1/ops/role-templates/{role_id}/publish` | Publish new version | `ops` |
| GET · PUT | `/v1/ops/can-do/{skill_id}` | "I can…" statements of a skill | `ops` |
| GET | `/v1/ops/link-checks` | Broken or blocked links | `ops` |
| GET · POST | `/v1/ops/audits/affiliate` | Results / run neutrality audit | `ops` |
| POST | `/v1/ops/demand/recompute` | Recompute demand for a role | `ops` |

#### Request and Response Examples

**1. Market view** — `GET /v1/roles/occ_data_analyst/demand?level=junior&region=remote`

```json
{
  "role_id": "occ_data_analyst",
  "level": "junior",
  "region": "remote",
  "window": {"start": "2026-04-05", "end": "2026-10-01"},
  "sample_size": 214,
  "sources": ["resana", "jaryan_mirror"],
  "insufficient_data": false,
  "skill_shares": [
    {"skill_id": "sk_sql", "name": "SQL", "share": 0.81, "essential": true},
    {"skill_id": "sk_excel", "name": "Excel", "share": 0.74, "essential": true},
    {"skill_id": "sk_power_bi", "name": "Power BI", "share": 0.46, "essential": false},
    {"skill_id": "sk_python", "name": "Python", "share": 0.39, "essential": false}
  ],
  "computed_at": "2026-10-02T02:14:00Z"
}
```

**2. Build roadmap** — `POST /v1/goals/gol_01JB89K2M4P6R8T0V2X4Z6B8D0/roadmaps` with `Idempotency-Key`

```json
{"weekly_hours": 7, "start_date": "2026-10-03", "prefs": {"free_first": true, "persian_first": true, "formats": ["video", "text"]}}
```

Response `202 Accepted`: `{"plan_job_id": "pjb_01JB8A0C2E4G6J8L0N2Q4S6U8W", "roadmap_id": "rdm_01JB8A1D3F5H7K9M1P3R5T7V9X", "status": "generating"}`; after completion, part of `GET /v1/roadmaps/rdm_01JB8A1D3F5H7K9M1P3R5T7V9X`:

```json
{
  "id": "rdm_01JB8A1D3F5H7K9M1P3R5T7V9X",
  "goal_id": "gol_01JB89K2M4P6R8T0V2X4Z6B8D0",
  "version": 1,
  "status": "draft",
  "mode": "full",
  "weekly_hours": 7,
  "est_weeks": {"min": 22, "max": 26},
  "milestones": [
    {
      "id": "mst_01JB8A2E4G6J8L0N2Q4S6U8W0Y",
      "order": 1,
      "title": "SQL for reporting",
      "outcome": "I can build a monthly sales report with JOIN and GROUP BY",
      "skill_ids": ["sk_sql"],
      "est_hours": {"min": 28, "max": 35},
      "resources": [
        {"resource_id": "rsc_01J7Q2W4E6R8T0Y2U4I6O8P0A2", "title": "Introductory SQL (video, Persian)", "language": "fa",
         "price": {"amount": 0, "currency": "IRR"}, "access_iran": "direct", "affiliate": false}
      ]
    }
  ]
}
```

**3. Busy week** — `POST /v1/roadmaps/rdm_01JB8A1D3F5H7K9M1P3R5T7V9X/busy-weeks` (does not consume review quota)

```json
{"weeks": ["1405-W30", "1405-W31"], "capacity_pct": 0, "reason": "exams"}
```

Response `200 OK`:

```json
{
  "roadmap_id": "rdm_01JB8A1D3F5H7K9M1P3R5T7V9X",
  "version": 2,
  "change": {
    "reason": "busy_week",
    "est_weeks_before": {"min": 22, "max": 26},
    "est_weeks_after": {"min": 24, "max": 28},
    "summary": "Two exam weeks; the third milestone slipped two weeks and completed progress stays put"
  }
}
```

**Error** — Second active goal on free plan:

```json
{
  "type": "https://masir.resana.ai/problems/goal-limit-reached",
  "title": "Active goal limit reached",
  "status": 403,
  "detail": "The free plan has one active goal. Pause the current goal or get Masir Plus; no progress is deleted.",
  "instance": "/api/v1/goals",
  "code": "goal_limit_reached",
  "trace_id": "0af7651916cd43dd8448eb211c80319c",
  "limit": 1,
  "upgrade_url": "https://masir.resana.ai/plus"
}
```

#### Error Codes

`type` is all in the form `https://masir.resana.ai/problems/<slug>`.

| Type | HTTP | When |
|---|---|---|
| `role-not-found` | 404 | Role not in taxonomy or merged (`merged_into` in response) |
| `goal-limit-reached` | 403 | Plan active goal limit |
| `replan-quota-exceeded` | 403 | Free plan monthly review quota |
| `entitlement-required` | 403 | City or remote slice, trend, role comparison, or README feedback without Plus |
| `invalid-time-budget` | 422 | Weekly hours outside 2 to 40 or past start date |
| `plan-infeasible` | 422 | Estimate over 104 weeks; suggestion to reduce scope or increase time |
| `prerequisite-violation` | 409 | Reorder or removal breaks prerequisite order |
| `resource-unavailable` | 409 | Selected resource outside catalog or inactive |
| `invalid-week` | 422 | Invalid Jalali week format or past week |
| `planner-unavailable` | 503 | Both planner and simple version unavailable; with `Retry-After` |
| `consent-required` | 403 | Profile import, Jooya share, or organization individual view without Grant; `consent_url` in response |
| `version-conflict` | 412 | Roadmap edit with stale `If-Match` (e.g., simultaneous with review) |
| `join-code-invalid` | 410 | Group code expired or program capacity full |
| `group-too-small` | 403 | Dashboard for group smaller than minimum size |
| `rate-limited` | 429 | Rate limit exceeded, with `Retry-After` |

#### Webhooks

Masir has no customer outbound webhook: the organizational package only has an aggregate dashboard and no individual event is sent to the organization.

#### Rate Limiting

| Category | Limit | Key |
|---|---|---|
| Public reads (roles, market, resources, "I can…" statements) | Anonymous 60/min; user 120/min | IP / user |
| Roadmap build and review | 5/hour, plus plan quota | User |
| Role suggestion and goal text analysis | 10/hour, plus plan quota | User |
| Writes to `/v1/me/*`, tasks, and milestones | 60/min | User |
| Feedback and resource suggestion | 20/day | User |
| iCal feed | 60/hour | Token |
| Organizational dashboard | 60/min | Organization |
| MCP tools | Same as user limit + `agents` execution budget | User |
| Operator | 600/min | User |

### MCP Tools

| Tool | What It Does | Authority Class |
|---|---|---|
| `create_career_plan` | Build goal and roadmap draft for the user themselves (role, level, weekly hours) | `write` |
| `get_skill_gaps` | User's prioritized gaps to target role, with market demand and sample size | `read` |
| `get_next_steps` | This week's tasks and next milestone | `read` |
| `log_progress` | Record week's task completion or skip and busy week from conversation | `write` |
| `get_market_demand` | Market view of a role: skill shares with sample size and window | `read` |

Tools run on behalf of the user (on-behalf-of token) and each action is recorded in the `agents` action log.

#### Tool Inputs and Outputs

**`create_career_plan`** (`write`, scope `masir.goals:write`)

| Input | Type | Required | Description |
|---|---|---|---|
| `role` | string | Yes | Role id (`occ_…`) or title normalized with `skills` |
| `level` | enum | Yes | `intern`/`junior`/`mid`/`senior` |
| `region` | string | No | City id or `remote` |
| `weekly_hours` | int | Yes | 2 to 40 |
| `start_date` | date | No | Default next Saturday |
| `prefs` | object | No | `free_first`, `persian_first`, `formats[]` |

Output: `goal_id`, `roadmap_id`, `status` (`generating`/`draft`), `est_weeks{min,max}`, `top_gaps[{skill_id,name,priority}]`, and `review_url`. The roadmap is a draft; activation and starting reminders only with the user themselves in the Masir interface. Errors: `goal-limit-reached`, `invalid-time-budget`, `plan-infeasible`, `role-not-found`.

**`get_skill_gaps`** (`read`) — Input: `goal_id` (default active goal), `limit` (max 20). Output: `gaps[{skill_id, name, current_level, required_level, demand_share, priority, reason}]`, `market{sample_size, window, region}`, `insufficient_data`. Errors: `role-not-found`.

**`get_next_steps`** (`read`) — Input: `goal_id` and `week` (`1405-W28`) both optional. Output: `week`, `tasks[{task_id, title, type, est_minutes, status, resource{title, url, price, access_iran, affiliate}}]`, `next_milestone{title, outcome, est_weeks}`, `progress{done_minutes, planned_minutes}`. Agent must state the "affiliate link" label and access from Iran alongside the resource.

**`log_progress`** (`write`, scope `masir.goals:write`)

| Input | Type | Required | Description |
|---|---|---|---|
| `task_id` | string | One of two | Week task |
| `week` | string | One of two | For marking busy week (`1405-W30`) |
| `status` | enum | Yes | `done`/`skipped`/`busy_week` |
| `minutes` | int | No | Actual time spent |
| `note` | string | No | Up to 500 characters |

Output: `updated`, `week_progress{done_minutes, planned_minutes}`, `replan_suggested`. Agent cannot mark a milestone as complete or record project evidence; these are only done with the user's own action in the interface so readiness doesn't inflate with agent claims. Errors: `invalid-week`, `version-conflict`.

**`get_market_demand`** (`read`, scope `masir.roles:read`) — Input: `role` (id or title, required), `level`, `region`. Output: `sample_size`, `window{start,end}`, `skill_shares[{skill_id, name, share, essential}]`, `insufficient_data`, `sources[]`. Only aggregate market data; no user data.

**Human confirmation:** All Masir tools are `read` or `write` and none returns `pending_approval` or `requires_human`; payment, Grant change, organization share, and data deletion are not available from MCP.

---

## 7. AI in the Product

| Where | Capability from `ai` | Control |
|---|---|---|
| Role suggestion | LLM + embedding similarity of user skills and roles | Reason for each suggestion; no age, gender, or any sensitive feature in input |
| Resource skill tag | `skills/extract` + embedding | Content team review for high-use resources |
| Milestone and project writing | LLM with structured output (JSON Schema) on the deterministic planner skeleton | Validator: each `resource_id` in catalog and active; order compatible with prerequisites; total hours within time budget |
| Resource selection | embedding + rerank | Ranking features do not include affiliate or commission (automatic audit) |
| Review message | LLM with template | Honest range estimate, no promise |

**Key prompts** (versioned in `ai` registry): `prompts/masir/planner.suggest_roles.v1`, `prompts/masir/planner.compose_roadmap.v1`, `prompts/masir/planner.project_brief.v1`, `prompts/masir/planner.replan_message.v1`, `prompts/masir/catalog.tag_resource.v1`.

**Eval before each release:** 100 roadmaps (20 roles × 5 sample profiles) with expert review per domain. Criteria: fabricated resource **0** (hard check), prerequisite order violation **0**, coverage of skills with demand ≥ 30% at least 90%, "realism" from expert view ≥ 4 of 5, Persian quality ≥ 4 of 5. **Counterfactual test:** changing name with gender or age load must not change the 3 suggested roles (overlap ≥ 90%). **Affiliate audit:** turning the `affiliate` flag off and on must not change resource order.

### Prompt List

Existing IDs (`prompts/masir/planner.suggest_roles.v1` etc.) stay; all are versioned in the `ai` registry and no version is released without the above Eval and counterfactual test.

| ID | What It Does | Input/Output | Eval and Release Threshold |
|---|---|---|---|
| `prompts/masir/planner.suggest_roles.v1` | Suggest 3 close roles | Skills and preferences (no sensitive feature) + embedding candidates ← `roles[{role_id, reason}]` | Counterfactual overlap ≥ 90%; "reasonable suggestion" from expert view ≥ 4 of 5 |
| `prompts/masir/planner.compose_roadmap.v1` | Write milestones on the deterministic skeleton | Skeleton, skills, hours, and retrieved resources ← roadmap JSON Schema | Fabricated resource 0; prerequisite violation 0; "realistic" ≥ 4 of 5 |
| `prompts/masir/planner.project_brief.v1` | Practice project brief | Milestone skills and level ← brief, suggested public dataset, checklist | Doable within hour budget in 90% of samples; no dataset with unclear license |
| `prompts/masir/planner.replan_message.v1` | Review message | Estimate change and reason ← short Persian text | Zero guarantee or blaming phrases (linter); estimate always a range |
| `prompts/masir/catalog.tag_resource.v1` | Skill and level tag of a resource | Resource metadata ← `skills[]`, `level` | Tag accuracy ≥ 0.85 on 500 reviewed resources |
| `prompts/masir/planner.parse_goal.v1` | Goal from free text | "I want to become a data analyst" ← candidate roles with level | Correct role in top 3 candidates ≥ 90% on 300 Persian and Finglish phrases |
| `prompts/masir/catalog.can_do_statements.v1` | Draft "I can…" statements | Skill and level definitions ← 4 fa/en statements | Draft only; release after content team review |
| `prompts/masir/catalog.triage_suggestion.v1` | Preprocess user resource suggestion | User address and text ← metadata, skills, duplicate or spam | Spam detection precision ≥ 0.95; final decision by human |
| `prompts/masir/planner.compare_roles.v1` | Compare two roles (after MVP) | Gaps and market data of two roles ← text summary | Each claim with the same data's number; no definitive recommendation |
| `prompts/masir/project.review_readme.v1` | README feedback (after MVP) | Pasted text + project checklist ← item-by-item feedback | Checklist relevance ≥ 4 of 5; no overall score |

### Behavior in Absence of AI

| Situation | Behavior |
|---|---|
| LLM unavailable | Roadmap in `mode = simple`: deterministic planner skeleton with role template titles and outcomes and retrieved resources without rerank, with "simple version" label and suggestion to fully rebuild when AI returns. |
| embedding or rerank unavailable | Resource selection with skill tag, level, and language filter and sort by quality score; never by affiliate. |
| Role suggestion unavailable | Role search and related roles from `skills` taxonomy without text explanation. |
| Review message | Fixed template with the same deterministic estimate numbers. |
| `core.ai.budget_exceeded` | Self-hosted models only; non-urgent tasks (resource tagging, statement drafts) queued until next day. |

---

## 8. External Integrations

| Integration | Allowed Path | Limit and Note |
|---|---|---|
| Quera, Maktabkhooneh, Faradars | Public catalog, feed, or official API, or official partnership — **if available**; until then manual metadata entry by content team | No partnership is assumed; metadata and link only, no content copy; respect robots.txt and terms of use |
| Coursera, Udemy | Affiliate program or catalog API, if available to us; otherwise manual entry | Foreign currency payment and access restriction from Iran shown with label |
| YouTube | Official YouTube Data API only for metadata (title, duration, channel) within quota | Filtering in Iran ← "may be restricted from Iran" label and alternative suggestion (e.g., video on Aparat or Persian text) |
| Official documentation, books, and open courses | Direct link | License check before adding |
| Bale, Telegram, SMS, email | Only from `comms` | Transactional and reminder messages; bot only after user starts it |

The link checker runs at low rate, with identifiable User-Agent and respect for robots.txt; no data is read from behind login or payment walls.

---

## 9. Connection to Resana Core and Other Products

### From Core

| Module | For What |
|---|---|
| `identity` | "Sign in with Resana" |
| `billing` | Free plan and "Masir Plus," Entitlement for active roadmap and review count, organizational package |
| `ai` | LLM for role suggestion and roadmap writing, embedding and rerank for catalog, prompt and Eval registry, PII masking |
| `skills` | Normalized job titles and skills, prerequisite relations, `skills/normalize` and `skills/extract` |
| `profiles` | Read Resana profile skills and experience **only with user Grant** |
| `search` | Target role postings for computing market demand and readiness view |
| `comms` | Weekly plan and reminders in Bale, Telegram, SMS, and email; quiet hours |
| `consent` | Profile read Grant (`GET /platform/v1/grants/check`), revocation, DSR result report (`POST /platform/v1/dsr/{id}/result`) |
| `orgs` | Organizational package: university or bootcamp organization, manager and counselor role with `POST /platform/v1/authz/check` (after MVP) |

### Events

| Event | Publish/Consume | Description |
|---|---|---|
| `masir.roadmap.created` | Publish | `data`: `roadmap_id`, `user_id`, `goal_id`, `role_id`, `level`, `top_gap_skill_ids[]` (← event content); `est_weeks_min`, `est_weeks_max`, and `milestones_count` from `GET /v1/roadmaps/{id}` — consumers: Jooya (with user Grant), `analytics` in Core |
| `masir.milestone.completed` | Publish | `data`: `roadmap_id`, `milestone_id`, `user_id`, `skill_ids[]`, `evidence_type`; `readiness_pct` from `GET /v1/me/readiness` and `completed_at` the same CloudEvent `time` — consumers: Jooya (suggest starting search when readiness crossed user's chosen threshold; ← `masir.goal.readiness_reached`), `analytics` |
| `masir.goal.readiness_reached` | Publish | User's readiness crossed their own chosen threshold (with milestone, skill change, or market change). `data`: `goal_id`, `user_id`, `role_id`, `level` — consumers: Jooya (only with `jooya_share` Grant), `analytics` |
| `core.profile.updated` · `core.profile.deleted` | Consume | Suggest skill updates and roadmap review (only with active Grant) · Delete profile-imported data |
| `core.skill.merged` · `core.taxonomy.released` | Consume | Re-map skills, roles, and resource tags |
| `core.user.deleted` · `core.dsr.requested` · `core.consent.revoked` | Consume | Data deletion or export; stop profile reads |
| `core.entitlement.changed` | Consume | Update quota cache |
| `tavan.attempt.scored` · `tavan.badge.issued` · `shafaf.benchmark.updated` | Consume (optional) | Milestone verification with test result or badge (if user connected Tavan) · Refresh role salary range |
| `tavan.badge.revoked` | Consume (optional) | Remove Tavan evidence from skill and recompute readiness |
| `core.contact.unsubscribed` · `core.message.received` | Consume | Disable that reminder channel · "Done" button in Bale and Telegram (after MVP) |
| `core.ai.budget_exceeded` | Consume | Reduced AI mode (← Section 7) |

#### Event Content

Per README (§7), `data` only has identifiers and enums, and no free text, numeric estimate, or readiness percentage is in it; the authorized consumer (with user Grant) reads details from the API with an on-behalf-of token. Career goal is sensitive data, so these events do not go to any organization webhook. All are published from `masir-api` with Outbox.

| Event | `data` | Partition Key | Typical Consumers |
|---|---|---|---|
| `masir.roadmap.created` | `roadmap_id`, `user_id`, `goal_id`, `role_id`, `level` (`intern`/`junior`/`mid`/`senior`), `top_gap_skill_ids[]` | `roadmap_id` (topic `masir.roadmap`) | Jooya with Grant, `analytics` |
| `masir.milestone.completed` | `roadmap_id`, `milestone_id`, `user_id`, `skill_ids[]`, `evidence_type` (`self_check`/`project_link`/`tavan_badge`/`tavan_attempt`) | `roadmap_id` | Jooya with Grant, Tajrobe (optional, mentor suggestion), `analytics` |
| `masir.goal.readiness_reached` | `goal_id`, `user_id`, `role_id`, `level` | `goal_id` (topic `masir.goal`) | Jooya with `jooya_share` Grant, `analytics` |

**Consumed events** — CloudEvent `id` is kept for seven days in `processed_events`.

| Event | Service | Idempotency Key | Effect |
|---|---|---|---|
| `core.user.deleted` · `core.dsr.requested` | `masir-api` | `DsrRequest` id | Export or full deletion (← retention and deletion) within 72 hours and report to `consent` |
| `core.consent.revoked` | `masir-api` | `grant_id` | Immediate stop of profile reads, Jooya share, or organization individual view; user chooses whether imported data stays or is deleted |
| `core.profile.updated` · `core.profile.deleted` | `masir-api` | `profile_id` + version | Suggest skill update (only with Grant) · Delete profile-imported data |
| `core.skill.merged` · `core.taxonomy.released` | `masir-planner`, `masir-catalog` | Taxonomy version | Re-map skills, roles, resources, and "I can…" statements |
| `core.entitlement.changed` | `masir-api` | Entitlement version | Quotas and plan downgrade behavior (← Section 3) |
| `tavan.attempt.scored` · `tavan.badge.issued` · `tavan.badge.revoked` | `masir-api` | Test or badge id + status | Skill evidence and milestone completion suggestion (completion only with user confirmation) / remove evidence |
| `shafaf.benchmark.updated` | `masir-planner` | `benchmark_id` | Refresh role salary range cache |
| `core.contact.unsubscribed` · `core.message.received` | `masir-nudges` | CloudEvent `id` | Disable channel · Record "Done" from message button (after MVP) |
| `core.ai.budget_exceeded` | `masir-planner` | CloudEvent `id` | Reduced AI mode |

### Other Products (all optional)

| Product | What It Adds | If Absent |
|---|---|---|
| Tavan | Skill-related test for each milestone and progress verification with test result (consume `tavan.attempt.scored`) or verifiable badge | "I can…" self-assessment + project checklist |
| Jaryan | Larger posting sample for market demand (from Jaryan mirror in `search`) | Resana postings only; "small sample" label on low-posting roles |
| Shafaf | Salary range and trend of target role (`get_salary_benchmark`) | Salary section not shown |
| Tajrobe | Suggest and book mentor session at each milestone (e.g., project review or path advice) | User coordinates with mentor outside Masir |
| Jooya | Start search and apply with user confirmation when ready (from `masir.goal.readiness_reached` and only with `jooya_share` Grant) | Ready search link in Resana postings |

---

## 10. Privacy, Security, and Responsible AI

1. **Honest suggestion:** No paid placement in ranking; affiliate link always has "affiliate link" label; ranking is independent of commission and checked with automatic audit; wherever a free alternative exists, it is shown. The public "Our Method" page explains how resources enter the catalog and are ranked.
2. **No guarantee:** Masir does not guarantee employment, income, or time to reach the goal; estimates are ranges; "readiness" is only coverage of posting requirements, not probability of employment; market data always with sample size and time window, and "data insufficient" label when sample is small.
3. **Career goal is sensitive data:** The user's current employer should not find out they intend to change jobs. Masir data is private by default and is not shown on the Resana employer side — even for `discoverable` profiles — shared only with explicit Grant. Events have no free text.
4. **Profile read only with Grant:** With revocation, reads stop and the user chooses whether imported data stays or is deleted. Only skills and levels are sent to the LLM, not name and contact info (PII masking in `ai`).
5. **Fairness:** Age, gender, marital status, or birthplace are not used in role suggestion; counterfactual test on every release; no message of the type "it's too late for this role."
6. **No deceptive pattern:** No fake urgency or blame for stopping the routine; pause with one click; reminders decrease with non-response.
7. **Retention:** Inactive account after 24 months with prior notice; export and deletion with a single DSR request.
8. **Security:** RLS on `tenant_id` (for organizational packages), OIDC, organizational dashboard aggregate only with at least 10 people per group.

---

## 11. MVP and Roadmap

| Milestone | Duration | Output |
|---|---|---|
| M0 — Role and market data | 4 weeks | 10-role template, market demand pipeline from `search`, 1,000-resource reviewed catalog |
| M1 — Gap and roadmap | 5 weeks | Goal, self-assessment, gap, roadmap build with validator, web |
| M2 — Weekly execution | 4 weeks | Weekly plan, `comms`, adaptive review, resource feedback; closed beta with 1,000 users |
| M3 — Release | 3 weeks | `billing`, 30 roles, 3,000 resources, readiness view, MCP; public release |
| After MVP | — | Tavan, Tajrobe, Jooya, Shafaf; organizational package and aggregate dashboard |

**MVP Acceptance Checklist:**
- [ ] A user with only a Resana account (no profile) reaches a roadmap in under 10 minutes; roadmap build p95 ≤ 30 seconds.
- [ ] In 1,000 generated roadmaps, each resource is in catalog and active and prerequisite order is not violated (0 errors).
- [ ] Market view always shows sample size and window and has "data insufficient" label under 30 postings.
- [ ] Changing the `affiliate` flag does not change resource order (automatic test) and every affiliate link has a visible label.
- [ ] Text linter rejects guarantee phrases ("guarantee," "you will definitely be hired," and similar) in UI and notifications.
- [ ] Weekly plan arrives Saturday at chosen time ±10 minutes on chosen channel and quiet hours are respected.
- [ ] "Busy week" shifts dates and shows new estimate, without losing progress.
- [ ] With Grant revocation, no subsequent call to `profiles` is made.
- [ ] Broken links under 2% and access-from-Iran label computed for 100% of resources.
- [ ] Roadmap editing (add, remove, reorder milestone) gives `prerequisite-violation` on violation; each review creates a new version and `RoadmapChange` and revert to previous version works without losing progress.
- [ ] Estimate over 104 weeks gives `plan-infeasible` with scope reduction suggestion; no unrealistic roadmap is built.
- [ ] Busy-week suggestion for Nowruz is shown 30 days before it and only applied with user acceptance.
- [ ] After 3 unresponded weeks only the monthly message is sent and `core.contact.unsubscribed` disables that channel (test).
- [ ] Readiness view always has sample size; crossing threshold publishes exactly one `masir.goal.readiness_reached`; agent cannot mark milestone as complete (MCP contract test).
- [ ] "No affiliate link" preference and "only direct access from Iran" filter are respected in resource selection.
- [ ] In absence of LLM, `simple` roadmap with label is built and can be fully rebuilt later.
- [ ] Reaching plan limit gives `goal-limit-reached` or `replan-quota-exceeded` with a way forward; plan downgrade deletes no data.
- [ ] Accessibility: axe without AA-level errors; roadmap and week usable with keyboard only; weekly plan read offline in PWA.
- [ ] `GET /v1/me/export` and `DELETE /v1/me` cover all user entities; public events have only identifiers and enums (contract test).

---

## 12. Success Metrics and Revenue

**North Star:** Number of "on-plan learners" per week — users who have completed at least 70% of their weekly plan.

| KPI | Target 6 Months After Release |
|---|---|
| Signup ← Roadmap build | ≥ 60% |
| First milestone completion in 30 days | ≥ 35% |
| Week 4 / Week 12 retention | ≥ 30% / ≥ 18% |
| Average weekly plan adherence | ≥ 60% |
| "Resource was useful" / "Roadmap is realistic" | ≥ 4 of 5 / ≥ 4 of 5 |
| Free to paid conversion | ≥ 3% |
| Complaint about misleading or biased suggestion | < 0.5% monthly active users |
| 6-month outcome survey (job, internship, promotion) — no causal claim | Response rate ≥ 25% |

| SLO | Target |
|---|---|
| Roadmap build | p50 ≤ 12s · p95 ≤ 30s |
| Gap computation (cached demand) | p95 ≤ 2s |
| API | p95 read < 300ms · write < 800ms |
| Weekly plan delivery | ±10 minutes for 99% |
| Market data freshness | ≤ 7 days |
| Availability | 99.5% monthly |
| p95 public role page (cached) | under 200 milliseconds TTFB |
| p95 market and readiness view (cached) | under 500 milliseconds |
| p95 role suggestion | under 8 seconds |
| p95 check and busy-week recording | under 800 milliseconds |
| Affiliate audit | 100% of releases before going to production |
| Midweek reminder and summary delivery | 99% within 15 minutes of chosen time |

**Pricing hypotheses** (Toman, quarterly review; payment from `billing`):
- **Free:** One active goal, full roadmap, weekly plan and reminders, market summary.
- **Masir Plus:** 99,000 Toman/month or 790,000 Toman/year: multiple goals and role comparison, unlimited reviews, detailed market (city, remote, trend), more projects.
- **Organizational Package** (university, bootcamp): from 25 million Toman/year for 500 people, with aggregate dashboard.
- **International:** $5/month.
- **Affiliate:** Only disclosed and only if available; target: under 20% of revenue, so financial incentive doesn't bias suggestions.

Exact quota of each plan and plan downgrade behavior is in "Quotas and Limits" (Section 3). Payment from `POST /platform/v1/checkout-sessions` in `billing`; price in UI in Toman and in API in Rials; organizational package with organization invoice and seat usage report with `POST /platform/v1/usage`.

---

## 13. Risks and Open Questions

| Risk | Mitigation |
|---|---|
| Market data is low for many roles and cities | Minimum sample, fallback to ESCO and edited template, honest label |
| Partnership with training providers may not exist or terms of use may limit metadata entry | Manual entry by content team, legal review of each resource, no partnership claim without contract |
| Catalog maintenance cost (broken links, price changes) | Automatic weekly check + content team priority on high-use resources |
| Fabricated resource from LLM | Closed catalog and hard validator |
| Motivation drop (common in learning products) | Small weekly tasks, blameless review, optional mentor |
| Perception of conflict of interest due to affiliate revenue | Disclosure, ranking audit, revenue share cap |
| Posting skills ≠ actual hiring criteria | Combine with expert template; show as "signal," not truth |

**Open questions:** Organizational package privacy model (what should a university counselor see with student permission?) · Which providers have a public catalog or affiliate program? · Is milestone verification without Tavan (e.g., peer review) needed?

**Suggested README changes:**
1. ✅ Applied: **`consent`:** Not in the Core product list, but reading profile "with Grant" (`GET /platform/v1/grants/check`) and reporting DSR result (`POST /platform/v1/dsr/{id}/result`) needs it — suggestion to add.
2. ✅ Applied: **`matching`:** `core/backend.md` considers Masir a consumer of the "intelligence" group (`/match/score` and `/match/rank`), but the Core list in `talent/README.md` doesn't have the `matching` module. This document computes the gap in `masir-planner` and only uses `skills`; either add `matching` (for readiness against specific postings) or fix the backend table.
3. **MCP:** Add `log_progress` (write) so Jooya or bots can record weekly progress from conversation.
4. **MCP (added to suggestion 3):** `get_market_demand` (read) for role market view; this document has included `log_progress` (write) and `get_market_demand` in the MCP table.
5. **`orgs`:** Organizational package (after MVP) needs organization, manager and counselor role, and `POST /platform/v1/authz/check`; suggestion to add to this product's Core modules.
6. **New event `masir.goal.readiness_reached`:** Since event `data` only has identifiers and enums, Jooya no longer gets `readiness_pct` from `masir.milestone.completed`; this event announces crossing the user's own threshold.
7. **Event content:** `est_weeks_*`, `milestones_count`, `readiness_pct`, and `completed_at` were removed from `data` (read from API or `time`); the Jooya document should consume the same.