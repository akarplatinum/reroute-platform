"""One definition of a brand's identity — the canonical key and the name humans read.

RER-892 asked for this. The case-fold was written in `analysis/brand_recovery.py` and then copied
into `brand_posture` (twice — once in SQL, once in Python), `storefront_targets`, and the directory
work, so there were four spellings of "same brand" and nothing kept them in step. One of those
copies had already drifted: `storefront_targets` wrapped the column in `NULLIF(...,'')` and the
others did not, so a blank brand counted as a distinct brand in two modules and not in the third.

Import this. Do not re-implement it.

The fold is **case and surrounding whitespace only**.

That restraint is the RER-883 fix: the source CSV carries `Roc`/`RoC`, `Muscletech`/`MuscleTech`,
`VEGA`/`Vega`, so every `GROUP BY brand` split them and halved their revenue — $33.7M/yr on RoC
alone. Folding case repairs that, and 243 brands in the live database are currently in that state.

What this must NOT do is what `reconcile.norm()` does. That also strips punctuation and spacing,
which is right for guessing whether a seller name *is* a brand and wrong for identity: it collapses
`Dr. Brown's` to `drbrowns` and would merge genuinely distinct brands differing by a hyphen.
Identity is conservative; matching is aggressive. Two jobs, two functions.
"""
from __future__ import annotations


def key_sql(col: str = "brand") -> str:
    """The fold, for use inside SQL. Pass the column expression.

    Always takes the column, never a bare name, because the alternative was real: brand_recovery
    carried `BRAND_KEY.replace('brand', 'hq.brand')` to retarget the constant at a joined table.
    That string surgery rewrites any occurrence of the substring "brand" — including one inside a
    table alias or a column called `brand_key` — and fails silently when it does.

    NULLIF collapses the empty string to NULL so a blank brand is never counted as a brand of its
    own. Every caller either filters blanks already or wants them excluded, so this is the safe
    default and removes the one way these copies had genuinely diverged.
    """
    return f"NULLIF(LOWER(TRIM({col})), '')"


def brand_key(name: str | None) -> str:
    """The same fold, in Python. Empty string for anything blank — never None, because a NULL key
    silently drops its rows out of every dict lookup and GROUP BY it takes part in."""
    return (name or "").strip().lower()


def display_name(counted) -> str:
    """Pick the spelling to show, from the spellings actually observed.

    Accepts either {spelling: count} or an iterable of spellings. Most frequent wins, because that
    is what the catalogue mostly says. Ties break toward the variant carrying capitals — `RoC` over
    `roc` — since an all-lower spelling is usually a normalisation artefact rather than how the
    brand writes itself.
    """
    if not isinstance(counted, dict):
        counts: dict[str, int] = {}
        for v in counted:
            if v and v.strip():
                counts[v.strip()] = counts.get(v.strip(), 0) + 1
        counted = counts
    counted = {k.strip(): n for k, n in counted.items() if k and k.strip()}
    if not counted:
        return ""
    return max(counted.items(),
               key=lambda kv: (kv[1], sum(c.isupper() for c in kv[0]), kv[0]))[0]


def display_names(db, table: str = "listings", col: str = "brand") -> dict[str, str]:
    """brand_key -> preferred display name, learned from one table's observed spellings."""
    seen: dict[str, dict[str, int]] = {}
    for row in db.execute(
            f"SELECT {col} AS b, COUNT(*) AS n FROM {table} "
            f"WHERE {col} IS NOT NULL AND TRIM({col}) != '' GROUP BY {col}"):
        seen.setdefault(brand_key(row["b"]), {})[row["b"]] = row["n"]
    return {k: display_name(v) for k, v in seen.items()}
