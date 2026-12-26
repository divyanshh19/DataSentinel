# Implementation and verification plan

Work in dependency order. Keep the browser path usable with the core profile alone. Every slice leaves commands, the last observed result and any pending checks in PROJECT_PROGRESS.md. Review the corresponding design document and exercise the failure path before promoting a slice to VERIFIED.

|Phase|Delivery|Exit check|
|---|---|---|
|1|Workspaces, configuration, containers, local runner|Resolve locks, parse Compose and boot dependencies|
|2|Independent migrations, grants, fixtures and manifests|Migrate blank stores, verify deterministic labels and persistence|
|3|Gateway, sessions, scoped roles|Exercise expiry, logout, forbidden cross-tenant reads|
|4|Streaming ingestion, row checks, quarantine and merge|Compare clean, dirty, empty and repeated batches|
|5|Durable jobs, Redis dispatch, event replay|Test duplicate keys, retries and restart recovery|
|6|Profile, drift, reconciliation and history|Change a column and check prior-only baselines|
|7|Incident transitions, Socket.IO and alerts|Replay an event and verify one incident and its timeline|
|8|Responsive React console|Build and exercise login through download in a browser|
|9|Bash tooling and Airflow|Syntax checks, DAG loading and scheduled run|
|10|Metrics and monitoring|Scrape real services and verify dashboard queries|
|11|Runbooks, vector indexing, optional Gemini|Retrieve held-out documents and exercise provider outage|
|12|Read-only MCP, graph and review|Call tools across a transport and inspect persisted evidence|
|13|Integration, failure and recovery suites|Capture failures, recovery and measured coverage|
|14|Independent evaluations and timings|Store actual trials and discrepancies separately from reference data|
|15|CI, reproducible demo, deployment and interviews|Repeat clean setup, verify docs and record residual gaps|
