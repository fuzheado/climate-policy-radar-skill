---
name: climate-policy-radar
description: >
  Navigate and extract research-grade information from Climate Policy Radar (CPR)
  at app.climatepolicyradar.org. Use this skill whenever the user wants to research
  climate laws, policies, NDCs, or national climate commitments using CPR — including
  finding documents for a specific country, extracting policy targets, comparing NDC
  versions, retrieving full document text, or building structured research from CPR's
  database. Also use when the user asks about what policies a country has, what their
  NDC says, or wants to cross-reference CPR data with other climate databases. Trigger
  even if the user doesn't mention CPR explicitly but is doing country-level climate
  policy research that CPR would cover.
---

# Climate Policy Radar — Navigation Skill

Climate Policy Radar (CPR) is a UK nonprofit with a searchable database of 30,000+
climate laws, policies, NDCs, and UN submissions. This skill documents how to navigate
it effectively via its **public REST API**, its SSR web pages, and complementary data
sources (Hugging Face dataset, public S3 bucket, CDN concept files).

---

## Architecture Overview

```
Frontend (Next.js SSR — limited programmatic utility)
  app.climatepolicyradar.org
  ├── /geographies/{slug}           ← Country hub page (SSR, fetchable)
  ├── /document/{slug}_{id}         ← Document metadata page (SSR, good metadata)
  ├── /documents/{slug}_{id}        ← Document viewer (JS-rendered, no text via fetch)
  └── /search                       ← Search UI (entirely JS, 0 results via fetch)

Backend API (primary programmatic interface — fully documented, no user auth required)
  app.climatepolicyradar.org/api/v1
  ├── POST /searches                ← Full-text search with filters & passages
  ├── POST /searches/download-csv   ← Download search results as CSV
  ├── GET  /documents/{slug}        ← Family/document detail with passages
  ├── GET  /families/{import_id}    ← Family detail from Vespa with concepts
  ├── GET  /document/{import_id}    ← Document detail from Vespa
  ├── GET  /summaries/geography/{x} ← Documents grouped by geography
  ├── GET  /config                  ← Geographies, corpus types, languages
  ├── GET  /homepage-counts         ← Document counts by category
  ├── GET  /latest                  ← Most recently added families
  └── GET  /collections/{slug}      ← Collection details

Families API (no auth required)
  api.climatepolicyradar.org
  ├── GET /families/?corpus.import_id=...       ← List families with filters
  ├── GET /families/slugs/{slug}                ← Resolve URL slug → import IDs
  ├── GET /families/{import_id}                 ← Family metadata (RDS)
  ├── GET /families/documents/{import_id}       ← Document metadata (RDS)
  ├── GET /families/collections/{collection_id} ← Collection with family list
  └── GET /families/aggregations/by-geography   ← Document counts by geography

Geographies API (no auth required)
  api.climatepolicyradar.org
  ├── GET /geographies/                         ← All geographies (regions, countries, subdivisions)
  ├── GET /geographies/{slug}                   ← Single geography with stats
  ├── GET /geographies/countries                ← All countries
  ├── GET /geographies/countries/{code}         ← Country by ISO alpha-3
  ├── GET /geographies/regions                  ← All regions
  ├── GET /geographies/regions/{slug}/countries ← Countries in a region
  └── GET /geographies/subdivisions/{iso}       ← Subdivisions by country ISO alpha-3

Supplementary data sources
  ├── cdn.climatepolicyradar.org/concepts/{wikibase_id}.json     ← Topic/concept definitions
  └── cpr-production-targets-json-store.s3.eu-west-1.amazonaws.com/families/{id}.json  ← Targets
```

---

## Authentication

### Backend API (`app.climatepolicyradar.org/api/v1`)

Requires an `app-token` header containing a JWT. A public production token is embedded
in the open-source frontend repo:

