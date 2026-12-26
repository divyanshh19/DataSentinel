# Interview preparation

## Thirty-second introduction

DataSentinel is a data quality and incident investigation platform. I can load a clean order batch, inject known errors, show exactly which records failed, and replay the delivery without adding duplicate orders. The application uses two service-owned MySQL schemas. A local investigation graph collects evidence through real MCP calls, retrieves troubleshooting instructions and records a human review.

## Two-minute walkthrough

Start with the cost of billing against unreliable order data. Duplicate payment identifiers risk counting a purchase twice. Missing customers make reconciliation difficult. The first design decision is to preserve every source occurrence in staging so an operator can explain each rejection.

The React console submits an authenticated request through Express. A successful submission returns a durable job ID. FastAPI or a Celery worker reads in chunks, checks the contract and commits a checkpoint with warehouse and quarantine writes. If the process stops, retry resumes from a committed prefix. Existing business keys remain unique. Users can refresh the page while the run is busy.

A transactional outbox crosses the service boundary. The gateway records an event receipt and either opens an incident or adds a repeat occurrence. WebSocket messages refresh the browser. An engineer can inspect the rejection reasons and ask LangGraph to investigate. The graph calls a private MCP process, collects scoped facts and retrieves versioned runbook sections. The optional provider can produce structured hypotheses. The demo runs without an external key and shows what was actually observed.

Finish with measurements. The 1,000-order corrupted fixture yielded 65 rejected records. The independent 100,000-order evaluation checks every labelled event. Explain why a sampled profile, a synthetic benchmark and a local development deployment each have different limitations.

## Architecture and decision points

Read [the system design](SYSTEM_DESIGN.md) and [the database dictionary](DATA_DICTIONARY.md) before the interview. The gateway handles session lifecycle and tenant authorization. Prisma owns domain state, while SQLAlchemy controls data-engineering transactions. PostgreSQL would be another suitable transactional store. Kafka could replace polling at high event volumes with extra operational cost. A single Python application would be simpler for a smaller team. A custom scheduler would need to implement dependency tracking, retries and history already available in Airflow.

Use [these actual execution plans](DATA_DICTIONARY.md), [Linux exercises](LINUX_COMMANDS.md) and [the incident recovery checks](../evaluation/reports/reliability.json) for a technical follow-up. The local CSV-to-SQLite microbenchmark measured a median of about 248,629 rows per second at one million rows over three trials. Review [the full measurements](../evaluation/reports/performance.json) before discussing those results. They exclude network and full validation. [Progress](../PROJECT_PROGRESS.md) records untested features.

## Purpose and design

**1. What does DataSentinel monitor?**

It measures pipeline execution, invalid rows and operational incidents. It keeps their evidence linked by a run ID.

**2. Why separate the backends?**

Node handles browser identity and organization policy. Python executes data workloads and the investigation graph.

**3. Could a single server work?**

Yes. A FastAPI monolith would simplify deployment at the cost of combining API and worker release cycles.

**4. Why use MySQL?**

A transaction can make warehouse writes, quarantine and a checkpoint visible together. Unique constraints provide concurrent write protection.

**5. Why two schemas?**

Grant and migration boundaries keep Prisma from evolving the engineering tables or Alembic from altering identity tables.

**6. Why use Redis?**

It carries Celery jobs in the container topology. SQL retains the authoritative execution history.

**7. How does local mode work?**

A bounded thread pool runs the same task body on the native service. It shares failure state with the API process.

**8. Why is HTTP 202 suitable?**

The API has accepted durable work but processing may still fail. The caller uses the returned ID to follow it.

**9. What is a correlation ID?**

The gateway creates an identifier passed to the processing request, job and event so an operator can trace one operation.

**10. How do the client and server recover a lost update?**

A socket invalidates cached queries. Polling and page reload independently fetch committed status.

## Identity and operations

**11. How does password verification work?**

BCrypt hashes each password with its own salt. Login compares the supplied password to the stored hash.

**12. Where are tokens stored?**

The short-lived access token is in browser memory. An HTTP-only cookie holds the opaque refresh secret and the database stores its digest.

**13. What makes logout immediate for HTTP?**

Verification loads the session referenced by the JWT. Logout removes that session.

**14. What does refresh rotation prevent?**

An already consumed refresh secret cannot create another session. Concurrent requests compete for one delete.

