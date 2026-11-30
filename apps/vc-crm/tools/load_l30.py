#!/usr/bin/env python3
"""Add the new funds Muse vetted in L30 (Done/L30/new_firms.csv, verdict=add) to the CRM as custom investors.

    python3 -I tools/load_l30.py            # preview, writes nothing
    python3 -I tools/load_l30.py --apply    # back up D1, insert, refresh data/custom_investors.json
    python3 -I tools/load_l30.py --selftest

Corporate VCs never load, whatever the verdict says (Sean, 2026-10-26). A firm already in the CRM, by
normalised name, is skipped, so re-running is safe. After --apply, run the intro chain (intro_router ->
build_crm_intro_map -> crm_import_intro_map --apply -> submit_intro_paths --apply) so each new firm gets
its connector route and lands in Submitted.
"""
import csv, json, os, re, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(__file__))
from load_l05 import money

SRC = os.path.expanduser("~/ReRoute Research Exchange/Done/L30/new_firms.csv")
ROOT = os.path.expanduser("~/reroute-vc-crm")
key = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
dom = lambda u: re.sub(r"^(https?://)?(www\.)?", "", (u or "").strip().lower()).split("/")[0]
# Dexter's L30 review (2026-10-27): no verified investment or fund in the last 24 months, so they do not load.
REVIEW_SKIP = {"Good Friends Venture Capital", "DoubleStar Venture Partners"}
NOISY = {"linkedin.com", "crunchbase.com", "angel.co", "twitter.com", "x.com", "facebook.com", "pitchbook.com", "tracxn.com"}
INTRO_MAP = os.path.join(ROOT, "data", "l30_intro_map.csv")