```
BACKEND_API_TOKEN=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhbGxvd2VkX2NvcnBvcmFfaWRzIjpbIkFjYWRlbWljLmNvcnB1cy5MaXRpZ2F0aW9uLm4wMDAwIiwiQ0NMVy5jb3JwdXMuaTAwMDAwMDAxLm4wMDAwIiwiQ1BSLmNvcnB1cy5Hb2xkc3RhbmRhcmQubjAwMDAiLCJDUFIuY29ycHVzLmkwMDAwMDAwMS5uMDAwMCIsIkNQUi5jb3JwdXMuaTAwMDAwMDAyLm4wMDAwIiwiQ1BSLmNvcnB1cy5pMDAwMDA1ODkubjAwMDAiLCJDUFIuY29ycHVzLmkwMDAwMDU5MS5uMDAwMCIsIkNQUi5jb3JwdXMuaTAwMDAwNTkyLm4wMDAwIiwiSUNDTi5jb3JwdXMuaTAwMDAwMDAxLm4wMDAwIiwiTUNGLmNvcnB1cy5BRi5HdWlkYW5jZSIsIk1DRi5jb3JwdXMuQUYubjAwMDAiLCJNQ0YuY29ycHVzLkNJRi5HdWlkYW5jZSIsIk1DRi5jb3JwdXMuQ0lGLm4wMDAwIiwiTUNGLmNvcnB1cy5HQ0YuR3VpZGFuY2UiLCJNQ0YuY29ycHVzLkdDRi5uMDAwMCIsIk1DRi5jb3JwdXMuR0VGLkd1aWRhbmNlIiwiTUNGLmNvcnB1cy5HRUYubjAwMDAiLCJPRVAuY29ycHVzLmkwMDAwMDAwMS5uMDAwMCIsIlVOLmNvcnB1cy5VTkNCRC5uMDAwMCIsIlVOLmNvcnB1cy5VTkNDRC5uMDAwMCIsIlVORkNDQy5jb3JwdXMuaTAwMDAwMDAxLm4wMDAwIl0sInN1YiI6IkNQUiIsImF1ZCI6ImxvY2FsaG9zdCIsImlzcyI6IkNsaW1hdGUgUG9saWN5IFJhZGFyIiwiZXhwIjoyMDkzMDk5MzU4LjAsImlhdCI6MTc3NzQ4MDE1OH0.Wqjqom_X4AnM9sdFni3WROIK6-_D8ssJuYTZXVdxLM4
```

Usage:
```bash
# Search
curl -X POST https://app.climatepolicyradar.org/api/v1/searches \
  -H "Content-Type: application/json" \
  -H "app-token: $BACKEND_API_TOKEN" \
  -d '{"query_string": "carbon tax", "exact_match": true}'

# Document detail
curl https://app.climatepolicyradar.org/api/v1/documents/peru-nationally-determined-contribution-ndc3-0_42b8 \
  -H "app-token: $BACKEND_API_TOKEN"
```

### Families API (`api.climatepolicyradar.org`)

**No authentication required.** The families API is publicly accessible. It does not
require an `app-token` header (but accepts it if provided).

### Geographies API (`api.climatepolicyradar.org/geographies`)

**No authentication required.** Fully public.

---

## URL Patterns Reference

```
# SSR pages (limited utility, see caveats below)
app.climatepolicyradar.org/geographies/{country-slug}    ✅ Best SSR page
app.climatepolicyradar.org/document/{slug}_{id}          ⚠️ Metadata only, no text
app.climatepolicyradar.org/documents/{slug}_{id}         ❌ JS shell, no text
app.climatepolicyradar.org/search                        ❌ Entirely JS

# API endpoints (preferred)
POST  app.climatepolicyradar.org/api/v1/searches         ✅ Full-text search
GET   app.climatepolicyradar.org/api/v1/documents/{slug} ✅ Family/doc detail with passages
GET   app.climatepolicyradar.org/api/v1/families/{id}    ✅ Family detail (Vespa)
GET   app.climatepolicyradar.org/api/v1/document/{id}    ✅ Document detail (Vespa)
GET   app.climatepolicyradar.org/api/v1/summaries/geography/{slug}  ✅ Country summary
GET   app.climatepolicyradar.org/api/v1/config           ✅ App configuration
GET   app.climatepolicyradar.org/api/v1/collections/{slug}         ✅ Collection detail
GET   app.climatepolicyradar.org/api/v1/geo_stats/{key}            ✅ Geo statistics
GET   app.climatepolicyradar.org/api/v1/latest           ✅ Latest families

GET   api.climatepolicyradar.org/families/slugs/{slug}   ✅ Resolve slug → import IDs
GET   api.climatepolicyradar.org/families/{import_id}    ✅ Family metadata
GET   api.climatepolicyradar.org/families/documents/{import_id}   ✅ Document metadata
GET   api.climatepolicyradar.org/families/collections/{id}        ✅ Collection (families API)
GET   api.climatepolicyradar.org/geographies/{slug}      ✅ Geography with stats
GET   api.climatepolicyradar.org/geographies/countries   ✅ All countries
GET   api.climatepolicyradar.org/geographies/regions     ✅ All regions
GET   api.climatepolicyradar.org/geographies/subdivisions/{iso}  ✅ Country subdivisions
```

