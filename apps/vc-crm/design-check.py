#!/usr/bin/env python3
"""Design-system guard for the CRM surfaces. Exit non-zero on any violation.

    python3 design-check.py

Adapted from the RER-909 design package's `check.py`, which contributed the two
lessons that matter here:

  · the rule cannot be a grep. It shipped as `grep -n '#[0-9a-fA-F]\\{6\\}'`,
    which matches six-digit hex only — it reported zero literals in a file with
    `color:#fff` in it, and could never catch `rgb()` or `hsl()` at all. A check
    that cannot fail is worse than no check, because it converts an unverified
    rule into a believed one.
  · named colours must be scoped to declarations. Scanning the whole file for the
    word "green" flagged the brand name "Simple Green" and prose about what the
    colours mean. A guard that fires on prose is a guard somebody switches off.

Two checks:

  1. literal colours below the token layer
  2. contrast — small text against every ground it actually sits on, WCAG 2.2 AA

There is deliberately no dark theme: light only, by decision. The three-block
parity check that used to live here went with it. If a dark palette is ever
specified, it needs its own values per token — a light palette cannot be
inverted, because coral on paper and coral on night are different decisions.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGES = [HERE / "public" / "index.html", HERE / "public" / "portal.html",
         HERE / "public" / "login.html"]   # login is the first screen anyone sees;
                                           # leaving it out is how it drifted onto an
                                           # old palette while its own comment claimed
                                           # it was "lifted from index.html"
SPLIT = "\n*{box-sizing:border-box}"          # end of the token layer in every page

HEX = r"#[0-9a-fA-F]{3}\b|#[0-9a-fA-F]{6}\b"
FUNC = r"\b(?:rgba?|hsla?)\s*\([^)]*\)"
# A named colour only counts when it stands alone. Without the hyphen guards this
# fires on `var(--green)`, on the token name `--red` and on `white-space:nowrap` —
# 70 false positives on this codebase, every one of them correct CSS. Same failure
# the source package hit on the brand name "Simple Green": a guard that cries wolf
# is a guard somebody deletes.
NAMED = (r"(?<![-\w])(?:aqua|black|blue|fuchsia|gray|grey|green|lime|maroon|navy|olive|orange|"
         r"purple|red|silver|teal|white|yellow)(?![-\w])")
COLOUR = re.compile(rf"(?:{HEX})|(?:{FUNC})|(?:{NAMED})")
TOKEN_REF = re.compile(r"var\(\s*--[a-z0-9-]+\s*\)|--[a-z0-9-]+")
CSS_COMMENT = re.compile(r"/\*.*?\*/", re.S)      # prose, even when it sits inside <style>

# Small text, and the grounds it is actually painted on. Metadata is 11–12px per
# the design system §07, so AA is 4.5:1 — not the 3:1 large-text threshold.
PAIRS = [("--muted", "--surface"), ("--muted", "--surface2"), ("--muted", "--bg"),
         ("--ink2", "--surface"), ("--ink", "--bg"),
         ("--brand", "--surface"), ("--brand", "--bg"),
         ("--rail-muted", "--side"), ("--rail-ink2", "--side"), ("--rail-danger", "--side"),
         ("--on-fill", "--brand"), ("--on-fill", "--brand-d"),
         ("--on-fill", "--green"), ("--on-fill", "--red"), ("--on-fill", "--amber"),
         ("--on-fill", "--score-1"), ("--on-fill", "--score-2"),
         ("--on-fill", "--score-3"), ("--on-fill", "--score-4")]


def lin(c: float) -> float:
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(h: str) -> float:
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def block(css: str, opener: str) -> dict:
    """`--name: value` pairs from one rule block, comments stripped."""
    i = css.find(opener)
    if i < 0:
        return {}
    body = css[i + len(opener): css.index("}", i + len(opener))]
    body = re.sub(r"/\*.*?\*/", "", body, flags=re.S)
    return dict(re.findall(r"(--[a-z0-9-]+)\s*:\s*([^;]+);", body))


def style_spans(text: str) -> list[tuple[int, int]]:
    """Only inside <style> or a style="…" attribute is a colour word a declaration."""
    spans = [m.span(1) for m in re.finditer(r"<style\b[^>]*>(.*?)</style>", text, re.S | re.I)]
    spans += [m.span(2) for m in re.finditer(r"""\bstyle\s*=\s*(["'])(.*?)\1""", text, re.S | re.I)]
    return spans


def check(page: Path) -> list[str]:
    text = page.read_text()
    head, rest = text.split(SPLIT, 1)
    tag = page.name
    bad = []

    offset = len(head) + len(SPLIT)
    spans = style_spans(text)
    # Blank out token references first, keeping length so offsets stay true. A token
    # name is not a colour literal however much it reads like one.
    blank = lambda m: " " * len(m.group(0))
    scan = CSS_COMMENT.sub(blank, TOKEN_REF.sub(blank, rest))
    for m in COLOUR.finditer(scan):
        at = offset + m.start()
        if not any(a <= at < b for a, b in spans):
            continue                                   # prose or data, not a declaration
        line = text.count("\n", 0, at) + 1
        bad.append(f"{tag}:{line}  literal colour {m.group(0)!r} below the token layer")

    tok = block(head, ":root{")

    for ink, ground in PAIRS:
        a, b = tok.get(ink, "").strip(), tok.get(ground, "").strip()
        if not (a.startswith("#") and b.startswith("#")):
            continue
        r = contrast(a, b)
        if r < 4.5:
            bad.append(f"{tag}  {ink} on {ground}: {r:.2f}:1 (AA wants 4.5:1)")
    return bad


if __name__ == "__main__":
    fails = [f for p in PAGES for f in check(p)]
    for f in fails:
        print("FAIL " + f)
    print(f"\n{len(fails)} violation(s) across {len(PAGES)} page(s)")
    sys.exit(1 if fails else 0)
