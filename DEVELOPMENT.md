# Developing Masir

[Product overview](README.md) · [Installation](docs/guide/en/deployment.md) · [API and tool inventory](docs/guide/en/interfaces.md)

## Try a learning plan

<details open>
<summary><strong>Plan a week and adjust your pace</strong></summary>

1. Sign in and visit [Goals](http://localhost:3350/en/goals). Pick a target role and record what you already know.
2. Review the missing skills and create a roadmap. Inspect the milestones before assigning time.
3. Open [Week](http://localhost:3350/en/week). Complete one task or mark a busy week. Compare the next steps and dates with the time you can spend.
4. Write a reflection. In a connected workspace, you can request a wording suggestion, compare it with your original and decide what to keep.

</details>

<details>
<summary><strong>Add one mentoring step and put the week on a calendar</strong></summary>

1. In a completed Tajrobe session, copy the step you want to keep. Open Masir from the session, pick a role and choose **Make this my goal**.
2. Open the optional goal choices, paste the step into your reason and review it. Choose **Create goal** to save. Neither the session ID nor the notes are in the link. You can also [start with any role](http://localhost:3350/en/roles) directly.
3. Add a task to your [weekly plan](http://localhost:3350/en/week). Open [Reminders](http://localhost:3350/en/reminders). The calendar file gives you a snapshot. For updates, confirm **Make a new link** and paste it into your calendar app’s subscription field.
4. Treat this address like a password. A replacement invalidates the earlier address. **Remove link** blocks future refreshes. To remove downloaded events, delete the subscription or imported events in your calendar app too.

</details>

<details>
<summary><strong>Turn your own notes into review cards</strong></summary>

Select an item in [Saved resources](http://localhost:3350/en/saved) and add a paragraph of notes. When Core AI is enabled, request card drafts and compare each quoted passage with the source. A draft gets stored as a card only after you choose to keep it. Manual card entry remains available without a model. Revisit saved cards in [Review](http://localhost:3350/en/review).

</details>

<details>
<summary><strong>Check a study group proposal before publishing</strong></summary>

Ask Career Copilot to add a topic to a [study group](http://localhost:3350/en/study-groups) you organize. Verify the group, title and due date in the approval card. A refusal leaves the group unchanged. After accepting, reopen the group to inspect the saved topic. Use My reading progress for a private library summary without including notes or certificate links.

</details>

## How a goal becomes a weekly plan

```mermaid
flowchart LR
    Learner --> Web["Masir web · 3350"]
    Web -->|Sign in with PKCE| Core["Resana Core"]
    Web -->|Access token| API["Masir API · 9350"]
    Core -->|Delegated MCP call| API
    API -->|Goals, skills, milestones| DB[(Masir PostgreSQL)]
    Jobs["Jobs worker"] -->|Read queued roadmap| DB
    Jobs --> Planner["Planner · skills, hours, dates"]
    Planner -->|Computed steps| Jobs
    Jobs -->|Optional wording| Core
    Jobs -->|Store roadmap| DB
    API -->|Card drafts from notes| Core
    DB -->|Outbox| Relay["Relay"]
    Relay --> Broker["Kafka"]
    Broker --> Consumer["Connected product events"]
    Consumer --> DB
```

The [planner](masir-planner/) computes the schedule. The jobs worker can ask Core for milestone wording and falls back to the planner's wording. Library and study data remain in Masir. Core handles login, agent policy and configured model routes. The [API](masir-api/) checks ownership and scopes again when a tool calls it. The [web app](masir-web/) supports Persian and English.

## Install

Masir needs a registered [Core product](deploy/resana/product.yaml) for sign-in. With the defaults below, register the public client `masir-web` with callback `http://localhost:3350/api/auth/callback`. Give only the backend the matching service credential for `masir-api`. Keep model credentials in Core.

<details>
<summary><strong>Run beside Core with Docker Compose</strong></summary>

Start Core first. From this repository root, use a new environment file and set `SESSION_SECRET` to a fresh random value of at least 32 characters. Supply `CORE_CLIENT_SECRET` from the private Core installation. Set `RESANA_NETWORK` if Core uses a network other than `resana-core_default`. The [Compose file](compose.yaml) includes its own PostgreSQL, migrations, API, web and workers.

```bash
cp -n .env.example .env
# Configure the private values in .env before continuing.
docker compose up -d --build
make seed
docker compose ps
```

Open [Masir](http://localhost:3350). The seed command loads roles and the resource catalogue. Run `make compose-down` to stop the stack and retain its database volume.

</details>

<details open>
<summary><strong>Run from source with Python 3.14, uv, Node 24 and pnpm 12</strong></summary>

Use an isolated PostgreSQL database with `pg_trgm` available. In the API and worker shells supply `DATABASE_URL` for that database and `CORE_CLIENT_SECRET` for this installation. For the web process supply a separate `SESSION_SECRET` and omit the service credential. Examples assume Core is reachable at localhost port 8080.

```bash
uv sync --all-packages --frozen --python 3.14
pnpm install --frozen-lockfile
source .venv/bin/activate
export CORE_ISSUER=http://localhost:8080 CORE_API_URL=http://localhost:8080
export CORE_CLIENT_ID=masir-api
export MASIR_WEB_URL=http://localhost:3350 MASIR_API_URL=http://localhost:9350
cd masir-api
python -m alembic upgrade head
python scripts/seed_roles.py
python scripts/seed_catalog.py
python -m uvicorn masir_api.main:app --host 127.0.0.1 --port 9350
```

In a second shell with the same backend settings, run the jobs worker for roadmap generation.

```bash
source .venv/bin/activate
cd masir-api
python -m masir_api.workers.jobs
```

In a web-only shell at repository root, run the application.

```bash
export APP_URL=http://localhost:3350 API_INTERNAL_URL=http://127.0.0.1:9350
export OIDC_ISSUER=http://localhost:8080 OIDC_CLIENT_ID=masir-web
export RESANA_COPILOT_URL=http://localhost:8080/copilot
pnpm dev
```

Check [readiness](http://localhost:9350/readyz) and [development API docs](http://localhost:9350/docs). A missing role list usually means the seed scripts ran against a different database. If a new roadmap stays queued, check the jobs process and its database. For cross-product events set `KAFKA_BOOTSTRAP` and run `python -m masir_api.workers.relay` and `python -m masir_api.workers.consumer` in separate backend shells.

</details>

## API and integrations

### Private progress reports

Use **My reading progress** in Career Copilot to review progress without copying notes, course addresses or certificates into the conversation. To integrate with Masir directly, send `{"progress_only":true,"part":1}` to `list_my_library` with your existing library permission. Each result contains only the title, author, format and percentage. The `progress` object counts all matching items before pagination, including the number at 0%, between 1% and 99%, and at 100%. Increase `part` while `more` is present and keep the same filters. Omit `progress_only` for the existing detailed item response, which includes notes.

### With the other Resana products

| Product | What happens | How |
|---|---|---|
| Jaryan | Open postings for the goal's role, how many name each missing skill, and the date of the newest | its public `GET /v1/jobs`, asked when the goal is opened |
| Tavan | Find tests for a missing skill and keep a badge as supporting evidence | Public `GET /v1/tests`, plus `tavan.badge.issued` and `tavan.badge.revoked` |
| Tajrobe | Mentors for a missing skill. finished sessions | its public `GET /v1/mentors`. event `tajrobe.session.completed` |
| Sohbat | A link to interview practice. finished practices | event `sohbat.practice.completed` |
| Jaryan alerts | How many openings the person's own alerts found | event `jaryan.alert.matched` |

Addresses come from Core's registry (`/platform/v1/products/{id}`). A product that is not registered or does not answer is
left out. Events are kept only for a person who connected that product on the account page, and never change a skill
level. The same page lists what arrived, from where and when. The events Masir publishes are in
[`contracts/events`](contracts/events), copies of those it reads in [`contracts/events/consumed`](contracts/events/consumed).

<details>
<summary>How does a Tavan badge appear in my evidence?</summary>

1. On your personal Account page, enable the Tavan connection before taking the assessment.
2. Open **Evidence** and choose **Badge from Tavan** in the source filter. Follow the verification link to inspect the credential in Tavan.
3. A withdrawn badge disappears from your evidence. Turning the connection off removes the evidence Masir received from that product.

A badge names a Tavan achievement and exam level. It does not specify a Masir skill and rubric score, so it cannot change your self-assessment. Masir checks that a personal badge event belongs to the connected learner. A replay after withdrawal cannot restore it while its revocation receipt remains.

</details>

### Courses and exercises of other sites

| Site | What is read | From where |
|---|---|---|
| Maktabkhooneh | title, teacher, hours, level, price, rating | its course sitemap and the public course pages |
| Quera | college courses with their price. exercises with name, level and how many solved them | `/college` and `/problemset` |
| Microsoft Learn | free learning paths with minutes and level | its Catalog API. Microsoft announced its end for June 2026. if it stops, the site is shown as stopped |
| Faradars | free videos with minutes | its video sitemap. its product pages are closed to programs and are not read |
| Coursera | nothing | its terms do not allow it |

Every site is off until staff switch it on under `/staff`. The jobs worker then reads it once a day as
`MasirCatalogue`, follows its `robots.txt`, opens at most one page a second, and stops when it is switched off. Masir
keeps facts and a link, with the day they were read. it copies no description, picture or exercise text. A price or a
length is stored only when its unit is certain. **Before a paid launch, ask the owners of these sites for permission.**

A person can also paste the address of any course (`POST /api/v1/me/library/read-link`). The page's schema.org data
fills the form, and nothing is stored until they save. The reader takes public HTTPS addresses only. The order of the
catalogue looks at language, quality, length and price, never at who pays a commission.

### REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/livez` | Kubernetes liveness probe endpoint |
| `GET` | `/readyz` | Kubernetes readiness probe endpoint |
| `GET` | `/api/v1/roles` | Search job roles with ESCO/ISCO taxonomy and demand scores |
| `GET` | `/api/v1/roles/{slug}` | Fetch detailed role requirements and prerequisite skill matrix |
| `POST` | `/api/v1/goals` | Define user target role goal with weekly available hours |
| `POST` | `/api/v1/roadmaps` | Start a roadmap job. poll `/api/v1/jobs/{id}` |
| `GET` | `/api/v1/roadmaps/{id}` | Milestones and timeline |
| `GET` | `/api/v1/weekly-plans/{year}/{week}` | The plan of a Jalali week |
| `POST` | `/api/v1/weekly-plans/{year}/{week}/busy` | Mark a week as busy |
| `GET` | `/api/v1/resources` | Courses by words, skill, site, price, length, level and rating |
| `GET` | `/api/v1/resources/compare` | Two or three courses side by side |
| `GET` | `/api/v1/exercises` | Practice exercises by topic and level |
| `GET`, `POST` | `/api/v1/milestones/{id}/courses` | Courses for a step. put one in or swap it |
| `GET` | `/api/v1/goals/{id}/readiness` | Readiness and missing skills |

The full contract is [`docs/api/openapi.json`](docs/api/openapi.json). Every route except the public catalogue needs a
Resana Core access token with the scopes of [`deploy/resana/product.yaml`](deploy/resana/product.yaml).

### Model Context Protocol (MCP) Server

`/mcp/` (Streamable HTTP, stateless) takes the same tokens. Every action of the pages has a tool or a written reason in
[`docs/agent-actions.md`](docs/agent-actions.md). A tool uses the same route, checks and limits as the page. Core's policy
decides whether an assistant may change something alone or asks first. what reaches other people always waits for a yes.
Library, cards, week tasks, steps, skills, study groups, reminder settings and an organisation's cohort figures open to Resana's own assistant only, never to an outside app
(`CORE_ASSISTANT_CLIENTS`). Everything else that is the person's stays private. The assistant gives the page and what to fill in. Courses come from the catalogue only.

---

## Verification and operation

<details>
<summary><strong>Check a change and rebuild the reference</strong></summary>

Use a dedicated empty PostgreSQL database for `TEST_DATABASE_URL`, separate from your development data. API tests can also use a disposable container when Docker is available.

```bash
make test
make lint
make docs
pnpm build
```

The [CI workflow](.github/workflows/ci.yml) covers the API, generated contract, web, image and chart checks. `pnpm e2e` uses the running API and web. Signed-in journeys also use the registered Core, a test mail sink, seeded roles and the jobs worker. Leave live course-source trials disabled in an isolated test.

</details>

- [Service operations and recovery](docs/deployment/python-services.md) and [production Compose template](compose.production.yaml)
- [Build and AI guide](docs/rules/build-run-and-ai-architecture.md), [shared AI design notes](docs/rules/shared-ai-architecture.md) and [design system](docs/rules/design-system-complete.md)

## License

This project is licensed under the MIT License.

Brand assets, logo marks, and visual trademarks in [`brand/`](./brand/) are property of **Resana AI** and subject to the brand usage guidelines in [`brand/README.md`](./brand/README.md).