**15. Why validate the organization server-side?**

A browser can submit another identifier. The authenticated member record determines the organization for every scoped request.

**16. What can a viewer do?**

View permitted summaries and reports. The gateway rejects pipeline submission and access to raw rejected rows.

**17. Who creates a data source?**

An administrator. MySQL credentials are configured by the operator through an allowlisted alias.

**18. How is an arbitrary SQL query avoided?**

The source projection is fixed. Identifiers must pass a strict character check and the cursor is a bound value.

**19. How are uploads constrained?**

The gateway caps bytes and requires a CSV extension. Python checks encoding, binary content, header names and row structure.

**20. Why avoid logging request bodies?**

Files, login credentials and comments may contain sensitive information. Correlation IDs and error classes suffice for most triage.

## Warehouse mechanics

**21. What identifies a run?**

A generated UUID. A separate unique organization and request key maps duplicate submissions to that run.

**22. What identifies a business entity?**

The pair of organization and upstream business ID within a specific warehouse table.

**23. Why store an ordinal?**

Two source rows can have the same upstream ID. Ordinals keep both raw occurrences independently traceable.

**24. Which duplicate wins?**

The first occurrence in input order is canonical for uniqueness. It can still fail other checks.

**25. How do duplicates span chunks?**

The worker records a digest per checked field and run inside the chunk transaction. Subsequent chunks query previously seen keys.

**26. Why preserve staging data?**

A normalized value loses details such as original whitespace. The raw snapshot supports diagnosis and reconciliation.

**27. When is a checkpoint safe?**

When the transaction recording its offset also commits all stage, destination and error rows for the chunk.

**28. How is an interrupted run resumed?**

Read the last committed offset, skip that immutable prefix and process the remaining records with the saved rule snapshot.

**29. What if the source changes mid-retry?**

Offset-based replay may skip or repeat rows. Use immutable snapshots or a source change stream with stable ordering.

**30. What is an incremental watermark?**

The greatest successfully consumed cursor. The next SQL read uses a strict greater-than comparison.

**31. Can timestamps alone be cursors?**

Only when unique and monotonic. Otherwise equal timestamps need a secondary ordering key or change capture.

**32. How does a run avoid double loading?**

Existing warehouse keys are excluded from inserts and the database enforces uniqueness. A retry can still reconcile a matched key.

**33. What does reconciliation prove?**

The current check confirms the expected accepted keys are present. Attribute equality requires a field-level comparison or reference rule.

**34. What happens if a submitted job is already active?**

The unique active key blocks another run on that pipeline. The same request key returns the original job.

**35. Which indexes matter most?**

Organization plus request key, run plus ordinal and status plus update time support frequent lookups and recovery scans.

## Validation and analysis

**36. How is the quality score calculated?**

Divide the number of fully passing records by the evaluated count and multiply by 100.

**37. What happens when no rows arrive?**

The score is null. The initial empty batch can raise a volume incident.

**38. Why can rule failures exceed rejected rows?**

One source occurrence can violate several independent checks. Quarantine has one row with all reasons.

**39. How is missing information handled?**

A required blank causes a completeness failure. The engine preserves the source instead of assigning a guessed replacement.

**40. How do reference and foreign-key checks differ?**

A foreign-key check requires a parent. A reference check compares a field to a trusted value on that parent.

**41. How are price and amount errors separated?**

Price validity checks sign. Total consistency independently compares quantity times price magnitude against the invoice total.

**42. How are money fields evaluated?**

Decimal parsing rejects non-finite inputs and excess scale. Warehouse money columns use fixed decimal types.

**43. What does a schema snapshot describe?**

Observed columns, inferred type and whether a null appeared in the bounded sample.

**44. Can you prove a column was renamed?**

An added and removed pair is a candidate. A human or producer contract must resolve the semantic meaning.

**45. Why sample profiles?**

Sampling bounds memory and median computation. A prefix can be biased and miss a rare outlier.

**46. How is a numeric outlier defined?**

An observation below Q1 minus 1.5 IQR or above Q3 plus 1.5 IQR is flagged for the profile.

**47. Why exclude the current observation from its baseline?**

Including a spike changes the reference distribution and can hide the very deviation being measured.

**48. What happens with no variance?**

The detector compares absolute deviation and the configured percentage rule. It avoids division by zero.

