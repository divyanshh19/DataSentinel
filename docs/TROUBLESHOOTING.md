# Troubleshooting

|Symptom|Check and response|
|---|---|
|Docker engine pipe missing|Start Docker Desktop with WSL2 and wait for docker info, or use native services.|
|Application access denied|Confirm port and schema in APP_DATABASE_URL, run Prisma migrations and the development seed. Never share .env.|
|Engineering access denied|Check the separate DATA_DATABASE_URL and Alembic revision. Restart after environment changes.|
|Login fails after registration|Each registration creates another workspace. Use the development email to see demo data.|
|Queued jobs accumulate|Check the Redis URL and worker environment. Compare the outbox, current lease and worker logs before retrying.|
|All orders rejected|Load customers and products first. Inspect the rejection reason codes.|
|Unexpected drift alert|Compare sample size and observed nulls. Inferred nullability can change with data alone.|
|No runbooks|Check child PYTHONPATH, current job state, tool audit and embedded model availability. Set VECTOR_SEARCH=0 for offline BM25.|
|No Gemini output|Provide both a model and a key if authorized. Otherwise use the diagnostic report.|
|Empty benchmarks|Run the corresponding evaluation from root. The gateway reads evaluation/reports on each request.|
|Email missing|Enable the preference and verify Mailpit. Look for delivery failures and SMTP configuration.|
|Stale console|Reload, inspect /api/overview and compare the run ID with pipeline details. The socket signals changes and polling recovers missed updates.|
