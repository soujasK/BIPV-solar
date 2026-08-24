#!/bin/sh
set -e

if [ "$DATA_BACKEND" = "postgis" ]; then
  echo "[entrypoint] data_backend=postgis -- waiting for database and running migrations..."
  python - <<'PYEOF'
import time
import sys
from sqlalchemy import create_engine, text
from app.core.config import get_settings

settings = get_settings()
engine = create_engine(settings.database_url)
for attempt in range(30):
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("[entrypoint] database is reachable")
        sys.exit(0)
    except Exception as exc:  # noqa: BLE001
        print(f"[entrypoint] database not ready yet ({exc}), retrying...")
        time.sleep(2)
print("[entrypoint] database never became reachable, continuing anyway")
PYEOF

  alembic upgrade head

  if [ "${AUTO_SEED:-true}" = "true" ]; then
    echo "[entrypoint] seeding database from /data/buildings.geojson..."
    python /scripts/import_buildings.py /data/buildings.geojson --neighborhoods /data/neighborhoods.geojson || \
      echo "[entrypoint] seed step failed or already seeded, continuing"
  fi
else
  echo "[entrypoint] data_backend=memory -- no database setup needed"
fi

exec "$@"
