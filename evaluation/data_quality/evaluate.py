"""Score frozen predictions after validation. Labels never enter the validator."""

import csv
import json
import sys
import tempfile
import os
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "python-backend")]
from datasets.generators.generate import generate
from app.validation.engine import validate, normalize
from app.anomaly_detection.stats import detect


def score(tp, fp, fn, n):
    tn = n - tp - fp - fn
    return dict(
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        matrix=[[tn, fp], [fn, tp]],
        precision=tp / (tp + fp) if tp + fp else None,
        recall=tp / (tp + fn) if tp + fn else None,
        f1=2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None,
        accuracy=(tp + tn) / n if n else None,
    )


def predict(folder):
    refs = {}
    for entity, field in [("customers", "customer_id"), ("products", "product_id")]:
        with (folder / (entity + ".csv")).open() as f:
            refs[entity] = {r[field] for r in csv.DictReader(f)}
    seen = set()
    events = set()
    with (folder / "orders.csv").open() as f:
        for raw in csv.DictReader(f):
            r = normalize(raw)
            key = r["order_id"]
            failed = validate(
                r,
                "orders",
                {"order_id"} if key in seen else set(),
                refs,
                [],
                datetime(2026, 2, 1),
            )
            seen.add(key)
            events.update(
                (r["source_row_id"], code)
                for group in failed.values()
                for code in group
            )
    return events


def evaluate(mode, n=100000):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        truth = generate(folder, n=n, mode=mode, manifest=folder / "truth.json")
        observed = predict(folder)
        labels = json.loads(truth.read_text())["labels"]
    expected = {(k, e) for k, v in labels.items() for e in v}
    rules = {
        "duplicate_order_id",
        "missing_customer_id",
        "negative_price",
        "invalid_timestamp",
        "incorrect_total",
        "unknown_product_id",
    } | {v for _, v in observed}

    def compare(a, b, num):
        return score(len(a & b), len(b - a), len(a - b), num)

    return dict(
        records=n,
        record=compare(set(labels), {i for i, _ in observed}, n),
        event=compare(expected, observed, n * len(rules)),
        rules={
            rule: compare(
                {i for i, k in expected if k == rule},
                {i for i, k in observed if k == rule},
                n,
            )
            for rule in sorted(rules)
        },
        false_positive=sorted(observed - expected),
        false_negative=sorted(expected - observed),
    )


def anomaly_eval():
    import numpy as np

    rng = np.random.default_rng(42)
    train = rng.normal(100, 5, 30)
    test = list(rng.normal(100, 5, 20)) + [45, 53, 56, 150, 160]
    results = {}
    for method in ["zscore", "iqr", "percent", "hybrid", "forest"]:
        predictions = [detect("volume", float(x), train, method) != None for x in test]
        results[method] = score(
            sum(predictions[20:]), sum(predictions[:20]), 5 - sum(predictions[20:]), 25
        )
    return results


if __name__ == "__main__":
    path = ROOT / "evaluation/reports"
    path.mkdir(exist_ok=True)
    data = {
        mode: evaluate(mode, int(os.getenv("EVAL_SIZE", "100000")))
        for mode in ["clean", "corrupted", "overlap"]
    }
    (path / "quality.json").write_text(json.dumps(data, indent=2))
    print({k: v["record"] for k, v in data.items()})
    (path / "anomalies.json").write_text(json.dumps(anomaly_eval(), indent=2))
