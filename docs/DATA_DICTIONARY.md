# Live MySQL schema and plans

## Engineering

```mermaid
erDiagram
  pipeline_runs ||--o{ anomaly_events : run_id
  pipeline_runs ||--o{ customers : run_id
  pipeline_runs ||--o{ data_lineage : run_id
  datasets ||--o{ data_lineage : dataset_id
  pipeline_runs ||--o{ data_quality_metrics : run_id
  data_sources ||--o{ datasets : source_id
  pipeline_runs ||--o{ event_outbox : run_id
  pipeline_runs ||--o{ investigation_reports : run_id
  pipeline_runs ||--o{ order_items : run_id
  orders ||--o{ order_items : order_id
  products ||--o{ order_items : product_id
  pipeline_runs ||--o{ orders : run_id
  customers ||--o{ orders : customer_id
  pipeline_runs ||--o{ payments : run_id
  orders ||--o{ payments : order_id
  pipeline_runs ||--o{ pipeline_checkpoints : run_id
  pipelines ||--o{ pipeline_runs : pipeline_id
  pipeline_runs ||--o{ pipeline_steps : run_id
  datasets ||--o{ pipelines : dataset_id
  pipeline_runs ||--o{ products : run_id
  pipeline_runs ||--o{ records : run_id
  pipeline_runs ||--o{ rejected_records : run_id
  staging_rows ||--o{ rejected_records : stage_id
  pipeline_runs ||--o{ schema_snapshots : run_id
  pipeline_runs ||--o{ staging_rows : run_id
  pipeline_runs ||--o{ tool_audit : run_id
  pipeline_runs ||--o{ unique_keys : run_id
  pipeline_runs ||--o{ validation_results : run_id
  datasets ||--o{ validation_rules : dataset_id
  anomaly_events {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR run_id
    VARCHAR metric
    FLOAT observed
    FLOAT expected
    JSON baseline
    FLOAT threshold
    FLOAT score
    VARCHAR method
    TEXT explanation
  }
  customers {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR business_id
    VARCHAR run_id
    VARCHAR source_row_id
    JSON data
    VARCHAR email
  }
  data_lineage {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR run_id
    VARCHAR dataset_id
    VARCHAR destination
    INTEGER matched
  }
  data_quality_metrics {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR run_id
    INTEGER total
    INTEGER failed
    FLOAT score
    JSON dimensions
  }
  data_sources {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR name
    VARCHAR kind
    JSON config
  }
  datasets {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR source_id
    VARCHAR name
    VARCHAR entity
    JSON columns
    JSON preview
  }
  event_outbox {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR run_id
    JSON payload
    TINYINT sent
  }
  investigation_reports {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR run_id
    VARCHAR incident_id
    JSON state
    VARCHAR review
  }
  order_items {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR business_id
    VARCHAR run_id
    VARCHAR source_row_id
    JSON data
    VARCHAR order_id
    VARCHAR product_id
    INTEGER quantity
  }
  orders {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR business_id
    VARCHAR run_id
    VARCHAR source_row_id
    JSON data
    VARCHAR customer_id
    DECIMAL total
    DATETIME ordered_at
  }
  payments {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR business_id
    VARCHAR run_id
    VARCHAR source_row_id
    JSON data
    VARCHAR order_id
    DECIMAL amount
  }
  pipeline_checkpoints {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR run_id
    INTEGER offset_rows
    JSON state
  }
  pipeline_runs {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR pipeline_id
    VARCHAR kind
    VARCHAR name
    VARCHAR status
    VARCHAR request_key
    VARCHAR correlation
    JSON options
    VARCHAR active_key
    DATETIME started_at
    DATETIME ended_at
    VARCHAR lease
    VARCHAR error
    JSON result
    INTEGER processed
    INTEGER attempts
  }
  pipeline_steps {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR run_id
    VARCHAR stage
    TEXT detail
  }
  pipelines {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR dataset_id
    VARCHAR name
    FLOAT threshold
    VARCHAR watermark
  }
  products {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR business_id
    VARCHAR run_id
    VARCHAR source_row_id
    JSON data
    DECIMAL price
  }
  records {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR business_id
    VARCHAR run_id
    VARCHAR source_row_id
    JSON data
    VARCHAR dataset
  }
  rejected_records {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR run_id
    VARCHAR stage_id
    VARCHAR source_row_id
    JSON reasons
  }
  schema_snapshots {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR run_id
    VARCHAR entity
    JSON structure
    JSON changes
  }
  staging_rows {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR run_id
    VARCHAR source_row_id
    JSON raw
    INTEGER ordinal
  }
  tool_audit {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR run_id
    VARCHAR tool
    VARCHAR status
    FLOAT duration
  }
  unique_keys {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR run_id
    VARCHAR field
    VARCHAR digest
  }
  validation_results {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR run_id
    VARCHAR rule
    INTEGER failures
    VARCHAR severity
  }
  validation_rules {
    VARCHAR id PK
    VARCHAR org
    DATETIME created_at
    DATETIME updated_at
    VARCHAR dataset_id
    VARCHAR kind
    VARCHAR field
    TEXT value
    VARCHAR severity
    TINYINT enabled
  }
```

