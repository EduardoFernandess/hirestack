#!/usr/bin/env bash
set -euo pipefail
python - <<'PY'
import os,socket,time
h=os.environ.get('POSTGRES_HOST','db');p=int(os.environ.get('POSTGRES_PORT','5432'))
for _ in range(60):
  try:socket.create_connection((h,p),1).close();break
  except OSError:time.sleep(1)
else:raise SystemExit('db down')
PY
alembic upgrade head || true
exec "$@"
