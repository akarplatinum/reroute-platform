"""Research fund size, check size and the ideal ReRoute partner for sourced VC CRM investors.

Search = Exa (keys in catalogs/.keys.json), reasoning = Claude on Bedrock (AWS credits).
Resumable: every firm lands as one line in the ledger; a re-run skips ids already there.

    python3 research_bedrock.py --input sourced_investors.json --ledger sourced_profiles.jsonl --limit 5
"""
import argparse, concurrent.futures as cf, json, os, sys, threading, time
from urllib.parse import urlparse

import html as htmllib, re
import boto3, requests
from botocore.config import Config
try:
    from curl_cffi import requests as creq
except ImportError:
    creq = None

KEYS = json.load(open(os.path.expanduser("~/reroute-keepa/catalogs/.keys.json")))
EXA_KEYS = [KEYS[k] for k in ("EXA_02", "EXA_03") if KEYS.get(k)]
MODELS = ["us.anthropic.claude-sonnet-4-6", "global.anthropic.claude-sonnet-4-6",
          "us.anthropic.claude-sonnet-4-5-20250929-v1:0", "global.anthropic.claude-sonnet-4-5-20250929-v1:0"]
BR = boto3.client("bedrock-runtime", region_name="us-east-1",
                  config=Config(retries={"max_attempts": 6, "mode": "adaptive"}, read_timeout=300))
dead_models, dead_keys, lock = set(), set(), threading.Lock()

REROUTE = ("ReRoute is marketplace workflow software for consumer brands: it recaptures the margin that "
           "third-party resellers take on a brand's Amazon, Walmart and eBay sales. It is raising a $3M seed.")

num = {"type": ["number", "null"]}
SCHEMA = {"type": "object", "properties": {
    "latest_fund_usd": {**num, "description": "Size of the most recent fund in USD."},
    "latest_fund_name": {"type": "string"},
    "latest_fund_year": num,
    "aum_usd": {**num, "description": "Total AUM in USD if stated separately."},
    "fund_size_evidence": {"type": "string", "description": "What the source said about size, with the source."},
    "check_min_usd": num, "check_max_usd": num,
    "check_avg_usd": {**num, "description": "Typical first check; midpoint if only a range is stated."},
    "check_evidence": {"type": "string"},
    "leads_rounds": {"type": ["boolean", "null"]},
    "ideal_partner": {"type": "object", "properties": {
        "name": {"type": "string"}, "title": {"type": "string"},
        "why": {"type": "string", "description": "One sentence on why they fit ReRoute."},
        "linkedin": {"type": "string"}},
        "required": ["name", "title", "why", "linkedin"]},
    "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
    "sources": {"type": "array", "items": {"type": "string"}},
    "notes": {"type": "string", "description": "Wind-down, rebrand, wrong-firm doubts, etc."}},
    "required": ["latest_fund_usd", "latest_fund_name", "latest_fund_year", "aum_usd", "fund_size_evidence",
                 "check_min_usd", "check_max_usd", "check_avg_usd", "check_evidence", "leads_rounds",
                 "ideal_partner", "confidence", "sources", "notes"]}

SYSTEM = ("You research venture capital firms from the search results provided and report only what those "
          "results actually say. Never estimate a fund size or check size, and never invent a partner: use null "
          "or empty strings when the results do not establish a fact, with confidence 'low'. Firms share names; "
          "if the results may be about a different firm, say so in notes. The ideal partner must be someone the "
          "results show currently at this firm.")


def exa(query, domain=None, n=5):
    body = {"query": query, "numResults": n, "type": "auto", "contents": {"text": {"maxCharacters": 2500}}}
    if domain:
        body["includeDomains"] = [domain]
    for key in EXA_KEYS:
        if key in dead_keys:
            continue
        r = requests.post("https://api.exa.ai/search", headers={"x-api-key": key}, json=body, timeout=60)
        if r.status_code in (401, 402, 403):
            with lock:
                dead_keys.add(key)
            continue
        r.raise_for_status()
        return r.json().get("results", [])
    raise RuntimeError("every Exa key is out of credit")


# --- direct lane: no search vendor. The firm's own site (box first, Cloudflare Worker when the
# box is refused) plus SEC EDGAR Form D filings, which state what a US fund set out to raise.
CF_FETCH = "https://vc-fetch.reroute-f61.workers.dev/"
CF_KEY_FILE = os.path.expanduser("~/vc-research/.fetch_key")
CF_KEY = open(CF_KEY_FILE).read().strip() if os.path.exists(CF_KEY_FILE) else None
SEC = {"User-Agent": "ReRoute research sean@getreroute.com"}
sec_lock, sec_last = threading.Lock(), [0.0]
lanes = {"box": 0, "cf": 0, "none": 0}
SUBPAGE = re.compile(r"team|people|partner|about|portfolio|companies|invest|approach", re.I)


