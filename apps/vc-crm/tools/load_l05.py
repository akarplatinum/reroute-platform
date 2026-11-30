#!/usr/bin/env python3
"""Load Muse's investor research (Research Exchange Done/L05) into the VC CRM.

    python3 -I tools/load_l05.py            # preview, writes nothing
    python3 -I tools/load_l05.py --apply    # D1 export backup, patch data/vcs.json + .assets copy, update custom_investors
    python3 -I tools/load_l05.py --selftest

Fills GAPS only: check size, best partner, website, HQ, stages, leads_rounds when the CRM has nothing
(or "unknown"). Never touches fit_score, firm name or anything already filled. Every matched investor gets
a `muse` object (verified name, is-VC verdict, commerce relevance, possible conflict, confidence, sources,
L05 score, cleanup reason) so nothing Muse found is lost. Rows match on the firm name with case, spaces and
punctuation stripped (Muse kept the CRM's own names; 100% matched 2026-10-25).
data/vcs.json ships with the app, so it needs a Pages deploy of .assets; custom_investors is live at once.
"""
import csv, glob, json, os, re, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(__file__))
L05 = os.path.expanduser("~/ReRoute Research Exchange/Done/L05")
ROOT = os.path.expanduser("~/reroute-vc-crm")
key = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
blank = lambda v: v in (None, "", [], {}) or str(v).strip().lower() in ("unknown", "n/a", "none", "-")


def money(s):
    """'$500K-$2M' -> (500000, 2000000); amounts over $25M are fund sizes, not checks."""
    m = [float(n) * {"k": 1e3, "m": 1e6, "b": 1e9}[u.lower()] for n, u in re.findall(r"\$\s?([\d.]+)\s?([KkMmBb])", s or "")]
    m = [x for x in m if x <= 25e6][:2]
    return (int(min(m)), int(max(m))) if m else None


def muse_rows():
    rows = {}
    for f in sorted(glob.glob(f"{L05}/refresh_*.csv")):  # later chunks win
        for r in csv.DictReader(open(f)):
            rows[key(r["Fund as listed"])] = r
    score = {key(r["firm"]): r for r in csv.DictReader(open(f"{L05}/firm_scores_final.csv"))}
    clean = {key(r["firm"]): r for r in csv.DictReader(open(f"{L05}/cleanup_list.csv"))}
    return rows, score, clean