## Application

```mermaid
erDiagram
  organizations ||--o{ audit_logs : org
  organizations ||--o{ generated_reports : org
  incidents ||--o{ incident_history : incidentId
  users ||--o{ incidents : assigneeId
  organizations ||--o{ incidents : org
  users ||--o{ notification_preferences : userId
  users ||--o{ notifications : userId
  organizations ||--o{ processed_events : org
  users ||--o{ sessions : userId
  roles ||--o{ user_roles : roleId
  users ||--o{ user_roles : userId
  organizations ||--o{ users : org
  audit_logs {
    VARCHAR id PK
    DATETIME createdAt
    DATETIME updatedAt
    VARCHAR org
    VARCHAR actor
    VARCHAR action
    VARCHAR correlation
  }
  generated_reports {
    VARCHAR id PK
    DATETIME createdAt
    DATETIME updatedAt
    VARCHAR org
    VARCHAR kind
    VARCHAR runId
    JSON payload
  }
  incident_history {
    VARCHAR id PK
    DATETIME createdAt
    DATETIME updatedAt
    VARCHAR incidentId
    VARCHAR actor
    VARCHAR action
    TEXT note
    VARCHAR runId
  }
  incidents {
    VARCHAR id PK
    DATETIME createdAt
    DATETIME updatedAt
    VARCHAR org
    VARCHAR title
    VARCHAR kind
    VARCHAR severity
    VARCHAR status
    VARCHAR fingerprint
    VARCHAR activeKey
    VARCHAR runId
    VARCHAR assigneeId
    DATETIME occurredAt
    DATETIME ackAt
    DATETIME resolvedAt
    TEXT resolution
    INTEGER occurrences
  }
  notification_preferences {
    VARCHAR id PK
    DATETIME createdAt
    DATETIME updatedAt
    VARCHAR userId
    TINYINT email
  }
  notifications {
    VARCHAR id PK
    DATETIME createdAt
    DATETIME updatedAt
    VARCHAR userId
    VARCHAR message
    VARCHAR eventKey
    TINYINT seen
    VARCHAR emailState
    INTEGER attempts
  }
  organizations {
    VARCHAR id PK
    DATETIME createdAt
    DATETIME updatedAt
    VARCHAR name
  }
  processed_events {
    VARCHAR id PK
    DATETIME createdAt
    DATETIME updatedAt
    VARCHAR org
    VARCHAR eventKey
  }
  roles {
    VARCHAR id PK
    DATETIME createdAt
    DATETIME updatedAt
    VARCHAR name
  }
  sessions {
    VARCHAR id PK
    DATETIME createdAt
    DATETIME updatedAt
    VARCHAR userId
    VARCHAR digest
    DATETIME expires
  }
  user_roles {
    VARCHAR id PK
    DATETIME createdAt
    DATETIME updatedAt
    VARCHAR userId
    VARCHAR roleId
  }
  users {
    VARCHAR id PK
    DATETIME createdAt
    DATETIME updatedAt
    VARCHAR email
    VARCHAR name
    VARCHAR password
    TINYINT active
    VARCHAR org
  }
```

### audit_logs

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|createdAt|DATETIME|False|
|updatedAt|DATETIME|False|
|org|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|actor|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|action|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|correlation|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|

Indexes include (org, createdAt).

### generated_reports

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|createdAt|DATETIME|False|
|updatedAt|DATETIME|False|
|org|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|kind|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|runId|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|True|
|payload|JSON|False|

Indexes include (org, createdAt).

### incident_history

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|createdAt|DATETIME|False|
|updatedAt|DATETIME|False|
|incidentId|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|actor|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|action|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|note|TEXT COLLATE "utf8mb4_unicode_ci"|False|
|runId|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|True|

Indexes include (incidentId, createdAt).

### incidents

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|createdAt|DATETIME|False|
|updatedAt|DATETIME|False|
|org|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|title|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|kind|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|severity|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|status|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|fingerprint|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|activeKey|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|True|
|runId|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|True|
|assigneeId|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|True|
|occurredAt|DATETIME|False|
|ackAt|DATETIME|True|
|resolvedAt|DATETIME|True|
|resolution|TEXT COLLATE "utf8mb4_unicode_ci"|True|
|occurrences|INTEGER|False|

