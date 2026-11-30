#!/usr/bin/env python3
"""Submit every Need-intro firm that already has an intro path (Sean, 2026-10-24: "why don't you submit it
if you filled the intros out"). Same effect as the UI's submitFromNeed(): needIntro off, stage Submitted,
connections and intro_map kept, needintro_clear + submitted rows in the activity log.

    python3 -I tools/submit_intro_paths.py            # preview
    python3 -I tools/submit_intro_paths.py --apply    # d1 export backup, write, re-read
"""
import json, os, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(__file__))
from crm_import_intro_map import DB, WRANGLER, d1

q = lambda s: "'" + str(s).replace("'", "''") + "'"
has_path = lambda d: any(k in (c.get("relation") or "") for c in d.get("connections") or [] for k in ("intro path", "direct"))

trash = {r["id"] for r in d1("SELECT id FROM trash")}
inv = {v["id"]: v for v in json.load(open(os.path.expanduser("~/reroute-vc-crm/data/vcs.json")))}
inv.update({r["id"]: json.loads(r["data"]) for r in d1("SELECT id, data FROM custom_investors")})
firm = {i: v.get("firm", "") for i, v in inv.items()}
# Muse: dead, not seed, corporate. Angels ("individual_not_a_fund") and renamed funds stay (Sean, 2026-10-25)
dead = {i for i, v in inv.items() if ((v.get("muse") or {}).get("cleanup") or "").split(":")[0]
        in ("not_a_seed_fund", "corporate_or_operating_company", "inactive_or_wound_down")}
todo = []
for r in d1("SELECT id, stage, data FROM deals"):
    d = json.loads(r["data"])
    # Need-intro firms, and Discovery firms (note-only) that Sales Navigator gave a path (Sean, 2026-10-25)
    if (d.get("needIntro") or d.get("_noteonly")) and not d.get("backer") and r["id"] not in trash \
            and r["id"] in firm and r["id"] not in dead and has_path(d):
        todo.append((r["id"], d))


def main():
    print(len(todo), "need-intro/discovery firms with an intro path:", ", ".join(firm[i] for i, _ in todo[:8]), "...")
    if "--apply" not in sys.argv:
        return

    backup = os.path.expanduser(f"~/backups/vc-crm/pre-submit-intro-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.sql")
    subprocess.run([WRANGLER, "d1", "export", DB, "--remote", "--output", backup], check=True, cwd="/tmp",
                   env={**os.environ, "CLOUDFLARE_ACCOUNT_ID": "497d1738b55a4a5f60fb912546dc6973"})
    print("backup:", backup)
    now = int(time.time() * 1000)
    with tempfile.NamedTemporaryFile("w", suffix=".sql", delete=False) as f:
        for i, d in todo:
            d["needIntro"] = False
            d.pop("_noteonly", None)
            f.write(f"UPDATE deals SET stage = 'submitted', data = {q(json.dumps(d))}, ts = {now}, updated_by = 'claude', updated_at = {now} WHERE id = {q(i)};\n")
            for t in ("needintro_clear", "submitted"):
                f.write(f"INSERT INTO log (id, firm, type, detail, ts, actor) VALUES ({q(i)}, {q(firm[i])}, '{t}', 'intro path filled', {now}, 'claude');\n")
    d1(file=f.name)
    os.unlink(f.name)
    left = [r["id"] for r in d1("SELECT id, data FROM deals") if r["id"] in dict(todo) and json.loads(r["data"]).get("needIntro")]
    print("still need-intro after write:", len(left))


if __name__ == "__main__":
    main()
