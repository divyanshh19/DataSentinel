import os
import json
from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")
DB = os.environ["DATA_DATABASE_URL"]
KEY = os.environ["SERVICE_KEY"]
if len(KEY) < 32:
    raise RuntimeError("Set SERVICE_KEY")
UPLOAD = Path(os.getenv("UPLOAD_DIR", ROOT / "uploads"))
UPLOAD.mkdir(exist_ok=True)
BATCH = int(os.getenv("BATCH_SIZE", "1000"))

if BATCH < 1 or BATCH > 10000:
    raise ValueError("BATCH_SIZE must be between 1 and 10000")


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def log(event, **fields):
    print(json.dumps(dict(time=now().isoformat(), event=event, **fields), default=str), flush=True)
