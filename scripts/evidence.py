"""Export schema, plan and test evidence without secrets or row contents."""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text

root = Path(__file__).resolve().parents[1]
load_dotenv(root / ".env")
sys.path[:0] = [str(root / "python-backend"), str(root)]
from app.api.main import app

(root / "docs/internal.openapi.json").write_text(json.dumps(app.openapi(), indent=2))
dictionary = []
for schema, url in [
    (
        "Application",
        os.environ["APP_DATABASE_URL"].replace("mysql://", "mysql+pymysql://"),
    ),
    ("Engineering", os.environ["DATA_DATABASE_URL"]),
]:
    engine = create_engine(url)
    inspector = inspect(engine)
    diagram = []
    fields = []
    for name in inspector.get_table_names():
        if name.startswith(("_", "fixture_", "alembic")):
            continue
        cols = inspector.get_columns(name)
        dictionary.append(
            "### "
            + name
            + "\n\n|Field|Type|Nullable|\n|---|---|---|\n"
            + "\n".join(
                "|{}|{}|{}|".format(c["name"], c["type"], c["nullable"]) for c in cols
            )
        )
        dictionary.append(
            "Indexes include "
            + ", ".join(
                ("unique " if i["unique"] else "")
                + "("
                + ", ".join(i["column_names"])
                + ")"
                for i in inspector.get_indexes(name)
            )
            + "."
        )
        fields.append(
            "  "
            + name
            + " {\n"
            + "\n".join(
                "    "
                + str(c["type"]).split("(")[0].split(" ")[0]
                + " "
                + c["name"]
                + (" PK" if c["name"] == "id" else "")
                for c in cols
            )
            + "\n  }"
        )
        for fk in inspector.get_foreign_keys(name):
            diagram.append(
                "  "
                + fk["referred_table"]
                + " ||--o{ "
                + name
                + " : "
                + fk["constrained_columns"][0]
            )
    dictionary.insert(
        0,
        "## "
        + schema
        + "\n\n```mermaid\nerDiagram\n"
        + "\n".join(diagram + fields)
        + "\n```",
    )
    if schema == "Engineering":
        with engine.connect() as con:
            for query in [
                "SELECT id FROM pipeline_runs WHERE status='QUEUED' ORDER BY updated_at LIMIT 100",
                "SELECT org,AVG(score) FROM data_quality_metrics GROUP BY org",
            ]:
                plan = con.execute(text("EXPLAIN " + query)).mappings().all()
                dictionary.append(
                    "Measured local plan\n\n```sql\nEXPLAIN "
                    + query
                    + ";\n```\n\n```json\n"
                    + json.dumps([dict(r) for r in plan], default=str, indent=2)
                    + "\n```"
                )
(root / "docs/DATA_DICTIONARY.md").write_text(
    "# Live MySQL schema and plans\n\n" + "\n\n".join(dictionary) + "\n",
    encoding="utf8",
)
py = json.loads((root / ".local/coverage.json").read_text())["totals"]
js = json.loads((root / "node-backend/coverage/coverage-summary.json").read_text())[
    "total"
]
(root / "evaluation/reports/coverage.json").write_text(
    json.dumps(
        {
            "collected": datetime.now(timezone.utc).isoformat(),
            "python_app_statements_pct": py["percent_covered"],
            "jest_imported_gateway": js,
        },
        indent=2,
    )
)
