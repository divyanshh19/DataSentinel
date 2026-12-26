"""Streaming, seeded fixture producer. Only the evaluator reads labels."""

import argparse
import csv
import json
import random
from datetime import datetime, timedelta
from pathlib import Path
from faker import Faker

ROOT = Path(__file__).resolve().parents[2]
COUNTS = dict(
    duplicate_order_id=2000,
    missing_customer_id=1500,
    negative_price=1000,
    invalid_timestamp=500,
    incorrect_total=800,
    unknown_product_id=700,
)


def generate(
    folder,
    n=100000,
    seed=42,
    mode="clean",
    customers=10000,
    products=2000,
    counts=None,
    anchor="2026-01-10",
    manifest=None,
):
    if min(customers, products) < 1 or n < 0:
        raise ValueError("Check sizes")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    manifest = Path(
        manifest or ROOT / "evaluation" / "ground_truth" / (folder.name + ".json")
    )
    manifest.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    fake = Faker("en_US")
    fake.seed_instance(seed)
    errors = {}
    requested = (
        counts
        if counts is not None
        else {k: round(v * n / 100000) for k, v in COUNTS.items()}
    )
    if mode == "clean":
        requested = {}
    if "volume_drop" in requested:
        n = max(0, n - requested["volume_drop"])
    positions = list(range(2, n + 1))
    rng.shuffle(positions)
    cursor = 0
    for key, amount in requested.items():
        if key in ["missing_column", "schema_change", "volume_drop"]:
            continue
        if amount < 0 or (amount + (0 if mode == "overlap" else cursor)) > len(
            positions
        ):
            raise ValueError("Too many injections")
        picks = (
            rng.sample(positions, amount)
            if mode == "overlap"
            else positions[cursor : cursor + amount]
        )
        cursor += amount
        for i in picks:
            errors.setdefault(i, []).append(key)
    files = {}

    def writer(name, fields):
        f = (folder / (name + ".csv")).open("w", newline="", encoding="utf8")
        files[name] = f
        w = csv.DictWriter(f, ["source_row_id"] + fields.split(), extrasaction="ignore")
        w.writeheader()
        return w.writerow

    customer = writer("customers", "customer_id name email")
    product = writer("products", "product_id name price")
    for i in range(1, customers + 1):
        customer(
            dict(
                source_row_id=f"c{i}",
                customer_id=f"C{i}",
                name=fake.name(),
                email=f"buyer{i}@example.org"
                if "invalid_email" not in errors.get(i, [])
                else "broken",
            )
        )
    for i in range(1, products + 1):
        price = (
            -(i % 300 + 1) if "negative_product" in errors.get(i, []) else i % 300 + 1
        )
        product(
            dict(
                source_row_id=f"p{i}",
                product_id=f"P{i}",
                name="Product " + str(i),
                price=price,
            )
        )
    fields = "order_id customer_id product_id quantity price total ordered_at"
    if "missing_column" in requested:
        fields = fields.replace("customer_id ", "")
    if "schema_change" in requested:
        fields += " region"
    order = writer("orders", fields)
    item = writer("order_items", "item_id order_id product_id quantity")
    payment = writer("payments", "payment_id order_id amount")
    labels = {}
    base = datetime.fromisoformat(anchor)
    for i in range(1, n + 1):
        p = rng.randint(1, products)
        q = rng.randint(1, 5)
        price = p % 300 + 1
        key = f"O{i}"
        row = dict(
            source_row_id=f"o{i}",
            order_id=key,
            customer_id=f"C{rng.randint(1, customers)}",
            product_id=f"P{p}",
            price=price,
            quantity=q,
            total=q * price,
            ordered_at=(base - timedelta(seconds=i % 86400)).isoformat(),
            region="West",
        )
        changes = {
            "duplicate_order_id": ("order_id", "O1"),
            "missing_customer_id": ("customer_id", ""),
            "negative_price": ("price", -price),
            "invalid_timestamp": ("ordered_at", "bad-date"),
            "incorrect_total": ("total", price * q + 1),
            "unknown_product_id": ("product_id", "missing"),
            "future_date": ("ordered_at", "2099-01-01"),
            "wrong_type": ("quantity", "many"),
            "delayed": ("ordered_at", "2001-01-01"),
        }
        for error in errors.get(i, []):
            if error in changes:
                col, val = changes[error]
                row[col] = val
                labels.setdefault(f"o{i}", []).append(error)
            elif error in ("invalid_email", "negative_product", "duplicate_payment_id"):
                if (
                    error == "invalid_email"
                    and i > customers
                    or error == "negative_product"
                    and i > products
                ):
                    raise ValueError("Reference injection outside table")
                labels.setdefault(
                    dict(
                        invalid_email="c",
                        negative_product="p",
                        duplicate_payment_id="pay",
                    )[error]
                    + str(i),
                    [],
                ).append(error)
            else:
                raise ValueError(error)
        order(row)
        item(
            dict(
                source_row_id=f"i{i}",
                item_id=f"I{i}",
                order_id=key,
                product_id=f"P{p}",
                quantity=q,
            )
        )
        payment(
            dict(
                source_row_id=f"pay{i}",
                payment_id="T1"
                if "duplicate_payment_id" in errors.get(i, [])
                else f"T{i}",
                order_id=key,
                amount=q * price,
            )
        )
    for f in files.values():
        f.close()
    manifest.write_text(
        json.dumps(
            dict(seed=seed, records=n, mode=mode, injections=requested, labels=labels)
        ),
        encoding="utf8",
    )
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name, default in dict(
        n=100000, customers=10000, products=2000, seed=42
    ).items():
        parser.add_argument("--" + name, type=int, default=default)
    parser.add_argument(
        "--mode", choices=["clean", "corrupted", "overlap"], default="clean"
    )
    parser.add_argument("--counts", type=json.loads)
    parser.add_argument("--anchor", default="2026-01-10")
    opts = vars(parser.parse_args())
    print(generate(ROOT / "datasets" / opts["mode"], **opts))
