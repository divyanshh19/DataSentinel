from hashlib import sha256
from collections import defaultdict
from sqlalchemy import select
from app.models.schema import targets, seen, rows, uid, staging, rejected
from app.validation.engine import (
    unique_fields,
    normalize,
    validate,
    REFERENCES,
    FIELDS,
    number,
    timestamp,
)
from app.core.config import now


def digest(value):
    return sha256(value.encode()).hexdigest()


def load_refs(con, org, entity, data, rules):
    required = defaultdict(set)
    for row in data:
        for field, table in REFERENCES.items():
            if field in FIELDS[entity].split()[1:]:
                required[table].add(row.get(field, ""))
        for r in rules:
            if r["kind"] == "FOREIGN_KEY":
                required[r["value"]].add(row.get(r["field"], ""))
            if r["kind"] == "REFERENCE":
                table, field, _ = r["value"].split(".")
                required[table].add(row.get(field, ""))
    refs = {}
    for table, keys in required.items():
        t = targets[table]
        refs[table] = {
            x["business_id"]: x
            for x in rows(con, select(t).where(t.c.org == org, t.c.business_id.in_(keys)))
        }
    return refs


def destination(entity, row, refs):
    if entity == "customers":
        return dict(email=row["email"].lower())
    if entity == "products":
        return dict(price=number(row["price"]))
    if entity == "orders":
        return dict(
            customer_id=refs["customers"][row["customer_id"]]["id"],
            total=number(row["total"]),
            ordered_at=timestamp(row["ordered_at"]),
        )
    if entity == "payments":
        return dict(order_id=refs["orders"][row["order_id"]]["id"], amount=number(row["amount"]))
    if entity == "order_items":
        return dict(
            order_id=refs["orders"][row["order_id"]]["id"],
            product_id=refs["products"][row["product_id"]]["id"],
            quantity=int(number(row["quantity"])),
        )


def add(counter, key):
    counter[key] = counter.get(key, 0) + 1


def process(con, job, dataset, raw, state, rules):
    org = job["org"]
    common = dict(org=org, run_id=job["id"])
    entity = dataset["entity"]
    target = targets[entity]
    data = [normalize(row) for row in raw]
    refs = load_refs(con, org, entity, data, rules)
    for i, row in enumerate(data, state["total"] + 1):
        row.setdefault("source_row_id", str(i))
    duplicate = [set() for _ in data]
    new = []
    for field in unique_fields(entity, rules):
        keys = [digest(row.get(field, "")) for row in data]
        existing = set(
            con.scalars(
                select(seen.c.digest).where(
                    seen.c.run_id == job["id"], seen.c.field == field, seen.c.digest.in_(keys)
                )
            )
        )
        for i, key in enumerate(keys):
            if key in existing:
                duplicate[i].add(field)
            else:
                existing.add(key)
                new.append(dict(**common, field=field, digest=key))
    if new:
        con.execute(seen.insert(), new)
    staged, bad, good = [], [], []
    clock = now()
    for i, row in enumerate(data):
        state["total"] += 1
        source = row["source_row_id"]
        base = dict(**common, source_row_id=source[:160])
        sid = uid()
        staged.append(dict(**base, id=sid, raw=raw[i], ordinal=state["total"]))
        failures = validate(row, entity, duplicate[i], refs, rules, clock)
        if not source:
            failures.setdefault("Completeness", []).append("missing_source_row_id")
        state["missing"] += sum(not v for v in row.values())
        if "Uniqueness" in failures:
            state["duplicates"] += 1
        for k in ["ordered_at"] + [r["field"] for r in rules if r["kind"] == "FRESHNESS"]:
            stamp = timestamp(row.get(k))
            if stamp and stamp <= clock:
                state["latest"][k] = max(stamp.isoformat(), state["latest"].get(k, ""))
        if failures:
            state["failed"] += 1
            reasons = []
            for dim, errors in failures.items():
                add(state["dims"], dim)
                for error in errors:
                    reasons.append(error)
                    add(state["failures"], error)
            bad.append(dict(**base, stage_id=sid, reasons=reasons))
        elif job["kind"] == "ETL":
            key = (
                dataset["id"] + ":" + digest(source)
                if entity == "records"
                else row[FIELDS[entity].split()[0]]
            )
            more = dict(dataset=dataset["id"]) if entity == "records" else destination(entity, row, refs)
            good.append(dict(**base, business_id=key, data=row, **more))
            if entity == "orders":
                state["revenue"] += float(row["total"])
    con.execute(staging.insert(), staged)
    if bad:
        con.execute(rejected.insert(), bad)
    if good:
        keys = [x["business_id"] for x in good]
        existing = set(
            con.scalars(
                select(target.c.business_id).where(target.c.org == org, target.c.business_id.in_(keys))
            )
        )
        fresh = [x for x in good if x["business_id"] not in existing]
        if fresh:
            con.execute(target.insert(), fresh)
        state["inserted"] += len(fresh)
        state["matched"] += len(
            set(
                con.scalars(
                    select(target.c.business_id).where(
                        target.c.org == org, target.c.business_id.in_(keys)
                    )
                )
            ).intersection(keys)
        )
