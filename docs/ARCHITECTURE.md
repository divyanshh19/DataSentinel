# DataSentinel architecture

The browser talks to one public origin. The gateway owns identity, decisions about who may see each dataset, and the incident timeline. The processing service owns source bytes, rules, execution, evidence and warehouse rows. The only shared identifiers across stores are opaque IDs. Neither service joins the other database.

```mermaid
flowchart LR
  UI[React] -->|HTTP and Socket.IO| Gateway[Express]
  Gateway --> App[(MySQL application)]
  Gateway <-->|authenticated REST and event polling| API[FastAPI]
  API --> Data[(MySQL engineering)]
  API --> Redis --> W[Celery]
  W --> Data
  Airflow --> API
  W --> Graph[LangGraph]
  Graph --> MCP --> Data
  MCP --> Chroma
  Graph --> Gemini
  Prometheus --> Gateway
  Prometheus --> API
  Grafana --> Prometheus
```

Start with a single host and shared upload volume. A SQL job exists before dispatch. A worker claims work and commits checkpoints with rows. A transactional outbox bridges databases. The gateway acknowledges after durable processing. Sockets tell the browser to refetch. A reconnect or page reload reads the same persisted history. Optional AI failures must leave validation independent.
