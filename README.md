# DataSentinel

A local data quality and incident investigation workspace for e-commerce pipelines. React talks to a Node gateway. FastAPI and workers validate immutable deliveries against MySQL, publish findings, and collect evidence through an MCP server.

**Start here** · [Setup](docs/SETUP.md) · [Five-minute demo](docs/DEMO_GUIDE.md) · [Verified scope and gaps](PROJECT_PROGRESS.md) · [Interview guide](docs/INTERVIEW_PREPARATION.md)

[Overview screenshot](docs/screenshots/overview.png) · [Benchmarks screenshot](docs/screenshots/benchmarks.png)

## Quick start on this Windows machine

Open [the local console](http://127.0.0.1:5173) while the services are running. The development user is `admin@sentinel.test`. Its generated password is the value of `DEMO_PASSWORD` in the private root `.env` file. A new registration creates its own empty workspace.

For later sessions, run from the repository root in PowerShell.

```powershell
powershell.exe -ExecutionPolicy Bypass -File scripts/start.ps1
```

The native setup uses a private MySQL instance on 33306, a local background executor and the installed Node and Python runtimes. The script expects installed dependencies, a configured .env and MySQL 8 binaries. See the setup guide for a clean checkout and stopping instructions.

## Linux or WSL2 with Docker Desktop

```bash
make setup
make core
docker compose ps
make generate ARGS="--n 1000 --customers 100 --products 20"
make demo
```

Wait for healthy services before the demo. The Compose configuration was parsed on Windows. The engine was stopped, so container runtime verification remains open. Keep the deployment on loopback until the security and resource checks in [Deployment](docs/DEPLOYMENT.md) are complete.

## What to inspect

- [Architecture](docs/ARCHITECTURE.md), [request and identity flows](docs/SYSTEM_DESIGN.md), [API contract](docs/API_DOCUMENTATION.md) and [database](docs/DATABASE_SCHEMA.md)
- [ETL](docs/ETL_PIPELINE.md), [quality](docs/DATA_QUALITY_ENGINE.md), [scoring results](evaluation/reports/quality.json) and [evaluations](docs/EVALUATION.md)
- [Agent workflow](docs/AI_ARCHITECTURE.md), [tool transport](docs/MCP_INTEGRATION.md), [retrieval](docs/RAG_IMPLEMENTATION.md) and [runbooks](runbooks/)
- [Tests](docs/TESTING.md), [Linux tools](docs/LINUX_COMMANDS.md), [troubleshooting](docs/TROUBLESHOOTING.md), [deployment](docs/DEPLOYMENT.md) and [implementation plan](docs/PLAN.md)

The demo uses generated test data. The default investigation mode calls real tools and retrieves documents locally. Gemini requires explicit configuration. Benchmark results describe the workload named in each report.