---

## Detailed API Reference

### POST /api/v1/searches — Full-Text Search

**Request body** (JSON):
```json
{
  "query_string": "carbon tax",
  "exact_match": true,
  "keyword_filters": {
    "sources": ["CCLW"],
    "categories": ["Legislative", "Executive"],
    "countries": ["PER"],
    "languages": ["English"],
    "regions": [],
    "subdivisions": []
  },
  "year_range": [2015, 2024],
  "sort_field": "date",
  "sort_order": "desc",
  "offset": 0,
  "page_size": 10,
  "limit": 100,
  "max_passages_per_doc": 3,
  "corpus_import_ids": ["CCLW.corpus.i00000001.n0000"]
}
```

| Field | Type | Default | Description |
|---|---|---|---|
| `query_string` | string | (required) | Search query. Empty string = browse mode (no passage matching) |
| `exact_match` | boolean | `true` | Exact match (BM25) vs semantic search (semantic is deprecated) |
| `keyword_filters` | object | `null` | Filters: `sources`, `countries` (ISO alpha-3), `regions`, `categories`, `languages`, `subdivisions` |
| `year_range` | [int\|null, int\|null] | `null` | Publication year range |
| `sort_field` | "date" \| "title" | `"date"` | Sort by |
| `sort_order` | "asc" \| "desc" | `"desc"` | Sort order |
| `offset` | int | `0` | Result offset (max 500) |
| `page_size` | int | `10` | Results per page (max 500) |
| `limit` | int | `100` | Max total results to fetch from Vespa |
| `max_passages_per_doc` | int | `3` | Max passage matches per document |
| `corpus_import_ids` | [string] | token's corpora | Restrict to specific corpora |

**Response**:
```json
{
  "hits": 10,
  "total_family_hits": 47,
  "query_time_ms": 134,
  "total_time_ms": 167,
  "continuation_token": null,
  "this_continuation_token": null,
  "prev_continuation_token": null,
  "families": [
    {
      "family_slug": "peru-law-framework-on-climate-change_1882",
      "family_name": "Law Framework on Climate Change",
      "family_description": "...",
      "family_category": "Legislative",
      "family_date": "2018-04-17",
      "family_source": "CCLW",
      "corpus_import_id": "CCLW.corpus.i00000001.n0000",
      "corpus_type_name": "Laws and Policies",
      "family_geographies": ["PER"],
      "family_metadata": {},
      "family_title_match": false,
      "family_description_match": true,
      "total_passage_hits": 8,
      "family_documents": [
        {
          "document_title": "Peru Law Framework on Climate Change",
          "document_slug": "peru-law-framework-on-climate-change_1882",
          "document_type": "Law",
          "document_source_url": "...",
          "document_url": "https://cdn.climatepolicyradar.org/...pdf",
          "document_content_type": "application/pdf",
          "document_passage_matches": [
            {
              "text": "The purpose of this Law is to establish...",
              "text_block_id": "...",
              "text_block_page": 1,
              "text_block_coords": [[0.1, 0.2], [0.9, 0.3]],
              "concepts": [...]
            }
          ]
        }
      ]
    }
  ]
}
```

### GET /api/v1/documents/{slug} — Document/Family Detail

Resolves a URL slug (e.g., `peru-nationally-determined-contribution-ndc3-0_42b8`) to a
family or document and returns full metadata from RDS + passage text from Vespa.

Requires `app-token` header. Returns `FamilyAndDocumentsResponse` if the slug resolves
to a family, or `FamilyDocumentWithContextResponse` if it resolves to a document.

### GET /api/v1/summaries/geography/{slug} — Geography Summary

Returns documents grouped by category for a geography. Takes a slug (e.g., `peru`) or
ISO alpha-3 code (e.g., `PER`). Returns top 5 families in each category with counts.
Requires `app-token` header.

**Example**: `GET /api/v1/summaries/geography/peru` → families grouped by Legislative,
Executive, Policy, etc., with document counts per category.

### GET /api/v1/config — Application Config

Returns geographies tree, corpus types with taxonomies, and languages. Used by the
frontend to populate filter dropdowns. Requires `app-token` header.

