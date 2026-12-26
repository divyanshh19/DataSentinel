"""Generate per-install secrets, never overwrite a configured installation."""

import os
from pathlib import Path
import secrets

root = Path(__file__).resolve().parents[1]
path = root / ".env"
if not path.exists():
    config = (root / ".env.example").read_text()
    values = {}
    for key in "APP_PASSWORD DATA_PASSWORD MYSQL_ROOT_PASSWORD JWT_SECRET SERVICE_KEY DEMO_PASSWORD AIRFLOW_PASSWORD GRAFANA_PASSWORD".split():
        values[key] = secrets.token_hex(24)
    values["APP_DATABASE_URL"] = (
        f"mysql://sentinel_app:{values['APP_PASSWORD']}@127.0.0.1:33306/sentinel_app"
    )
    values["DATA_DATABASE_URL"] = (
        f"mysql+pymysql://sentinel_data:{values['DATA_PASSWORD']}@127.0.0.1:33306/sentinel_data"
    )
    for key, value in values.items():
        config = config.replace(f"{key}=\n", f"{key}={value}\n")
    with path.open("x") as handle:
        handle.write(config)
    os.chmod(path, 0o600)
    print("Local .env created. Use DEMO_PASSWORD for the development account.")
else:
    print("Keeping existing .env")