def patch(inv, r, s, c):
    """Return the patched investor and the list of fields filled."""
    inv, filled = json.loads(json.dumps(inv)), []
    chk = (r or {}).get("Check size") or (s or {}).get("check_size")
    if blank(inv.get("check_size")) or inv.get("check_avg") in (None, 0):
        mm = money(chk)
        if mm and not blank(chk):
            inv.update(check_size=chk, check_min=mm[0], check_max=mm[1], check_avg=(mm[0] + mm[1]) // 2)
            filled.append("check")
    bp = inv.get("best_partner") if isinstance(inv.get("best_partner"), dict) else {}
    name = (r or {}).get("Partner 1") or (s or {}).get("partner_1")
    if blank(bp.get("name")) and not blank(name):
        inv["best_partner"] = {**bp, "name": name, "title": (r or {}).get("Partner 1 title", "") or bp.get("title", "")}
        filled.append("partner")
    for f, col in (("website", "Website"), ("hq", "HQ")):
        if blank(inv.get(f)) and r and not blank(r.get(col)):
            inv[f] = r[col]
            filled.append(f)
    if blank(inv.get("stages")) and r and not blank(r.get("Stages")):
        inv["stages"] = [x.strip() for x in r["Stages"].split(",") if x.strip()]
        filled.append("stages")
    ls = ((r or {}).get("Leads seed") or (s or {}).get("leads_seed") or "").lower()
    if inv.get("leads_rounds") is None and ls[:3] in ("yes", "no"):
        inv["leads_rounds"] = ls.startswith("yes")
        filled.append("leads")
    m = {"refreshed": "2026-10-23", "l05_fit": (s or {}).get("fit_score", "")}
    if r:
        m.update(verified_name=r["Verified name"], is_vc=r["Is VC fund"], sectors=r["Sectors"], commerce=r["Commerce relevance"],
                 conflict=r["Possible conflict"], confidence=r["Confidence"], sources=r["source_urls"].split())
    if c:
        m["cleanup"] = f'{c["category"]}: {c["detail"]}'
    inv["muse"] = m
    return inv, filled


def demo():
    inv = {"firm": "Acme VC", "check_size": "unknown", "check_avg": None, "best_partner": {}, "fit_score": 72, "website": "x.vc", "leads_rounds": None}
    r = {"Check size": "$500K-$2M (Fund II $40M)", "Partner 1": "Ann Lee", "Partner 1 title": "GP", "Website": "acme.vc", "HQ": "NYC",
         "Stages": "Pre-seed, Seed", "Leads seed": "Yes", "Verified name": "Acme Ventures", "Is VC fund": "Yes", "Sectors": "commerce",
         "Commerce relevance": "High", "Possible conflict": "unknown", "Confidence": "high", "source_urls": "https://a https://b"}
    out, filled = patch(inv, r, {"fit_score": "90"}, {"category": "not_seed", "detail": "growth fund"})
    assert out["check_min"] == 500000 and out["check_max"] == 2000000 and out["check_avg"] == 1250000, out
    assert out["best_partner"]["name"] == "Ann Lee" and out["website"] == "x.vc" and out["fit_score"] == 72
    assert out["stages"] == ["Pre-seed", "Seed"] and out["leads_rounds"] is True and out["muse"]["cleanup"].startswith("not_seed")
    assert money("$40M fund") is None and money("~$1.5M") == (1500000, 1500000)
    print("selftest ok")


def main(apply):
    from crm_import_intro_map import DB, WRANGLER, d1
    rows, score, clean = muse_rows()
    base = json.load(open(f"{ROOT}/data/vcs.json"))
    custom = [(x["id"], json.loads(x["data"])) for x in d1("SELECT id, data FROM custom_investors")]
    stats, new_base, upd = {}, [], []
    for src, items in (("vcs.json", [(v["id"], v) for v in base]), ("D1", custom)):
        for i, inv in items:
            k = key(inv.get("firm"))
            if k not in rows and k not in score:
                (new_base.append(inv) if src == "vcs.json" else None)
                stats[f"{src} unmatched"] = stats.get(f"{src} unmatched", 0) + 1
                continue
            out, filled = patch(inv, rows.get(k), score.get(k), clean.get(k))
            for f in filled or ["notes only"]:
                stats[f"{src} {f}"] = stats.get(f"{src} {f}", 0) + 1
            if src == "vcs.json":
                new_base.append(out)
            else:
                upd.append((i, out))
    for k in sorted(stats):
        print(f"{stats[k]:5}  {k}")
    if not apply:
        return
    backup = os.path.expanduser(f"~/backups/vc-crm/pre-l05-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.sql")
    subprocess.run([WRANGLER, "d1", "export", DB, "--remote", "--output", backup], check=True, cwd="/tmp",
                   env={**os.environ, "CLOUDFLARE_ACCOUNT_ID": "497d1738b55a4a5f60fb912546dc6973"}, capture_output=True)
    print("backup:", backup)
    q = lambda s: "'" + s.replace("'", "''") + "'"
    now = int(time.time() * 1000)
    with tempfile.NamedTemporaryFile("w", suffix=".sql", delete=False) as f:
        for i, out in upd:  # one row per statement: D1 caps a statement at 100 KB
            f.write(f"UPDATE custom_investors SET data = {q(json.dumps(out))}, updated_by = 'muse-l05', updated_at = {now} WHERE id = {q(i)};\n")
    d1(file=f.name)
    os.unlink(f.name)
    txt = json.dumps(new_base, indent=1)
    for p in (f"{ROOT}/data/vcs.json", f"{ROOT}/.assets/data/vcs.json"):
        open(p, "w").write(txt)
    n = d1("SELECT count(*) n FROM custom_investors WHERE updated_by = 'muse-l05'")[0]["n"]
    print(f"D1 rows updated: {n} of {len(upd)}; vcs.json rewritten ({len(new_base)} investors). Deploy .assets to ship vcs.json.")


if __name__ == "__main__":
    demo() if "--selftest" in sys.argv else main("--apply" in sys.argv)
