# HTTP contract

Browser requests use /api. Sign up or log in with email and password. Send the short-lived JWT as a Bearer token and renew with an HTTP-only cookie. Send Idempotency-Key on execution requests. The gateway injects organization and correlation IDs into authenticated internal requests. A background submission returns 202 and a job id. Read persistent status by ID until succeeded or failed. Lists are scoped by the authenticated organization. Errors include an error message and correlation ID. Files use multipart/form-data. Internal FastAPI serves its OpenAPI schema at /openapi.json.

## Public and private APIs

See the [gateway route inventory](public.openapi.json) and [FastAPI generated schema](internal.openapi.json). The public inventory describes routes and principal request formats. The TypeScript validators define exact body constraints. FastAPI uses x-service-key and x-org internally. The outbox poll has service-wide scope. Keep that network private.

|Method and path|Input|Result|
|---|---|---|
|POST /api/auth/register|name, organization, email, password of 10 to 72 bytes|User, access token, cookie|
|POST /api/auth/login|email and password|User, access token, cookie|
|POST /api/auth/refresh or logout|Session cookie|Rotated credentials or 204|
|GET /api/overview|Bearer token|Catalog, latest 200 runs, incidents, alerts and operations|
|POST /api/datasets|Multipart file, name, entity|Dataset ID|
|POST /api/sources?test=true|alias, table, cursor, name, entity|Sample column names. Omit test to register|
|POST /api/pipelines|dataset_id, name, threshold|Pipeline ID|
|POST /api/rules or PUT /api/rules/{id}|dataset_id, field, kind, value, severity, enabled|Rule ID|
|POST /api/jobs|pipeline_id, kind ETL or CHECK, optional rule_id|202 and persistent id|
|GET /api/jobs/{id}|Job identifier|QUEUED, RUNNING, SUCCEEDED or FAILED with steps|
|GET /api/jobs/{id}/rejected?offset=0|Offset in rows|Up to 100 raw records with ordinal and reasons|
|POST /api/jobs/{id}/retry|Original failed ETL ID|202 with same job ID|
|PATCH /api/incidents/{id}|status, note, assigneeId or escalate|Updated incident|
|POST /api/incidents/{id}/investigate|Optional question|202 with new investigation ID|
|POST /api/jobs/{id}/review|decision APPROVED or REJECTED|Recorded review|
|POST /api/reports|kind and compatible completed runId|Report snapshot ID|
|GET /api/reports/{id}/{format}|csv, json or pdf|File attachment|
|GET /api/benchmarks|Bearer token|Local evaluation artifacts|

The gateway assigns a correlation UUID and propagates it to the data service. Internal timeouts are 15 seconds. Safe reads and keyed submissions use bounded retries. Browser ETL submissions should send one unique Idempotency-Key per logical request. A repeated key returns the original ID. Distinct concurrent submissions to the same pipeline conflict. For a failed run, investigate the error and retry after restoring its input.

HTTP failures return error and correlation on the public API. Expect 401 on expired credentials, 403 on insufficient role, 404 for inaccessible scoped resources, 409 on lifecycle or uniqueness conflicts, 413 on size limits, 422 on validation and 503 when the engineering service cannot respond. Stringent validation detail is kept inside the processing boundary. See scripts/demo.py for an executable client.
