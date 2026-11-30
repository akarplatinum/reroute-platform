# D1 → AWS migration

State as of **2026-09-03**. Five databases are loaded into RDS Postgres and
verified row-for-row. No application has been cut over — this is data only.

## Where things are

**RDS**: `reroute-queue.cqpii4qsy4p3.us-east-1.rds.amazonaws.com:5432`,
Postgres 18.3, db.t4g.large, 100 GB, **not publicly accessible**. That last part
decides how you work: the laptop cannot reach it. Everything runs from the box
(`ssh reroute-box`), whose security group is allowed.

**Credentials** live in the `reroute-queue-api` Lambda's environment
(`DB_HOST`, `DB_USER`, `DB_NAME`, `DB_PASS`). Read them with
`aws lambda get-function-configuration --function-name reroute-queue-api`.
The box has `~/migration/.pgpass` (0600). Note the box also has an older
`~/.pgpass` holding a **stale 7-character password** — psql prefers it unless
`PGPASSFILE` is set explicitly, and the failure looks like a permissions
problem rather than a wrong password.

**The password contains shell metacharacters.** Never put it in a `KEY=value`
file you `source`, and never on a command line. Write a `.pgpass` and point
`PGPASSFILE` at it.

## Loaded and verified

| Postgres database | from D1 | rows | tables |
|---|---|---|---|
| `founder_crm` | founder-crm-db | 679 | 7 |
| `tasks` | reroute-tasks-db | 340 | 3 |
| `pipeline` | reroute-pipeline-db | 153,875 | 28 |
| `penlight` | penlight-vc-crm-db | 3 | 15 |
| `vc_crm` | reroute-vc-crm-db | 1,224 | 16 |

Every table matches its dump row-for-row, and the identity sequences are
resynced (verified by an identity insert that produced 394,116 against a stored
max of 394,115, then rolled back).

**Verified against the 2026-09-02 snapshot, not against live D1.** vc-crm and
founder-crm are in daily use and have moved on. Any cutover needs a fresh
`wrangler d1 export` first.

## Three things SQLite tolerates and Postgres does not

All three were found by actually applying the dumps on 2026-09-03. Each produced
a dump that looked correct until it was loaded, which is why the earlier
"verified row-for-row" claim was not enough: it compared the SQLite dumps to
D1 and never applied the Postgres conversions. **A conversion is not verified
until it has been loaded.**

1. **`INTEGER` → `BIGINT`.** SQLite's INTEGER is 64-bit, Postgres's is 32-bit
   and stops at 2,147,483,647. Every `created`/`updated`/`ts` column here holds
   an epoch in *milliseconds* — thirteen digits. Symptom: `integer out of range`
   on the first row.
2. **Declared type vs actual type.** SQLite columns have affinity, not
   constraint. `desk_book.confidence` is declared `REAL` and holds the string
   `'measured'` in **12,545 rows**. The converter now checks each numeric column
   against `typeof()` on the stored values and widens to `TEXT` when the data
   disagrees, reporting every widening on stderr. Widening preserves the value;
   coercing or nulling would destroy it silently.
3. **Foreign keys vs load order.** Data is emitted in `sqlite_master` order,
   which is not dependency order, and Postgres checks `REFERENCES` per row. FKs
   are now emitted `DEFERRABLE INITIALLY DEFERRED` so the check happens at
   COMMIT with every parent present. **This forced a second change**: deferred
   FKs leave pending trigger events, and Postgres refuses `CREATE INDEX` while
   any are outstanding (`cannot CREATE INDEX because it has pending trigger
   events`). The dump therefore commits the data first and builds indexes in a
   second transaction.

## How to re-run it

```bash
# On the box. Raw dumps -> fixed Postgres SQL -> load -> verify.
ssh reroute-box
cd ~/migration
aws s3 sync s3://reroute-data-895576357705/migration/d1/<STAMP>/ ./raw/ \
    --exclude "*" --include "*-db.sql.gz"
bash reconvert.sh     # runs d1_to_postgres.py over raw/, writes fixed/
bash load.sh          # creates one database per app, refuses a non-empty target
bash verify.sh        # per-table row counts against the dump
```

`load.sh` skips any database that already holds rows, so a re-run cannot
double-load. To reload one, drop it first.

## Still outstanding

- **Nothing is cut over.** Each app talks to D1 through bindings; pointing one at
  Postgres means a Lambda + API Gateway read path and a rewrite of its store
  layer. `reroute-brandq` is the working example of that pattern.
- **The VC CRM cannot move its front door.** A live investor portal link is
  `reroute-vc-crm.pages.dev/p/<token>` plus a PIN, and `.pages.dev` is not a
  domain we own. The decision on record is to keep Pages as a thin proxy to the
  AWS API so the link and PIN keep working.
- **A duplicate VC CRM copy sits inside the `brandq` database** (deals, log,
  trash, intros, portals…) from an earlier attempt, mixed in with
  `asin_task`/`brand_task`. `vc_crm` is the clean copy. The `brandq` one should
  be dropped once someone confirms nothing reads it — left in place here rather
  than dropped unilaterally.
- **The ops schema exists twice, empty both times**: `ops_*` tables inside
  `brandq`, and a whole `opsdb` database. Zero rows either way.
- **`reroute-ops-db` should probably never migrate.** It holds no original data:
  it is a nightly projection of the box's `reroute.db`, 322 MB mostly churn
  bloat. Repointing `push_entities.py` at Postgres is cheaper than moving the
  history.
- **There is no cost pressure.** The account is on Workers Paid and using 0.03%
  of monthly reads and ~23% of writes, so this can proceed app by app.