Indexes include unique (activeKey), (assigneeId), (org, fingerprint), (org, status, createdAt).

### notification_preferences

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|createdAt|DATETIME|False|
|updatedAt|DATETIME|False|
|userId|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|email|TINYINT|False|

Indexes include unique (userId).

### notifications

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|createdAt|DATETIME|False|
|updatedAt|DATETIME|False|
|userId|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|message|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|eventKey|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|seen|TINYINT|False|
|emailState|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|attempts|INTEGER|False|

Indexes include unique (userId, eventKey).

### organizations

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|createdAt|DATETIME|False|
|updatedAt|DATETIME|False|
|name|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|

Indexes include .

### processed_events

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|createdAt|DATETIME|False|
|updatedAt|DATETIME|False|
|org|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|eventKey|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|

Indexes include unique (eventKey), (org).

### roles

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|createdAt|DATETIME|False|
|updatedAt|DATETIME|False|
|name|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|

Indexes include unique (name).

### sessions

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|createdAt|DATETIME|False|
|updatedAt|DATETIME|False|
|userId|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|digest|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|expires|DATETIME|False|

Indexes include unique (digest), (userId).

### user_roles

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|createdAt|DATETIME|False|
|updatedAt|DATETIME|False|
|userId|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|roleId|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|

Indexes include (roleId), unique (userId).

### users

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|createdAt|DATETIME|False|
|updatedAt|DATETIME|False|
|email|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|name|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|password|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|
|active|TINYINT|False|
|org|VARCHAR(191) COLLATE "utf8mb4_unicode_ci"|False|

Indexes include unique (email), (org).

### anomaly_events

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|run_id|VARCHAR(36)|False|
|metric|VARCHAR(160)|False|
|observed|FLOAT|False|
|expected|FLOAT|False|
|baseline|JSON|False|
|threshold|FLOAT|False|
|score|FLOAT|False|
|method|VARCHAR(160)|False|
|explanation|TEXT|False|

Indexes include (org), (run_id).

### customers

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|business_id|VARCHAR(160)|False|
|run_id|VARCHAR(36)|False|
|source_row_id|VARCHAR(160)|False|
|data|JSON|False|
|email|VARCHAR(160)|False|

Indexes include (org), (run_id), unique (org, business_id).

### data_lineage

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|run_id|VARCHAR(36)|False|
|dataset_id|VARCHAR(36)|False|
|destination|VARCHAR(160)|False|
|matched|INTEGER|False|

Indexes include (dataset_id), (org), (run_id).

### data_quality_metrics

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|run_id|VARCHAR(36)|False|
|total|INTEGER|False|
|failed|INTEGER|False|
|score|FLOAT|True|
|dimensions|JSON|False|

Indexes include (org), (run_id), unique (run_id).

### data_sources

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|name|VARCHAR(160)|False|
|kind|VARCHAR(160)|False|
|config|JSON|False|

Indexes include (org).

### datasets

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|source_id|VARCHAR(36)|False|
|name|VARCHAR(160)|False|
|entity|VARCHAR(160)|False|
|columns|JSON|False|
|preview|JSON|False|

Indexes include (org), (source_id).

### event_outbox

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|run_id|VARCHAR(36)|False|
|payload|JSON|False|
|sent|TINYINT|False|

Indexes include (org), (run_id), (sent).

### investigation_reports

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|run_id|VARCHAR(36)|False|
|incident_id|VARCHAR(160)|False|
|state|JSON|False|
|review|VARCHAR(160)|False|

Indexes include (org), (run_id), unique (run_id).

### order_items

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|business_id|VARCHAR(160)|False|
|run_id|VARCHAR(36)|False|
|source_row_id|VARCHAR(160)|False|
|data|JSON|False|
|order_id|VARCHAR(36)|False|
|product_id|VARCHAR(36)|False|
|quantity|INTEGER|False|

Indexes include (order_id), (org), (product_id), (run_id), unique (org, business_id).

### orders

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|business_id|VARCHAR(160)|False|
|run_id|VARCHAR(36)|False|
|source_row_id|VARCHAR(160)|False|
|data|JSON|False|
|customer_id|VARCHAR(36)|False|
|total|DECIMAL(16, 2)|False|
|ordered_at|DATETIME|False|

Indexes include (customer_id), (org), (run_id), unique (org, business_id).

### payments

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|business_id|VARCHAR(160)|False|
|run_id|VARCHAR(36)|False|
|source_row_id|VARCHAR(160)|False|
|data|JSON|False|
|order_id|VARCHAR(36)|False|
|amount|DECIMAL(16, 2)|False|

Indexes include (order_id), (org), (run_id), unique (org, business_id).

### pipeline_checkpoints

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|run_id|VARCHAR(36)|False|
|offset_rows|INTEGER|False|
|state|JSON|False|

