"""Pull the same fields out of an Amazon product page, whichever vendor fetched it.

Six vendors return that page in three different shapes — raw HTML, a vendor-parsed JSON product,
and JSON with the HTML embedded as an escaped string. Comparing them is only meaningful if the
extraction is identical, so it lives here once rather than six times in the adapters.

WHAT IS DELIBERATELY CONSERVATIVE

`amazon_present` is the column `analysis/probe_score.py` calls decisive, because it is binary, does
not drift, and is what the offers pass exists to answer. A false negative there reads an exposed
brand as clean, which is the expensive direction. So it is answered from Amazon's own merchant id
(`ATVPDKIKX0DER`) or an explicit "sold by Amazon" string, and returns **None** rather than 0 when
neither the seller block nor the merchant id could be found at all. An absent seller block is not
evidence that Amazon is absent.

Every field returns None on doubt. A null is not an answer, but an invented number is worse: the
scorer counts nulls separately and reports them, whereas a wrong value is scored as a disagreement
and blamed on the vendor.
"""
from __future__ import annotations

import json
import re

# Amazon.com's own US merchant id. Stable for years and used across this repo.
AMAZON_MERCHANT = "ATVPDKIKX0DER"

BADGE = re.compile(r'a-text-bold\\?">\s*([\d.,]+[KM]?\+?\s*bought[^<\\"]*)', re.I)
BADGE_JSON = re.compile(r'"(?:sales_volume|bought_in_past_month|boughtInPastMonth)"\s*:\s*'
                        r'"?([^",}]+)"?', re.I)

# Price. `priceToPay` is the current live figure; `a-offscreen` is the fallback and appears many
# times per page, so it is only trusted inside a price container.
PRICE_JSON = re.compile(r'"(?:price|current_price|price_to_pay)"\s*:\s*"?\$?([\d,]+\.?\d*)', re.I)
PRICE_HTML = re.compile(
    r'(?:priceToPay|apexPriceToPay|corePrice_feature_div)[\s\S]{0,400}?'
    r'a-offscreen\\?">\s*\$([\d,]+\.?\d*)', re.I)
BUYBOX_JSON = re.compile(r'"(?:price_buybox|buybox_price|buy_box_price)"\s*:\s*"?\$?([\d,]+\.?\d*)',
                         re.I)

MERCHANT_HTML = re.compile(r'"merchantId"\s*:\s*\\?"([A-Z0-9]{10,16})\\?"')
SELLER_ID_JSON = re.compile(r'"seller_id"\s*:\s*"([A-Z0-9]{10,16})"', re.I)
SOLD_BY_HTML = re.compile(r'sellerProfileTriggerId[^>]*>\s*([^<>]{2,80}?)\s*</a>', re.I)
# The tag between "sold by" and the seller name is OPTIONAL. Requiring it (`</?[^>]*>?`) meant the
# plain-text form — which is what the structured vendors return, and what a stripped-down page
# renders — never matched, so `amazon_present` answered None on a listing that plainly says Amazon
# sells it. That is the false-negative direction `probe_score.py` calls the expensive error.
SOLD_BY_AMAZON = re.compile(
    r'(?:Ships from and sold by|Sold by)\s*(?:<[^>]*>\s*)*Amazon\.com', re.I)

BRAND_JSON = re.compile(r'"brand"\s*:\s*"([^"]{1,80})"', re.I)
BRAND_HTML = re.compile(r'id=\\?"bylineInfo\\?"[^>]*>\s*(?:Visit the\s*)?([^<]{1,80}?)'
                        r'(?:\s+Store)?\s*</a>', re.I)

RATING_JSON = re.compile(r'"(?:rating|average_rating|rating_stars)"\s*:\s*"?([\d.]+)', re.I)
RATING_HTML = re.compile(r'([\d.]+)\s*out of 5 stars', re.I)
REVIEWS_JSON = re.compile(r'"(?:reviews_count|review_count|ratings_total)"\s*:\s*"?([\d,]+)', re.I)
# Anchored on Amazon's own review-count element rather than the bare phrase. The unanchored form
# `([\d,]+)\s*(?:ratings|reviews)` matched a "2 ratings" string somewhere in a related-products
# block on a partially-rendered Crawlbase response and reported **2** for a listing with 28,686 —
# a confident wrong number where a null was the honest answer.
REVIEWS_HTML = re.compile(
    r'acrCustomerReviewText\\?"[^>]*>\s*([\d,]+)\s*(?:global\s+)?(?:ratings|reviews)', re.I)

OFFER_COUNT_JSON = re.compile(r'"(?:pricing_count|offer_count|total_offers)"\s*:\s*"?(\d+)', re.I)
OFFER_COUNT_HTML = re.compile(r'(\d+)\s*(?:New)?\s*(?:offers?|sellers?)\s*from', re.I)


def _num(m, cast=float):
    if not m:
        return None
    try:
        return cast(m.group(1).replace(",", "").strip())
    except (ValueError, AttributeError):
        return None


def _cents(m):
    v = _num(m)
    return None if v is None else int(round(v * 100))


def _all_seller_ids(body: str) -> set[str]:
    return set(MERCHANT_HTML.findall(body)) | set(SELLER_ID_JSON.findall(body))


