#!/usr/bin/env python3
"""Empty the Directory: every live investor with no deal and no intro path goes to Need intros (Sean,
2026-10-26: "if we cannot find intros you have the authority to mark as intros needed ... my goal is to
have 0 deals in directory"). Same record the UI's toggleNeedIntro() writes. When Sales Navigator later
finds a path, submit_intro_paths.py moves it on to Submitted, so this list converges.
Run it AFTER submit_intro_paths.py so firms that do have a path are submitted, not parked.

    python3 -I tools/park_no_path.py            # preview
    python3 -I tools/park_no_path.py --apply    # d1 export backup, write, re-count
    --skip=id1,id2 leaves those investors in the Directory (e.g. a pending connector path)
"""
import json, os, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(__file__))
from crm_import_intro_map import DB, WRANGLER, d1
from submit_intro_paths import q, has_path, trash, inv, firm, dead  # submit_intro_paths runs nothing on import


SKIP = set(next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--skip=")), "").split(",")) - {""}


def directory():
    deals = {r["id"]: json.loads(r["data"]) for r in d1("SELECT id, data FROM deals")}
    out = []
    for i in inv:
        d = deals.get(i)
        if i in SKIP or i in trash or i in dead or (d and (d.get("backer") or d.get("needIntro") or not d.get("_noteonly"))):
            continue
        if d and has_path(d):  # submit_intro_paths.py's job, not ours
            continue
        out.append((i, d))
    return out


todo = directory()
print(len(todo), "Directory firms with no intro path:", ", ".join(firm[i] for i, _ in todo[:8]), "...")
if "--apply" not in sys.argv:
    sys.exit()

backup = os.path.expanduser(f"~/backups/vc-crm/pre-park-no-path-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.sql")
subprocess.run([WRANGLER, "d1", "export", DB, "--remote", "--output", backup], check=True, cwd="/tmp",
               env={**os.environ, "CLOUDFLARE_ACCOUNT_ID": "497d1738b55a4a5f60fb912546dc6973"})
print("backup:", backup)
now = int(time.time() * 1000)
with tempfile.NamedTemporaryFile("w", suffix=".sql", delete=False) as f:
    for i, d in todo:
        d = {**(d or {}), "_noteonly": True, "needIntro": True}
        f.write(f"INSERT INTO deals (id, stage, notes, data, ts, updated_by, updated_at) VALUES ({q(i)}, 'submitted', '', {q(json.dumps(d))}, {now}, 'claude', {now}) "
                f"ON CONFLICT(id) DO UPDATE SET data = excluded.data, updated_by = 'claude', updated_at = {now};\n")
        f.write(f"INSERT INTO log (id, firm, type, detail, ts, actor) VALUES ({q(i)}, {q(firm[i])}, 'needintro', 'no intro path found yet', {now}, 'claude');\n")
d1(file=f.name)
os.unlink(f.name)
print("Directory after write:", len(directory()))
