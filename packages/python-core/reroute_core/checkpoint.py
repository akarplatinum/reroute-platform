"""Cross-instance sweep checkpoint, in Cloudflare KV.

The problem: the harvest can be stopped — deliberately, or by a reboot, or by the box going away —
and picked up somewhere else. Locally that already works, because the queue is idempotent (a run
that dies mid-chunk re-derives 'harvested' from `listings.offer_count`). What does *not* survive is
**where to start**: a fresh instance with an empty local DB rescans from rank 1 and re-spends.

So the cursor lives off-box, in KV, which every instance can read:

    export CF_ACCOUNT_ID=...  CF_KV_NAMESPACE_ID=...  CF_API_TOKEN=...
    python3 -m core.checkpoint status spapi_offers

With those unset it falls back to `data/checkpoint.json` and says so, so nothing here can block a
local run. The fallback is per-machine and therefore *not* a coordination point — that is the whole
difference, and `state()["backend"]` reports which one you are on.

**Leases are advisory, and that is a deliberate choice.** KV is eventually consistent, so two
instances can briefly claim the same block. That is safe here because every write downstream is
idempotent — `offers` upserts on (asin, seller_id), `harvest_queue.status` only ever moves forward —
so a collision costs duplicate SP-API quota, never a wrong number. Do not add locking on top of an
eventually-consistent store and call it exclusive; it would read as a guarantee that is not there.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL_PATH = ROOT / "data" / "checkpoint.json"
LEASE_SECONDS = 3600          # a dead worker's claim expires within the hour


class _Backend:
    name = "none"

    def read(self, key: str) -> dict | None: ...
    def write(self, key: str, value: dict) -> None: ...


class LocalFile(_Backend):
    name = "local-file"

    def read(self, key):
        if not LOCAL_PATH.exists():
            return None
        return json.loads(LOCAL_PATH.read_text() or "{}").get(key)

    def write(self, key, value):
        blob = json.loads(LOCAL_PATH.read_text() or "{}") if LOCAL_PATH.exists() else {}
        blob[key] = value
        LOCAL_PATH.parent.mkdir(parents=True, exist_ok=True)
        LOCAL_PATH.write_text(json.dumps(blob, indent=1))


class CloudflareKV(_Backend):
    name = "cloudflare-kv"

    def __init__(self, account: str, namespace: str, token: str):
        self.base = (f"https://api.cloudflare.com/client/v4/accounts/{account}"
                     f"/storage/kv/namespaces/{namespace}/values")
        self.headers = {"Authorization": f"Bearer {token}"}

    def read(self, key):
        req = urllib.request.Request(f"{self.base}/{key}", headers=self.headers)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None      # never written yet is not an error
            raise
        except json.JSONDecodeError:
            return None

    def write(self, key, value):
        # KV's value endpoint takes multipart/form-data; assembling it by hand keeps this stdlib.
        boundary = "----checkpoint"
        body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"value\"\r\n\r\n"
                f"{json.dumps(value)}\r\n--{boundary}\r\n"
                "Content-Disposition: form-data; name=\"metadata\"\r\n\r\n{}\r\n"
                f"--{boundary}--\r\n").encode()
        req = urllib.request.Request(
            f"{self.base}/{key}", data=body, method="PUT",
            headers={**self.headers, "content-type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=20):
            pass


def _backend() -> _Backend:
    acct, ns, tok = (os.environ.get("CF_ACCOUNT_ID"), os.environ.get("CF_KV_NAMESPACE_ID"),
                     os.environ.get("CF_API_TOKEN"))
    if acct and ns and tok:
        return CloudflareKV(acct, ns, tok)
    return LocalFile()


class Checkpoint:
    """A named sweep cursor. `name` is the KV key, e.g. 'spapi_offers'."""

    def __init__(self, name: str, backend: _Backend | None = None):
        self.name = f"sweep:{name}"
        self.backend = backend or _backend()

    def state(self) -> dict:
        s = self.backend.read(self.name) or {}
        return {"backend": self.backend.name, "cursor": s.get("cursor", 0),
                "leases": s.get("leases", {}), "done": s.get("done", 0),
                "updated_at": s.get("updated_at")}

    def _save(self, s: dict) -> None:
        s["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self.backend.write(self.name, s)

    def claim(self, worker: str, size: int, stop_rank: int = 0) -> tuple[int, int] | None:
        """Reserve the next `size` ranks past the cursor and any live lease. None = nothing left."""
        s = self.backend.read(self.name) or {"cursor": 0, "leases": {}, "done": 0}
        now = time.time()
        live = {w: l for w, l in (s.get("leases") or {}).items()
                if l.get("expires", 0) > now and w != worker}
        lo = max([s.get("cursor", 0)] + [l["hi"] for l in live.values()]) + 1
        if stop_rank and lo > stop_rank:
            return None
        hi = min(lo + size - 1, stop_rank) if stop_rank else lo + size - 1
        live[worker] = {"lo": lo, "hi": hi, "expires": now + LEASE_SECONDS}
        s["leases"] = live
        self._save(s)
        return lo, hi

    def complete(self, worker: str, hi: int, processed: int = 0) -> None:
        """Advance the cursor and drop this worker's lease."""
        s = self.backend.read(self.name) or {"cursor": 0, "leases": {}, "done": 0}
        s["cursor"] = max(s.get("cursor", 0), hi)
        s["done"] = s.get("done", 0) + processed
        s.get("leases", {}).pop(worker, None)
        self._save(s)

    def reset(self) -> None:
        self._save({"cursor": 0, "leases": {}, "done": 0})


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    name = sys.argv[2] if len(sys.argv) > 2 else "spapi_offers"
    cp = Checkpoint(name)
    if cmd == "reset":
        cp.reset()
    s = cp.state()
    print(f"sweep {name} · backend {s['backend']} · cursor rev_rank {s['cursor']:,} · "
          f"{s['done']:,} ASINs done · updated {s['updated_at']}")
    if s["backend"] == "local-file":
        print("  (local file — set CF_ACCOUNT_ID / CF_KV_NAMESPACE_ID / CF_API_TOKEN to share "
              "this cursor between instances)")
    for w, l in (s["leases"] or {}).items():
        alive = l.get("expires", 0) > time.time()
        print(f"  lease {w}: ranks {l['lo']:,}-{l['hi']:,} {'live' if alive else 'EXPIRED'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
