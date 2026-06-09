#!/usr/bin/env python3
"""
hf_dataset_query.py — Query the Hugging Face CPR document text dataset.

CPR publishes all document text (passages/chunks) openly on Hugging Face.
This script demonstrates how to search and filter the dataset.

Requirements:
    pip install datasets

Usage:
    python hf_dataset_query.py --country PER
    python hf_dataset_query.py --country PER --search "carbon"
    python hf_dataset_query.py --search "renewable energy" --limit 10
    python hf_dataset_query.py --corpus "Laws and policies" --search "electric vehicle"
    python hf_dataset_query.py --info
"""

import argparse
import json
import os
import sys
import textwrap


def main():
    parser = argparse.ArgumentParser(
        description="Query the CPR Hugging Face document text dataset"
    )
    parser.add_argument("--country", type=str, default=None,
                        help="Filter by ISO alpha-3 country code (e.g. 'PER')")
    parser.add_argument("--search", type=str, default=None,
                        help="Search for text in passages (case-insensitive substring)")
    parser.add_argument("--corpus", type=str, default=None,
                        help="Filter by corpus type ('Laws and policies' or 'UNFCCC submissions')")
    parser.add_argument("--limit", type=int, default=5,
                        help="Number of results to show")
    parser.add_argument("--info", action="store_true",
                        help="Show dataset info only")
    parser.add_argument("--json", action="store_true",
                        help="Output raw JSON")

    args = parser.parse_args()

    if args.info:
        print_dataset_info()
        return

    query_hf_dataset(args)


def print_dataset_info():
    """Print information about the HF dataset."""
    info = {
        "dataset": "ClimatePolicyRadar/all-document-text-data",
        "license": "CC BY 4.0",
        "description": (
            "All document text from Climate Policy Radar, split into passage chunks. "
            "Each row is one text block with document metadata."
        ),
        "key_columns": [
            "text_block — the passage text",
            "document_metadata.corpus_type_name — 'Laws and policies' or 'UNFCCC submissions'",
            "document_metadata.geography_iso — ISO3 country code",
            "document_metadata.document_title — title of the source document",
            "document_metadata.document_type — type (Law, Policy, NDC, etc.)",
            "document_metadata.publication_date — when the document was published",
            "page_number — page number in source PDF",
            "text_block_coords — coordinates on the page for locating text",
        ],
        "usage": "from datasets import load_dataset\nds = load_dataset('ClimatePolicyRadar/all-document-text-data', split='train')",
        "note": "Install with: pip install datasets",
    }
    print(json.dumps(info, indent=2))


def query_hf_dataset(args):
    """Query the HF dataset with optional filters."""
    try:
        from datasets import load_dataset
    except ImportError:
        print(
            "The 'datasets' library is required. Install it with:\n"
            "  pip install datasets\n\n"
            "Alternatively, you can download the dataset manually from:\n"
            "  huggingface.co/datasets/ClimatePolicyRadar/all-document-text-data",
            file=sys.stderr,
        )
        sys.exit(1)

    # Check for HF_TOKEN early
    hf_token = os.environ.get("HF_TOKEN")
    if not hf_token:
        print(
            "Note: The CPR dataset on Hugging Face is gated and requires authentication.\n"
            "\n"
            "To set up access:\n"
            "  1. Create a Hugging Face account: https://huggingface.co/join\n"
            "  2. Generate a read token: https://huggingface.co/settings/tokens\n"
            "  3. Set it as an environment variable:\n"
            "       export HF_TOKEN=hf_...\n"
            "\n"
            "Alternatively, you can use the CPR API instead:\n"
            "  python search_demo.py \"your query\" --filters '{{\"countries\":[\"PER\"]}}' --passages\n"
            "  python country_overview.py peru\n",
            file=sys.stderr,
        )
    
    print("Loading dataset (this may take a moment on first run)...", file=sys.stderr)
    try:
        load_kwargs = {"split": "train", "streaming": args.limit <= 20}
        if hf_token:
            load_kwargs["token"] = hf_token
        ds = load_dataset(
            "ClimatePolicyRadar/all-document-text-data",
            **load_kwargs,
        )
    except Exception as e:
        err_msg = str(e)
        if "gated" in err_msg.lower() or "authenticated" in err_msg.lower():
            print(
                f"\nAuthentication failed. The dataset requires a Hugging Face token.\n"
                f"Set HF_TOKEN in your environment or run:\n"
                f"  huggingface-cli login\n",
                file=sys.stderr,
            )
        else:
            print(f"Error loading dataset: {e}", file=sys.stderr)
        sys.exit(1)

    # Apply filters
    filtered = ds

    if args.country:
        filtered = filtered.filter(
            lambda x: x["document_metadata"]["geography_iso"] == args.country.upper()
        )

    if args.corpus:
        filtered = filtered.filter(
            lambda x: x["document_metadata"]["corpus_type_name"] == args.corpus
        )

    if args.search:
        search_lower = args.search.lower()
        filtered = filtered.filter(
            lambda x: search_lower in x["text_block"].lower()
        )

    # Collect results
    results = []
    for i, row in enumerate(filtered):
        if i >= args.limit:
            break
        meta = row.get("document_metadata", {})
        results.append({
            "text": row.get("text_block", "")[:500],
            "document_title": meta.get("document_title", "?"),
            "document_type": meta.get("document_type", "?"),
            "country": meta.get("geography_iso", "?"),
            "corpus_type": meta.get("corpus_type_name", "?"),
            "page": row.get("page_number"),
        })

    if args.json:
        print(json.dumps(results, indent=2))
        return

    if not results:
        print("No matching passages found.")
        return

    print(f"\n{'='*60}")
    filters_desc = []
    if args.country:
        filters_desc.append(f"country={args.country}")
    if args.corpus:
        filters_desc.append(f"corpus={args.corpus}")
    if args.search:
        filters_desc.append(f'search="{args.search}"')
    print(f"Results ({', '.join(filters_desc) or 'no filters'}):")
    print(f"{'='*60}\n")

    for i, r in enumerate(results, 1):
        print(f"[{i}] {r['document_title']}")
        print(f"    Type: {r['document_type']} | Country: {r['country']} | Page: {r['page']}")
        text = r['text']
        wrapped = textwrap.shorten(text, width=120, placeholder="...")
        print(f"    {wrapped}")
        print()


if __name__ == "__main__":
    main()