def page_text(raw):
    raw = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", raw)
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"(?s)<[^>]+>", " ", raw))).strip()


def fetch(url):
    """Returns (html, lane) or (None, None). A page under 500 chars of text counts as refused."""
    try:
        r = (creq.get(url, impersonate="chrome", timeout=25) if creq
             else requests.get(url, timeout=25, headers={"User-Agent": "Mozilla/5.0"}))
        if r.status_code == 200 and len(page_text(r.text)) > 500:
            return r.text, "box"
    except Exception:
        pass
    if CF_KEY:
        try:
            r = requests.get(CF_FETCH, params={"u": url}, headers={"x-key": CF_KEY}, timeout=40)
            if r.status_code == 200 and len(page_text(r.text)) > 500:
                return r.text, "cf"
        except Exception:
            pass
    return None, None


def sec_get(url, **kw):
    with sec_lock:   # SEC allows 10 req/s; stay well under
        wait = sec_last[0] + 0.25 - time.time()
        if wait > 0:
            time.sleep(wait)
        sec_last[0] = time.time()
    return requests.get(url, headers=SEC, timeout=30, **kw)


def edgar(firm):
    core = re.sub(r"(?i)\b(ventures?|capital|partners|vc|fund|management|llc|inc|group)\b", "", firm).strip(" ,.&")
    if len(core) < 3:
        core = firm
    try:
        hits = sec_get("https://efts.sec.gov/LATEST/search-index", params={"q": f'"{firm}"', "forms": "D"}).json()["hits"]["hits"]
    except Exception:
        return ""
    hits = [h for h in hits if core.lower() in " ".join(h["_source"].get("display_names", [])).lower()]
    hits.sort(key=lambda h: h["_source"].get("file_date", ""), reverse=True)
    out, seen = [], set()
    for h in hits:
        cik = h["_source"]["ciks"][0]
        if cik in seen:   # one filing per fund entity, the latest
            continue
        seen.add(cik)
        adsh, fn = h["_id"].split(":")
        url = f"https://www.sec.gov/Archives/edgar/data/{cik.lstrip('0')}/{adsh.replace('-', '')}/{fn}"
        try:
            x = sec_get(url).text
        except Exception:
            continue
        f = {t: (m.group(1).strip() if (m := re.search(f"<{t}>(.*?)</{t}>", x, re.S)) else "")
             for t in ("entityName", "totalOfferingAmount", "totalAmountSold", "investmentFundType")}
        out.append(f'{f["entityName"]} · filed {h["_source"].get("file_date")} · type {f["investmentFundType"]} · '
                   f'offering ${f["totalOfferingAmount"]} · sold ${f["totalAmountSold"]} · {url}')
        if len(out) == 5:
            break
    return ("SEC EDGAR Form D filings (offering = what the fund set out to raise; 'Indefinite' means unstated):\n"
            + "\n".join(out)) if out else ""


def gather_direct(v):
    site = v.get("website") or ""
    if site and "://" not in site:
        site = "https://" + site
    parts = []
    if site:
        home, lane = fetch(site)
        lanes[lane or "none"] += 1
        if home:
            parts.append(f"URL: {site}\n{page_text(home)[:5000]}")
            d = domain_of(site)
            links = []
            for href in re.findall(r'href="([^"#]+)"', home):
                full = requests.compat.urljoin(site, href)
                if domain_of(full) == d and SUBPAGE.search(urlparse(full).path) and full not in links:
                    links.append(full)
            for u in links[:4]:
                t, _ = fetch(u)
                if t:
                    parts.append(f"URL: {u}\n{page_text(t)[:4000]}")
    e = edgar(v["firm"])
    if e:
        parts.append(e)
    if not parts:
        raise RuntimeError("nothing fetched: site refused on every lane and no EDGAR filing")
    return "\n\n---\n\n".join(parts)


def domain_of(url):
    h = urlparse(url if "://" in (url or "") else "http://" + (url or "")).netloc.lower()
    return h[4:] if h.startswith("www.") else h


def gather(v):
    d = domain_of(v.get("website", ""))
    res = exa(f'{v["firm"]} venture capital fund size typical check size')
    if d:
        res += exa(f'{v["firm"]} team partners investment focus', domain=d, n=4)
    seen, out = set(), []
    for r in res:
        if r.get("url") in seen:
            continue
        seen.add(r.get("url"))
        out.append(f'URL: {r.get("url")}\nTITLE: {r.get("title")}\n{(r.get("text") or "")[:2500]}')
    return "\n\n---\n\n".join(out)


