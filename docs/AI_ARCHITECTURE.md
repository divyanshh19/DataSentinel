# Investigation architecture

```mermaid
flowchart TD
 Context -->|schema| Schema --> Quality
 Context -->|duplicate| BatchHistory --> Quality
 Context -->|pipeline failure| Logs
 Context -->|dependency| Database
 Context -->|other| Quality
 Quality --> Logs --> Database --> HistoricalIncidents --> Runbooks
 Runbooks --> Analysis --> Recommendations --> Verification --> HumanReview --> DraftReport
 DraftReport -->|owner decision| ApprovedOrRejected
```

The gateway sends a scoped incident and up to eight related resolved cases. The worker in ai/graphs/investigate.py starts an MCP server, asks the applicable tools for observed evidence and saves investigation state after each LangGraph node. A restarted graph reloads SQL state and reuses collected evidence. It compiles with a recursion limit of 18, per-tool deadlines and a 175-second graph deadline.

The optional Gemini client in ai/agents/provider.py accepts an explicit GEMINI_MODEL and GEMINI_API_KEY. The application sends numeric evidence, allowlisted fields and topic words with local runbook excerpts. Raw records, user questions in full, incident resolution notes and arbitrary log payloads are excluded from provider requests. Keep the runbook folder free of confidential text. Gemini emits structured hypotheses, proposed recommendations and missing evidence. A reference check flags unmatched citations. Matching a citation does not prove entailment.

Without Gemini the workspace shows the observed diagnostics and matching runbook steps under a diagnostics-only label. Questions adjust retrieval and allowlisted provider topics. Each follow-up creates a new investigation. The approval endpoint records a decision on the pending draft. The graph stops at a draft, with approval managed outside the graph. There is no autonomous repair path. The worker has no command or general SQL tool.

Use the duplicate incident from scripts/demo.py. Check the tool list for get_pipeline_run_history and search_runbooks. Open observed evidence and compare its results with the affected run before reviewing. A separate job ID is assigned to each investigation.
