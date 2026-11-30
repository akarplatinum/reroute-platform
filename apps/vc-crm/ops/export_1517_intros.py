#!/usr/bin/env python3
"""Export the 1517 intro board from the live CRM to CSV + XLSX.

One row per (fund, 1517 connector) — the same set the 1517 portal shows, built
the same way the Worker builds it: a connection belongs to the 1517 umbrella
when the firm in its parentheses normalises to "1517" (worker.js orgKey /
umbrellaFor). Answers come from `portal_claims`, intro state from `intros`;
fund detail is joined from data/vcs.json by deal id.

The workbook is two sheets. "Intros" is the working list: who to ask, the fund,
the partner to aim at, and a column to write in. "Detail" holds every field
behind it for when a row needs looking up. Columns
that carry one value for every row (tie strength, deal stage) are left out of
both — a constant is not a column.

Run from the repo root:  python3 ops/export_1517_intros.py
"""

import csv, json, os, re, subprocess, sys, unicodedata
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ACCOUNT = "497d1738b55a4a5f60fb912546dc6973"   # sean@getreroute.com
DB = "reroute-vc-crm-db"
OUT = os.path.join(ROOT, "exports")

# The order Sean named them in the ask email; anyone new sorts after.
CONNECTOR_ORDER = ["zak slayback", "danielle strachman", "stacey", "alexander schwarzkopf", "nick arnett"]

# The working sheet, and the CSV: what you need to chase an intro, nothing else.
SIMPLE = ["Person at 1517", "Fund", "Who to ask for", "Brief link", "Notes"]

# Everything, for the Detail sheet.
FULL = ["Person at 1517", "Fund", "Type", "Relationship", "Answer", "Answered", "Their note",
        "Intro state", "Fit", "Structural", "Researcher", "Best partner", "Partner title",
        "Partner LinkedIn", "HQ", "Stages", "Check size", "Leads", "Sectors", "Website",
        "Why this fund", "Thesis", "Partner focus", "Other partners", "Conflicts", "Brief link", "Deal id"]

ORG_NOISE = re.compile(r"\b(fund|funds|ventures|venture|capital|partners|holdings|group|labs|management|vc|llc|lp|inc|co|the)\b")


def person_key(s):
    s = unicodedata.normalize("NFKD", str(s or ""))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"\([^)]*\)", " ", s).lower()
    s = re.sub(r"[^a-z0-9 ]+", "", s)
    return re.sub(r"\s+", " ", s).strip()


def org_key(s):
    base = person_key(str(s or "").replace("(", " ").replace(")", " "))
    stripped = re.sub(r"\s+", " ", ORG_NOISE.sub(" ", base)).strip()
    return stripped or base


def org_from_name(s):
    m = re.search(r"\(([^)]*)\)", str(s or ""))
    return m.group(1).strip() if m else ""


def bare_name(s):
    return re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", " ", str(s or ""))).strip()


def d1(sql):
    """Query the live D1 and return rows. JSON only — never text-parse a dump."""
    env = dict(os.environ, CLOUDFLARE_ACCOUNT_ID=ACCOUNT)
    p = subprocess.run(
        ["npx", "wrangler", "d1", "execute", DB, "--remote", "-c", "wrangler.toml", "--json", "--command", sql],
        cwd=ROOT, env=env, capture_output=True, text=True,
    )
    try:
        body = json.loads(p.stdout)
    except json.JSONDecodeError:
        sys.exit(f"d1 query failed:\n{p.stdout}\n{p.stderr}")
    if isinstance(body, dict) and body.get("error"):
        sys.exit(f"d1 query failed: {json.dumps(body['error'])}")
    return body[0]["results"]


def day(t):
    return datetime.fromtimestamp(int(t) / 1000, timezone.utc).strftime("%Y-%m-%d") if t else ""


ANSWERS = {"can_intro": "Yes, can intro", "already_know": "Already knows them",
           "pass": "Not a fit", "done": "Done"}


