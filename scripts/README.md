# Climate Policy Radar — Python Scripts

Demo scripts and a reusable client library for the [Climate Policy Radar](https://app.climatepolicyradar.org) public API.

## Quick Start

```bash
# 1. Create a virtual environment (one-time)
python3 -m venv .venv

# 2. Activate it
source .venv/bin/activate       # macOS/Linux
# .venv\Scripts\activate        # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run a demo
python search_demo.py "carbon tax" --limit 5
python country_overview.py peru
```

## Scripts

| Script | What it does | Example |
|---|---|---|
| `cpr_client.py` | **Reusable client library** (imported by all scripts below) | `from cpr_client import CPRClient; client = CPRClient()` |
| `search_demo.py` | Simple keyword search with optional country/year filters | `python search_demo.py "just transition" --filters '{"countries":["PER"]}'` |
| `country_overview.py` | Full policy overview for a country (documents by category) | `python country_overview.py "united-kingdom"` |
| `document_detail.py` | Fetch document/family metadata and passage text | `python document_detail.py peru-nationally-determined-contribution-ndc3-0_42b8 --passages --topics` |
| `fetch_targets.py` | Retrieve structured policy targets from public S3 | `python fetch_targets.py peru-nationally-determined-contribution-ndc3-0_42b8 --pretty` |
| `full_workflow.py` | End-to-end research pipeline (search → detail → targets → report) | `python full_workflow.py "renewable energy" --country IND --targets --output report.json` |
| `hf_dataset_query.py` | Query the Hugging Face document text dataset (requires `pip install datasets`) | `python hf_dataset_query.py --country PER --search "carbon" --limit 10` |

## Requirements

**Minimum**: `requests` (installed automatically via `requirements.txt`)

**Optional**: `datasets` (for `hf_dataset_query.py`) and `pytest` (for running tests)

All other imports are Python standard library (`os`, `json`, `argparse`, `textwrap`, `dataclasses`, etc.).

## Tests

```bash
# Unit tests only (no network, no API key)
python -m pytest tests/ -v

# Integration tests (hits the live CPR API)
python -m pytest tests/ -v --run-integration

# All tests
python -m pytest tests/ -v --run-integration
```

## How It Works

The client communicates with three CPR API endpoints:

1. **Backend API** (`app.climatepolicyradar.org/api/v1`) — search, document detail, geography summaries. Requires `app-token` header (public token embedded in the client).
2. **Families API** (`api.climatepolicyradar.org`) — family metadata, slug resolution, geography listing. No auth required.
3. **Supplementary data** — policy targets from a public S3 bucket, concept definitions from the CDN.

See the main `SKILL.md` for full API documentation.
