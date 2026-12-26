"""Reference data stays here. Never pass the answer key into an agent."""

from pathlib import Path
import argparse
import json
import sys
import time
import os
import statistics

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from ai.rag.search import search
from ai.agents.provider import generate


def evaluate(live=False):
    cases = json.loads(
        (root / "evaluation/ground_truth/incidents.json").read_text(encoding="utf8")
    )
    trials = []
    for case in cases:
        prompt = " ".join([case["description"], *case["logs"], *case["validation"]])
        start = time.perf_counter()
        hits = search(prompt, "offline-eval")
        latency = time.perf_counter() - start
        ids = [d["source"] for d in hits]
        expected = set(case["documents"])
        matched = len(set(ids) & expected)
        trial = dict(
            case=case["id"],
            retrieved=ids,
            hit=int(matched > 0),
            precision=matched / 3,
            recall=matched / len(expected),
            rr=next((1 / (i + 1) for i, key in enumerate(ids) if key in expected), 0),
            seconds=latency,
        )
        if live:
            for mode in ["LLM", "LLM+RAG"]:
                start = time.perf_counter()
                result, usage = generate(
                    {"get_incident_details": {"kind": prompt}},
                    hits if mode.endswith("RAG") else [],
                    "",
                )
                trial[mode] = {
                    "report": result,
                    "seconds": time.perf_counter() - start,
                    "usage": usage,
                    "citation_matches": [
                        any("[" + d["citation"] + "]" in r for d in hits)
                        for r in result["recommendations"]
                    ],
                }
        trials.append(trial)
    out = dict(
        cases=len(cases),
        method=hits[0]["method"],
        review="Automated retrieval only. Template-derived labels, no independent review.",
        metrics={
            name: statistics.mean(t[key] for t in trials)
            for key, name in zip(
                ["hit", "precision", "recall", "rr", "seconds"],
                ["Hit@3", "Precision@3", "Recall@3", "MRR", "mean_seconds"],
            )
        },
        trials=trials,
    )
    (root / "evaluation/reports/ai.json").write_text(json.dumps(out, indent=2))
    print(out["metrics"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    args = p.parse_args()
    if args.live and not os.getenv("GEMINI_MODEL"):
        raise SystemExit("Set an approved Gemini model and API key")
    evaluate(args.live)