**49. What happens with limited history?**

Fewer than five prior runs produce no statistical signal. Explicit count and freshness thresholds can still apply.

**50. When would Isolation Forest help?**

A nonlinear boundary across multiple related metrics can add signal. Compare it against simple baselines on separate labelled examples.

## Reliability

**51. What is the transactional outbox?**

The transaction writes an event beside its business state. A later poll can deliver that event even after a service restart.

**52. How is a duplicate completion handled?**

An event receipt has a unique event key. A repeated delivery finds the receipt and produces no second notification.

**53. How is recurrence different from redelivery?**

Recurrence is a genuinely new event for the same active fingerprint. It increments occurrences and appends history.

**54. What makes a notification durable?**

It is stored per member inside the incident transaction. Socket delivery is an additional signal.

**55. How are slow notifications handled?**

The dispatcher retries pending deliveries up to four times. Delivery state remains available for investigation.

**56. What if sending succeeds but the state update fails?**

A retry may deliver again. Use downstream idempotency where available and monitor uncertain sends.

**57. How is an incident resolved?**

A permitted user provides a resolution note. The gateway records the time, clears the active fingerprint and appends history.

**58. What does mean detection time measure here?**

Time from outbox event creation to incident creation. A source outage preceding validation is outside that interval.

**59. What is a lease token for?**

A reclaimed run gets a different token. A former worker must verify ownership before committing new rows.

**60. Why use Airflow and Celery together?**

Airflow schedules dependency-aware workflows. Celery runs accepted long tasks, so task execution can scale independently.

## Investigation

**61. What does LangGraph add?**

Typed state, conditional edges and an explicit sequence of evidence gathering, interpretation and review.

**62. What is MCP in this project?**

An SDK client talks over stdio to an SDK server in a separate process and invokes restricted named diagnostics.

**63. How does a tool know its incident?**

Its parent gives it a job-bound capability. The server loads the organization-scoped job and uses its stored incident reference.

**64. Why avoid general SQL tools?**

Named queries can enforce tenancy, return only necessary fields and cap output before it enters the graph.

**65. How does retrieval work offline?**

BM25 ranks versioned Markdown chunks and relevant resolved cases. Top results are deduplicated by source.

**66. What changes in vector mode?**

Sentence Transformers embeds text and a tenant-scoped Chroma collection supports similarity queries.

**67. How do you avoid repeated vector inserts?**

Stable content-version and section IDs allow upserts and skip previously indexed chunks.

**68. What happens without Gemini?**

Diagnostics, runbook citations and human review remain available. The report explicitly describes the provider state.

**69. How do recommendations acquire citations?**

The provider is asked to reference observed tool IDs or returned documents. Verification checks reference membership.

**70. Does a valid citation prove a claim?**

No. A person must check the actual source passage and whether it justifies the recommendation.

**71. How is evidence separated from hypotheses?**

Tool results occupy the evidence map. The structured response has distinct hypotheses, missing information and proposed actions.

**72. Why keep model review manual?**

An explanation can be incorrect, especially when a novel incident has weak evidence. Humans decide what to do.

## Measurement and trade-offs

**73. What does precision measure?**

The fraction of flagged rows that truly contain an injected error.

**74. What does recall measure?**

The fraction of erroneous rows the validator found.

**75. Why measure event accuracy separately?**

A correct row rejection can hide a missed second error on that row. The overlap run exposed exactly that problem.

**76. Why are clean-set precision and recall null?**

There are no predicted or labelled positives, so their denominators are zero.

**77. What does Hit@3 mean?**

At least one reference document appears among the first three distinct retrieved sources.

**78. Why is the retrieval benchmark optimistic?**

Its template cases reuse runbook vocabulary. Independently authored and reviewed incident cases would give stronger evidence.

**79. How would you improve the benchmark?**

Separate warm and cold starts, repeat identical workloads, report medians and variability and include actual database and network costs.

**80. How would you scale the system?**

Move uploads to object storage, stream large report exports, partition staging, retain summary tables and scale workers with queue age.

**81. How would you handle worker overload?**

Bound API submissions per tenant, limit worker concurrency and monitor queue age and memory before adding replicas.

**82. Which mistake would you avoid in a demo?**

Presenting a local microbenchmark as full-system throughput or a cited runbook as model-generated reasoning.
