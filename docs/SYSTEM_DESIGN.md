# System design

```mermaid
sequenceDiagram
  Browser->>Gateway: Authorize and submit Idempotency-Key
  Gateway->>FastAPI: Scope by org and attach correlation ID
  FastAPI->>MySQL: Save QUEUED job with unique active key
  FastAPI-->>Gateway: 202 and id
  Gateway-->>Browser: 202 and id
  FastAPI->>Worker: Dispatch
  Worker->>MySQL: Claim lease and commit checkpoints
  Worker->>MySQL: Commit result and outbox
  Gateway->>FastAPI: Read unacknowledged events
  Gateway->>MySQL: Transactional receipt, incident and alerts
  Gateway->>FastAPI: Acknowledge receipt
  Gateway-->>Browser: Socket invalidation
  Browser->>Gateway: Read current run
```

```mermaid
sequenceDiagram
  Browser->>Express: Credentials
  Express->>MySQL: Get password hash and role
  Express->>Express: BCrypt comparison
  Express->>MySQL: Store digest of random refresh secret
  Express-->>Browser: 15 minute JWT and HTTP-only cookie
  Browser->>Express: Bearer token
  Express->>MySQL: Verify session, user and organization
  Browser->>Express: Refresh before next protected read
  Express->>MySQL: Consume old digest and issue new session
```

Registration creates a separate organization. Admins can add users to the current one. Viewers see dashboards, incident summaries and permitted reports. Engineers run checks, edit rules, investigate and review. Admins alone connect inputs and create pipelines. Session checks happen on the server. The in-memory token is restored after reload with an HTTP-only SameSite cookie. HTTPS enables its Secure attribute.

```mermaid
stateDiagram-v2
 [*] --> OPEN
 OPEN --> ACKNOWLEDGED
 OPEN --> INVESTIGATING
 OPEN --> RESOLVED
 ACKNOWLEDGED --> INVESTIGATING
 ACKNOWLEDGED --> RESOLVED
 INVESTIGATING --> RESOLVED
 RESOLVED --> CLOSED
 RESOLVED --> OPEN
 CLOSED --> OPEN
```

Resolution requires notes. Repeats increment an active organization's pipeline and category fingerprint. The event ID prevents duplicate delivery effects. Detection time is measured from outbox creation to the gateway insert, acknowledgement and resolution from incident creation. Recurrence is the fraction of incidents with repeated observations. Recovery rate currently counts successful runs among runs with more than one attempt. A corrected new run is independent.

The overview returns up to 200 recent jobs plus org-scoped catalogs and incidents. Counts are derived in this window. At larger scale replace whole-result reads with indexed summaries, cursor pagination, partitioned staging and object storage. Backpressure, lease renewal during long network reads and bounded storage retention need dedicated operational testing.
