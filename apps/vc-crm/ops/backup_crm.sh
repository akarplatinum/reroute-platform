#!/bin/bash
# Back up the VC CRM out of D1. Every table, verified readable, kept 30 days.
#
# WHY THIS EXISTS. On 2026-09-01 the CRM had NO backup of any kind -- not on the box, not locally,
# not in the repo, which holds schema files and no data. 321 deals, 41 intros, the portal claims
# and the outbox existed in exactly one place. That was the whole business's record of who has been
# spoken to.
#
# It nearly went. D1's daily read limit is per ACCOUNT, and an unrelated queue on the same account
# spent it, so every CRM read failed and the board rendered blank while the rows sat intact. The
# save path infers deletion from ABSENCE -- anything in the database and not in the browser payload
# is deleted -- so one save against that blank board would have removed all 321. A guard now
# refuses an emptying save, but a guard is not a backup.
#
# READ-ONLY. SELECTs only, no writes, and it runs when D1's daily budget is freshest.
set -euo pipefail

export CLOUDFLARE_ACCOUNT_ID=497d1738b55a4a5f60fb912546dc6973
DB=reroute-vc-crm-db
REPO="${CRM_REPO:-$HOME/reroute-vc-crm}"
OUT="$HOME/backups/vc-crm"
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$OUT"
cd "$REPO"

# _cf% is excluded because Cloudflare's own internal tables (_cf_KV) are not
# selectable and abort the run. sqlite_% likewise.
# Discover tables rather than hard-coding them: a table added later would otherwise be silently
# left out of every future backup, and nobody would notice until they needed it.
TABLES=$(timeout 90 npx wrangler d1 execute "$DB" --remote --json \
  --command "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '_cf%'" \
  2>/dev/null | python3 -c "
import json,sys
d=json.load(sys.stdin)
r=d[0]['results'] if isinstance(d,list) else d['result'][0]['results']
print(' '.join(x['name'] for x in r))")

[ -z "$TABLES" ] && { echo "could not list tables — refusing to write an empty backup" >&2; exit 1; }

for t in $TABLES; do
  timeout 120 npx wrangler d1 execute "$DB" --remote --json --command "SELECT * FROM $t" \
    > "$WORK/$t.json" 2>/dev/null || { echo "dump failed: $t" >&2; exit 1; }
done

# PROVE IT IS READABLE BEFORE CALLING IT A BACKUP, and refuse to ship an empty one over a good one.
# The reroute.db snapshot has always done this with integrity_check; this is the same rule.
python3 - "$WORK" <<'PY'
import glob, json, sys, os
work = sys.argv[1]
total = 0
for f in sorted(glob.glob(os.path.join(work, "*.json"))):
    d = json.load(open(f))
    rows = d[0]["results"] if isinstance(d, list) else d["result"][0]["results"]
    total += len(rows)
    if os.path.basename(f) == "deals.json" and not rows:
        sys.exit("REFUSING: deals is empty — that is what a failed read looks like, not a backup")
print(f"verified {total} rows across {len(glob.glob(os.path.join(work,'*.json')))} tables")
PY

tar -czf "$OUT/crm-$STAMP.tar.gz" -C "$WORK" .
echo "wrote $OUT/crm-$STAMP.tar.gz ($(du -h "$OUT/crm-$STAMP.tar.gz" | cut -f1))"

# 30 days of dailies is ~1.2MB. Keeping them is free; needing one and not having it is not.
find "$OUT" -name 'crm-*.tar.gz' -mtime +30 -delete 2>/dev/null || true
echo "kept $(ls -1 "$OUT"/crm-*.tar.gz 2>/dev/null | wc -l) snapshots"