### GET api.climatepolicyradar.org/families/slugs/{slug} — Slug Resolution

Resolves a URL slug to its underlying import IDs. Returns:
```json
{
  "data": {
    "name": "peru-nationally-determined-contribution-ndc3-0_42b8",
    "family_import_id": "CCLW.family.10121.0",
    "family_document_import_id": "CCLW.document.54321.0",
    "collection_import_id": null,
    "created": "2024-01-15T10:30:00"
  }
}
```

### GET api.climatepolicyradar.org/families/?corpus.import_id=... — Family List

Lists all families, filterable by corpus import ID. Returns paginated results with
full family metadata including documents, events, collections, concepts, and geographies.

---

## Resolving the Three SSR Blockers

Each of the three issues documented in the original skill is a limitation of the
**SSR web frontend**, not the underlying data. Here are the remedies:

### Blocker 1: Search UI (JS-rendered, 0 results)

**SSR page**: `/search?q=term` → 0 results (JS-rendered)
**✅ Remedy**: Use the REST API:
```bash
curl -X POST https://app.climatepolicyradar.org/api/v1/searches \
  -H "app-token: $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query_string": "carbon tax", "exact_match": true, "page_size": 10}'
```
Returns structured results with passages, metadata, and pagination.

### Blocker 2: Document text viewer (tags only, no passage text)

**SSR page**: `/documents/{slug}` → topic tags only
**✅ Remedy**: Use the REST API:
```bash
# Option A: Get family + all passages
curl https://app.climatepolicyradar.org/api/v1/documents/{slug} \
  -H "app-token: $TOKEN"

# Option B: Get from Vespa directly (includes concepts)
curl "https://app.climatepolicyradar.org/api/v1/families/{import_id}?max_hits_per_family=100" \
  -H "app-token: $TOKEN"
```

### Blocker 3: Direct URL construction (permissions error)

**SSR page**: URL not in prior search → permissions error
**✅ Remedy**: The API has no such restriction. You can fetch any slug directly:
```bash
curl https://app.climatepolicyradar.org/api/v1/documents/peru-nationally-determined-contribution-ndc3-0_42b8 \
  -H "app-token: $TOKEN"
```
The "search first" requirement is a frontend session concept, not an API restriction.

---

## Common Workflows

### Workflow A: Simple text search

```python
import requests

token = "eyJhbGciOiJIUzI1NiIs..."  # from .env.example
resp = requests.post(
    "https://app.climatepolicyradar.org/api/v1/searches",
    headers={"app-token": token, "Content-Type": "application/json"},
    json={"query_string": "carbon tax", "exact_match": True, "page_size": 5},
)
for family in resp.json()["families"]:
    print(family["family_name"], "-", family["family_category"])
```

### Workflow B: Country policy overview

1. Fetch geography summary: `GET /api/v1/summaries/geography/{country-slug}`
2. This returns documents grouped by category (Legislative, Executive, Policy, UNFCCC)
3. For each document, get detail: `GET /api/v1/documents/{slug}` to see passages
4. For structured targets: `GET {TARGETS_URL}/families/{family_import_id}.json`

### Workflow C: Compare NDC versions

1. Fetch geography summary for the country
2. Find all UNFCCC documents
3. Fetch each document page via `GET /api/v1/documents/{slug}`
4. Each family lists its collection membership — get collection via `GET /api/v1/collections/{slug}`
5. The collection contains all NDC versions with links

### Workflow D: Get document passages for analysis

```python
# 1. Search for documents about a topic
search_resp = requests.post(
    "https://app.climatepolicyradar.org/api/v1/searches",
    headers={"app-token": token},
    json={"query_string": "just transition", "page_size": 20},
)
for family in search_resp.json()["families"]:
    for doc in family["family_documents"]:
        for passage in doc["document_passage_matches"]:
            print(passage["text_block_page"], passage["text"])
```

### Workflow E: Hugging Face dataset for bulk research

The HF dataset contains all document text as passages. Download and search locally:

```python
# pip install datasets
from datasets import load_dataset

ds = load_dataset("ClimatePolicyRadar/all-document-text-data", split="train")

# Filter by country
peru = ds.filter(lambda x: x["document_metadata"]["geography_iso"] == "PER")

# Filter by text search
carbon = ds.filter(lambda x: "carbon" in x["text_block"].lower())

# Access columns
for row in carbon:
    print(row["document_metadata"]["document_title"])
    print(row["text_block"][:200])
    print("---")
```

