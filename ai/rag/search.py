from pathlib import Path
from hashlib import sha256
import os

ROOT = Path(__file__).resolve().parents[2]


def chunks(history=()):
    for path in sorted((ROOT / "runbooks").glob("*.md")):
        raw = path.read_text(encoding="utf8")
        title = raw.splitlines()[0][2:]
        version = sha256(raw.encode()).hexdigest()[:10]
        for i, section in enumerate(raw.split("## Diagnostics")):
            yield dict(
                title=title,
                text=title + " " + section[:1800],
                citation=f"{path.stem}@{version}#{i}",
                source=path.stem,
                version=version,
                action=raw.split("## Resolution")[1].split("##")[0].strip(),
            )
    for issue in history:
        text = issue["kind"] + " " + str(issue.get("resolution", ""))[:500]
        version = sha256(text.encode()).hexdigest()[:10]
        yield dict(
            title="Resolved " + issue["kind"],
            text=text,
            citation=issue["id"] + "@" + version,
            source=issue["id"],
            version=version,
            action="",
        )


def search(query, org, history=(), k=3, source=None):
    docs = list(chunks(history))
    if source:
        docs = [d for d in docs if d["source"] == source]
    if not docs:
        return []
    texts = [d["text"] for d in docs]
    if os.getenv("VECTOR_SEARCH") == "1":
        import chromadb
        from sentence_transformers import SentenceTransformer

        encoder = SentenceTransformer(
            os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
        )
        host = os.getenv("CHROMA_HOST")
        client = (
            chromadb.HttpClient(host=host)
            if host
            else chromadb.PersistentClient(path=str(ROOT / ".local" / "chroma"))
        )
        collection = client.get_or_create_collection(
            "sentinel_" + sha256(org.encode()).hexdigest()[:20]
        )
        ids = [d["citation"] for d in docs]
        indexed = set(collection.get(ids=ids, include=[])["ids"])
        pending = (
            [i for i, x in enumerate(ids) if x not in indexed]
            if os.getenv("REINDEX") != "1"
            else list(range(len(ids)))
        )
        if pending:
            collection.upsert(
                ids=[ids[i] for i in pending],
                documents=[texts[i] for i in pending],
                embeddings=encoder.encode([texts[i] for i in pending]).tolist(),
                metadatas=[
                    {k: docs[i][k] for k in ("source", "version")} for i in pending
                ],
            )
        hits = collection.query(
            query_embeddings=encoder.encode([query]).tolist(),
            n_results=len(ids),
            where={"source": source} if source else None,
        )["ids"][0]
        order = [ids.index(hit) for hit in hits if hit in ids]
        method = "Chroma / MiniLM"
    else:
        import re
        import math
        from collections import Counter

        def tokens(text):
            return re.findall("[a-z0-9]+", text.lower())

        counts = [Counter(tokens(text)) for text in texts]
        df = Counter(word for row in counts for word in row)
        avg = sum(sum(row.values()) for row in counts) / len(counts)

        def rank(i):
            row = counts[i]
            norm = 0.25 + 0.75 * sum(row.values()) / avg
            return sum(
                math.log(1 + (len(counts) - df[t] + 0.5) / (df[t] + 0.5))
                * row[t]
                * 2.2
                / (row[t] + 1.2 * norm)
                for t in tokens(query)
            )

        order = sorted(range(len(counts)), key=rank, reverse=True)
        method = "BM25"
    selected = {}
    for i in order:
        d = docs[i]
        selected.setdefault(d["source"], dict(d, method=method))
    return list(selected.values())[:k]
