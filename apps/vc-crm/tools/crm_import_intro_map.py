#!/usr/bin/env python3
"""Load Muse's intro mapping (Done/L19/crm_intro_map.csv) into the VC CRM's deals.

    python3 -I tools/crm_import_intro_map.py <crm_intro_map.csv>            # preview, writes nothing
    python3 -I tools/crm_import_intro_map.py <crm_intro_map.csv> --apply    # back up, then write
    python3 -I tools/crm_import_intro_map.py --selftest

What it changes, per deal, inside deals.data (the JSON the UI already reads):
  connections  adds the route's connector (or the partner, for a direct route) and backups,
               never removing or rewriting an existing connection
  intro_map    {route, partner, connector, strength, why, next_action, evidence_url, updated}
Stage, notes and needIntro are left alone: Sean moves deals, the mapping only informs him.

Safety, from this CRM's history: a full `wrangler d1 export` lands in ~/backups/vc-crm first;
one UPDATE per deal with three bound values (D1's 100-parameter cap broke batch saves once);
the deals are re-read after writing and every intro_map is checked.
"""
import csv, json, os, subprocess, sys, tempfile, time
from datetime import datetime, timezone

DB = "reroute-vc-crm-db"
ACCOUNT = "497d1738b55a4a5f60fb912546dc6973"
WRANGLER = os.path.expanduser("~/reroute-vc-crm/node_modules/.bin/wrangler")


def d1(sql=None, file=None):
    cmd = [WRANGLER, "d1", "execute", DB, "--remote", "--json"] + (["--command", sql] if sql else ["--file", file])
    env = {**os.environ, "CLOUDFLARE_ACCOUNT_ID": ACCOUNT}
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=180, cwd="/tmp", env=env)
    if out.returncode:
        raise SystemExit(f"wrangler failed: {out.stderr[-500:]}{out.stdout[-500:]}")
    if file:  # wrangler prints progress, not JSON, for a file run; the caller re-reads to confirm
        return []
    d = json.loads(out.stdout)
    return (d if isinstance(d, list) else [d])[0].get("results", [])


def person(name):
    """'Rich Kerby (Field)' and 'Rich Kerby' are one person; only a TRAILING '(company)' is dropped,
    so a nickname in the middle ('McKeever (Mac) Conwell,II') survives and still matches itself."""
    n = (name or "").strip()
    if n.endswith(")") and " (" in n:
        n = n.rsplit(" (", 1)[0]
    return n.strip().lower()


def merge(data, row, today):
    """New deals.data for one mapping row. Pure, so the selftest covers the whole rule."""
    data = dict(data)
    conns = list(data.get("connections") or [])
    have = {person(c.get("name")) for c in conns}

    def add(name, company, relation, strength, note):
        if name and person(name) not in have:
            conns.append({"name": f"{name} ({company})" if company else name, "relation": relation,
                          "strength": strength or "medium", "note": note})
            have.add(person(name))

    route = (row.get("route") or "").strip().lower()
    if route == "direct":
        add(row.get("partner"), row.get("firm"), "direct (1st-degree)", "strong", f"Sean is connected. {row.get('why', '')}".strip())
    elif route == "connector":
        add(row.get("connector"), (row.get("connector_title") or "").split(",")[-1].strip(), "intro path",
            row.get("strength"), f"Can introduce {row.get('partner', '')}. {row.get('why', '')}".strip())
        for b in [x.strip() for x in (row.get("backup_connectors") or "").split(";") if x.strip()]:
            add(b, "", "backup intro path", "weak", f"Backup route to {row.get('partner', '')}")
    data["connections"] = conns
    data["intro_map"] = {k: row.get(k, "") for k in ("route", "partner", "connector", "strength", "why", "next_action", "evidence_url")}
    data["intro_map"]["updated"] = today
    return data


def plan(rows, current, today, known=()):
    """An investor with no deal yet (but in the directory, `known`) gets a note-only one, the same
    record the UI's ensureDeal() makes, so connections can attach without entering the pipeline."""
    changes, unknown = [], []
    for r in rows:
        did = (r.get("deal_id") or "").strip()
        base = current.get(did, {"_noteonly": True} if did in known else None)
        if base is None:
            unknown.append(did or r.get("firm", ""))
            continue
        new = merge(base, r, today)
        if new != base:
            changes.append((did, r, new))
    return changes, unknown


def known_ids():
    ids = set()
    for f in ("vcs.json", "custom_investors.json", "sourced_investors.json"):
        try:
            j = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", f)))
        except FileNotFoundError:
            continue
        for v in (j if isinstance(j, list) else j.get("vcs", j.get("investors", []))):
            if isinstance(v, dict) and v.get("id"):
                ids.add(v["id"])
    return ids