def collect():
    deals = d1("SELECT id, stage, notes, data FROM deals")
    intros = d1("SELECT deal_id, connector_key, state, note, sent_at, replied_at, landed_at FROM intros")
    portals = d1("SELECT token, name, org, umbrella, display FROM portals")
    portal = next((p for p in portals if org_key(p["org"] or p["name"]) == "1517"), None)
    claims = d1(f"SELECT deal_id, status, note, ts FROM portal_claims WHERE token = '{portal['token']}'") if portal else []

    vcs = {v["id"]: v for v in json.load(open(os.path.join(ROOT, "data", "vcs.json")))}
    intro_by = {(i["deal_id"], i["connector_key"]): i for i in intros}
    claim_by = {c["deal_id"]: c for c in claims}

    rows, flags = [], []
    for d in deals:
        for c in (json.loads(d["data"] or "{}").get("connections") or []):
            name = (c.get("name") or "").strip()
            if org_key(org_from_name(name)) != "1517":
                continue
            v = vcs.get(d["id"], {})
            if not v:
                flags.append(f"{d['id']}: on a 1517 connection but missing from vcs.json")
            bp = v.get("best_partner") or {}
            intro = intro_by.get((d["id"], person_key(name)), {})
            claim = claim_by.get(d["id"], {})
            rows.append({
                "Person at 1517": bare_name(name),
                # The partner's private brief, minted by the CRM once the intro is agreed. Blank until then.
                "Brief link": json.loads(d["data"] or "{}").get("brief_url") or "",
                "Fund": v.get("firm", d["id"]),
                "Type": v.get("type") or "",
                "Relationship": (c.get("relation") or "").strip(),
                "Answer": ANSWERS.get(claim.get("status"), "No answer yet"),
                "Answered": day(claim.get("ts")),
                "Their note": claim.get("note") or "",
                "Intro state": intro.get("state") or "not started",
                "Fit": v.get("fit_score"),
                "Structural": v.get("structural_score"),
                "Researcher": v.get("researcher_score"),
                "Best partner": bp.get("name") or "",
                "Partner title": bp.get("title") or "",
                "Partner LinkedIn": bp.get("linkedin") or "",
                "HQ": v.get("hq") or "",
                "Stages": ", ".join(v.get("stages") or []),
                "Check size": v.get("check_size") or "",
                "Leads": {True: "Yes", False: "No"}.get(v.get("leads_rounds"), ""),
                "Sectors": ", ".join(v.get("category") or []),
                "Website": v.get("website") or "",
                "Why this fund": v.get("fit_rationale") or "",
                "Thesis": v.get("thesis") or "",
                "Partner focus": bp.get("focus") or "",
                "Other partners": "; ".join(
                    f"{p.get('name','')} ({p.get('title','')})".strip() for p in (v.get("other_partners") or [])),
                "Conflicts": "; ".join(v.get("conflicts") or []),
                "Deal id": d["id"],
            })

    def sort_key(r):
        k = person_key(r["Person at 1517"])
        rank = CONNECTOR_ORDER.index(k) if k in CONNECTOR_ORDER else len(CONNECTOR_ORDER)
        return (rank, k, -(r["Fit"] or 0), r["Fund"].lower())

    rows.sort(key=sort_key)

    # Things a reader should not have to notice for themselves.
    seen = {}
    for r in rows:
        seen.setdefault(r["Fund"], []).append(r["Person at 1517"])
    for fund, who in seen.items():
        if len(who) > 1:
            flags.append(f"{fund}: two paths in ({', '.join(who)}) — one fund, two rows")
    for r in rows:
        rel = r["Relationship"]
        if rel and person_key(rel) not in ("vc", "my vc", "my investor", "friend", "founder"):
            flags.append(f"{r['Fund']}: relationship field reads \"{rel}\" — looks like a note, not a relationship")
    return rows, flags, portal


def short_why(text):
    """The first sentence of the rationale, which is the part that is the reason.
    A very short opener ("Medium fit.") is a verdict, not a reason, so it keeps
    the sentence after it as well."""
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", t)
    out = parts[0] if parts else ""
    if len(out) < 60 and len(parts) > 1:
        out = out + " " + parts[1]
    return out