Indexes include (org), (run_id), unique (run_id).

### pipeline_runs

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|pipeline_id|VARCHAR(36)|True|
|kind|VARCHAR(160)|False|
|name|VARCHAR(160)|False|
|status|VARCHAR(160)|False|
|request_key|VARCHAR(160)|False|
|correlation|VARCHAR(160)|False|
|options|JSON|False|
|active_key|VARCHAR(140)|True|
|started_at|DATETIME|True|
|ended_at|DATETIME|True|
|lease|VARCHAR(36)|True|
|error|VARCHAR(240)|True|
|result|JSON|True|
|processed|INTEGER|False|
|attempts|INTEGER|False|

Indexes include unique (active_key), (org), (pipeline_id), unique (org, request_key), (status, updated_at).

### pipeline_steps

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|run_id|VARCHAR(36)|False|
|stage|VARCHAR(160)|False|
|detail|TEXT|False|

Indexes include (org), (run_id).

### pipelines

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|dataset_id|VARCHAR(36)|False|
|name|VARCHAR(160)|False|
|threshold|FLOAT|False|
|watermark|VARCHAR(160)|True|

Indexes include (dataset_id), (org).

### products

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|business_id|VARCHAR(160)|False|
|run_id|VARCHAR(36)|False|
|source_row_id|VARCHAR(160)|False|
|data|JSON|False|
|price|DECIMAL(16, 2)|False|

Indexes include (org), (run_id), unique (org, business_id).

### records

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|business_id|VARCHAR(160)|False|
|run_id|VARCHAR(36)|False|
|source_row_id|VARCHAR(160)|False|
|data|JSON|False|
|dataset|VARCHAR(160)|False|

Indexes include (org), (run_id), unique (org, business_id).

### rejected_records

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|run_id|VARCHAR(36)|False|
|stage_id|VARCHAR(36)|False|
|source_row_id|VARCHAR(160)|False|
|reasons|JSON|False|

Indexes include (org), (run_id), (stage_id), unique (stage_id).

### schema_snapshots

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|run_id|VARCHAR(36)|False|
|entity|VARCHAR(160)|False|
|structure|JSON|False|
|changes|JSON|False|

Indexes include (org), (run_id).

### staging_rows

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|run_id|VARCHAR(36)|False|
|source_row_id|VARCHAR(160)|False|
|raw|JSON|False|
|ordinal|INTEGER|False|

Indexes include (org), (run_id), unique (run_id, ordinal).

### tool_audit

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|run_id|VARCHAR(36)|False|
|tool|VARCHAR(160)|False|
|status|VARCHAR(160)|False|
|duration|FLOAT|False|

Indexes include (org), (run_id).

### unique_keys

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|run_id|VARCHAR(36)|False|
|field|VARCHAR(160)|False|
|digest|VARCHAR(64)|False|

Indexes include (org), (run_id), unique (run_id, field, digest).

### validation_results

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|run_id|VARCHAR(36)|False|
|rule|VARCHAR(160)|False|
|failures|INTEGER|False|
|severity|VARCHAR(160)|False|

Indexes include (org), (run_id).

### validation_rules

|Field|Type|Nullable|
|---|---|---|
|id|VARCHAR(36)|False|
|org|VARCHAR(64)|False|
|created_at|DATETIME|False|
|updated_at|DATETIME|False|
|dataset_id|VARCHAR(36)|False|
|kind|VARCHAR(160)|False|
|field|VARCHAR(160)|False|
|value|TEXT|False|
|severity|VARCHAR(160)|False|
|enabled|TINYINT|False|

Indexes include (dataset_id), (org).

Measured local plan

```sql
EXPLAIN SELECT id FROM pipeline_runs WHERE status='QUEUED' ORDER BY updated_at LIMIT 100;
```

```json
[
  {
    "id": 1,
    "select_type": "SIMPLE",
    "table": "pipeline_runs",
    "partitions": null,
    "type": "ref",
    "possible_keys": "run_status_time",
    "key": "run_status_time",
    "key_len": "642",
    "ref": "const",
    "rows": 1,
    "filtered": 100.0,
    "Extra": "Using index"
  }
]
```

Measured local plan

```sql
EXPLAIN SELECT org,AVG(score) FROM data_quality_metrics GROUP BY org;
```

```json
[
  {
    "id": 1,
    "select_type": "SIMPLE",
    "table": "data_quality_metrics",
    "partitions": null,
    "type": "index",
    "possible_keys": "ix_data_quality_metrics_org",
    "key": "ix_data_quality_metrics_org",
    "key_len": "258",
    "ref": null,
    "rows": 63,
    "filtered": 100.0,
    "Extra": null
  }
]
```