def investor(r):
    """CRM record for one L30 row, in the fields the directory already renders."""
    mm = money(r.get("check_size"))
    v = {"id": "sn-" + key(r["firm"])[:40], "firm": r["firm"].strip(), "type": "Angel" if r.get("fund_type") == "angel_group" else "VC",
         "tier": "custom", "source": "salesnav-l30", "website": r.get("website", ""), "hq": r.get("hq", ""),
         "check_size": r.get("check_size", ""), "stages": ["Seed"] if r.get("invests_seed") == "yes" else [],
         "best_partner": {"name": r.get("partner", ""), "title": r.get("partner_title", ""), "linkedin": r.get("partner_linkedin", "")},
         "conflicts": [r["possible_conflict"]] if (r.get("possible_conflict") or "").strip().lower() not in ("", "none", "unknown") else [],
         "muse": {"refreshed": time.strftime("%Y-%m-%d"), "is_vc": r.get("fund_type", ""), "commerce": r.get("commerce_relevance", ""),
                  "conflict": r.get("possible_conflict", ""), "confidence": r.get("confidence", ""), "sources": (r.get("evidence_url") or "").split(),
                  "best_connector": r.get("best_connector", ""), "latest_fund": r.get("latest_fund", "")}}
    if mm:
        v.update(check_min=mm[0], check_max=mm[1], check_avg=(mm[0] + mm[1]) // 2)
    return v


def wanted(r):
    return r.get("verdict", "").strip().lower() == "add" and r.get("fund_type", "").strip().lower() != "corporate" \
        and r["firm"].strip() not in REVIEW_SKIP


def intro_row(v):
    """crm_import_intro_map.py input for one new firm: its partner through the connector Muse named."""
    p, c = v["best_partner"]["name"], v["muse"]["best_connector"]
    return {"deal_id": v["id"], "firm": v["firm"], "route": "connector", "partner": p, "connector": c, "connector_title": "",
            "strength": "medium", "why": f"Sales Navigator: {c} is connected to {p}", "next_action": f"Ask {c} to introduce {p}",
            "evidence_url": " ".join(v["muse"]["sources"][:1]), "backup_connectors": ""}


def selftest():
    r = {"firm": "Outside VC", "verdict": "add", "fund_type": "vc", "invests_seed": "yes", "check_size": "$250K-$1M",
         "partner": "Ethan Austin", "possible_conflict": "none", "evidence_url": "https://a https://b", "commerce_relevance": "high"}
    v = investor(r)
    assert v["id"] == "sn-outsidevc" and v["check_avg"] == 625000 and v["conflicts"] == [] and v["muse"]["sources"] == ["https://a", "https://b"]
    assert wanted(r) and not wanted({**r, "fund_type": "corporate"}) and not wanted({**r, "verdict": "skip"})
    assert not wanted({**r, "firm": "DoubleStar Venture Partners"})
    assert dom("https://www.acme.vc/team") == "acme.vc"
    v["muse"]["best_connector"] = "Earnest Sweat"
    assert intro_row(v)["next_action"] == "Ask Earnest Sweat to introduce Ethan Austin"
    print("selftest ok")


def main(apply):
    from crm_import_intro_map import DB, WRANGLER, d1
    rows = [r for r in csv.DictReader(open(SRC, encoding="utf-8-sig", newline="")) if wanted(r)]
    allv = json.load(open(f"{ROOT}/data/vcs.json")) + [json.loads(x["data"]) for x in d1("SELECT data FROM custom_investors")]
    have = {key(v.get("firm")) for v in allv}  # custom_investors includes the h500- (500 Founder Hub) records
    sites = {dom(v.get("website")) for v in allv} - {""} - NOISY
    by_name = [r for r in rows if key(r["firm"]) in have]
    by_site = [r for r in rows if key(r["firm"]) not in have and dom(r.get("website")) in sites]
    new = [investor(r) for r in rows if r not in by_name and r not in by_site]
    print(f"{len(rows)} 'add' rows (minus review skips {sorted(REVIEW_SKIP)}); {len(new)} new to the CRM; "
          f"{len(by_name)} name already there; {len(by_site)} website already there: {[r['firm'] for r in by_site]}")
    print("  already by name:", [r["firm"] for r in by_name])
    for v in new[:8]:
        print(f"  {v['firm'][:36]:36} {v['muse']['commerce']:7} {v['check_size'][:18]:18} {v['best_partner']['name']}")
    if not apply or not new:
        return
    backup = os.path.expanduser(f"~/backups/vc-crm/pre-l30-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.sql")
    subprocess.run([WRANGLER, "d1", "export", DB, "--remote", "--output", backup], check=True, cwd="/tmp", capture_output=True, timeout=600,
                   env={**os.environ, "CLOUDFLARE_ACCOUNT_ID": "497d1738b55a4a5f60fb912546dc6973"})
    print("backup:", backup)
    q = lambda s: "'" + s.replace("'", "''") + "'"
    now = int(time.time() * 1000)
    with tempfile.NamedTemporaryFile("w", suffix=".sql", delete=False) as f:
        for v in new:
            f.write(f"INSERT INTO custom_investors (id, data, updated_by, updated_at) VALUES ({q(v['id'])}, {q(json.dumps(v))}, "
                    f"'muse-l30', {now}) ON CONFLICT(id) DO NOTHING;\n")
    d1(file=f.name)
    os.unlink(f.name)
    rows = [{**json.loads(x["data"]), "id": x["id"]} for x in d1("SELECT id, data FROM custom_investors")]
    json.dump(rows, open(f"{ROOT}/data/custom_investors.json", "w"), indent=1)  # build_crm_intro_map reads this copy
    with open(INTRO_MAP, "w", newline="") as f:
        w = csv.DictWriter(f, list(intro_row(new[0])))
        w.writeheader()
        w.writerows(intro_row(v) for v in new)
    print(f"custom investors now {len(rows)}; data/custom_investors.json refreshed; intro map for the new firms: {INTRO_MAP}")
    print("Next: crm_import_intro_map.py data/l30_intro_map.csv --apply, then submit_intro_paths.py --apply")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main("--apply" in sys.argv)