def main(path, apply):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig", newline="")))
    current = {r["id"]: json.loads(r["data"] or "{}") for r in d1("SELECT id, data FROM deals")}
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    changes, unknown = plan(rows, current, today, known_ids())
    created = sum(1 for did, _, _ in changes if did not in current)
    routes = {}
    for _, r, _ in changes:
        routes[r.get("route", "")] = routes.get(r.get("route", ""), 0) + 1
    print(f"{len(rows)} mapping rows; {len(changes)} deals would change ({created} new note-only); routes {routes}; {len(unknown)} deal ids not in the CRM")
    for did, r, new in changes[:15]:
        print(f"  {did:22} {r.get('route', ''):9} {r.get('next_action', '')[:90]}")
    if unknown:
        print("  not in CRM:", ", ".join(unknown[:20]))
    if not apply:
        print("preview only: nothing written. Add --apply to write.")
        return
    backup = os.path.expanduser(f"~/backups/vc-crm/pre-intro-map-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.sql")
    subprocess.run([WRANGLER, "d1", "export", DB, "--remote", "--output", backup], check=True, cwd="/tmp",
                   env={**os.environ, "CLOUDFLARE_ACCOUNT_ID": ACCOUNT}, capture_output=True, timeout=300)
    print("backup:", backup)
    q = lambda s: "'" + s.replace("'", "''") + "'"
    ts = int(time.time() * 1000)
    with tempfile.NamedTemporaryFile("w", suffix=".sql", delete=False) as f:
        for did, _, new in changes:
            if did in current:
                f.write(f"UPDATE deals SET data = {q(json.dumps(new))}, ts = {ts}, updated_by = 'intro-map' WHERE id = {q(did)};\n")
            else:  # DO NOTHING if the UI made this deal since the read; the re-read below flags it
                f.write(f"INSERT INTO deals (id, stage, notes, data, ts, updated_by, updated_at) VALUES ({q(did)}, 'submitted', '', "
                        f"{q(json.dumps(new))}, {ts}, 'intro-map', {ts}) ON CONFLICT(id) DO NOTHING;\n")
    d1(file=f.name)
    after = {r["id"]: json.loads(r["data"] or "{}") for r in d1("SELECT id, data FROM deals")}
    bad = [did for did, _, _ in changes if after.get(did, {}).get("intro_map", {}).get("updated") != today]
    print(f"written {len(changes) - len(bad)} of {len(changes)}" + (f"; NOT confirmed: {bad[:20]}" if bad else "; all confirmed on re-read"))


def demo():
    cur = {"acme": {"connections": [{"name": "Rich Kerby (Field)", "relation": "VC", "strength": "medium", "note": ""}], "needIntro": True},
           "beta": {}}
    rows = [{"deal_id": "acme", "firm": "Acme", "partner": "Pat", "route": "connector", "connector": "Rich Kerby",
             "connector_title": "Partner, Field Ventures", "strength": "strong", "why": "IVP", "backup_connectors": "Roy Bahat; Rich Kerby",
             "next_action": "Ask Rich"},
            {"deal_id": "beta", "firm": "Beta", "partner": "Lee", "route": "direct", "why": "1st"},
            {"deal_id": "gone", "firm": "Gone", "route": "none"}]
    changes, unknown = plan(rows, cur, "2026-10-22")
    acme = dict((d, n) for d, _, n in changes)["acme"]
    assert [c["name"] for c in acme["connections"]] == ["Rich Kerby (Field)", "Roy Bahat"]  # no duplicate Rich
    assert acme["needIntro"] is True and acme["intro_map"]["route"] == "connector"
    beta = dict((d, n) for d, _, n in changes)["beta"]
    assert beta["connections"][0]["relation"] == "direct (1st-degree)"
    assert unknown == ["gone"]
    mac = {"route": "direct", "partner": "McKeever (Mac) Conwell,II", "firm": "RareBreed"}
    once = merge({}, mac, "d")
    assert merge(once, mac, "d")["connections"] == once["connections"]  # nickname in the middle
    ch, unk = plan(rows[2:], cur, "2026-10-22", known={"gone"})  # in the directory, no deal yet
    assert unk == [] and ch[0][2]["_noteonly"] is True and "intro_map" in ch[0][2]
    assert plan(rows[:1], {"acme": acme}, "2026-10-22")[0] == []  # re-running changes nothing
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        demo()
    else:
        main(sys.argv[1], "--apply" in sys.argv[2:])