def who_to_ask(r):
    """An angel is their own fund, so naming them twice on one line says nothing."""
    bp, fund = r["Best partner"], r["Fund"]
    if not bp:
        return "No partner researched yet"
    if bp.lower() in fund.lower():
        return "Direct (angel)"
    return bp


def simplify(rows):
    out = []
    for r in rows:
        out.append({
            "Person at 1517": r["Person at 1517"],
            "Fund": r["Fund"],
            "Who to ask for": who_to_ask(r),
            "Brief link": r["Brief link"],
            "Notes": r["Their note"] or "",
        })
    return out


def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


# ---- the spreadsheet ----

INK = "1A1A1A"
HEAD_BG = "22303D"
GROUP_TINT = ["FFFFFF", "F1F4F8"]   # alternating person blocks
RULE = "D5DBE3"
LINK = "1155CC"

SIMPLE_WIDTH = {"Person at 1517": 22, "Fund": 34, "Who to ask for": 28, "Brief link": 52, "Notes": 76}
FULL_WIDTH = {"Person at 1517": 20, "Fund": 28, "Type": 10, "Relationship": 14, "Answer": 15,
              "Answered": 11, "Their note": 22, "Intro state": 12, "Fit": 6, "Structural": 10,
              "Researcher": 11, "Best partner": 20, "Partner title": 30, "Partner LinkedIn": 32,
              "HQ": 20, "Stages": 20, "Check size": 30, "Leads": 7, "Sectors": 30, "Website": 26,
              "Why this fund": 60, "Thesis": 60, "Partner focus": 38, "Other partners": 38,
              "Conflicts": 32, "Brief link": 52, "Deal id": 14}
CENTRED = {"Fit", "Structural", "Researcher", "Leads", "Type", "Answered", "Intro state"}


def style_header(ws, cols, row=1):
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    for i, c in enumerate(cols, 1):
        cell = ws.cell(row=row, column=i, value=c)
        cell.font = Font(bold=True, size=10, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=HEAD_BG)
        cell.alignment = Alignment(horizontal="center" if c in CENTRED else "left",
                                   vertical="center", wrap_text=True)
        cell.border = Border(bottom=Side(style="thin", color=HEAD_BG))
    ws.row_dimensions[row].height = 26


def write_xlsx(path, rows, flags, portal):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    simple = simplify(rows)
    wb = Workbook()

    # ---- sheet 1: the working list ----
    ws = wb.active
    ws.title = "Intros"
    style_header(ws, SIMPLE)
    thin = Side(style="thin", color=RULE)
    med = Side(style="medium", color="A9B3C0")

    shade, group = -1, None
    for n, r in enumerate(simple):
        row = 2 + n
        new_group = r["Person at 1517"] != group
        if new_group:
            group, shade = r["Person at 1517"], shade + 1
        for i, c in enumerate(SIMPLE, 1):
            cell = ws.cell(row=row, column=i, value=r[c] if r[c] != "" else None)
            cell.fill = PatternFill("solid", fgColor=GROUP_TINT[shade % 2])
            cell.font = Font(size=10, color=INK, bold=(c == "Fund"))
            cell.alignment = Alignment(horizontal="center" if c in CENTRED else "left",
                                       vertical="center" if c in CENTRED else "top",
                                       wrap_text=c not in CENTRED)
            cell.border = Border(top=med if new_group and n else thin,
                                 bottom=thin, left=thin, right=thin)
        link = rows[n]["Website"]
        if link:
            fc = ws.cell(row=row, column=SIMPLE.index("Fund") + 1)
            fc.hyperlink = link
            fc.font = Font(size=10, bold=True, color=LINK, underline="single")

    last = 1 + len(simple)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(SIMPLE))}{last}"
    for c, w in SIMPLE_WIDTH.items():
        ws.column_dimensions[get_column_letter(SIMPLE.index(c) + 1)].width = w
    for r in range(2, last + 1):
        ws.row_dimensions[r].height = 22

    ws.sheet_view.showGridLines = False
    ws.print_title_rows = "1:1"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    # ---- sheet 2: everything behind it ----
    d = wb.create_sheet("Detail")
    style_header(d, FULL)
    for n, r in enumerate(rows):
        for i, c in enumerate(FULL, 1):
            cell = d.cell(row=2 + n, column=i, value=r[c] if r[c] != "" else None)
            cell.font = Font(size=10, color=INK)
            cell.alignment = Alignment(horizontal="center" if c in CENTRED else "left",
                                       vertical="top", wrap_text=c not in CENTRED)
            cell.border = Border(bottom=Side(style="thin", color=RULE))
        for c in ("Website", "Partner LinkedIn"):
            v = r[c]
            if v:
                cell = d.cell(row=2 + n, column=FULL.index(c) + 1)
                cell.hyperlink = v
                cell.font = Font(size=10, color=LINK, underline="single")
    d.freeze_panes = "C2"
    d.auto_filter.ref = f"A1:{get_column_letter(len(FULL))}{1 + len(rows)}"
    for c, w in FULL_WIDTH.items():
        d.column_dimensions[get_column_letter(FULL.index(c) + 1)].width = w
    d.sheet_view.showGridLines = False

    read_me(wb, rows, flags, portal)
    wb.save(path)


