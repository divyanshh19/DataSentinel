# MCP integration

```mermaid
sequenceDiagram
  participant Worker
  participant Client as MCP ClientSession
  participant Server as FastMCP child
  participant Store as MySQL
  Worker->>Server: Start private stdio process scoped to a job
  Client->>Server: Initialize
  Client->>Server: tools/call with per-process capability
  Server->>Store: Authorize active org and job
  Server->>Store: Read scoped diagnostic and write audit
  Server-->>Client: Structured tool and value
  Client-->>Worker: Update evidence
```

The official Python SDK uses stdio_client and ClientSession. The MCP server module is ai.mcp.server. It is created for a single authorized investigation using a random capability and inherited organization and job IDs. No public TCP listener is required. The only tool parameter is a string capability checked against the process secret. The server reads incident and run identity from storage. It checks active state and limits serialized output to 24,000 characters. Restrict the OS account and child environment in production.

|Tool|Scope|
|---|---|
|get_pipeline_status|Status, error class, attempts and processed count|
|get_pipeline_run_history|Six recent runs on the same pipeline|
|get_failed_validations|Rule failure counts|
|get_quality_score|Record score|
|get_recent_sanitized_logs|System-generated step messages|
|get_database_health|Read connectivity probe|
|get_schema_changes|Snapshot differences|
|get_dataset_profile|Types, missing and unique counts|
|get_anomaly_details|Historical comparisons|
|get_incident_details|Scoped incident metadata|
|get_historical_incidents|Related resolved identifiers and categories|
|search_runbooks|Up to three versioned documents|

Trigger POST /api/incidents/{id}/investigate and poll GET /api/jobs/{id}. Inspect tool_audit. The server records tool names, duration and status. Correlate those rows by investigation run ID. An error is reported as missing evidence when an individual tool is unavailable.