def amazon_present(body: str) -> int | None:
    """1 / 0 / None. None means the page carried no seller information at all.

    Returning 0 there would assert that Amazon is not on a listing we could not read the sellers
    of — the false negative `probe_score.py` calls the expensive error.
    """
    if SOLD_BY_AMAZON.search(body):
        return 1
    ids = _all_seller_ids(body)
    if AMAZON_MERCHANT in ids:
        return 1
    if not ids and not SOLD_BY_HTML.search(body):
        return None
    return 0


def _first(d: dict, *keys, cast=None):
    for k in keys:
        v = d.get(k)
        if v in (None, "", [], {}):
            continue
        if cast is None:
            return v
        try:
            return cast(str(v).replace("$", "").replace(",", "").strip())
        except (ValueError, TypeError):
            continue
    return None


def extract_structured(p: dict) -> dict:
    """Read a vendor's own parsed product object by field name.

    THIS EXISTS BECAUSE REGEX OVER JSON IS WRONG. Oxylabs' `amazon_product` response contains many
    keys whose name contains "price" — shipping, a variant, `price_upper` — and pattern-matching the
    serialised text picked the first one it saw. Measured on B000056W74 the regex path read **$0.99
    and a 5.0 rating** where the real values are $7.48 and 4.7, which would have scored the most
    accurate vendor in the pool as the least. Named lookups cannot make that mistake.
    """
    bb = p.get("buybox")
    bb0 = bb[0] if isinstance(bb, list) and bb and isinstance(bb[0], dict) else {}
    fm = p.get("featured_merchant") if isinstance(p.get("featured_merchant"), dict) else {}
    rank = p.get("sales_rank")
    if isinstance(rank, list) and rank and isinstance(rank[0], dict):
        rank = rank[0].get("rank")

    price = _first(p, "price", "current_price", "price_to_pay", cast=float)
    buybox = _first(bb0, "price", cast=float) or _first(
        p, "price_buybox", "buybox_price", "buy_box_price", cast=float) or price
    sid = _first(fm, "seller_id", "id") or _first(p, "seller_id")
    return {
        "price_cents": None if price is None else int(round(price * 100)),
        "buybox_price_cents": None if buybox is None else int(round(buybox * 100)),
        "buybox_seller": _first(fm, "name") or sid,
        "offer_count": _first(p, "pricing_count", "offer_count", "total_offers", cast=int),
        "sellers": sid,
        "amazon_present": None,          # filled by the caller from the raw body
        "units_bought_raw": _first(p, "sales_volume", "bought_in_past_month"),
        "brand": _first(p, "brand", "manufacturer"),
        "rating": _first(p, "rating", "average_rating", "rating_stars", cast=float),
        "review_count": _first(p, "reviews_count", "review_count", "ratings_total", cast=int),
        "sales_rank": rank,
    }


def extract(body: str) -> dict:
    """Every field `probe_score.py` asks for. Works on raw HTML, escaped HTML and vendor JSON.

    A vendor that already parsed the page is trusted over our regexes — that is the whole reason a
    25KB structured answer is worth more than a 2.7MB one. `amazon_present` is still derived from
    the raw body either way, because it depends on the full seller list rather than on the single
    featured merchant most vendors expose.
    """
    p = structured_hint(body)
    if p:
        out = extract_structured(p)
        out["amazon_present"] = amazon_present(body)
        if not out["units_bought_raw"]:
            m = BADGE.search(body) or BADGE_JSON.search(body)
            out["units_bought_raw"] = m.group(1).strip() if m else None
        return out

    units_m = BADGE.search(body) or BADGE_JSON.search(body)
    units_raw = units_m.group(1).strip() if units_m else None
    # A vendor JSON field can legitimately be the string "null"/"None"; treat that as absent.
    if units_raw and units_raw.lower() in {"null", "none", "false", ""}:
        units_raw = None

    ids = _all_seller_ids(body)
    sold_by = SOLD_BY_HTML.search(body)
    return {
        "price_cents": _cents(PRICE_JSON.search(body) or PRICE_HTML.search(body)),
        "buybox_price_cents": _cents(BUYBOX_JSON.search(body) or PRICE_HTML.search(body)),
        "buybox_seller": (sold_by.group(1).strip() if sold_by
                          else (next(iter(ids)) if len(ids) == 1 else None)),
        "offer_count": _num(OFFER_COUNT_JSON.search(body) or OFFER_COUNT_HTML.search(body), int),
        "sellers": ";".join(sorted(ids)) or None,
        "amazon_present": amazon_present(body),
        "units_bought_raw": units_raw,
        "brand": (lambda m: m.group(1).strip() if m else None)(
            BRAND_JSON.search(body) or BRAND_HTML.search(body)),
        "rating": _num(RATING_JSON.search(body) or RATING_HTML.search(body)),
        "review_count": _num(REVIEWS_JSON.search(body) or REVIEWS_HTML.search(body), int),
    }


def structured_hint(body: str) -> dict | None:
    """If the vendor already parsed the page, prefer its fields over our regexes.

    Decodo and Oxylabs both return a real product object; reading `results[0].content.results`
    beats pattern-matching their JSON, and it is what makes their 25KB answer worth more than a
    2.7MB page. Returns None when the body is not one of those shapes.
    """
    try:
        d = json.loads(body)
    except Exception:
        return None
    node = d
    for path in (("results", 0, "content", "results"), ("results", 0, "content"),
                 ("results", 0), ("content",)):
        cur = node
        try:
            for p in path:
                cur = cur[p]
            if isinstance(cur, dict) and ("asin" in cur or "title" in cur or "price" in cur):
                return cur
        except (KeyError, IndexError, TypeError):
            continue
    return None
