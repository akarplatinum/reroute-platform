"""Map Sean's LinkedIn connections onto every investor in the raise list.

    python3 -I network_map.py <Connections.csv> <investors.json> <out_dir>

Three kinds of path, strongest first:
  partner     Sean is connected to a partner at the firm (name match, confirmed by company or URL)
  inside      a connection works at the firm (not necessarily a partner)
  founder     a connection founded/runs a company the firm backed (portfolio match)
plus "portfolio" (a connection works at a portfolio company, not as founder) as a weak path.

Company matching is exact on a normalised name, so "Acme Ventures" != "Acme Inc". It misses
renamed firms rather than inventing paths; Muse's portfolio refresh widens it later.
"""
import ast, csv, json, re, sys, unicodedata
from collections import defaultdict

STOP = {"ventures", "venture", "capital", "partners", "partner", "vc", "fund", "funds", "llc", "inc",
        "lp", "ltd", "management", "group", "the", "co", "company", "holdings", "investments", "labs"}
FOUNDER = re.compile(r"\b(founder|co-?founder|ceo|chief executive|president|owner|cto|coo)\b", re.I)


def fold(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]+", " ", s).strip()


def org_key(s):
    words = [w for w in fold(s).split() if w not in STOP]
    k = " ".join(words)
    return k if len(k.replace(" ", "")) >= 3 else ""


def person_key(s):
    words = [w for w in fold(s).split() if len(w) > 1 and w not in {"jr", "sr", "ii", "iii", "phd", "md", "mba", "dr", "mr", "mrs", "ms"}]
    return f"{words[0]} {words[-1]}" if len(words) >= 2 else ""


def lit(v):
    if isinstance(v, str) and v[:1] in "[{":
        try:
            return ast.literal_eval(v)
        except Exception:
            return v
    return v


def li_slug(u):
    m = re.search(r"linkedin\.com/in/([^/?#]+)", u or "", re.I)
    return m.group(1).lower() if m else ""


def load_connections(path):
    with open(path, encoding="utf-8-sig") as f:
        lines = f.read().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("First Name,"))
    return list(csv.DictReader(lines[start:]))


def main(conn_path, inv_path, out_dir):
    conns = load_connections(conn_path)
    by_person, by_org, by_slug = defaultdict(list), defaultdict(list), {}
    for c in conns:
        c["name"] = f"{c['First Name']} {c['Last Name']}".strip()
        if (k := person_key(c["name"])):
            by_person[k].append(c)
        if (k := org_key(c["Company"])):
            by_org[k].append(c)
        if (s := li_slug(c["URL"])):
            by_slug[s] = c

    investors = json.load(open(inv_path))
    rows, counts = [], defaultdict(int)
    for inv in investors:
        firm = inv.get("firm", "")
        backer = any(x in firm.lower() for x in ("1517", "500 global", "500 startups"))
        fk = org_key(firm)
        partners = [lit(inv.get("best_partner"))] + list(lit(inv.get("other_partners")) or [])
        partners = [p for p in partners if isinstance(p, dict) and p.get("name")]
        paths = []
        seen = set()

        for p in partners:
            hit = by_slug.get(li_slug(p.get("linkedin", "")))
            how = "LinkedIn URL"
            if not hit:
                for c in by_person.get(person_key(p["name"]), []):
                    if fk and org_key(c["Company"]) == fk:
                        hit, how = c, "name + company"
                        break
            if hit and hit["URL"] not in seen:
                seen.add(hit["URL"])
                paths.append(("partner", hit, f"{p['name']} ({p.get('title', '')}) matched by {how}"))

        for c in by_org.get(fk, []) if fk else []:
            if c["URL"] not in seen:
                seen.add(c["URL"])
                paths.append(("inside", c, f"works at {firm}"))

        portfolio = lit(inv.get("relevant_portfolio")) or []
        portfolio = portfolio if isinstance(portfolio, list) else [x.strip() for x in str(portfolio).split(";")]
        for co in portfolio:
            for c in by_org.get(org_key(str(co)), []) if org_key(str(co)) else []:
                if c["URL"] in seen:
                    continue
                seen.add(c["URL"])
                kind = "founder" if FOUNDER.search(c["Position"] or "") else "portfolio"
                paths.append((kind, c, f"{c['Position']} at {co}, a {firm} portfolio company"))

        rank = {"partner": 0, "inside": 1, "founder": 2, "portfolio": 3}
        paths.sort(key=lambda p: rank[p[0]])
        best = paths[0][0] if paths else "none"
        counts["backer (connector only)" if backer else best] += 1
        rows.append({
            "investor_id": inv.get("id", ""), "firm": firm, "list": inv.get("tier", ""),
            "is_existing_backer": "yes" if backer else "",
            "best_path_type": best, "paths": len(paths),
            "best_path_person": paths[0][1]["name"] if paths else "",
            "best_path_linkedin": paths[0][1]["URL"] if paths else "",
            "best_path_detail": paths[0][2] if paths else "",
            "all_paths": " | ".join(f"{k}: {c['name']} ({d})" for k, c, d in paths[:8]),
        })

    order = {"partner": 0, "inside": 1, "founder": 2, "portfolio": 3, "none": 4}
    rows.sort(key=lambda r: (r["is_existing_backer"] == "yes", order[r["best_path_type"]], -r["paths"]))
    with open(f"{out_dir}/network_map.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(conns):,} connections vs {len(investors):,} investors")
    for k in ("partner", "inside", "founder", "portfolio", "none", "backer (connector only)"):
        print(f"  {k:24} {counts[k]:5}")


def demo():
    assert org_key("Acme Ventures LLC") == org_key("ACME Capital") == "acme"
    assert org_key("VC") == ""  # too short to trust
    assert person_key("Dr. Jane Q. Doe, PhD") == person_key("Jane Doe")
    assert li_slug("https://www.linkedin.com/in/Jane-Doe-123?x=1") == "jane-doe-123"
    print("ok")


if __name__ == "__main__":
    demo() if sys.argv[1:] == ["--selftest"] else main(*sys.argv[1:4])
