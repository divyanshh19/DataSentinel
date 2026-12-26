# Setup

Use Node 22.14 or newer compatible Node 22, Python 3.11, Git, MySQL 8 and an isolated environment. Keep the two service users separate. Never put a personal database password in a tracked file.

## Windows native

PowerShell commands for a fresh checkout follow. The local script targets the standard MySQL Server 8.0 installation path. Port 33306 must be free on first use. The script initializes only .local/mysql. The generated credentials are random and local.

```powershell
python scripts/setup.py
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r python-backend/requirements.lock
Push-Location node-backend
npm.cmd ci
.\node_modules\.bin\prisma.cmd generate
Pop-Location
Push-Location frontend
npm.cmd ci
Pop-Location
powershell.exe -ExecutionPolicy Bypass -File scripts/start.ps1
```

Check .local/*.log if a process exits. The services use ports 8000, 3000 and 5173. For a console-managed alternative use three terminals from the root.

```powershell
$env:PYTHONPATH="$PWD;$PWD\python-backend"
.\.venv\Scripts\python.exe -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000
# Second terminal
Set-Location node-backend
npm.cmd start
# Third terminal
Set-Location frontend
npm.cmd run dev -- --host 127.0.0.1
```

Use Ctrl+C in those terminals or scripts/stop.ps1 for processes recorded by start.ps1. Keep the private database directory and .env together. A missing .env with an existing volume requires restoring the original credentials or a deliberate database administration procedure.

## Linux and Windows WSL2

Install Git, Make, Python with venv, Node, Docker Engine and Compose v2.24+ or equivalent. On Windows enable WSL2 integration in Docker Desktop and use a checkout inside the Linux filesystem. Use LF line endings for scripts. Run `make setup`, `make core`, `docker compose ps` and `make demo` after generating inputs as shown in README. Every core service is unprofiled so it starts with any profile. Add `--profile monitoring`, `--profile ai`, `--profile orchestration` or `--profile full` to docker compose up -d --build. Stop with `make stop`. Volumes remain in place.

For native Linux, provision both schemas with the grants in docker/init.sh, point the two URLs at the correct server, export APP_DATABASE_URL for Prisma CLI, run `cd node-backend && npm run migrate && npm run seed && npm run build`, then `cd python-backend && ../.venv/bin/alembic upgrade head` from root. Set PYTHONPATH to the root and python-backend. Start service processes as above with Linux executable paths. For Celery set EXECUTOR=celery, run Redis on the configured URL and start `.venv/bin/celery -A app.workers.tasks:celery worker -c 2`. The worker shares UPLOAD_DIR with FastAPI.

## Configuration

scripts/setup.py uses .env.example as its template and preserves an existing .env. Node and Python load the root file for native use. Compose overrides service database hostnames. JWT_SECRET and SERVICE_KEY must each be at least 32 characters. Changing initialization passwords after a volume exists does not change the corresponding database accounts.

For a MySQL input use an explicitly provisioned, read-only alias. Add SOURCE_HOSTS=SHOP and SOURCE_SHOP with a SQLAlchemy mysql+pymysql URL to native .env. In Compose put the alias URL in ignored docker/sources.env, and the alias list in .env. Restart both data processes. The console accepts SHOP, a safe table name and a strictly increasing unique cursor column. Never use an application service user as a production source reader.

For local email set SMTP_HOST and SMTP_PORT to a test SMTP server and enable email in Settings. Compose routes email to Mailpit on port 1025 and exposes its web UI at 8025. Use only an operator-controlled HTTPS URL for ALERT_WEBHOOK. Leave it empty for offline use.
