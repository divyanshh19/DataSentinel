import itertools
import os
import time
from datetime import datetime
from app.core.config import BATCH, now
from app.models.schema import *
from app.pipelines.io import stream_rows
from app.pipelines.load import process
from app.validation.engine import FIELDS, DATASET_RULES, normalize
from app.profiling.stats import profile, drift
from app.anomaly_detection.stats import detect


def verify_owner(con, job):
    token = con.scalar(select(runs.c.lease).where(runs.c.id == job["id"]).with_for_update())
    if token != job["lease"]:
        raise RuntimeError("Lost lease")


def execute(job):
    started = time.monotonic()
    org = job["org"]
    key = job["id"]
    common = dict(org=org, run_id=key)
    with engine.begin() as con:
        pipe = get(con, pipelines, org, job["pipeline_id"])
        dataset = get(con, datasets, org, pipe["dataset_id"])
        config = get(con, sources, org, dataset["source_id"])["config"]
        active = job["options"]["rules"]
        cp = con.execute(select(checkpoints).where(checkpoints.c.run_id == key)).mappings().first()
        state = (
            cp["state"]
            if cp
            else dict(
                total=0,
                failed=0,
                missing=0,
                duplicates=0,
                inserted=0,
                matched=0,
                dims={},
                failures={},
                latest={},
                revenue=0,
                watermark=None,
            )
        )
        step(con, job, "Extract", "Resume at row " + str(state["total"]))
    entity = dataset["entity"]
    sample = []
    data = stream_rows(config, job["options"].get("watermark"))
    for row in itertools.islice(data, state["total"]):
        if len(sample) < 5000:
            sample.append(normalize(row))
    while chunk := list(itertools.islice(data, BATCH)):
        sample.extend(normalize(r) for r in chunk[: 5000 - len(sample)])
        with engine.begin() as con:
            verify_owner(con, job)
            process(con, job, dataset, chunk, state, active)
            if "cursor" in config:
                state["watermark"] = chunk[-1][config["cursor"]]
            values = dict(offset_rows=state["total"], state=state)
            if cp:
                con.execute(checkpoints.update().where(checkpoints.c.run_id == key).values(**values))
            else:
                con.execute(checkpoints.insert().values(**common, **values))
                cp = True
            con.execute(runs.update().where(runs.c.id == key).values(processed=state["total"]))
    stats = profile(sample)
    with engine.begin() as con:
        verify_owner(con, job)
        state["duration"] = round(time.monotonic() - started, 4)
        total = state["total"]
        passed = total - state["failed"]
        state.update(
            passed=passed,
            score=round(100 * passed / total, 3) if total else None,
            profile=stats,
            sample=len(sample),
        )
        state["dimensions"] = {
            dim: round(100 * (1 - state["dims"].get(dim, 0) / total), 3) if total else None
            for dim in set(
                ["Completeness", "Uniqueness", "Validity", "Consistency", "Integrity"]
                + list(state["dims"])
            )
        }
        step(con, job, "Validate", f"{passed} passed, {total - passed} quarantined")
        prior = con.scalar(
            select(snapshots.c.structure)
            .where(
                snapshots.c.org == org,
                snapshots.c.entity == entity
                if entity != "records"
                else snapshots.c.entity == dataset["name"],
            )
            .order_by(snapshots.c.created_at.desc())
            .limit(1)
        )
        changes = drift(prior, stats) if stats else []
        for field in set(FIELDS[entity].split()) - set(dataset["columns"]):
            changes.append(dict(field=field, change="Required column absent", severity="HIGH"))
        state["changes"] = changes
        con.execute(
            snapshots.insert().values(
                **common,
                entity=entity if entity != "records" else dataset["name"],
                structure=stats,
                changes=changes,
            )
        )
        flags = []

        def flag(kind, title, severity="HIGH"):
            flags.append(dict(kind=kind, title=title, severity=severity))

        if changes:
            flag("SCHEMA", "Schema drift detected")
        if not total and not job["options"].get("watermark"):
            flag("VOLUME", "Empty input")
        elif total and state["score"] < pipe["threshold"]:
            flag("QUALITY", f"Quality {state['score']}% below {pipe['threshold']}%")
        if state["duplicates"]:
            flag("DUPLICATE", f"{state['duplicates']} duplicate records")
        state["checks"] = []
        state["freshness"] = None
        if "ordered_at" in state["latest"]:
            state["freshness"] = (
                now() - datetime.fromisoformat(state["latest"]["ordered_at"])
            ).total_seconds() / 3600
        for rule in active:
            kind = rule["kind"]
            if kind not in DATASET_RULES:
                continue
            value = rule["value"]
            if kind == "FRESHNESS":
                newest = state["latest"].get(rule["field"])
                age = (now() - datetime.fromisoformat(newest)).total_seconds() / 3600 if newest else None
                state["freshness"] = age
                ok = age is not None and age <= float(value)
            elif kind == "SCHEMA":
                ok = set(value.split(",")) == set(dataset["columns"])
            elif kind == "MIN_ROWS":
                ok = total >= int(value)
            else:
                ok = total <= int(value)
            state["checks"].append(dict(kind=kind, passed=ok))
            if not ok:
                flag(kind, kind + " check failed", rule["severity"])
        for name, count in state["failures"].items():
            severity = next((r["severity"] for r in active if name.endswith(r["id"][:8])), "HIGH")
            con.execute(results.insert().values(**common, rule=name, failures=count, severity=severity))
            if severity == "CRITICAL":
                flag("QUALITY", name + " failed", severity)
        con.execute(
            metrics.insert().values(
                **common,
                total=total,
                failed=total - passed,
                score=state["score"],
                dimensions=state["dimensions"],
            )
        )
        if job["kind"] == "ETL":
            if state["matched"] != passed:
                raise ValueError("Reconciliation mismatch")
            con.execute(
                lineage.insert().values(
                    **common, dataset_id=dataset["id"], destination=entity, matched=state["matched"]
                )
            )
            if state["watermark"] is not None:
                con.execute(
                    pipelines.update()
                    .where(pipelines.c.id == pipe["id"])
                    .values(watermark=state["watermark"])
                )
            step(con, job, "Reconcile", f"{passed} keys matched, {state['inserted']} new rows")
        history = list(
            con.scalars(
                select(runs.c.result)
                .where(
                    runs.c.org == org,
                    runs.c.pipeline_id == pipe["id"],
                    runs.c.status == "SUCCEEDED",
                    runs.c.kind == "ETL",
                )
                .order_by(runs.c.created_at.desc())
                .limit(30)
            )
        )[::-1]
        state.update(
            duplicate_pct=100 * state["duplicates"] / max(1, total),
            missing_pct=100 * state["missing"] / max(1, total * len(dataset["columns"])),
            anomalies=[],
        )
        for metric in [
            "total",
            "failed",
            "duplicate_pct",
            "missing_pct",
            "duration",
            "revenue",
            "freshness",
        ]:
            baseline = [prev[metric] for prev in history if prev.get(metric) != None]
            if metric == "total":
                state["expected"] = sum(baseline) / len(baseline) if baseline else None
            event = detect(
                metric, state[metric], baseline, pct=float(os.getenv("ANOMALY_PERCENT", "30"))
            )
            if event:
                con.execute(anomalies.insert().values(**common, **event))
                state["anomalies"].append(event)
                flag("VOLUME" if metric == "total" else "ANOMALY", "Unexpected " + metric, "MEDIUM")
        for issue in flags:
            emit(con, job, **issue)
        finish(con, job, state)


def finish(con, job, result):
    verify_owner(con, job)
    con.execute(
        runs.update()
        .where(runs.c.id == job["id"])
        .values(result=result, ended_at=now(), status="SUCCEEDED", active_key=None, lease=None)
    )
    emit(con, job, kind="COMPLETED", title=job["name"] + " completed", severity="LOW")
    step(con, job, "Complete", "Committed")
