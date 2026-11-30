"""Merge research results into the sourced VC CRM records and emit UPDATE SQL for D1."""
import json, sys, time

S = "/home/sean/reroute-vc-crm/research/"
# base on the LIVE rows (snapshot: wrangler d1 execute ... --json > live_sourced.json), not the import file,
# so edits made in the CRM since the import survive
recs = {r["id"]: json.loads(r["data"]) for r in json.load(open(S + "live_sourced.json"))[0]["results"]}
prof = {}
for ln in open(S + "sourced_profiles.jsonl"):
    r = json.loads(ln)
    if not r.get("error") and "confidence" in r:   # one early row came back half-shaped
        prof[r["id"]] = r


def money(x):
    if x is None:
        return None
    return f"${x/1e9:.1f}B" if x >= 1e9 else f"${x/1e6:.0f}M" if x >= 1e6 else f"${x/1e3:.0f}K"


def num(x):
    return x if isinstance(x, (int, float)) and x > 0 else None


out, n = [], 0
for i, p in prof.items():
    v = recs.get(i)
    if not v:
        continue
    lo, hi, avg = num(p["check_min_usd"]), num(p["check_max_usd"]), num(p["check_avg_usd"])
    fund = num(p["latest_fund_usd"])
    parts = []
    if lo and hi and lo != hi:
        parts.append(f"{money(lo)}–{money(hi)} checks" + (f" (avg ~{money(avg)})" if avg else ""))
    elif avg or lo or hi:
        parts.append(f"~{money(avg or lo or hi)} checks")
    if fund:
        yr = f" ({int(p['latest_fund_year'])})" if num(p.get("latest_fund_year")) else ""
        parts.append(f"{p.get('latest_fund_name') or 'Latest fund'} {money(fund)}{yr}")
    elif num(p["aum_usd"]):
        parts.append(f"AUM {money(p['aum_usd'])}")
    v["check_size"] = " · ".join(parts) or "unknown"
    v["check_min"], v["check_max"], v["check_avg"] = lo or avg, hi or avg, avg or ((lo + hi) / 2 if lo and hi else lo or hi)
    if isinstance(p["leads_rounds"], bool):
        v["leads_rounds"] = p["leads_rounds"]
    v.update({"fund_size_usd": fund, "fund_name": p.get("latest_fund_name") or "", "fund_year": num(p.get("latest_fund_year")),
              "aum_usd": num(p["aum_usd"]), "research_confidence": p["confidence"], "research_sources": p["sources"][:8],
              "research_notes": p["notes"], "check_evidence": p["check_evidence"], "fund_size_evidence": p["fund_size_evidence"]})
    ip = p.get("ideal_partner") or {}
    listed = v.get("best_partner") or {}
    if ip.get("name"):
        same = ip["name"].strip().lower() == (listed.get("name") or "").strip().lower()
        new = {"name": ip["name"], "title": ip.get("title", ""), "why_this_partner": ip.get("why", ""),
               "linkedin": ip.get("linkedin", ""), "twitter_x": "", "email": listed.get("email", "") if same else ""}
        if not same and listed.get("name"):
            v["other_partners"] = [listed] + [o for o in v.get("other_partners", []) if o.get("name") != listed.get("name")]
        v["best_partner"] = new
    v["fit_rationale"] = ("Not yet scored (placeholder 30). Researched 2026-09-29 (" + p["confidence"] + " confidence): "
                          + (p["notes"] or "")[:600])
    out.append(v)
    n += 1

q = lambda s: "'" + s.replace("'", "''") + "'"
with open(S + "writeback.sql", "w") as f:
    for v in out:
        f.write(f"UPDATE custom_investors SET data={q(json.dumps(v, ensure_ascii=False))}, updated_by='research', "
                f"updated_at={int(time.time() * 1000)} WHERE id={q(v['id'])};\n")
print(n, "records updated;",
      sum(1 for v in out if v.get("fund_size_usd")), "with fund size;",
      sum(1 for v in out if v.get("check_avg")), "with check size;",
      sum(1 for v in out if (v.get("best_partner") or {}).get("why_this_partner")), "with ideal partner", file=sys.stderr)