### Workflow F: Fetch structured targets from S3

Targets (emission reduction targets, net-zero targets, sector targets) are stored
per family in a public S3 bucket:

```python
import requests

# First, get the family import ID
slug_resp = requests.get(
    "https://api.climatepolicyradar.org/families/slugs/peru-law-framework-on-climate-change_1882"
).json()
family_id = slug_resp["data"]["family_import_id"]

# Then fetch targets
targets = requests.get(
    f"https://cpr-production-targets-json-store.s3.eu-west-1.amazonaws.com/families/{family_id}.json"
).json()

for target in targets:
    print(target["Description"], "-", target["Year"], "-", target["Sector"])
```

---

## Fallback Chain (Error Recovery)

When a primary method fails, use this cascade:

```
1. REST API (POST /api/v1/searches, GET /api/v1/documents/{slug})
   ↓ on 401/403 → token expired, check BACKEND_API_TOKEN
   ↓ on 404 → slug/ID doesn't exist, try alternative slug format
   ↓ on 429 → rate limited, wait 1s and retry
   
2. Families API (api.climatepolicyradar.org/families/...)
   ↓ on 404 → try different slug variant (with/without suffix)
   
3. Hugging Face dataset (via datasets library or HF API)
   ↓ on download failure → check network, try single shard
   
4. Source PDF (document_source_url from metadata)
   ↓ on HTTP error → PDF may be behind CAPTCHA or removed
   ↓ instead try CDN URL (document_url) if available
   
5. web_search with "site:app.climatepolicyradar.org {query}"
   → last resort for discovering URLs that exist
   
6. Playwright browser automation
   → render JS-heavy pages (search results, document viewer)
   → see the playwright-cli skill for setup instructions
```

---

## What Each SSR Page Returns (for reference)

### Geography Page (`/geographies/{country}`)
- Recent documents grouped by category (with direct URLs)
- Targets with sector, metric, target year, source document
- Country statistics (political groups, emissions share, risk index, income group)
- Legislative process summary

### Document Metadata Page (`/document/{slug}_{id}`)
- Core metadata (title, year, geography, document type, author type)
- Topic taxonomy tags (70+ tags grouped by category)
- Collection membership with links to related documents
- Source attribution with link to original PDF

---

## Adjacent Databases

| Resource | URL | Use |
|---|---|---|
| Climate Action Tracker | climateactiontracker.org/countries/{country} | NDC ambition ratings |
| Climate Watch | climatewatchdata.org/ndcs/country/{ISO3}/full | NDC full text + commitments |
| NDC Partnership | ndcpartnership.org/country/{ISO3} | NDC implementation support |
| Climate Policy Initiative | climatepolicyinitiative.org | Finance flows analysis |

---

## Known Limitations

- **Search uses exact match by default** (BM25). Semantic search is deprecated in the backend.
- **Topic tag accuracy**: AI-extracted, CPR flags them as "not 100% accurate."
- **Coverage gaps**: No "expected vs. actual" document count per country.
- **Translation quality**: Google Cloud Translate — varies by language pair.
- **NDC2 sometimes missing**: Some countries (e.g., Peru) jump NDC1 → NDC3.0. Check UNFCCC directly.
- **Data freshness**: No per-document "last checked" date. Verify against UNFCCC for recent submissions.
- **Token expiry**: The public token from `.env.example` expires in 2093, but CPR may rotate it.
- **Rate limiting**: The API has no documented rate limit, but be respectful (≤1 req/s for bulk operations).

---

## Detailed Reference Files

See `references/` for:
- `country-slugs.md` — full list of country URL slugs for all CPR-covered geographies
- `topic-taxonomy.md` — complete CPR topic taxonomy with groupings
- `cpr-sdk.md` — notes on the Python SDK for programmatic access (requires Vespa credentials)

## Demo Scripts

See `scripts/` for a complete Python client library and usage examples:
- `cpr_client.py` — reusable client wrapping all API endpoints
- `search_demo.py` — simple string search with output
- `country_overview.py` — get all documents/policies for a country
- `document_detail.py` — fetch document passages with context
- `fetch_targets.py` — retrieve structured policy targets from S3
- `hf_dataset_query.py` — query the Hugging Face dataset
- `full_workflow.py` — end-to-end research workflow combining multiple sources
