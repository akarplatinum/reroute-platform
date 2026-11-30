#!/usr/bin/env python3
"""Load Hermes's checked investor profiles (box ~/vc-research, audit.csv "pass") into the CRM as deals.data.voice.

    python3 -I tools/load_profiles.py            # preview, writes nothing
    python3 -I tools/load_profiles.py --apply    # back up D1, then write
    python3 -I tools/load_profiles.py --selftest

Only "pass" profiles: every fact's quote was found word for word in a fetched page next to the person's
surname (research_agent_v4.grounded). The drawer shows the QUOTE, with the model's one-line claim only as a
label, because a claim can still overstate its quote ("co-founded Resy" from "guided Resy to its exit").
Family details never load (business details only). Re-running replaces each investor's voice; it never
touches stage, notes or anything else in the deal.
"""
import json, os, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(__file__))
FIELDS = ["writing_themes", "notable_investments", "previous_roles", "personal_interests", "fun_facts",
          "sports", "pets", "causes", "content_they_create", "education"]
PULL = r'''
import csv, json
out = []
for r in csv.DictReader(open("/home/ec2-user/vc-research/audit.csv")):
    if r["verdict"] == "pass":
        p = json.load(open(r["file"]))
        out.append({k: p.get(k) for k in ["deal_id", "name", "firm", "title", "researched_at", "sources"] + %s})
print(json.dumps(out))
''' % json.dumps(FIELDS)


def voice(p, limit=12):
    """deals.data.voice for one profile: up to `limit` facts, a few per field so no one field crowds out the rest."""
    facts, per = [], max(2, limit // 4)
    for f in FIELDS:
        for i in (p.get(f) or [])[:per]:
            if isinstance(i, dict) and i.get("quote"):
                facts.append({"field": f.replace("_", " "), "claim": i.get("claim", ""), "quote": i["quote"].strip(),
                              "url": i.get("url", "")})
    return {"name": p.get("name", ""), "title": p.get("title", ""), "checked": (p.get("researched_at") or "")[:10],
            "facts": facts[:limit]} if facts else None


def selftest():
    p = {"name": "Jane Roe", "title": "GP", "researched_at": "2026-10-26T02:00Z",
         "writing_themes": [{"claim": "Pre-seed", "quote": " I back pre-seed ", "url": "u"}] * 5,
         "family_details": [{"claim": "kids", "quote": "has kids", "url": "u"}], "pets": ["a bare string"]}
    v = voice(p)
    assert len(v["facts"]) == 3 and v["facts"][0]["quote"] == "I back pre-seed" and v["checked"] == "2026-10-26"
    assert all(f["field"] != "family details" for f in v["facts"]) and voice({"pets": []}) is None
    print("selftest ok")


def main(apply):
    from crm_import_intro_map import DB, WRANGLER, d1, known_ids
    out = subprocess.run(["ssh", "reroute-box", "python3", "-I", "-"], input=PULL, capture_output=True, text=True, timeout=120)
    profiles = json.loads(out.stdout or "[]")
    known = known_ids() | {r["id"] for r in d1("SELECT id FROM custom_investors")}
    deals = {r["id"]: json.loads(r["data"] or "{}") for r in d1("SELECT id, data FROM deals")}
    todo = [(p["deal_id"], voice(p)) for p in profiles if p.get("deal_id") in known and voice(p)]
    same = sum(1 for i, v in todo if deals.get(i, {}).get("voice") == v)
    todo = [(i, v) for i, v in todo if deals.get(i, {}).get("voice") != v]  # unchanged voices are not rewritten
    print(f"{len(profiles)} pass profiles; {len(todo)} load ({sum(1 for i, _ in todo if i not in deals)} need a note-only deal); "
          f"{same} already loaded unchanged; {len(profiles) - len(todo) - same} skipped (not in CRM or no quoted facts)")
    for i, v in todo[:5]:
        print(f"  {i:28} {v['name']}: {len(v['facts'])} facts, e.g. \"{v['facts'][0]['quote'][:70]}\"")
    if not apply or not todo:
        return
    backup = os.path.expanduser(f"~/backups/vc-crm/pre-profiles-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.sql")
    subprocess.run([WRANGLER, "d1", "export", DB, "--remote", "--output", backup], check=True, cwd="/tmp", capture_output=True,
                   env={**os.environ, "CLOUDFLARE_ACCOUNT_ID": "497d1738b55a4a5f60fb912546dc6973"})
    print("backup:", backup)
    q = lambda s: "'" + s.replace("'", "''") + "'"
    now = int(time.time() * 1000)
    with tempfile.NamedTemporaryFile("w", suffix=".sql", delete=False) as f:
        for i, v in todo:  # one statement per deal: D1 caps a statement at 100 KB
            if i in deals:
                f.write(f"UPDATE deals SET data = json_set(data, '$.voice', json({q(json.dumps(v))})), updated_at = {now} WHERE id = {q(i)};\n")
            else:
                f.write(f"INSERT INTO deals (id, stage, notes, data, ts, updated_by, updated_at) VALUES ({q(i)}, 'submitted', '', "
                        f"{q(json.dumps({'_noteonly': True, 'voice': v}))}, {now}, 'hermes-profiles', {now}) ON CONFLICT(id) DO NOTHING;\n")
    d1(file=f.name)
    os.unlink(f.name)
    n = d1("SELECT count(*) n FROM deals WHERE json_extract(data, '$.voice') IS NOT NULL")[0]["n"]
    print(f"deals with a voice section now: {n}")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main("--apply" in sys.argv)
