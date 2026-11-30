#!/usr/bin/env python3
"""Read-only CRM snapshot for the Research Exchange, from the newest nightly backup.

    python3 -I tools/crm_snapshot.py <backup.tar.gz> <investors.json> <exchange repo>

Writes CRM/pipeline.csv, CRM/intros.csv, CRM/connectors.csv. Deliberately leaves out every
email address, portal PIN, portal/share token and intro body: Muse and the exchange repo get
the state of the raise, never the means to act as Sean or a connector.
"""
import csv, json, os, sys, tarfile, tempfile
from datetime import datetime, timezone


def day(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%d") if ms else ""


def load(d, t):
    x = json.load(open(os.path.join(d, f"{t}.json")))
    return (x[0] if isinstance(x, list) else x)["results"]


def main(backup, investors_path, repo):
    d = tempfile.mkdtemp()
    with tarfile.open(backup) as tf:
        tf.extractall(d, filter="data")
    firms = {}
    for r in json.load(open(investors_path)):
        firms[r["id"]] = r.get("firm", "")
        firms[r["id"].split("-", 1)[-1]] = r.get("firm", "")
    out = os.path.join(repo, "CRM")
    os.makedirs(out, exist_ok=True)

    with open(f"{out}/pipeline.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["deal_id", "firm", "stage", "need_intro", "last_edit", "notes"])
        for r in load(d, "deals"):
            data = json.loads(r.get("data") or "{}")
            w.writerow([r["id"], firms.get(r["id"], r["id"]), r["stage"], "yes" if data.get("needIntro") else "",
                        day(r.get("ts")), (r.get("notes") or "").replace("\n", " ")[:300]])

    with open(f"{out}/intros.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["intro_id", "deal_id", "firm", "connector", "state", "connector_note", "agreed", "drafted", "sent", "replied", "landed", "declined"])
        for r in load(d, "intros"):
            w.writerow([r["id"], r["deal_id"], firms.get(r["deal_id"], r["deal_id"]), r["connector"], r["state"],
                        (r.get("note") or "").strip(), day(r.get("agreed_at")), day(r.get("drafted_at")), day(r.get("sent_at")),
                        day(r.get("replied_at")), day(r.get("landed_at")), day(r.get("declined_at"))])

    with open(f"{out}/connectors.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["connector", "org", "portal_created", "portal_last_seen", "portal_views", "revoked", "firms_answered"])
        claims = {}
        for c in load(d, "portal_claims"):
            claims[c.get("by_name", "")] = claims.get(c.get("by_name", ""), 0) + 1
        for p in load(d, "portals"):
            w.writerow([p.get("name") or p.get("display", ""), p.get("org", ""), day(p.get("created_at")), day(p.get("last_seen")),
                        p.get("views", ""), "yes" if p.get("revoked") else "", claims.get(p.get("name") or "", "")])
    print(f"snapshot from {os.path.basename(backup)} -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
