# DataSentinel progress

Initial inspection found an empty Windows workspace, Node 22.14, Python 3.11 and MySQL 8 binaries. Docker Compose is installed. Docker Desktop reported stopped. The verified local path uses the native MySQL, Node and Python runtimes.

See [the implementation plan](docs/PLAN.md) for the acceptance check for each phase. VERIFIED applies only to the named checks. NOT RUN denotes a missing measurement.

- Phase 1 — IN PROGRESS  
  Dependency locks and core Compose validation completed. Engine offline.
- Phase 2 — VERIFIED  
  Verified Prisma and Alembic migrations and development seed on private MySQL 8.0.42.
- Phase 3 — VERIFIED  
  Gateway login, token rotation, role denial, logout tested.
- Phase 4 — VERIFIED  
  1,000 clean and corrupted orders exercised through REST. Repeated load added zero rows.
- Phase 5 — IN PROGRESS  
  Local dispatch, job persistence, recovery, duplicate event consumption and socket reconnect exercised. Redis and Celery runtime pending.
- Phase 6 — IN PROGRESS  
  Profiles, snapshot changes, anomaly baselines and key reconciliation exercised. Calendar-level metrics and failure frequency remain open.
- Phase 7 — IN PROGRESS  
  Automatic incidents, event deduplication and transitions exercised.
- Phase 8 — IN PROGRESS  
  Production build, 15 navigation destinations and the critical Playwright journey passed. Large report exports and more mobile coverage remain open.
- Phase 9 — IN PROGRESS  
  Airflow workflow and 11 operational scripts implemented. Git executable mode recorded and Bash syntax checked. Airflow execution and Linux host exercises NOT RUN.
- Phase 10 — IN PROGRESS  
  Both metrics endpoints returned 200. Five provisioned Grafana dashboards written. Prometheus and Grafana runtime NOT RUN.
- Phase 11 — IN PROGRESS  
  15 runbooks, BM25 and local Chroma/MiniLM retrieval exercised. Live Gemini unavailable.
- Phase 12 — IN PROGRESS  
  11 scoped MCP calls returned OK through LangGraph on a duplicate incident.
- Phase 13 — IN PROGRESS  
  21 MySQL Python tests, 8 Jest tests and 1 Playwright journey passed. Eleven isolated recovery cases passed. Nine other simulations NOT RUN.
- Phase 14 — IN PROGRESS  
  Measured CSV and SQLite microbenchmarks and validation. Four overlapping incorrect totals initially missed because negative prices skipped the comparison. The corrected independent amount check passes all generated event labels.
- Phase 15 — IN PROGRESS  
  CI, deployment notes, schema dictionary, request contracts and 82 interview questions written. Remote workflows and a clean Docker build NOT RUN.

## Verification log and handoff

**VERIFIED** on the private MySQL instance and Windows native processes

- Prisma migration, Alembic migration, seed, restart persistence and generated schema evidence. See [the live dictionary](docs/DATA_DICTIONARY.md).
- Login, role denial, refresh rotation, logout, team management, rule edits, CSV processing, quarantine and report file signatures. Socket.IO reconnected and received a real completion.
- The clean 1,000-order file loaded in full. The corrupted copy produced 935 accepted and 65 rejected orders. Replaying the clean file inserted zero records.
- The separate MySQL cursor test loaded two initial rows, one later row, and zero rows on the next call. Missing input recovery, transaction rollback, concurrent idempotency and immutable raw records have regression checks.
- The browser completed the workflow through PDF download. All 15 console destinations were visited. The native startup script relaunched services. The frontend, two health probes and two metrics probes returned 200.
- A local LangGraph investigation called the official MCP server through stdio. Eleven tool calls succeeded and the duplicate runbook ranked first. Chroma with cached MiniLM was independently smoke-tested on the host. The browser path used BM25.
- Node and frontend production builds passed. Ruff and ESLint passed. Git records the Bash files as executable. The full Compose configuration parsed.
- Evaluation artifacts live in evaluation/reports. Measured statement coverage was 88.24% for the Python app and 85.22% for Jest-loaded gateway modules. The final Locust loopback bursts each used one shared login. The 200-reader P95 was 2.0 seconds after coalescing overlapping requests, compared with 9.8 seconds in the earlier single trial. All 360 reads per build completed. A high spawn-rate warning and a gevent shutdown warning were observed. Coverage scopes are documented in [testing](docs/TESTING.md). For the demo follow [the five-minute guide](docs/DEMO_GUIDE.md). For the implementation decisions, commands, diagrams and interview questions use the links in README.

**BLOCKED** for runtime verification here

- Docker Desktop was stopped. Compose builds, live Celery with Redis, scheduled Airflow execution, Mailpit delivery and actual Grafana scrapes remain NOT RUN. A native background executor was used. Container and Linux runtime behavior may differ.
- No external model was authorized or configured. Paid calls, provider failure injection, pricing, independent review and live model comparisons remain NOT RUN. The app does not invent a diagnosis.

**IN PROGRESS** for additional acceptance criteria

- Constrain large-file memory in the gateway and report exports. Add retention controls, distributed socket fan-out, stronger distributed delivery retries, and a scalable historical summary query. Public OpenAPI has a route inventory with partial payload schemas.
- Key reconciliation does not compare every stored attribute. Data profiling uses a 5,000-row prefix. Date filtering operates on the latest 200 jobs. Daily calendar baselines, pipeline failure frequency, arbitrary transformation policies and durable full change capture need more work.
- The Airflow implementation combines stages in one daily DAG. Scheduled historical partition selection, email summaries and durable scheduled report publication need further work. The native scripts were syntax checked, not exercised against a Linux deployment.
- Investigation drafts require an application review. There is no resumable graph interrupt after human input, and the question field starts another investigation. Citation checks establish membership only. Independent scenarios, live variants C/D, human scoring, and monitoring of model cost remain open.
- The reliability harness reports nine unexercised cases. The largest timings use a CSV and SQLite microbenchmark. End-to-end million-row MySQL profiling, sustained multi-user loads and independent AI evaluation are outstanding.

## Reproduction

From the repository root use scripts/start.ps1 or make setup and make core, followed by make generate and make demo. The native Windows commands, including test database selection, are in [Setup](docs/SETUP.md) and [Testing](docs/TESTING.md). Run make evaluate, make benchmark, make failures and make ai for isolated measurements. Run make stop to stop the Compose stack. The local Git index tracks only executable scripts. No commit, remote publication or cloud provisioning was performed.
