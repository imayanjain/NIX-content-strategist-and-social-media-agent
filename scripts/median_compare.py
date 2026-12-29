#!/usr/bin/env python3
"""Compare posts with the account's own median reach and retention (stdlib only).

Usage: python3 scripts/median_compare.py brands/<brand>/performance-log.csv [--platform instagram] [--since 2026-01-01]

CSV columns: post_date,platform,account,post_url,format,topic,reach,retention_pct,notes
Rows with an empty reach/retention are skipped for that metric. Baseline = median of the
OTHER posts on the same platform+account (needs >= 5 others, else "baseline too small").
Output: one line per post: WIN (>=1.5x median), ABOVE (1-1.5x), IN RANGE (0.67-1x), BELOW (0.5-0.67x), FAIL (<0.5x).
"""
import argparse, csv, statistics, sys
from collections import defaultdict


def num(v):
    try:
        return float(str(v).replace(",", "").strip().rstrip("%"))
    except ValueError:
        return None


def verdict(r):
    if r >= 1.5: return "WIN"
    if r >= 1.0: return "ABOVE"
    if r >= 0.67: return "IN RANGE"
    if r >= 0.5: return "BELOW"
    return "FAIL"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--platform")
    ap.add_argument("--since")
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.csv, newline="", encoding="utf-8")))
    if a.platform:
        rows = [r for r in rows if r["platform"].lower() == a.platform.lower()]
    groups = defaultdict(list)
    for r in rows:
        groups[(r["platform"].lower(), r["account"].lower())].append(r)
    for (plat, acct), rs in groups.items():
        print(f"== {plat} / {acct} ({len(rs)} posts)")
        for r in rs:
            if a.since and r["post_date"] < a.since:
                continue
            out = []
            for col in ("reach", "retention_pct"):
                v = num(r[col])
                others = [num(o[col]) for o in rs if o is not r and num(o[col]) is not None]
                if v is None:
                    raw = (r[col] or "").strip()
                    out.append(f"{col}: n/a" + (f" (could not read '{raw}')" if raw else ""))
                elif len(others) < 5:
                    out.append(f"{col}: {v:g} (baseline too small: {len(others)} others)")
                else:
                    m = statistics.median(others)
                    ratio = v / m if m else 0
                    out.append(f"{col}: {v:g} vs median {m:g} = {ratio:.2f}x {verdict(ratio)}")
            print(f"  {r['post_date']} {r['post_url']} [{r['format']}/{r['topic']}] " + " | ".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
