# Sculpey / Polyform deal catalog

Observed 2026-11-24 15:55:59 UTC. Production source documented as EC2 SQLite /mnt/reroute-production/live/reroute.db. Production access unavailable because the SSH/SSM route and direct AWS identity check failed at the AWS sign-in token endpoint. Production listing population, SKU crosswalk, and marketplace sales total are unavailable.

Read-only title search ran over listings and discovered_asin in /home/sean/reroute-keepa/data/explorer.db and /home/sean/reroute-keepa/data/reroute.db. The covered populations were 28,636 and 4,696 titled listing rows respectively, with zero titled discovery rows in either. The query and normalization are in export.py. Catalog brand is returned as context and does not filter title matches. Zero matches in these local subsets. Neither queried schema exposed a SKU column.

historical-asin-seeds.csv contains 47 distinct ASINs from /home/sean/reroute-keepa/data/all_summary.csv, scoped to rows labeled Sculpey in that historical export. The source has no title column and no observation dates. These are seed IDs for reconciliation, with title, SKU and current listing status unavailable.

Product aliases include Sculpey, Polyform, Premo, Soufflé, Bake Shop and Living Doll. The official catalog describes product lines. Product-line-only title hits require review for generic terms, third-party bundles, compatible accessories and other false positives. Source: https://www.sculpey.com/collections/all and https://www.sculpey.com/pages/about-us
