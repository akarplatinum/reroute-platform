#!/usr/bin/env python3
"""Add the NEW investors from the 500 Founder Hub fundraising scrape (~/reroute-investors-500) to the CRM
as custom investors, parked in Need intros (no intro path yet: the 500 'Request intro' button is off until
Sean reactivates his 500 fundraising form). Same records as load_l30.py + park_no_path.py.

    python3 -I tools/load_500hub.py            # preview, writes nothing
    python3 -I tools/load_500hub.py --apply    # d1 export backup, insert, re-count every table
    python3 -I tools/load_500hub.py --selftest

Skips: rows analyze.py matched to the CRM (incl. fuzzy ones judged the same firm), rows whose website
domain is already on a CRM record, corporate VCs (Sean, 2026-10-26), 1517 / 500 Global, empty profiles,
and in-batch repeats (the higher fit keeps the record, the other profile url is kept on it).
"""
import json, os, re, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(__file__))
SRC = os.path.expanduser("~/reroute-investors-500/raw/investors.json")
ROOT = os.path.expanduser("~/reroute-vc-crm")
SOURCE = "500 Founder Hub fundraising (2026-10-27)"
NOTE = "500 intro available once Sean reactivates his 500 fundraising form"
key = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
dom = lambda u: re.sub(r"^(https?://)?(www\.)?", "", (u or "").strip().lower()).split("/")[0].strip(";")
# Fuzzy matches judged DIFFERENT firms (different site and/or region), so they load. The other 22 are the same firm.
FUZZY_DIFFERENT = {"Divergent Capital", "Frontier Ventures", "Atlas Ventures", "MGV Capital Group",
                   "Pinnacle Capital", "Translink Investment", "Yes Ventures"}
CVC = re.compile(r"\bCVC\b|corporate venture", re.I)
BACKER = re.compile(r"1517|^500\b|500 ?(global|startups)", re.I)
NOISY_DOMAINS = {"linkedin.com", "crunchbase.com", "angel.co", "twitter.com", "x.com", "facebook.com"}
FIT = {5: 85, 4: 70, 3: 55, 2: 35, 1: 20}  # CRM fit_score is 1-99; the 1-5 hub score stays in hub500.fit


def money(s):
    """'100K - 400K' -> (100000, 400000); '0 - 0' and '1 - 2' mean not stated."""
    m = re.match(r"\s*([\d.]+)([KMB]?)\s*-\s*([\d.]+)([KMB]?)", s or "")
    if not m:
        return None
    f = lambda n, u: int(float(n) * {"": 1, "K": 1e3, "M": 1e6, "B": 1e9}[u])
    lo, hi = f(m[1], m[2]), f(m[3], m[4])
    return (lo, hi) if hi >= 1000 else None


