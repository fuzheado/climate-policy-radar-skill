#!/usr/bin/env python3
"""
country_overview.py — Get a full policy/document overview for a country.

Usage:
    python country_overview.py peru
    python country_overview.py PER --json
    python country_overview.py "united-kingdom" --targets
"""

import argparse
import json
import sys
import textwrap

from cpr_client import CPRClient


def main():
    parser = argparse.ArgumentParser(
        description="Get a climate policy overview for a country"
    )
    parser.add_argument("country", help="Country slug (e.g. 'peru') or ISO alpha-3 (e.g. 'PER')")
    parser.add_argument("--targets", action="store_true",
                        help="Fetch structured targets from S3")
    parser.add_argument("--json", action="store_true",
                        help="Output raw JSON")
    parser.add_argument("--limit", type=int, default=5,
                        help="Max families per category")

    args = parser.parse_args()
    client = CPRClient()

    # Step 1: Get geography summary
    print(f"\n{'='*60}")
    print(f"🌍 Country: {args.country}")
    print(f"{'='*60}")

    try:
        summary = client.geography_summary(args.country)
    except Exception as e:
        print(f"Error fetching geography summary: {e}", file=sys.stderr)
        # Try geo_stats as fallback
        try:
            stats = client.geo_stats(args.country)
            print(f"\nGeography statistics available (no document summary):")
            print(json.dumps(stats, indent=2))
            return
        except Exception:
            sys.exit(1)
        return

    if args.json:
        print(json.dumps(summary, indent=2))
        return

    family_counts = summary.get("family_counts", {})
    top_families = summary.get("top_families", {})

    print(f"\nDocument counts by category:")
    for cat, count in sorted(family_counts.items(), key=lambda x: -x[1]):
        print(f"  • {cat:20s} {count} documents")

    for cat in sorted(top_families.keys()):
        families = top_families.get(cat, [])
        if not families:
            continue
        print(f"\n{'─'*60}")
        print(f"  {cat} (top {min(len(families), args.limit)})")
        print(f"{'─'*60}")
        for fam in families[: args.limit]:
            print(f"\n  {fam['family_name']}")
            print(f"    Slug:    {fam['family_slug']}")
            print(f"    Date:    {fam['family_date']}")
            print(f"    Source:  {fam['family_source']}")
            desc = fam.get("family_description", "")
            if desc:
                print(f"    Desc:    {textwrap.shorten(desc, 100, placeholder='...')}")

    # Step 2: Optionally fetch targets
    if args.targets:
        print(f"\n{'='*60}")
        print(f"🎯 Structured Targets")
        print(f"{'='*60}")

        for cat in sorted(top_families.keys()):
            for fam in top_families.get(cat, [])[:args.limit]:
                # Need import_id - resolve via slug
                slug = fam.get("family_slug", "")
                if not slug:
                    continue
                try:
                    resolved = client.resolve_slug(slug)
                    fid = resolved.get("data", {}).get("family_import_id")
                    if fid:
                        targets = client.fetch_targets(fid)
                        if targets:
                            print(f"\n  📄 {fam['family_name']}")
                            for t in targets[:5]:
                                print(f"    • {t.get('Description', '?')}")
                                print(f"      Year: {t.get('Year', '?')} | "
                                      f"Sector: {t.get('Sector', '?')} | "
                                      f"Type: {t.get('Target type', '?')}")
                except Exception:
                    pass

        print()


if __name__ == "__main__":
    main()
