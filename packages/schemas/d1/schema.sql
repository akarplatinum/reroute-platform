-- Normalized Keepa store (§3). Serves card 3 (category builder) and card 4 (all_summary dashboard).
-- Money in cents, Keepa's native unit. Overlaps are rows, never dedups (Appendix A mapping rule 1).

CREATE TABLE IF NOT EXISTS nodes (
  node_id       INTEGER PRIMARY KEY,
  name          TEXT,
  parent_id     INTEGER,
  product_count INTEGER,
  is_priority   INTEGER DEFAULT 0,     -- 1 = Josh's paid node (§8 J4)
  children_json TEXT,
  fetched_at    TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS brands (
  brand      TEXT PRIMARY KEY,
  is_client  INTEGER DEFAULT 0,        -- 1 = IMD
  is_seed    INTEGER DEFAULT 0,        -- 1 = client-named competitor (docs/imd-brand-brief.md)
  notes      TEXT
);

CREATE TABLE IF NOT EXISTS listings (
  asin           TEXT PRIMARY KEY,
  title          TEXT,
  brand          TEXT,
  price_cents    INTEGER,              -- NEW price (stats.current[1]) — cheap pass
  buy_box_cents  INTEGER,              -- stats.buyBoxPrice — offers pass only
  monthly_units  INTEGER,
  units_source   TEXT,
  sales_rank     INTEGER,
  rank_node      INTEGER,
  offer_count    INTEGER,
  fba_count      INTEGER,
  fbm_count      INTEGER,
  listing_type   TEXT,                 -- primary | duplicate | bundle
  duplicate_of   TEXT,
  keep_anyway    INTEGER DEFAULT 0,
  rating         INTEGER,              -- stars x10 (47 = 4.7) — needs Keepa rating=1
  review_count   INTEGER,              -- ditto; absent from a plain product request
  buy_box_method TEXT,                 -- dominant | rotating | no_dominant | no_offers
  reseller_share REAL,                 -- fraction of volume held by non-brand sellers
  category_tree  TEXT,
  -- Variation family. Amazon pools REVIEWS across a parent's children while reporting units per
  -- child, so a family shares one moat and splits its demand. Scoring a child against the family's
  -- review count — which is what every row here does when parent_asin is NULL — compares a fraction
  -- of the demand against the whole of the defence. Keepa returns both fields free with any product
  -- request (analysis/families.py).
  parent_asin    TEXT,
  variation_csv  TEXT,                 -- sibling ASINs, Keepa's variationCSV, comma-separated
  updated_at     TEXT DEFAULT (datetime('now'))
);

-- A listing legitimately sits under several nodes: one row per (node, asin) pair.
CREATE TABLE IF NOT EXISTS node_listings (
  node_id     INTEGER NOT NULL,
  asin        TEXT NOT NULL,
  bsr_position INTEGER,                -- position in the node's best-seller list
  PRIMARY KEY (node_id, asin)
);

CREATE TABLE IF NOT EXISTS sellers (
  seller_id   TEXT PRIMARY KEY,
  name        TEXT,
  is_amazon   INTEGER DEFAULT 0,
  authorized  INTEGER,                 -- NULL = unknown until the brand's list arrives
  first_seen  TEXT DEFAULT (datetime('now')),
  last_seen   TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS offers (
  asin        TEXT NOT NULL,
  seller_id   TEXT NOT NULL,
  price_cents INTEGER,
  fulfillment TEXT,                    -- FBA | FBM | AMAZON
  stock       INTEGER,
  share       REAL,                    -- §6 buy-box share of forecast volume
  units       INTEGER,
  revenue_cents INTEGER,
  is_dominant INTEGER DEFAULT 0,
  owner_class TEXT,                    -- brand_own | amazon_1p | third_party (see reconcile.py)
  match_reason TEXT,                   -- why the seller was classed that way — audit trail
  -- Which system observed this offer: 'keepa' | 'fastyr'. Added before any second source could
  -- write here. Once scraped sellers sit alongside Keepa-measured ones with no marker the two can
  -- never be separated: no cross-check, no disagreement detection, and no way to tell a client
  -- where a number came from — which defeats the point of having a second source at all.
  -- No index on this deliberately. It would have to live below, after the table, and
  -- store.connect() runs this whole file BEFORE applying LATE_COLUMNS — so on any database
  -- created before `source` existed, CREATE TABLE IF NOT EXISTS skips the table, the index
  -- references a column that is not there yet, and connect() dies. Two values also make it a
  -- poor index; filter on it freely without one.
  source      TEXT NOT NULL DEFAULT 'keepa',
  seen_at     TEXT DEFAULT (datetime('now')),
  PRIMARY KEY (asin, seller_id)
);

CREATE TABLE IF NOT EXISTS snapshots (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  asin       TEXT,
  seller_id  TEXT,
  stock      INTEGER,
  price_cents INTEGER,
  monthly_units INTEGER,
  taken_at   TEXT DEFAULT (datetime('now'))
);

-- Review-count history, downsampled to one point per month (analysis/review_velocity.py).
CREATE TABLE IF NOT EXISTS review_history (
  asin   TEXT NOT NULL,
  month  TEXT NOT NULL,                -- YYYY-MM, last observation in that month
  count  INTEGER NOT NULL,
  PRIMARY KEY (asin, month)
);

-- Amazon's returned ordering per search term — the page-one proxy (analysis/market_data.py).
CREATE TABLE IF NOT EXISTS keyword_ranks (
  term      TEXT NOT NULL,
  stage     TEXT,
  position  INTEGER NOT NULL,
  asin      TEXT NOT NULL,
  pulled_at TEXT DEFAULT (datetime('now')),
  PRIMARY KEY (term, position)
);

-- Every keyword pull ever made, retained. `keyword_ranks` above holds only the LATEST ordering
-- (its PK is (term,position), so each pull overwrites the last) — which is enough to answer "who is
-- on page one today" and structurally incapable of answering "who moved". Rank tracking needs the
-- history, so it gets its own table keyed by pull date (analysis/cerebro.py).
CREATE TABLE IF NOT EXISTS keyword_rank_history (
  term      TEXT NOT NULL,
  asin      TEXT NOT NULL,
  pulled_on TEXT NOT NULL,             -- YYYY-MM-DD, one row per term/asin/day
  position  INTEGER NOT NULL,
  PRIMARY KEY (term, asin, pulled_on)
);

-- Package dimensions, needed for the FBA size tier and therefore the fulfilment fee
-- (analysis/profit.py). Keepa returns these with any product request at no extra token cost — the
-- earlier passes simply did not store them, so they backfill on the next pull rather than costing
-- a dedicated one.
CREATE TABLE IF NOT EXISTS dimensions (
  asin           TEXT PRIMARY KEY,
  package_g      INTEGER,              -- Keepa packageWeight, grams
  package_l_mm   INTEGER,
  package_w_mm   INTEGER,
  package_h_mm   INTEGER,
  item_g         INTEGER,
  seen_at        TEXT DEFAULT (datetime('now'))
);

-- Detected market events (analysis/alerts.py). An alert is re-detected on every run; `first_seen`
-- is preserved so "this seller has held the buy box for 3 weeks" is answerable, and `resolved_at`
-- is stamped when the condition stops being true rather than the row being deleted.
CREATE TABLE IF NOT EXISTS alerts (
  fingerprint TEXT PRIMARY KEY,        -- kind|asin|subject — stable, so re-detection updates
  kind        TEXT NOT NULL,           -- hijack | buybox_lost | price_undercut | stock_out | new_entrant | review_spike
  asin        TEXT,
  subject     TEXT,                    -- seller_id, brand, or term, depending on kind
  severity    TEXT,                    -- high | medium | low
  detail      TEXT,                    -- human-readable, states the evidence
  value_cents INTEGER,                 -- monthly revenue at stake, where computable
  first_seen  TEXT DEFAULT (datetime('now')),
  last_seen   TEXT DEFAULT (datetime('now')),
  resolved_at TEXT
);

-- The term registry. Search terms used to live in a Python list in market_data.py, which meant
-- widening the market meant editing code — and meant the phrases surfaced by revenue-weighted mining
-- had no way back into the pipeline. Terms are data: mined candidates are promoted into this table,
-- and the pull reads from it.
CREATE TABLE IF NOT EXISTS keywords (
  term        TEXT PRIMARY KEY,
  stage       TEXT,                    -- IMD's ritual stage, or a free label
  source      TEXT,                    -- seed | mined | manual
  -- core = tattoo/piercing aftercare, the market Josh actually sells into.
  -- adjacent = general skincare and first aid that shares the language but not the shelf. Mining
  -- surfaces these constantly, because aftercare titles borrow skincare vocabulary — but as SEARCH
  -- terms they land on CeraVe and The Ordinary, and folding them into one total overstates the
  -- addressable market by an order of magnitude. Sized separately, never summed by default.
  scope       TEXT DEFAULT 'core',
  revenue_hint INTEGER,                -- for mined terms: the revenue that justified promoting it
  added_at    TEXT DEFAULT (datetime('now')),
  first_pulled TEXT,                   -- NULL = never pulled; this is the work queue
  last_pulled  TEXT
);

-- The Product Finder universe: every ASIN whose TITLE matches a term, from Keepa's /query endpoint.
-- Distinct from keyword_ranks, and the distinction matters: keyword_ranks is Amazon's /search
-- ordering (the top 20, a RANKING), while this is a catalog filter by title text (thousands, NO
-- ranking). Conflating them would let a title-match with no page-one presence read as a page-one
-- competitor. `total_results` records how big the full universe was at pull time, so coverage of it
-- is answerable even when only the head was enriched (analysis/deepen.py).
CREATE TABLE IF NOT EXISTS keyword_catalog (
  term          TEXT NOT NULL,
  asin          TEXT NOT NULL,
  finder_pos    INTEGER,               -- position in the Product Finder result, not a sales rank
  total_results INTEGER,               -- size of the full title-match universe when pulled
  found_at      TEXT DEFAULT (datetime('now')),
  PRIMARY KEY (term, asin)
);

-- Sales-rank / price time series, one row per (asin, day). Every liveness and offers pass records
-- the current point, so the series builds forward as the sweep runs and re-runs — no extra tokens
-- (rank + price already come back with the pass we pay for). Deep back-history is an opt-in
-- history=1 pull; this is the always-on, budget-free spine of the per-product dashboards.
CREATE TABLE IF NOT EXISTS rank_history (
  asin          TEXT NOT NULL,
  observed_on   TEXT NOT NULL,             -- YYYY-MM-DD; latest observation that day wins
  sales_rank    INTEGER,
  price_cents   INTEGER,
  monthly_units INTEGER,
  PRIMARY KEY (asin, observed_on)
);
CREATE INDEX IF NOT EXISTS idx_rank_history_asin ON rank_history(asin, observed_on);

CREATE TABLE IF NOT EXISTS runs_meta (
  key   TEXT PRIMARY KEY,
  value TEXT
);

CREATE INDEX IF NOT EXISTS idx_listings_brand ON listings(brand);
CREATE INDEX IF NOT EXISTS idx_node_listings_asin ON node_listings(asin);
CREATE INDEX IF NOT EXISTS idx_offers_seller ON offers(seller_id);
CREATE INDEX IF NOT EXISTS idx_krh_asin ON keyword_rank_history(asin);
CREATE INDEX IF NOT EXISTS idx_alerts_kind ON alerts(kind, resolved_at);

-- ---------------------------------------------------------------------------
-- Persistence layer for the token-efficient economics pass.
--
-- The pass is ~1 token/ASIN (stats + history, offers=None). What makes it cheap
-- month-over-month is `keepa_cache`: an ASIN pulled inside the freshness window
-- is served from here and costs nothing. The saving compounds — a monthly
-- refresh only pays for what actually went stale.
-- ---------------------------------------------------------------------------

-- Raw response per ASIN, so a rerun inside the freshness window spends no tokens.
-- One row per ASIN (latest wins); `pulled_at` is what the freshness check reads.
CREATE TABLE IF NOT EXISTS keepa_cache (
  asin       TEXT PRIMARY KEY,
  pulled_at  TEXT NOT NULL,               -- UTC ISO-8601
  tokens     INTEGER,                     -- what this ASIN cost, for cost accounting
  payload    TEXT NOT NULL                -- the product dict as JSON
);
CREATE INDEX IF NOT EXISTS idx_keepa_cache_pulled ON keepa_cache(pulled_at);

-- Per-ASIN economics. Separate from `listings` because listings mixes crawl
-- bookkeeping with measurements; this is the clean economic grain.
CREATE TABLE IF NOT EXISTS asin_economics (
  asin              TEXT PRIMARY KEY,
  sales_volume      INTEGER,              -- monthly units
  current_price     INTEGER,              -- cents
  fulfillment_cost  INTEGER,              -- cents; NULL until a fee source exists
  storage_cost      INTEGER,              -- cents; NULL until a fee source exists
  amazon_present    INTEGER,              -- 1 if Amazon 1P is on the listing
  saturation        REAL,                 -- 90d mean COUNT_NEW (offer count)
  pct_listing_spread REAL,                -- (max-min)/mean of 90d COUNT_NEW
  buy_box_price     INTEGER,              -- cents; the price margin is computed against
  est_margin        INTEGER,              -- cents/month = sales_volume * buy_box_price * fee_rate
  est_margin_net    INTEGER,              -- cents/month = est_margin * (1 - wholesale_rate)
  pulled_at         TEXT
);

-- Brand per ASIN. A dimension, kept separate so a brand rename is one write.
CREATE TABLE IF NOT EXISTS asin_brand (
  asin   TEXT PRIMARY KEY,
  brand  TEXT
);
CREATE INDEX IF NOT EXISTS idx_asin_brand_brand ON asin_brand(brand);

-- Seller -> brand edge. Identity provenance is explicit: `source` records which
-- system observed it, so a Keepa-derived edge is never mistaken for a scraped one.
CREATE TABLE IF NOT EXISTS seller_brand (
  seller_id         TEXT NOT NULL,
  brand             TEXT NOT NULL,
  seller_name       TEXT,
  listings_on_brand INTEGER,
  is_buybox_winner  INTEGER,
  source            TEXT NOT NULL DEFAULT 'keepa',
  updated_at        TEXT,
  PRIMARY KEY (seller_id, brand)
);
CREATE INDEX IF NOT EXISTS idx_seller_brand_brand ON seller_brand(brand);

-- Provenance is the moat, so enforce it here rather than only in the one script that happens to
-- respect it. `analysis/storefront_ingest.py` already guards both rules correctly — but it is one
-- writer among four, it was written locally and deployed days later, and the next writer will be
-- written by someone who has not read it. A rule that lives only in a script protects only the
-- rows that script wrote.

-- 1. Provenance is set at INSERT and never changes. This blocks the damaging direction — a
--    storefront walk overwriting a Keepa-observed edge, which would quietly convert a measured
--    fact into a partially-blocked scrape — and equally blocks laundering a scraped edge into a
--    Keepa one. Rebuilds are unaffected: analysis/reconstruct.py DELETEs then re-INSERTs, and
--    this only fires on UPDATE.
CREATE TRIGGER IF NOT EXISTS seller_brand_source_is_immutable
BEFORE UPDATE ON seller_brand
WHEN NEW.source <> OLD.source
BEGIN
  SELECT RAISE(ABORT, 'seller_brand.source is immutable: provenance cannot change after insert. DELETE and re-INSERT if a rebuild is genuinely intended.');
END;

-- 2. A non-Keepa source may not carry a computed count. `listings_on_brand` and
--    `is_buybox_winner` are aggregates, and an aggregate off a scan that Amazon blocked ~30% of
--    is not a smaller true number — it is a wrong one, biased in an unknown direction, because
--    blocking is not random. Presence ("this seller carries this brand") survives a partial scan;
--    counts do not. Keepa-sourced rows are exempt: those come from complete offer payloads.
CREATE TRIGGER IF NOT EXISTS seller_brand_scan_rows_carry_no_counts_ins
BEFORE INSERT ON seller_brand
WHEN NEW.source <> 'keepa'
 AND (NEW.listings_on_brand IS NOT NULL OR NEW.is_buybox_winner IS NOT NULL)
BEGIN
  SELECT RAISE(ABORT, 'a non-keepa seller_brand row must leave listings_on_brand and is_buybox_winner NULL: a count off a partly-blocked scan is biased, not merely incomplete.');
END;

CREATE TRIGGER IF NOT EXISTS seller_brand_scan_rows_carry_no_counts_upd
BEFORE UPDATE ON seller_brand
WHEN NEW.source <> 'keepa'
 AND (NEW.listings_on_brand IS NOT NULL OR NEW.is_buybox_winner IS NOT NULL)
BEGIN
  SELECT RAISE(ABORT, 'a non-keepa seller_brand row must leave listings_on_brand and is_buybox_winner NULL: a count off a partly-blocked scan is biased, not merely incomplete.');
END;

-- Brand-level rollup and lead score. Rebuilt from the tables above, never
-- hand-edited; every column is reproducible from asin_economics + seller_brand.
CREATE TABLE IF NOT EXISTS brand_rollup (
  brand              TEXT PRIMARY KEY,
  total_listings     INTEGER,
  total_est_revenue  INTEGER,             -- cents
  distinct_resellers INTEGER,
  pct_listing_spread REAL,
  amazon_present     INTEGER,
  total_est_margin   INTEGER,             -- cents/month, summed from asin_economics.est_margin
  total_est_margin_net INTEGER,           -- cents/month, after the wholesale share
  lead_score         REAL,
  tier               TEXT,
  needs_cogs         INTEGER,             -- 1 = margin is pre-COGS, flag for human input
  computed_at        TEXT
);

-- One row per run. Answers "what did that cost and did it work" without journalctl.
CREATE TABLE IF NOT EXISTS run_log (
  run_id          TEXT PRIMARY KEY,
  started_at      TEXT NOT NULL,
  finished_at     TEXT,
  mode            TEXT,                   -- full | incremental | sample
  asins_processed INTEGER DEFAULT 0,
  asins_cached    INTEGER DEFAULT 0,      -- served from keepa_cache, cost 0
  tokens_spent    INTEGER DEFAULT 0,
  rows_upserted   INTEGER DEFAULT 0,
  failures        INTEGER DEFAULT 0,
  notes           TEXT
);
CREATE INDEX IF NOT EXISTS idx_run_log_started ON run_log(started_at);

-- Reseller share per ASIN, with where the number came from. Derived — models/estimate.py rebuilds
-- every row and nothing here is hand-edited.
--
-- This table exists because `harvest_queue.held_rev_usd_mo` conflates three different things under one
-- column: a measurement, a model output, and a flat 43.4% assumption. On the recovery board a
-- brand whose exposure was measured and one whose exposure was assumed are indistinguishable, and
-- they are completely different conversations. Provenance is therefore not metadata here, it is
-- the point.
--
-- The band is not a confidence interval in the frequentist sense and must not be described as one:
--   measured  lo = share counting ONLY sellers whose name we have verified is not the brand's
--             hi = share counting every third-party seat, including the 33,718 sellers that have
--                  never had a name fetched and default to third_party
--             The gap between them IS the unnamed-seller problem, per listing.
--   modelled  empirical 10th/90th percentile of out-of-fold residuals in the predicted band
--   defaulted no features to model from; the bear/bull rates enrich_summary already documents
--
-- TWO REVENUE BASES, and they disagree — this is why `rev_source` is not optional.
-- `offers.revenue_cents` summed per ASIN and `harvest_queue.monthly_rev_usd_mo` are two different
-- estimators of the same listing's monthly revenue, and across the 14,885 measured ASINs the
-- offers base is 0.624x the queue base in total (median ratio 0.656). Multiplying a share
-- measured against the offers base by the queue's revenue therefore inflates measured exposure
-- ~1.6x. So: `share`/`lo`/`hi` are dimensionless and always comparable, and every dollar column
-- states which base produced it. A SUM over mixed `rev_source` is mixing estimators — group by it.
CREATE TABLE IF NOT EXISTS share_estimate (
  asin        TEXT PRIMARY KEY,
  share       REAL NOT NULL,          -- point estimate, 0..1, of third-party held share
  lo          REAL,                   -- band low  (see above — NOT a confidence interval)
  hi          REAL,                   -- band high
  provenance  TEXT NOT NULL,          -- measured | modelled | defaulted
  verified    REAL,                   -- measured only: fraction of tp revenue on a NAMED seller
  model_id    TEXT,                   -- e.g. share-gbm-2026-07-29 — a prediction stays traceable
  rev_base_usd_mo    REAL,                   -- $/month revenue the dollar columns below are built on
  rev_source  TEXT,                   -- offers | queue — which estimator rev_base_usd_mo came from
  held_rev_usd_mo    REAL,                   -- $/month = share * rev_base_usd_mo
  held_lo_usd_mo     REAL,                   -- $/month at lo
  held_hi_usd_mo     REAL,                   -- $/month at hi
  computed_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_share_estimate_prov ON share_estimate(provenance);