def investor(r):
    c = r.get("crit") or {}
    j = lambda k: [x for x in c.get(k, []) if x]
    fit = int(r["fit"])
    lf = (c.get("Lead / follow") or [""])[0]
    li = re.search(r"linkedin: (\S+)", r.get("notes", ""))
    ticket = (c.get("Ticket size") or [""])[0]
    mm = money(ticket)
    angel = r.get("offer_type") == "Angel"
    v = {"id": "h500-" + key(r["firm"])[:40], "firm": r["firm"].strip(), "type": "Angel" if angel else "VC", "tier": "custom",
         "source": SOURCE, "website": (r.get("website") or "").strip(), "linkedin": li[1] if li else "",
         "hq": ", ".join(j("Geographies"))[:80], "geography": j("Geographies"),
         "category": (["low fit"] if fit <= 2 else []) + j("Sectors"), "stages": j("Stages"),
         "check_size": ticket if mm else "unknown", "leads_rounds": {"Lead": True, "Both": True, "Follow": False}.get(lf),
         "thesis": re.sub(r"\s+", " ", r.get("thesis") or "").strip()[:400], "relevant_portfolio": [], "conflicts": [],
         "best_partner": {"name": r["firm"].strip(), "title": "Angel"} if angel else {}, "other_partners": [],
         "fit_score": FIT[fit], "structural_score": None, "researcher_score": None,
         "fit_rationale": f"500 Founder Hub fit {fit}/5: {r.get('why', '')}",
         "hub500": {"fit": fit, "why": r.get("why", ""), "profile_url": r["url"], "profile_urls": [r["url"]], "note": NOTE,
                    "intro_history": r.get("intro_status") or "", "fetched_at": r.get("fetched_at", ""), "low_fit": fit <= 2}}
    if mm:
        v.update(check_min=mm[0], check_max=mm[1], check_avg=(mm[0] + mm[1]) // 2)
    return v


def select(rows, have_keys, have_domains):
    """-> (records to add, {reason: [firm, ...]})."""
    skip, out = {}, {}
    sk = lambda why, r: skip.setdefault(why, []).append(r["firm"])
    for r in sorted(rows, key=lambda r: -int(r["fit"] or 0)):
        if r["novelty"] != "new" and not (r["firm"] in FUZZY_DIFFERENT and "fuzzy" in (r.get("crm_status") or "")):
            sk("fuzzy: same firm" if "fuzzy" in (r.get("crm_status") or "") else "already in CRM", r)
        elif not r.get("crit") or r["firm"] == "(empty profile)":
            sk("empty profile", r)
        elif BACKER.search(r["firm"]):
            sk("existing backer", r)
        elif CVC.search(r["firm"] + " " + (r.get("thesis") or "")[:200]) and "co-invest" not in (r.get("thesis") or "")[:200]:
            sk("corporate VC", r)
        elif key(r["firm"]) in have_keys:
            sk("name already in CRM", r)
        elif dom(r.get("website")) and dom(r.get("website")) not in NOISY_DOMAINS and dom(r.get("website")) in have_domains:
            sk("website already on a CRM record", r)
        elif "h500-" + key(r["firm"])[:40] in out:
            out["h500-" + key(r["firm"])[:40]]["hub500"]["profile_urls"].append(r["url"])
            sk("repeat within the 500 list (url kept on the record)", r)
        else:
            v = investor(r)
            out[v["id"]] = v
    return list(out.values()), skip


def selftest():
    base = {"novelty": "new", "crm_status": "", "fit": "2", "url": "u1", "website": "https://www.acme.vc/", "thesis": "seed b2b",
            "why": "seed", "offer_type": "Fund", "crit": {"Stages": ["Seed"], "Ticket size": ["100K - 400K"], "Lead / follow": ["Both"],
                                                       "Sectors": ["SaaS"], "Geographies": ["North America"]}}
    v = investor({**base, "firm": "Acme VC"})
    assert v["id"] == "h500-acmevc" and v["check_avg"] == 250000 and v["leads_rounds"] is True and v["category"][0] == "low fit"
    assert money("0 - 0") is None and money("1 - 2") is None and money("1M - 3M") == (1000000, 3000000)
    rows = [{**base, "firm": "Acme VC"}, {**base, "firm": "Acme VC", "url": "u2", "fit": "4"},
            {**base, "firm": "Pinnacle Capital", "novelty": "already_in_crm", "crm_status": "x | fuzzy name match, check"},
            {**base, "firm": "Rakuten Ventures", "novelty": "already_in_crm", "crm_status": "x | fuzzy name match, check"},
            {**base, "firm": "Leap CVC", "website": ""}, {**base, "firm": "Dup Site", "website": "http://taken.com"},
            {**base, "firm": "1517 Fund", "website": ""}]
    add, skip = select(rows, set(), {"taken.com"})
    assert sorted(v["firm"] for v in add) == ["Acme VC", "Pinnacle Capital"], add
    acme = next(v for v in add if v["firm"] == "Acme VC")
    assert acme["hub500"]["fit"] == 4 and acme["hub500"]["profile_urls"] == ["u2", "u1"] and "low fit" not in acme["category"]
    assert skip["fuzzy: same firm"] == ["Rakuten Ventures"] and skip["corporate VC"] == ["Leap CVC"] and skip["existing backer"] == ["1517 Fund"]
    print("selftest ok")


def counts(d1):
    tabs = [r["name"] for r in d1("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE '_cf_%' AND name NOT LIKE 'sqlite_%'")]
    return d1("SELECT " + ", ".join(f"(SELECT count(*) FROM \"{t}\") AS \"{t}\"" for t in tabs))[0]


def main(apply):
    from crm_import_intro_map import DB, WRANGLER, d1
    os.environ.pop("CF_API_TOKEN", None)  # ~/.env holds the account id there, not a token
    crit = {r["url"]: r.get("crit") or {} for r in json.load(open(SRC.replace("investors.json", "investors_raw.json")))}
    rows = [{**r, "crit": crit.get(r["url"], {})} for r in json.load(open(SRC))]
    vcs = json.load(open(f"{ROOT}/data/vcs.json"))
    custom = [json.loads(x["data"]) for x in d1("SELECT data FROM custom_investors")]
    deal_ids = {r["id"] for r in d1("SELECT id FROM deals")}
    have_keys = {key(v.get("firm")) for v in vcs + custom}
    have_domains = {dom(v.get("website")) for v in vcs + custom} - {""}
    add, skip = select(rows, have_keys, have_domains)
    clash = [v["id"] for v in add if v["id"] in deal_ids or v["id"] in {c.get("id") for c in custom + vcs}]
    assert not clash, clash
    print(f"{len(rows)} rows; {len(add)} to add ({sum(v['hub500']['low_fit'] for v in add)} low fit)")
    for why, fs in skip.items():
        print(f"  skip {len(fs):4}  {why}: {', '.join(fs[:40])}")
    if not apply:
        return
    before = counts(d1)
    backup = os.path.expanduser(f"~/backups/vc-crm/pre-500hub-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.sql")
    subprocess.run([WRANGLER, "d1", "export", DB, "--remote", "--output", backup], check=True, cwd="/tmp", capture_output=True,
                   timeout=600, env={**os.environ, "CLOUDFLARE_ACCOUNT_ID": "497d1738b55a4a5f60fb912546dc6973"})
    assert os.path.getsize(backup) > 1e6, "backup looks too small"
    print("backup:", backup)
    q = lambda s: "'" + str(s).replace("'", "''") + "'"
    now = int(time.time() * 1000)
    deal = json.dumps({"_noteonly": True, "needIntro": True})
    with tempfile.NamedTemporaryFile("w", suffix=".sql", delete=False) as f:  # literal SQL, one row per statement: no bound params
        for v in add:
            f.write(f"INSERT INTO custom_investors (id, data, updated_by, updated_at) VALUES ({q(v['id'])}, {q(json.dumps(v))}, 'hub500', {now}) ON CONFLICT(id) DO NOTHING;\n")
            f.write(f"INSERT INTO deals (id, stage, notes, data, ts, updated_by, updated_at) VALUES ({q(v['id'])}, 'submitted', {q(NOTE)}, {q(deal)}, {now}, 'hub500', {now}) ON CONFLICT(id) DO NOTHING;\n")
            f.write(f"INSERT INTO log (id, firm, type, detail, ts, actor) VALUES ({q(v['id'])}, {q(v['firm'])}, 'needintro', {q('added from ' + SOURCE + '; no intro path yet')}, {now}, 'claude');\n")
    d1(file=f.name)
    os.unlink(f.name)
    after = counts(d1)
    got = d1("SELECT count(*) n FROM custom_investors WHERE updated_by = 'hub500'")[0]["n"]
    gotd = d1("SELECT count(*) n FROM deals WHERE updated_by = 'hub500' AND json_extract(data,'$.needIntro') = 1")[0]["n"]
    for t in sorted(after):
        d = after[t] - before.get(t, 0)
        print(f"  {t:22} {before.get(t)} -> {after[t]}  ({d:+d})")
    print(f"custom_investors hub500 rows: {got} of {len(add)}; Need-intro deals: {gotd} of {len(add)}")
    rows = [{**json.loads(x["data"]), "id": x["id"]} for x in d1("SELECT id, data FROM custom_investors")]
    json.dump(rows, open(f"{ROOT}/data/custom_investors.json", "w"), indent=1)  # build_crm_intro_map reads this copy


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main("--apply" in sys.argv)
