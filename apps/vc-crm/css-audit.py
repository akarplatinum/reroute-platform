#!/usr/bin/env python3
"""CSS audit for the single-file surfaces. Reports; does not change anything.

Written after a real bug: `@media(max-width:820px){ .side{display:none} }` was
silently defeated by a plain `.side{…display:flex…}` three rules below it, at
equal specificity and later in the sheet. The rail was never hidden and mobile
had been broken for the life of the file. Nothing flagged it, because the CSS is
valid — it is only *ordered* wrong.

So the checks here are the ones a validator cannot do:

  1. media-query overrides   a declaration inside @media undone by a later
                             plain rule of equal-or-higher specificity
  2. dangling tokens         var(--x) with no declaration in the token layer
  3. orphan tokens           declared and never referenced
  4. duplicate declarations  the same property set twice in one rule
  5. dead selectors          class rules matching nothing in markup or script
  6. !important              each one is a lost specificity argument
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


def specificity(sel: str) -> tuple[int, int, int]:
    """(ids, classes+attrs+pseudo-classes, elements). Good enough for this sheet."""
    s = re.sub(r"::[a-z-]+", " ", sel)
    ids = len(re.findall(r"#[\w-]+", s))
    cls = len(re.findall(r"\.[\w-]+|\[[^\]]+\]|:[a-z-]+(?:\([^)]*\))?", s))
    els = len(re.findall(r"(?:^|[\s>+~])([a-z][\w-]*)", s))
    return ids, cls, els


def rules(css: str):
    """(selector, body, in_media, position) for every rule, media blocks included."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out, i, n = [], 0, len(css)
    while i < n:
        brace = css.find("{", i)
        if brace < 0:
            break
        head = css[i:brace].strip()
        if head.startswith("@media") or head.startswith("@supports"):
            depth, j = 1, brace + 1
            while j < n and depth:
                depth += (css[j] == "{") - (css[j] == "}")
                j += 1
            for sel, body, _, pos in rules(css[brace + 1:j - 1]):
                out.append((sel, body, head, brace + 1 + pos))
            i = j
            continue
        close = css.find("}", brace)
        if close < 0:
            break
        for sel in head.split(","):
            if sel.strip():
                out.append((sel.strip(), css[brace + 1:close], None, brace))
        i = close + 1
    return out


def decls(body: str) -> list[tuple[str, str]]:
    out = []
    for part in re.split(r";(?![^(]*\))", body):
        if ":" in part:
            k, v = part.split(":", 1)
            if k.strip().startswith("--") or not k.strip():
                continue
            out.append((k.strip().lower(), v.strip()))
    return out


def used_anywhere() -> set:
    """Both surfaces share one token layer on purpose, so "unused" is only a finding
    when it holds across every page. The portal has no nav rail; that does not make
    --rail-ink dead, it makes the layer shared."""
    seen = set()
    for p in PAGES:
        seen |= set(re.findall(r"var\(\s*(--[\w-]+)", p.read_text()))
    return seen


