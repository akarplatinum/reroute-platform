-- ReRoute VC CRM — the model spend ledger, and the cap that reads it.
--
-- Apply once per database:
--   npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-spend.sql
--
-- Why this exists rather than leaning on the AWS budget: AWS Budgets is a
-- lagging control. Bedrock usage can take hours to surface in Cost Explorer, so
-- a budget action fires well after the money is gone — fine as a backstop,
-- useless as a cap. This table is written synchronously on every model call and
-- read before the next one, so the ceiling holds in real time. The AWS budget
-- (aws/bedrock-budget.sh) still catches anything that bypasses the Worker.

CREATE TABLE IF NOT EXISTS model_spend (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  -- Epoch ms, matching outbox.send_after rather than an ISO string.
  at           INTEGER NOT NULL,
  -- 'YYYY-MM' in UTC. Denormalised from `at` so the cap check is an indexed
  -- equality test instead of a scan with date arithmetic on every call.
  month        TEXT    NOT NULL,
  -- Which generator spent it: 'intro', 'forward', 'learn', 'triage', 'health'.
  -- Makes "what is actually costing money" answerable without parsing logs.
  route        TEXT    NOT NULL DEFAULT '',
  model        TEXT    NOT NULL DEFAULT '',
  in_tok       INTEGER NOT NULL DEFAULT 0,
  -- Split out from in_tok because they are billed at different rates (1.25x to
  -- write, 0.1x to read). Keeping them apart is what makes it possible to see
  -- whether the cache is actually being hit: cache_r_tok near zero across a run
  -- means a silent invalidator crept into the system prompt.
  cache_w_tok  INTEGER NOT NULL DEFAULT 0,
  cache_r_tok  INTEGER NOT NULL DEFAULT 0,
  out_tok      INTEGER NOT NULL DEFAULT 0,
  -- Estimated, not billed. Priced from the rate table in src/worker.js, which
  -- is Anthropic list pricing; AWS sets Bedrock's rates independently. Treat
  -- this as a governor, and the AWS budget as the number of record.
  usd          REAL    NOT NULL DEFAULT 0
);

-- The only hot query: SUM(usd) for the current month.
CREATE INDEX IF NOT EXISTS model_spend_month ON model_spend (month);