def read_me(wb, rows, flags, portal):
    from openpyxl.styles import Alignment, Font, PatternFill
    ws = wb.create_sheet("Read me")
    link = f"https://reroute-vc-crm.pages.dev/p/{portal['token']}" if portal else ""
    people = {}
    for r in rows:
        people.setdefault(r["Person at 1517"], []).append(r)
    answered = sum(1 for r in rows if r["Answer"] != "No answer yet")

    def head(t):
        ws.append([])
        ws.append([t])
        c = ws.cell(row=ws.max_row, column=1)
        c.font = Font(bold=True, size=11, color="FFFFFF")
        for i in (1, 2):
            ws.cell(row=ws.max_row, column=i).fill = PatternFill("solid", fgColor=HEAD_BG)

    ws.append(["1517 intro board"])
    ws.cell(row=1, column=1).font = Font(bold=True, size=14, color=INK)
    ws.append([f"{len(rows)} asks, {len({r['Fund'] for r in rows})} funds, "
               f"{len(people)} people at 1517, {answered} answered so far."])

    head("Who has what")
    for who, rs in people.items():
        ws.append([who, f"{len(rs)} funds, top fit {max(x['Fit'] or 0 for x in rs)}"])

    head("How to use it")
    for a, b in [
        ("Intros", "the working list, best fit first inside each person. Filter by person and write what happens in Notes."),
        ("Detail", "the same rows with every field: partner title and LinkedIn, HQ, stages, sectors, thesis, conflicts, deal id."),
        ("Order", "each person's funds run best fit first. The score itself, the check size and the reason live on Detail."),
        ("Who to ask for", "the partner to be introduced to. 'Direct (angel)' means the fund is one person, so the intro is to them."),
        ("Board", link),
        ("Rebuild", "python3 ops/export_1517_intros.py"),
    ]:
        ws.append([a, b])

    if flags:
        head("Worth a look")
        for f in flags:
            ws.append(["", f])

    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 104
    for r in ws.iter_rows(min_col=1, max_col=2):
        if r[0].value and r[0].row > 2 and not r[0].fill.fgColor.rgb.endswith(HEAD_BG):
            r[0].font = Font(bold=True, color=INK)
        r[1].alignment = Alignment(wrap_text=True, vertical="top")
    ws.sheet_view.showGridLines = False


def main():
    rows, flags, portal = collect()
    os.makedirs(OUT, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d")
    write_csv(os.path.join(OUT, f"1517-intros-{stamp}.csv"), simplify(rows), SIMPLE)
    write_csv(os.path.join(OUT, f"1517-intros-detail-{stamp}.csv"), rows, FULL)
    write_xlsx(os.path.join(OUT, f"1517-intros-{stamp}.xlsx"), rows, flags, portal)
    json.dump(rows, open(os.path.join(OUT, f"1517-intros-{stamp}.json"), "w"), indent=1)
    print(f"{len(rows)} rows: {len(SIMPLE)} columns on Intros, {len(FULL)} on Detail")
    for f in flags:
        print("  flag:", f)
    print(os.path.join(OUT, f"1517-intros-{stamp}.xlsx"))


if __name__ == "__main__":
    main()
