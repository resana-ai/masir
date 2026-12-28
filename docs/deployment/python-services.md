# Running the Python side of Masir

Masir has one Python image, `ghcr.io/resana-ai/masir/api`, built from
[`deploy/docker/python.Dockerfile`](../../deploy/docker/python.Dockerfile). It holds `masir-api` and the library
`masir-planner`. The command decides which process runs; the entry point is `python -m`.

| Process | Command | Replicas | Needs |
|---|---|---|---|
| API: REST `/api/v1`, MCP `/mcp/` | `uvicorn masir_api.main:app --host 0.0.0.0 --port 8000` (default) | 2 or more | PostgreSQL, Core |
| Jobs: roadmaps, audit entries for Core, reminders, market figures | `masir_api.workers.jobs` | 1 | PostgreSQL, Core |
| Relay: outbox to Kafka | `masir_api.workers.relay` | 1, which keeps events in order | PostgreSQL, Kafka |
| Consumer: events of Core, Tavan, Tajrobe, Sohbat and Jaryan | `masir_api.workers.consumer` | 1 | PostgreSQL, Kafka |
| Migration | `alembic upgrade head` | once per release, before the rest | PostgreSQL |

Without `KAFKA_BOOTSTRAP` the relay and the consumer log a line and stop. The API and the jobs worker run without Kafka.

What to do when events wait or were refused: [event-relay.md](../runbooks/event-relay.md). The chart raises the alerts.
Without the chart, watch the logs of the consumer and the jobs worker for `ALARM`.

## Settings

| Variable | Meaning |
|---|---|
| `DATABASE_URL` | PostgreSQL address. Secret |
| `CORE_CLIENT_ID`, `CORE_CLIENT_SECRET` | Masir's service client in Core. The second is a secret |
| `CORE_ISSUER` | Core's issuer, exactly as in the tokens |
| `CORE_ASSISTANT_CLIENTS` | The client ids of Core's own chat, separated by commas; `resana-copilot` by default. Never an outside app: they may use the person's library, cards, tasks, steps, skills, study groups and reminder settings, and an organisation's cohort figures |
| `CORE_API_URL`, `CORE_JWKS_URL` | Core inside the cluster |
| `KAFKA_BOOTSTRAP` | The broker Core uses |
| `MASIR_WEB_URL`, `MASIR_API_URL` | Public addresses, for links, CORS and the MCP metadata |
| `MCP_ALLOWED_HOSTS` | Further host names `/mcp/` answers to, comma separated |
| `RESANA_JOBS_URL` | Resana's job search page. Empty: no job link is offered |
| `ENVIRONMENT` | `production`: the API, the workers and the web app stop at once and name each setting that is missing, local or an example |
| `MASIR_COURSE_PAGES` | Course pages opened in one daily reading of a site (400) |
| `DB_POOL_SIZE`, `DB_MAX_OVERFLOW` | Database connections of one process (5 and 10) |
| `LOG_LEVEL` | `INFO` by default; `DEBUG` is refused in production |

AI wording of roadmaps goes through Core. There is no model key in Masir.

## On a laptop

Start Resana Core first, copy `.env.example` to `.env`, fill in the two secrets, then:

```bash
make dev     # migration, API on 9350, web on 3350, relay, consumer, jobs
make seed    # the roles and resources, once
```

## On Kubernetes

The chart is [`deploy/helm/masir`](../../deploy/helm/masir). Argo CD applies the settings, the secret and the
database, then the migration job, then the programs (sync waves -3 to 0).
External Secrets reads `DATABASE_URL`, `CORE_CLIENT_SECRET` and the web app's `SESSION_SECRET` from the Vault path
`products/masir`.

The gateway sends `/api/v1`, `/mcp` and `/.well-known/oauth-protected-resource` to the API and everything else,
including the rest of `/api`, to the web app.

## With Compose, in production

`compose.production.yaml` runs the migration once, then the API, the relay, the consumer, the jobs worker and the web
app. PostgreSQL, Kafka and Core are outside it. Copy `.env.example`, fill in the secrets and its production part, then:

```bash
docker compose -f compose.production.yaml up --detach
docker compose -f compose.production.yaml run --rm masir-seed   # first release only
```

A proxy with TLS stands before it: `/api/v1`, `/mcp` and `/.well-known/oauth-protected-resource` go to `masir-api:8000`,
everything else to `masir-web:3000`. The API writes no access log, because calendar links and shared months are private
addresses; the log of the proxy should leave out the paths `/api/v1/calendar/feed/` and `/shared/`.

## Backup and restore

The database holds everything of Masir. Its text is not encrypted, so a backup needs the same protection as the database.

1. Helm: CloudNativePG archives the log and takes a base backup every day into the object store named by
   `postgres.backups.objectStore`. That `ObjectStore` is not part of the chart; make it first, with a retention of 30 days.
   Compose: run `pg_dump --format=custom --file=masir.dump "$URL"` every day.
2. Restore into an empty database: `pg_restore --no-owner --dbname="$URL" masir.dump`, or a new CloudNativePG cluster that
   recovers from the store.
3. Run `alembic upgrade head`, start the API and open a goal.
4. Repeat the deletions that came after the backup: Core keeps the list of deleted accounts. A person who deleted only
   the data of Masir is named in Core's audit as `data.erased`.

Try a restore before the first release. It has not been tried yet.

## Going back to the version before

1. Take a backup.
2. Start the images of the version before: `VERSION` in Compose, `image.tag` in the GitOps repository.
3. Migrations 0006 to 0011 add tables and columns, and let a resource have no level. Turn every course source off on the
   staff page first, so that the version before meets no course without a level. Run `alembic downgrade` only if that version does not work with the newer tables: it removes the course data, cards, shared months and study groups.

## Many users

- One process holds at most `DB_POOL_SIZE` + `DB_MAX_OVERFLOW` connections. All processes together must stay below
  `max_connections`. The chart: 13 pods of 6, and a quarter more during a release, is 98 of 200.
- The API keeps no state of its own that another replica needs: limits are counted in the database, answers of other
  products are only kept for five minutes to save requests.
- Limits a minute: 60 changes for a person, 10 for the model and for codes, 6 for reading a pasted address, 300 requests
  and 120 roadmaps for an organisation. Above it the answer is 429 with `Retry-After`.
- Lists of a person are bounded by what a person may keep: 300 library items, 1000 cards, 5 study groups, 100 roadmaps.
- Roadmaps are made in the background. A row is taken by one worker only, no connection is held while the model answers,
  and the person can stop it. After 150 seconds without all texts the planner's own wording is used.
- More API pods help readers. The jobs worker, the relay and the consumer stay at one replica; reminders go out one
  person after another, which is the first thing to change above some ten thousand active people.

## Health

| Path | Answers 200 when |
|---|---|
| `/livez` | the process runs |
| `/readyz` | the database answers too |

```bash
kubectl -n masir logs deploy/masir-api
kubectl -n masir logs deploy/masir-jobs
```

## Migrations

```bash
cd masir-api
uv run alembic upgrade head
uv run alembic revision --autogenerate -m "what changes"
```
