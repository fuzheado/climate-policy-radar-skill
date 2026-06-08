#!/usr/bin/env python3
"""
fetch_targets.py — Retrieve structured policy targets from CPR's public S3 bucket.

CPR stores quantitative policy targets (emission reduction, net-zero, sectoral)
per family in a public S3 bucket. This script resolves a slug → family import ID
→ targets.

Usage:
    python fetch_targets.py peru-nationally-determined-contribution-ndc3-0_42b8
    python fetch_targets.py --family-id CCLW.family.10121.0
    python fetch_targets.py peru-law-framework-on-climate-change_1882 --json
"""

import argparse
import json
import sys
import textwrap

from cpr_client import CPRClient


def main():
    parser = argparse.ArgumentParser(
        description="Fetch structured policy targets from CPR public S3 bucket"
    )
    parser.add_argument("slug", nargs="?", help="Document or family URL slug")
    parser.add_argument("--family-id", dest="family_id", default=None,
                        help="Family import ID directly (skips slug resolution)")
    parser.add_argument("--json", action="store_true",
                        help="Output raw JSON")
    parser.add_argument("--pretty", action="store_true",
                        help="Pretty-print table")

    args = parser.parse_args()
    client = CPRClient()

    if not args.slug and not args.family_id:
        parser.error("Provide a slug or --family-id")

    # Resolve family import ID
    family_id = args.family_id
    slug = None
    if not family_id and args.slug:
        slug = args.slug
        try:
            resolved = client.resolve_slug(slug)
            family_id = resolved.get("data", {}).get("family_import_id")
            if not family_id:
                print(f"Slug '{slug}' doesn't resolve to a family (may be a document)", file=sys.stderr)
                sys.exit(1)
        except Exception as e:
            print(f"Error resolving slug: {e}", file=sys.stderr)
            sys.exit(1)

    # Fetch targets
    try:
        targets = client.fetch_targets(family_id)
    except Exception as e:
        print(f"Error fetching targets: {e}", file=sys.stderr)
        sys.exit(1)

    if args.json:
        print(json.dumps(targets, indent=2))
        return

    if not targets:
        print(f"No targets found for family {family_id}")
        return

    print(f"\n{'='*60}")
    print(f"🎯 Policy Targets for {slug or family_id}")
    print(f"{'='*60}")
    print(f"  {len(targets)} target(s) found\n")

    if args.pretty:
        # Table format
        header = f"{'Description':40s} {'Year':8s} {'Sector':25s} {'Type':20s}"
        print(header)
        print("-" * 100)
        for t in targets:
            desc = textwrap.shorten(t.get("Description", "?"), 38, placeholder="..")
            year = t.get("Year", "?")
            sector = textwrap.shorten(t.get("Sector", "?"), 23, placeholder="..")
            ttype = textwrap.shorten(t.get("Target type", "?"), 18, placeholder="..")
            print(f"{desc:40s} {year:8s} {sector:25s} {ttype:20s}")
    else:
        for i, t in enumerate(targets, 1):
            print(f"[{i}] {t.get('Description', '?')}")
            print(f"    Year:      {t.get('Year', '?')}")
            print(f"    Sector:    {t.get('Sector', '?')}")
            print(f"    Type:      {t.get('Target type', '?')}")
            print(f"    GHG?:      {t.get('GHG target', '?')}")
            print(f"    Net-zero?: {t.get('Net zero target?', '?')}")
            print(f"    Geography: {t.get('Geography', '?')} ({t.get('Geography ISO', '?')})")
            print(f"    Source:    {t.get('Source', '?')}")
            print()


if __name__ == "__main__":
    main()
