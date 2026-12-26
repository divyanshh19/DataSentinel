"""Pure checks. No file, network or manifest access."""

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import re
from collections import defaultdict

FIELDS = {
    "customers": "customer_id email",
    "products": "product_id price",
    "orders": "order_id customer_id product_id quantity price total ordered_at",
    "order_items": "item_id order_id product_id quantity",
    "payments": "payment_id order_id amount",
    "records": "",
}
REFERENCES = {"customer_id": "customers", "product_id": "products", "order_id": "orders"}
TYPES = [
    "NOT_NULL",
    "UNIQUE",
    "RANGE",
    "REGEX",
    "TYPE",
    "ALLOWED",
    "FOREIGN_KEY",
    "COMPARE",
    "DATE",
    "MIN_ROWS",
    "MAX_ROWS",
    "FRESHNESS",
    "SCHEMA",
    "REFERENCE",
    "TOTAL",
]
DATASET_RULES = {"FRESHNESS", "MIN_ROWS", "MAX_ROWS", "SCHEMA"}


def number(value):
    try:
        num = Decimal(value)
        if num.is_finite() and abs(num) < 10**14 and num.as_tuple().exponent >= -2:
            return num
    except (InvalidOperation, TypeError, ValueError):
        pass
    return None


def timestamp(value):
    try:
        d = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return d.astimezone(timezone.utc).replace(tzinfo=None) if d.tzinfo else d
    except (ValueError, AttributeError, OverflowError):
        return None


def normalize(row):
    return {k: (v or "").strip() for k, v in row.items()}


def unique_fields(entity, rules):
    return sorted(
        set(
            FIELDS[entity].split()[:1]
            + ["source_row_id"]
            + [r["field"] for r in rules if r["kind"] == "UNIQUE"]
        )
    )


def validate(row, entity, duplicate, refs, rules, clock):
    failures = defaultdict(list)

    def fail(dim, reason):
        if reason not in failures[dim]:
            failures[dim].append(reason)

    required = FIELDS[entity].split()
    for field in required:
        if not row.get(field):
            fail("Completeness", "missing_" + field)
    for field in duplicate:
        if field in required[:1] + ["source_row_id"]:
            fail("Uniqueness", "duplicate_" + field)
    for field in required[1:]:
        if field in REFERENCES and row.get(field) and row[field] not in refs.get(REFERENCES[field], {}):
            fail("Integrity", "unknown_" + field)
    for field in required + ["source_row_id"]:
        val = row.get(field)
        if not val:
            continue
        if field.endswith("_id") and len(val) > 150:
            fail("Validity", "long_" + field)
        if field in ("price", "total", "amount", "quantity"):
            x = number(val)
            if x is None or field == "quantity" and (x != int(x) or x < 1 or x > 2147483647):
                fail("Validity", "invalid_" + field)
            elif x < 0:
                fail("Validity", "negative_" + field)
        if field == "email" and (len(val) > 160 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", val)):
            fail("Validity", "invalid_email")
        if field == "ordered_at":
            d = timestamp(val)
            if not d or d.year < 1000:
                fail("Validity", "invalid_timestamp")
            elif d > clock:
                fail("Validity", "future_date")
    if entity == "orders":
        p, q, t = [number(row.get(k)) for k in ("price", "quantity", "total")]
        if None not in (p, q, t) and abs(p) * q != t:
            fail("Consistency", "incorrect_total")
    for r in rules:
        kind, field, param = r["kind"], r["field"], r["value"]
        if kind in DATASET_RULES:
            continue
        v = row.get(field, "")
        dim = "Validity"
        try:
            if kind == "NOT_NULL":
                dim, ok = "Completeness", bool(v)
            elif kind == "UNIQUE":
                dim, ok = "Uniqueness", field not in duplicate
            elif kind == "RANGE":
                lo, hi = param.split(",")
                ok = number(v) is not None and Decimal(lo) <= number(v) <= Decimal(hi)
            elif kind == "REGEX":
                ok = len(v) <= 1024 and re.fullmatch(param, v) is not None
            elif kind == "DATE":
                ok = timestamp(v) is not None and timestamp(v) <= clock
            elif kind == "TYPE":
                ok = {
                    "number": number(v) is not None,
                    "integer": v.isdigit(),
                    "date": timestamp(v) is not None,
                    "text": bool(v),
                }[param]
            elif kind == "ALLOWED":
                ok = v in param.split(",")
            elif kind == "FOREIGN_KEY":
                dim, ok = "Integrity", v in refs.get(param, {})
            elif kind == "REFERENCE":
                table, key, column = param.split(".")
                dim, ok = "Accuracy", v == refs[table][row[key]]["data"][column]
            elif kind == "COMPARE":
                dim, ok = "Consistency", v == row[param]
            elif kind == "TOTAL":
                a, b = param.split(",")
                dim, ok = "Consistency", number(v) == number(row[a]) * number(row[b])
            else:
                raise ValueError("Unknown rule")
        except (KeyError, TypeError, ValueError, InvalidOperation, re.error):
            ok = False
        if not ok:
            fail(dim, kind + " " + field + " " + r["id"][:8])
    return dict(failures)
