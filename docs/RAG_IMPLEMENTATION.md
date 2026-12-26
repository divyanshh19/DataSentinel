# Retrieval

```mermaid
flowchart LR
 Markdown --> Split --> Version
 ResolvedIncidents --> Version
 Version --> BM25
 Version --> MiniLM --> Chroma
 Query --> BM25
 Query --> MiniLM
 BM25 --> Results
 Chroma --> Results
 Results --> Citations --> Reviewer
```

Each of the 15 Markdown runbooks is split at the diagnostics heading. A short content digest and section ordinal form a citation. Resolved cases use the scoped incident ID and content version. Retrieval returns distinct sources with the highest matching chunk. BM25 runs without a model. The optional vector path uses a Sentence Transformer, tenant-specific Chroma collection and current-version filtering. REINDEX=1 recomputes embeddings. Old version IDs may remain in storage and should be pruned under a retention policy.

For native vector mode install python-backend/optional.lock into an isolated Python 3.11 environment with sufficient disk. Set VECTOR_SEARCH=1. Leave CHROMA_HOST unset for local storage or supply the Chroma hostname on the private network. Provide an existing model through EMBEDDING_MODEL or provision the MiniLM weights before offline use. On Compose set VECTOR_SEARCH=1 and rebuild with the ai or full profile. The default core image omits large tensor libraries.

A cached MiniLM model and a local persistent Chroma collection were tested independently of the default worker. The integrated interview journey used BM25. Inspect the method field on each document. Results can be irrelevant, particularly with short queries or few runbooks. Check the cited source text against the actual evidence.

Run the offline evaluation with `make ai`. Its cases are template-derived and share terminology with the source material. Use separately written cases and independent reviewers before drawing conclusions about retrieval on production incidents.