def ask(v, pages):
    bp = v.get("best_partner") or {}
    prompt = (f'Firm: {v["firm"]}\nWebsite: {v.get("website","")}\nHQ: {v.get("hq","")}\n'
              f'Stages: {", ".join(v.get("stages") or [])}\nListed contact: {bp.get("name","")}\n'
              f'Description: {v.get("thesis","")}\n\nSOURCES:\n{pages}\n\n'
              f"Record the most recent fund size (and AUM), typical first check size (min/max/average) and whether "
              f"they lead rounds. Then pick the single current investing partner best matched to ReRoute: {REROUTE} "
              f"Prefer partners covering commerce, retail, marketplaces, consumer brands or B2B SaaS. "
              f"Call save_profile once.")
    tool = {"tools": [{"toolSpec": {"name": "save_profile", "description": "Save the researched profile.",
                                    "inputSchema": {"json": SCHEMA}}}],
            "toolChoice": {"tool": {"name": "save_profile"}}}
    for m in MODELS:
        if m in dead_models:
            continue
        try:
            r = BR.converse(modelId=m, system=[{"text": SYSTEM}],
                            messages=[{"role": "user", "content": [{"text": prompt}]}],
                            inferenceConfig={"maxTokens": 2000}, toolConfig=tool)
        except BR.exceptions.ThrottlingException as e:
            if "per day" in str(e).lower():
                with lock:
                    dead_models.add(m)
                continue
            raise
        for b in r["output"]["message"]["content"]:
            if "toolUse" in b:
                return b["toolUse"]["input"], m, r["usage"]
        raise RuntimeError("no tool call")
    raise RuntimeError("every Bedrock model is capped today")


def done_ids(path):
    ids = set()
    if os.path.exists(path):
        for ln in open(path):
            try:
                row = json.loads(ln)
                if not row.get("error"):
                    ids.add(row["id"])
            except Exception:
                pass
    return ids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--direct", action="store_true", help="firm site + EDGAR instead of Exa search")
    a = ap.parse_args()
    recs = json.load(open(a.input))
    skip = done_ids(a.ledger)
    queue = [v for v in recs if v["id"] not in skip]
    if a.limit:
        queue = queue[:a.limit]
    print(f"{len(recs)} firms · {len(skip)} done · {len(queue)} to research", file=sys.stderr, flush=True)
    out = open(a.ledger, "a")
    stats = {"ok": 0, "fail": 0, "in": 0, "out": 0}

    def one(v):
        t0 = time.time()
        try:
            prof, model, use = ask(v, (gather_direct if a.direct else gather)(v))
            row = {"id": v["id"], "firm": v["firm"], **prof, "_model": model, "_at": int(time.time())}
            with lock:
                out.write(json.dumps(row) + "\n"); out.flush()
                stats["ok"] += 1; stats["in"] += use["inputTokens"]; stats["out"] += use["outputTokens"]
            size = f'${prof["latest_fund_usd"]/1e6:.0f}M' if prof.get("latest_fund_usd") else "—"
            chk = f'${prof["check_avg_usd"]/1e3:.0f}K' if prof.get("check_avg_usd") else "—"
            p = (prof.get("ideal_partner") or {}).get("name") or "—"
            print(f'[{stats["ok"]+stats["fail"]}/{len(queue)}] {v["firm"]}: fund {size} · check {chk} · {p} · '
                  f'{prof.get("confidence")} · {time.time()-t0:.0f}s', file=sys.stderr, flush=True)
        except Exception as e:
            with lock:
                out.write(json.dumps({"id": v["id"], "firm": v["firm"], "error": str(e)[:300]}) + "\n"); out.flush()
                stats["fail"] += 1
            print(f'[{stats["ok"]+stats["fail"]}/{len(queue)}] {v["firm"]}: FAILED {str(e)[:200]}', file=sys.stderr, flush=True)

    with cf.ThreadPoolExecutor(a.concurrency) as ex:
        list(ex.map(one, queue))
    cost = stats["in"] / 1e6 * 3 + stats["out"] / 1e6 * 15   # Sonnet list rate; billed to AWS credits
    print(f'done: {stats["ok"]} ok, {stats["fail"]} failed · {stats["in"]:,} in / {stats["out"]:,} out · '
          f'~${cost:.2f} Bedrock' + (f' · site lanes {lanes}' if a.direct else f' + ~{2*(stats["ok"]+stats["fail"])} Exa searches'),
          file=sys.stderr)


if __name__ == "__main__":
    main()
