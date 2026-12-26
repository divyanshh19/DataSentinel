# Verification

Use a disposable installation. The tests create randomized organizations, sessions, fixtures, stages and incident records. Keep TEST_MYSQL unset for the default temporary SQLite Python suite. With TEST_MYSQL=1 the incremental test creates and drops a uniquely named fixture table on the selected engineering database. Never point this at production.

Start the native services first for Jest and Playwright. Install Chrome or set CHROME_CHANNEL to an available Playwright channel. Run these commands in PowerShell from the root.

```powershell
$env:TEST_MYSQL="1"
Push-Location python-backend
..\.venv\Scripts\python.exe -m pytest -q --cov=app --cov-report=term --cov-report=json:../.local/coverage.json
Pop-Location
Push-Location node-backend
npm.cmd run lint
npm.cmd run build
npm.cmd test -- --coverage --coverageReporters=text --coverageReporters=json-summary
Pop-Location
Push-Location frontend
npm.cmd run build
npm.cmd test
Pop-Location
.\.venv\Scripts\python.exe scripts/evidence.py
```

The Python suite exercises real requests through FastAPI TestClient, normalization, range and reference checks, time conversion, duplicate detection across chunks, checkpoint recovery, tenant separation, transaction rollback, empty batches, thresholds, drift, statistics, offline retrieval and incremental MySQL ingestion. Gateway tests use Supertest and a live socket against the local gateway. The real engineering process must share the test app's service configuration. Each integration test creates fresh scoped data.

Playwright registers an isolated organization, logs in, uploads CSV, edits the rule catalog, submits a pipeline, reloads the page, checks score and raw rejected values, reviews MCP diagnostics, approves a draft, resolves an incident and downloads a PDF. It also checks the overview at a mobile viewport. Unit coverage measures Python app and Jest-loaded gateway modules. It excludes live server subprocesses, browser behavior, AI modules and infrastructure.

The most useful historical defects were a duplicate updated_at argument during claim, PowerShell connection option parsing, a rule selector including option text, hidden diagnostics caused by pagination, and four missing secondary amount errors in overlapping labels. Each was fixed and the relevant check repeated.

GitHub Actions starts MySQL and Redis, verifies both builds, runs tests and builds images. Manual evaluations are separate. CI jobs have not run remotely. For local Bash syntax verification use `for f in scripts/*.sh docker/*.sh; do bash -n "$f" || exit 1; done`.
