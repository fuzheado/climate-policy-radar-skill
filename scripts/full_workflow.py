#!/usr/bin/env python3
"""
full_workflow.py — End-to-end research workflow combining multiple CPR data sources.

Demonstrates a complete research pipeline:
  1. Search for documents on a topic
  2. For a selected result, fetch detailed document data with passages
  3. Resolve the slug and fetch structured targets from S3
  4. Fetch topic/concept definitions from CDN
  5. (Optional) Query the HF dataset for additional passages

Usage:
    python full_workflow.py "carbon tax" --country PER --output report.json
    python full_workflow.py "just transition" --limit 3 --targets
"""

import argparse
import json
import os
import sys
import textwrap
from datetime import datetime

from cpr_client import CPRClient


def research_workflow(query: str, country: str = None, limit: int = 3,
                      fetch_targets: bool = False, fetch_topics: bool = False,
                      output: str = None) -> dict:
    """Execute a complete CPR research workflow.

    Returns a report dict with all collected data.
    """
    client = CPRClient()
    report = {
        "query": query,
        "timestamp": datetime.utcnow().isoformat(),
        "search_results": [],
        "targets": {},
        "errors": [],
    }

    # Step 1: Search
    print(f"\n{'='*60}")
    print(f"Step 1: Searching for \"{query}\"")
    print(f"{'='*60}")

    filters = None
    if country:
        filters = {"countries": [country.upper()]}

    try:
        search_result = client.search(
            query_string=query,
            exact_match=True,
            keyword_filters=filters,
            page_size=limit,
        )
    except Exception as e:
        report["errors"].append(f"Search failed: {e}")
        print(f"  ❌ Search failed: {e}")
        return report

    print(f"  Found {search_result.get('total_family_hits', 0)} total matches")

    # Step 2: For each result, get detail + targets + topics
    for i, family in enumerate(search_result.get("families", [])[:limit]):
        slug = family["family_slug"]
        name = family["family_name"]
        print(f"\n{'─'*60}")
        print(f"Step 2: Processing [{i+1}/{limit}] {name}")
        print(f"{'─'*60}")

        family_report = {
            "family_name": name,
            "family_slug": slug,
            "category": family["family_category"],
            "source": family["family_source"],
            "date": family["family_date"],
            "geographies": family["family_geographies"],
            "passages": [],
            "meta": {},
        }

        # Collect passages
        for doc in family.get("family_documents", []):
            for passage in doc.get("document_passage_matches", []):
                family_report["passages"].append({
                    "document": doc["document_title"],
                    "page": passage.get("text_block_page"),
                    "text": passage["text"],
                })
        print(f"  Collected {len(family_report['passages'])} passage(s)")

        # Step 3: Fetch detailed metadata via /api/v1/documents/{slug}
        try:
            detail = client.document_detail(slug)
            print(f"  ✅ Fetched detailed document data")
            family_report["meta"]["detail_fetched"] = True
        except Exception as e:
            family_report["meta"]["detail_error"] = str(e)
            report["errors"].append(f"Detail fetch failed for {slug}: {e}")
            print(f"  ⚠️  Detail fetch failed: {e}")

        # Step 4: Fetch structured targets from S3
        if fetch_targets:
            try:
                resolved = client.resolve_slug(slug)
                family_id = resolved.get("data", {}).get("family_import_id")
                if family_id:
                    targets = client.fetch_targets(family_id)
                    if targets:
                        report["targets"][slug] = targets
                        print(f"  🎯 Found {len(targets)} structured target(s)")
                    else:
                        print(f"  📭 No targets available for this family")
            except Exception as e:
                report["errors"].append(f"Target fetch failed for {slug}: {e}")
                print(f"  ⚠️  Target fetch failed: {e}")

        # Step 5: Fetch topics from CDN
        if fetch_topics:
            # Extract concept wikibase IDs from the search result metadata
            metadata = family.get("metadata", [])
            if metadata:
                # metadata is a list of {name, value} pairs
                print(f"  🏷️  Metadata available: {len(metadata)} fields")
                family_report["meta"]["metadata"] = metadata

        report["search_results"].append(family_report)

    # Step 6: Compile summary
    report["summary"] = {
        "total_families": len(report["search_results"]),
        "total_passages": sum(
            len(r["passages"]) for r in report["search_results"]
        ),
        "total_targets": sum(
            len(t) for t in report["targets"].values()
        ),
        "errors": len(report["errors"]),
    }

    return report


def print_report(report: dict):
    """Print a human-readable report."""
    print(f"\n\n{'='*60}")
    print(f"📊 RESEARCH REPORT")
    print(f"Query: \"{report['query']}\"")
    print(f"Time:  {report['timestamp']}")
    print(f"{'='*60}")

    s = report.get("summary", {})
    print(f"\nSummary:")
    print(f"  Families:     {s.get('total_families', 0)}")
    print(f"  Passages:     {s.get('total_passages', 0)}")
    print(f"  Targets:      {s.get('total_targets', 0)}")
    print(f"  Errors:       {s.get('errors', 0)}")

    for res in report.get("search_results", []):
        print(f"\n{'─'*60}")
        print(f"📄 {res['family_name']}")
        print(f"  Slug:    {res['family_slug']}")
        print(f"  Cat:     {res['category']} | Source: {res['source']} | "
              f"Date: {res['date']}")
        print(f"  Geo:     {', '.join(res['geographies'])}")
        print(f"  Passages: {len(res['passages'])}")
        for p in res["passages"][:3]:
            wrapped = textwrap.shorten(p["text"], width=100, placeholder="...")
            print(f"    [p.{p['page']}] {wrapped}")

    targets = report.get("targets", {})
    if targets:
        print(f"\n{'─'*60}")
        print(f"🎯 Targets collected for {len(targets)} family/families")
        for slug, tlist in targets.items():
            print(f"  {slug}: {len(tlist)} target(s)")

    if report.get("errors"):
        print(f"\n⚠️  Errors ({len(report['errors'])}):")
        for err in report["errors"]:
            print(f"  • {err}")


def main():
    parser = argparse.ArgumentParser(
        description="End-to-end CPR research workflow"
    )
    parser.add_argument("query", help="Search query string")
    parser.add_argument("--country", type=str, default=None,
                        help="Filter by country (ISO alpha-3)")
    parser.add_argument("--limit", type=int, default=3,
                        help="Max families to process")
    parser.add_argument("--targets", action="store_true",
                        help="Fetch structured targets from S3")
    parser.add_argument("--topics", action="store_true",
                        help="Fetch topic/concept metadata")
    parser.add_argument("--output", type=str, default=None,
                        help="Save report as JSON file")
    parser.add_argument("--json", action="store_true",
                        help="Output raw JSON report")

    args = parser.parse_args()

    report = research_workflow(
        query=args.query,
        country=args.country,
        limit=args.limit,
        fetch_targets=args.targets,
        fetch_topics=args.topics,
    )

    if args.output:
        with open(args.output, "w") as f:
            json.dump(report, f, indent=2, default=str)
        print(f"\nReport saved to {args.output}")

    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print_report(report)


if __name__ == "__main__":
    main()
