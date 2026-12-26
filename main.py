import hashlib
import os
import time
import urllib.request
from datetime import datetime, timezone

URL = os.getenv("TARGET_URL", "https://make.fun/")
INTERVAL = int(os.getenv("POLL_INTERVAL_SECONDS", "300"))
last_hash = None
print(f"make.fun monitor started url={URL} interval={INTERVAL}s", flush=True)
while True:
    ts = datetime.now(timezone.utc).isoformat()
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "make-fun-monitor/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read()
            digest = hashlib.sha256(body).hexdigest()[:16]
            changed = "initial" if last_hash is None else ("changed" if digest != last_hash else "unchanged")
            print(f"{ts} status={resp.status} bytes={len(body)} sha256={digest} {changed}", flush=True)
            last_hash = digest
    except Exception as exc:
        print(f"{ts} ERROR {type(exc).__name__}: {exc}", flush=True)
    time.sleep(INTERVAL)
