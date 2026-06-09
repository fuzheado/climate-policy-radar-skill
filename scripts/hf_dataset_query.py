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

    # Check for HF_TOKEN early and show setup instructions
    hf_token = os.environ.get("HF_TOKEN")
    has_token = bool(hf_token)

    if not has_token:
        print(
            "=" * 60,
            "\nHugging Face authentication required\n",
            "=" * 60,
            "\nThe CPR dataset (ClimatePolicyRadar/all-document-text-data) is "
            "gated — you must be logged in to access it.\n",
            "\nStep-by-step setup:",
            "\n  1. Create a free Hugging Face account:",
            "\n       https://huggingface.co/join",
            "\n",
            "\n  2. Visit the dataset page and click \"Agree and access repository\":",
            "\n       https://huggingface.co/datasets/ClimatePolicyRadar/all-document-text-data",
            "\n       (You must accept CPR's terms of use even for non-commercial access.)",
            "\n",
            "\n  3. Generate a read-only access token:",
            "\n       https://huggingface.co/settings/tokens",
            "\n       (Create a token with \"read\" scope — no write access needed.)",
            "\n",
            "\n  4. Set it in your environment:",
            "\n       export HF_TOKEN=hf_your_token_here",
            "\n",
            "\n---",
            "\nAlternative: Use the CPR REST API instead (no account needed):",
            "\n",
            "\n  python search_demo.py \"carbon\" --filters '{{\"countries\":[\"PER\"]}}' --passages",
            "\n  python country_overview.py peru",
            "\n",
            "=" * 60,
            file=sys.stderr, sep="",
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
        err_msg = str(e).lower()
        print(file=sys.stderr)
        if has_token and ("gated" in err_msg or "authenticated" in err_msg):
            print(
                "=" * 60,
                "\nAuthentication failed (even with HF_TOKEN set)\n",
                "=" * 60,
                "\nThis usually means one of the following:",
                "\n",
                "\n  1. You haven't accepted the dataset's terms of use yet.",
                "\n     Visit this page and click \"Agree and access repository\":",
                "\n       https://huggingface.co/datasets/ClimatePolicyRadar/all-document-text-data",
                "\n",
                "\n  2. Your token may not have read scope.",
                "\n     Go to https://huggingface.co/settings/tokens and ensure",
                "\n     the token has at least \"read\" access to public datasets.",
                "\n",
                "\n  3. Your token is expired or invalid.",
                "\n     Generate a new one at https://huggingface.co/settings/tokens",
                "\n",
                "\n  Alternatively, use `huggingface-cli login` instead of HF_TOKEN:",
                "\n       huggingface-cli login",
                "\n       (Then re-run this script without setting HF_TOKEN.)",
                "\n",
                "\n---",
                "\nStill stuck? Use the CPR REST API instead (no account needed):",
                "\n",
                "\n  python search_demo.py \"carbon\" --filters '{{\"countries\":[\"PER\"]}}' --passages",
                "\n  python country_overview.py peru",
                "\n",
                "=" * 60,
                file=sys.stderr, sep="",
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
