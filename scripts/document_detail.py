#!/usr/bin/env python3
"""
document_detail.py — Fetch document/family detail with passages.

Usage:
    python document_detail.py peru-nationally-determined-contribution-ndc3-0_42b8
    python document_detail.py peru-nationally-determined-contribution-ndc3-0_42b8 --passages
    python document_detail.py --import-id CCLW.family.10121.0
"""

import argparse
import json
import sys
import textwrap

from cpr_client import CPRClient


def main():
    parser = argparse.ArgumentParser(
        description="Fetch detailed document/family information from CPR"
    )
    parser.add_argument("slug", nargs="?", help="Document or family URL slug")
    parser.add_argument("--import-id", dest="import_id", default=None,
                        help="Family import ID (instead of slug)")
    parser.add_argument("--document-id", dest="doc_id", default=None,
                        help="Document import ID (instead of slug)")
    parser.add_argument("--passages", action="store_true",
                        help="Show passage text")
    parser.add_argument("--topics", action="store_true",
                        help="Show topic/concept labels")
    parser.add_argument("--resolve-only", action="store_true",
                        help="Only resolve slug to import IDs")
    parser.add_argument("--json", action="store_true",
                        help="Output raw JSON")

    args = parser.parse_args()
    client = CPRClient()

    if not args.slug and not args.import_id and not args.doc_id:
        parser.error("Provide a slug, --import-id, or --document-id")

    if args.resolve_only and args.slug:
        try:
            resolved = client.resolve_slug(args.slug)
            print(json.dumps(resolved, indent=2))
            return
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

    try:
        if args.doc_id:
            data = client.document_detail_by_id(args.doc_id)
        elif args.import_id:
            data = client.family_detail(args.import_id)
        elif args.slug:
            data = client.document_detail(args.slug)
        else:
            raise ValueError("No identifier provided")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    if args.json:
        print(json.dumps(data, indent=2))
        return

    families = data.get("families", data.get("data", []))
    if isinstance(families, dict):
        families = [families]

    for fam in families:
        print(f"\n{'='*60}")
        print(f"📄 {fam.get('family_name') or fam.get('title', 'Unknown')}")
        print(f"{'='*60}")
        print(f"  Slug:      {fam.get('family_slug') or fam.get('slug', '?')}")
        print(f"  Category:  {fam.get('family_category') or fam.get('category', '?')}")
        print(f"  Date:      {fam.get('family_date') or fam.get('published_date', '?')}")
        print(f"  Source:    {fam.get('family_source') or fam.get('organisation', '?')}")
        geos = fam.get("family_geographies") or fam.get("geographies", [])
        print(f"  Geography: {', '.join(geos) if geos else '?'}")
        print(f"  Corpus:    {fam.get('corpus_type_name') or fam.get('corpus_type_name', '?')}")

        # Description/summary
        desc = fam.get("family_description") or fam.get("summary", "")
        if desc:
            print(f"  Description:")
            for line in textwrap.wrap(desc, width=72):
                print(f"    {line}")

        # Topics/concepts
        if args.topics:
            concepts = fam.get("concepts", [])
            if concepts:
                print(f"\n  🏷️  Topics:")
                for c in concepts:
                    label = c.get("preferred_label", c.get("relation", "?"))
                    print(f"    • {label}")

        # Passages
        if args.passages:
            docs = fam.get("family_documents") or fam.get("documents", [])
            for doc in docs:
                title = doc.get("document_title") or doc.get("title", "Document")
                print(f"\n  📄 {title}")
                passages = doc.get("document_passage_matches", [])
                for p in passages:
                    page = p.get("text_block_page", "?")
                    text = p["text"]
                    wrapped = textwrap.shorten(text, width=120, placeholder="...")
                    print(f"    [p.{page}] {wrapped}")

        print()


if __name__ == "__main__":
    main()
