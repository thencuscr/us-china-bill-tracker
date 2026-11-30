#!/usr/bin/env python3
"""Accuracy check: screen every bill linked in recent China & the Hill issues
(ncuscr.substack.com) and report which ones the tracker would have missed.

Usage:  .venv/bin/python check_against_newsletter.py [number_of_issues]
Uses Claude if an Anthropic key is configured, otherwise keyword screening.
"""
import json
import os
import re
import sys

import requests

import bill_watch as bw

TYPES = {"house-bill": "hr", "senate-bill": "s", "house-resolution": "hres", "senate-resolution": "sres",
         "house-joint-resolution": "hjres", "senate-joint-resolution": "sjres"}


def main():
    issues = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    cfg = bw.load_config()
    api = bw.Congress(cfg["congress_api_key"])
    key = cfg.get("anthropic_api_key") or os.environ.get("ANTHROPIC_API_KEY")
    client = None
    if key:
        import anthropic
        client = anthropic.Anthropic(api_key=key)
    model = cfg.get("model", "claude-opus-5-5")
    print(f"Screening with {'Claude (' + model + ')' if client else 'keywords'}\n")

    posts = requests.get("https://ncuscr.substack.com/api/v1/archive",
                         params={"sort": "new", "limit": issues}, timeout=60).json()["posts"]
    bench = {}
    for p in posts:
        body = requests.get(f"https://ncuscr.substack.com/api/v1/posts/{p['slug']}", timeout=60).json().get("body_html", "")
        for c, t, n in re.findall(r"congress\.gov/bill/(\d+)th-congress/([a-z\-]+)/(\d+)", body):
            if t in TYPES:
                bench.setdefault((int(c), TYPES[t], n), p["post_date"][:10])

    caught = 0
    for (c, t, n), issue in sorted(bench.items(), key=lambda x: x[1]):
        b = {"congress": c, "type": t.upper(), "number": n}
        rec = bw.build_bill_record(api, b)
        text = api.text(b)
        v = bw.analyze_with_claude(client, model, rec, text) if client else bw.analyze_with_keywords(rec, text)
        caught += v["relevant"]
        print(f"{'HIT ' if v['relevant'] else 'MISS'} issue {issue}  {rec['label']:12} {rec['title'][:70]}")
    print(f"\nCaught {caught}/{len(bench)} bills linked in the last {len(posts)} issues")


if __name__ == "__main__":
    main()
