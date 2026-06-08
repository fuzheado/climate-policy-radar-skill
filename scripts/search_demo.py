#!/usr/bin/env python3
"""
search_demo.py — Simple string search against the CPR API.

Usage:
    python search_demo.py "carbon tax" --filters '{"countries": ["PER"]}' --limit 5
    python search_demo.py "just transition" --exact --year-start 2020
    python search_demo.py ""  # Browse mode (no query, just filters)
"""

import argparse
import json
import sys
import textwrap

from cpr_client import CPRClient


def main():
    parser = argparse.ArgumentParser(description="Search Climate Policy Radar")
    parser.add_argument("query", nargs="?", default="", help="Search query string")
    parser.add_argument("--exact", action="store_true", default=True,
                        help="Exact match mode (default: on)")
    parser.add_argument("--no-exact", action="store_false", dest="exact",
                        help="Disable exact match")
    parser.add_argument("--filters", type=str, default=None,
                        help='JSON filters, e.g. \'{"countries": ["PER"]}\'')
    parser.add_argument("--year-start", type=int, default=None,
                        help="Start year")
    parser.add_argument("--year-end", type=int, default=None,
                        help="End year")
    parser.add_argument("--limit", type=int, default=5,
                        help="Number of results to show")
    parser.add_argument("--passages", action="store_true",
                        help="Show passage text")
    parser.add_argument("--json", action="store_true",
                        help="Output raw JSON")
    parser.add_argument("--max-passages", type=int, default=3,
                        help="Max passages per document")

    args = parser.parse_args()

    filters = json.loads(args.filters) if args.filters else None
    year_range = None
    if args.year_start or args.year_end:
        year_range = [args.year_start, args.year_end]

    client = CPRClient()

    try:
        result = client.search(
            query_string=args.query,
            exact_match=args.exact,
            keyword_filters=filters,
            year_range=year_range,
            page_size=args.limit,
            max_passages_per_doc=args.max_passages,
        )
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    if args.json:
        print(json.dumps(result, indent=2))
        return

    hits = result.get("hits", 0)
    total = result.get("total_family_hits", 0)
    print(f"\n{'='*60}")
    print(f"Search: \"{args.query or '(browse)'}\"")
    print(f"Results: {hits} families shown, {total} total matches")
    print(f"{'='*60}\n")

    for i, family in enumerate(result.get("families", []), 1):
        print(f"[{i}] {family['family_name']}")
        print(f"    Slug:      {family['family_slug']}")
        print(f"    Category:  {family['family_category']}")
        print(f"    Source:    {family['family_source']}")
        print(f"    Date:      {family['family_date']}")
        print(f"    Geography: {', '.join(family['family_geographies'])}")
        print(f"    Passages:  {family['total_passage_hits']}")

        if args.passages:
            for doc in family.get("family_documents", []):
                title = doc["document_title"]
                for passage in doc.get("document_passage_matches", []):
                    page = passage.get("text_block_page", "?")
                    text = passage["text"]
                    wrapped = textwrap.shorten(text, width=120, placeholder="...")
                    print(f"\n      📄 {title} (p.{page})")
                    print(f"        {wrapped}")
        print()


if __name__ == "__main__":
    main()
