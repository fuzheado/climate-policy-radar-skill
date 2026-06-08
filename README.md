# Climate Policy Radar Skill

A navigational skill + Python client library for programmatic access to [Climate Policy Radar](https://app.climatepolicyradar.org) — a searchable database of 30,000+ climate laws, policies, NDCs, and UN submissions.

This repo documents how to work with CPR's **public REST API**, its SSR web pages, and complementary data sources (Hugging Face dataset, public S3 bucket, CDN concept files).

---

## What's Inside

```
├── SKILL.md                          # Full navigation skill (API reference, workflows, blockers resolved)
├── scripts/
│   ├── cpr_client.py                 # Reusable Python client for all API endpoints
│   ├── search_demo.py                # Keyword search with filters
│   ├── country_overview.py           # Full policy overview per country
│   ├── document_detail.py            # Fetch document passages and topics
│   ├── fetch_targets.py              # Structured policy targets from S3
│   ├── full_workflow.py              # End-to-end research pipeline
│   ├── hf_dataset_query.py           # Query the Hugging Face document dataset
│   ├── requirements.txt              # Dependencies (requests only)
│   └── README.md                     # Script-specific setup guide
├── tests/
│   ├── test_client.py                # 29 unit tests (no network)
│   ├── test_api_integration.py       # 18 live API integration tests
│   └── conftest.py                   # Fixtures and mock data
└── references/
    ├── country-slugs.md              # All CPR geography slugs
    ├── topic-taxonomy.md             # Complete topic tag taxonomy
    └── cpr-sdk.md                    # Notes on the Python SDK
```

---

## Quick Start

```bash
# Clone
git clone https://github.com/fuzheado/climate-policy-radar-skill.git
cd climate-policy-radar-skill

# Set up virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies (requests is the only third-party package)
pip install -r scripts/requirements.txt

# Run a search
python scripts/search_demo.py "carbon tax" --limit 5

# Get a country overview
python scripts/country_overview.py peru

# Fetch document detail with passages
python scripts/document_detail.py peru-nationally-determined-contribution-ndc3-0_42b8 --passages

# Full research pipeline
python scripts/full_workflow.py "renewable energy" --country IND --targets
```

---

## Tests

```bash
# Unit tests only (no network required)
python -m pytest tests/ -v

# Integration tests against the live API
python -m pytest tests/ -v --run-integration

# Everything
python -m pytest tests/ -v --run-integration
```

**47 tests total** — 29 unit + 18 integration — all passing against the live CPR API.

---

## API Overview

The Python client wraps three data sources:

| Service | Base URL | Auth | Use |
|---|---|---|---|
| **Backend API** | `app.climatepolicyradar.org/api/v1` | Public JWT token | Search, document detail, geography summaries |
| **Families API** | `api.climatepolicyradar.org` | None | Family metadata, slug resolution, geographies |
| **S3 Bucket** | `cpr-production-targets-json-store.s3.eu-west-1.amazonaws.com` | None | Structured policy targets |

The JWT token is publicly available from the open-source frontend repo and is embedded in the client — no sign-up required.

---

## Key Findings

The original CPR navigation skill documented three blockers with the **SSR web frontend** (search returns 0 results, document viewer shows no text, direct URLs return permissions errors). Analysis of CPR's open-source backend (`navigator-backend`) and frontend (`navigator-frontend`) revealed that all three are **frontend-only limitations** — the **real REST API works fine** for all of them:

| Blocker | SSR Page | ✅ API Remedy |
|---|---|---|
| Search returns 0 results | `/search?q=term` (JS-rendered) | `POST /api/v1/searches` with query + filters |
| Document viewer has no text | `/documents/{slug}` (shell only) | `GET /api/v1/documents/{slug}` returns passages |
| Direct URL permissions error | Session-based frontend check | `GET /api/v1/documents/{slug}` has no such restriction |

---

## License

Data from Climate Policy Radar is CC BY 4.0. Scripts and documentation in this repo are provided for research purposes.