def audit(page: Path) -> list[str]:
    text = page.read_text()
    css = re.search(r"<style>(.*?)</style>", text, re.S).group(1)
    tag = page.name
    found = []
    all_rules = rules(css)

    # 1. a media-query declaration undone by a later unconditional rule
    for sel, body, media, pos in all_rules:
        if not media:
            continue
        for prop, _ in decls(body):
            for sel2, body2, media2, pos2 in all_rules:
                if media2 or pos2 <= pos or sel2 != sel:
                    continue
                if any(p == prop for p, _ in decls(body2)):
                    found.append(
                        f"{tag}  @media rule `{sel}{{{prop}}}` is overridden by the later "
                        f"unconditional `{sel2}` — equal specificity, later in the sheet, so the "
                        f"media query never takes effect")

    # 2 & 3. token hygiene
    root = re.search(r":root\{(.*?)\n\}", css, re.S)
    declared = set(re.findall(r"(--[\w-]+)\s*:", root.group(1))) if root else set()
    used = set(re.findall(r"var\(\s*(--[\w-]+)", text))
    for t in sorted(used - declared):
        found.append(f"{tag}  var({t}) is referenced but never declared — resolves to nothing")
    for t in sorted(declared - used_anywhere()):
        found.append(f"{tag}  {t} is declared and used on no page at all")

    # 4. same property twice in one rule
    for sel, body, media, _ in all_rules:
        seen = {}
        for prop, val in decls(body):
            if prop in seen and seen[prop] != val:
                found.append(f"{tag}  `{sel}` sets {prop} twice ({seen[prop]!r} then {val!r})"
                             f"{' inside ' + media if media else ''}")
            seen[prop] = val

    # 5. class selectors that match nothing in the markup or the script
    markup = text[text.index("</style>"):]
    for sel, _, _, _ in all_rules:
        for cls in set(re.findall(r"\.([a-zA-Z][\w-]*)", sel)):
            if not re.search(rf"\b{re.escape(cls)}\b", markup):
                found.append(f"{tag}  `.{cls}` is styled but appears nowhere in markup or script")

    # 6. !important — except inside prefers-reduced-motion, where overriding author
    #    transitions IS the mechanism and every implementation is written this way
    rm = [m.span() for m in re.finditer(r"@media\s*\(prefers-reduced-motion[^{]*\{.*?\}\s*\}", css, re.S)]
    for m in re.finditer(r"([^;{}]+)!important", css):
        if any(a <= m.start() < b for a, b in rm):
            continue
        line = text.count("\n", 0, text.index("<style>") + m.start()) + 1
        found.append(f"{tag}:{line}  !important on `{m.group(1).strip()[:60]}`")

    # 7. §07 type floor
    for m in re.finditer(r"font-size:(\d+(?:\.\d+)?)px", css):
        if float(m.group(1)) < 10:
            line = text.count("\n", 0, text.index("<style>") + m.start()) + 1
            found.append(f"{tag}:{line}  font-size:{m.group(1)}px is below the §07 10px floor")

    # 8. §07 focus visibility
    if re.search(r"outline:\s*(?:none|0)", css) and ":focus-visible" not in css:
        found.append(f"{tag}  outline is suppressed with no :focus-visible replacement — "
                     f"keyboard users get no focus indicator (WCAG 2.4.7)")

    # 9. §07 named fields
    named = set(re.findall(r'<label[^>]*\bfor="([\w-]+)"', text))
    for tagm in re.findall(r"<(?:input|textarea)\b[^>]*>", text):
        if 'type="hidden"' in tagm or 'type="checkbox"' in tagm or "placeholder=" not in tagm:
            continue
        idm = re.search(r'\bid="([\w-]+)"', tagm)
        if "aria-label" in tagm or (idm and idm.group(1) in named):
            continue
        found.append(f"{tag}  placeholder-only field, no accessible name: {tagm[:70]}")

    # 10. §07 motion bands — chrome only; width/flex transitions carry a value
    for sel, body, _, pos in all_rules:
        for prop, val in decls(body):
            if prop != "transition" or re.search(r"\b(width|height|flex|flex-basis)\b", val):
                continue
            for d in re.findall(r"(\d*\.?\d+)s\b", val):
                ms = float(d) * 1000
                if not (120 <= ms <= 220):
                    found.append(f"{tag}  `{sel}` transition {ms:.0f}ms is outside the §07 bands "
                                 f"(hover/focus 120–160ms, drawer/modal 180–220ms)")

    return sorted(set(found))


if __name__ == "__main__":
    total = 0
    for p in PAGES:
        out = audit(p)
        total += len(out)
        for line in out:
            print("  " + line)
    print(f"\n{total} finding(s) across {len(PAGES)} page(s)")
    sys.exit(0)
