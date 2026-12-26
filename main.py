#!/usr/bin/env python3
"""Multi-platform public-page monitor for Railway (stdlib only, no keys/cookies).

Watches public pages only. Logs status/bytes/hash and flags changes.
429 -> exponential backoff per target. Never logs in, never sends credentials.
Config via env:
  INTERVAL_SECONDS  default 300
  TARGETS_JSON      optional JSON list [{"name": "...", "url": "https://..."}]
Run once for testing:  python3 main.py --once
"""
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

DEFAULT_TARGETS = [
    {"name": "make.fun", "url": "https://make.fun/"},
    {"name": "goofish-quota-pack", "url": "https://www.goofish.com/item?id=1109441911676"},
    {"name": "gumroad-wallpaper", "url": "https://lidahu.gumroad.com/l/rwujcp"},
    {"name": "pollinations-api", "url": "https://text.pollinations.ai/models"},
]

INTERVAL = max(60, int(os.environ.get("INTERVAL_SECONDS", "300")))
UA = "Mozilla/5.0 (compatible; jianwuji-monitor/1.0; public-page-check)"


def load_targets():
    raw = os.environ.get("TARGETS_JSON", "").strip()
    if raw:
        try:
            data = json.loads(raw)
            targets = [t for t in data if t.get("name") and str(t.get("url", "")).startswith("https://")]
            if targets:
                return targets
        except Exception as e:  # fall back to defaults, never crash the worker
            print(f"config error TARGETS_JSON: {e}; using defaults", flush=True)
    return DEFAULT_TARGETS


def check(target, state):
    name, url = target["name"], target["url"]
    now = time.time()
    if now < state.get("skip_until", 0):
        print(f"{name} backoff skip_until={int(state['skip_until'])}", flush=True)
        return
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read(2_000_000)
            status = resp.status
    except urllib.error.HTTPError as e:
        status, body = e.code, b""
        if status == 429:
            state["backoff"] = min(state.get("backoff", INTERVAL) * 2, 3600)
            state["skip_until"] = now + state["backoff"]
            print(f"{name} status=429 backoff={state['backoff']}s", flush=True)
            return
    except Exception as e:
        print(f"{name} error={type(e).__name__}: {e}", flush=True)
        return
    state["backoff"] = INTERVAL
    digest = hashlib.sha256(body).hexdigest()[:16]
    changed = "initial" if "hash" not in state else ("CHANGED" if state["hash"] != digest else "same")
    state["hash"] = digest
    print(f"{name} status={status} bytes={len(body)} sha256={digest} {changed}", flush=True)


def main():
    targets = load_targets()
    states = {t["name"]: {} for t in targets}
    print(f"multi-monitor started targets={[t['name'] for t in targets]} interval={INTERVAL}s", flush=True)
    while True:
        for t in targets:
            check(t, states[t["name"]])
            time.sleep(2)  # stagger targets, stay gentle
        if "--once" in sys.argv:
            return
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
