# Climate Policy Radar API — Unofficial Documentation & Tutorial

> **Status**: Community-researched documentation based on analysis of CPR's open-source
> codebase (`navigator-backend`, `navigator-frontend`, `cpr-sdk`). Not officially
> maintained by Climate Policy Radar.
>
> **Caveats**: See [Known Unknowns](#known-unknowns) at the end for endpoints and
> behaviors that need further exploration.

Climate Policy Radar (CPR) maintains a searchable database of 30,000+ climate laws,
policies, NDCs, and UN submissions. This document describes how to access that data
programmatically via CPR's public HTTP API.

---

## Quick Start

```bash
# One-time setup
export CPR_TOKEN="eyJhbGciOiJIUzI1NiIs..."
export CPR_API="https://app.climatepolicyradar.org/api/v1"

# Search for documents about carbon pricing
curl -X POST "$CPR_API/searches" \
  -H "app-token: $CPR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query_string": "carbon tax", "page_size": 3}'

# Get a country's policy overview
curl "$CPR_API/summaries/geography/peru" \
  -H "app-token: $CPR_TOKEN"

# Fetch a specific document with passage text
curl "$CPR_API/documents/peru-nationally-determined-contribution-ndc3-0_42b8" \
  -H "app-token: $CPR_TOKEN"
```

Or with Python:

```python
import requests, os

TOKEN = os.environ["CPR_TOKEN"]
API = "https://app.climatepolicyradar.org/api/v1"
HEADERS = {"app-token": TOKEN, "Content-Type": "application/json"}

resp = requests.post(f"{API}/searches", headers=HEADERS,
    json={"query_string": "just transition", "page_size": 5})

for family in resp.json()["families"]:
    print(family["family_name"], "-", family["family_category"])
```

---

## Authentication

### Backend API (`app.climatepolicyradar.org/api/v1`)

All endpoints under `/api/v1` require an `app-token` header containing a JWT.

**Where to get a token**: A production token is embedded in CPR's open-source frontend
repository at `navigator-frontend/.env.example`:

```
BACKEND_API_TOKEN=eyJhbGciOiJIUzI1NiIs...
```

This is a long-lived token (expires 2093) covering all major corpora (CCLW laws &
policies, UNFCCC submissions, MCF climate finance projects, etc.). It is intentionally
public — the API was designed for external integrators.

If the token changes, check the [navigator-frontend repo](https://github.com/climatepolicyradar/navigator-frontend)
for the latest value, or contact `support@climatepolicyradar.org` for a dedicated token.

**Usage**:
```bash
curl -H "app-token: $CPR_TOKEN" https://app.climatepolicyradar.org/api/v1/...
```

A bad token returns `400 Bad Request` (not 401). If you see a 400, check your token.

### Families API and Geographies API (`api.climatepolicyradar.org`)

**No authentication required.** These services are publicly accessible.

---

## API Reference

### `POST /api/v1/searches` — Full-text search

The primary search endpoint. Searches document passages using BM25 exact match.
Returns matching families with document passages.

**Request body** (`SearchRequestBody`):

```json
{
  "query_string": "carbon tax",
  "exact_match": true,
  "keyword_filters": {
    "sources": ["CCLW"],
    "categories": ["Legislative", "Executive"],
    "countries": ["PER"],
    "regions": [],
    "languages": ["English"],
    "subdivisions": []
  },
  "year_range": [2015, 2024],
  "sort_field": "date",
  "sort_order": "desc",
  "offset": 0,
  "page_size": 10,
  "limit": 100,
  "max_passages_per_doc": 3
}
```

| Field | Type | Default | Description |
|---|---|---|---|
| `query_string` | string | **required** | Search query. Empty string = browse mode (no passage matching, just document listing) |
| `exact_match` | boolean | `true` | Whether to use exact BM25 match. Semantic search is deprecated in the backend. |
| `keyword_filters` | object | `null` | Filter by `sources`, `countries` (ISO alpha-3), `regions`, `categories`, `languages`, `subdivisions` |
| `year_range` | `[int\|null, int\|null]` | `null` | Publication year range, e.g. `[2015, 2024]` or `[2020, null]` |
| `sort_field` | `"date" \| "title"` | `"date"` | Sort results by |
| `sort_order` | `"asc" \| "desc"` | `"desc"` | Sort direction |
| `offset` | integer | `0` | Result offset (max 500) |
| `page_size` | integer | `10` | Results per page (max 500) |
| `limit` | integer | `100` | Max total results to fetch from the search database |
| `max_passages_per_doc` | integer | `3` | Max passage matches returned per document |

> **Note on `keyword_filters.countries`**: Use ISO 3166-1 alpha-3 codes (e.g., `"PER"`,
> `"GBR"`, `"IDN"`), not country names or slugs.

**Response** (`SearchResponse`):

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
      "family_description": "A framework law establishing principles...",
      "family_category": "Legislative",
      "family_date": "2018-04-17",
      "family_source": "CCLW",
      "corpus_import_id": "CCLW.corpus.i00000001.n0000",
      "corpus_type_name": "Laws and Policies",
      "family_geographies": ["PER"],
      "family_title_match": false,
      "family_description_match": true,
      "total_passage_hits": 8,
      "family_documents": [
        {
          "document_title": "Law Framework on Climate Change",
          "document_slug": "peru-law-framework-on-climate-change_1882",
          "document_type": "Law",
          "document_source_url": "https://example.com/source.pdf",
          "document_url": "https://cdn.climatepolicyradar.org/...pdf",
          "document_content_type": "application/pdf",
          "document_passage_matches": [
            {
              "text": "The purpose of this Law is to establish principles...",
              "text_block_id": "abc123",
              "text_block_page": 1,
              "text_block_coords": [[0.1, 0.2], [0.9, 0.3]],
              "concepts": []
            }
          ]
        }
      ]
    }
  ]
}
```

| Field | Description |
|---|---|
| `hits` | Number of families returned in this page |
| `total_family_hits` | Total matching families in the database |
| `continuation_token` | Token for the next page of results from the search database |
| `families[].family_slug` | URL-safe slug for the family (use with `/documents/{slug}` endpoint) |
| `families[].family_geographies` | ISO alpha-3 country codes |
| `families[].family_documents[].document_passage_matches` | The matching text passages with page numbers and coordinates |

**Browse mode**: Pass an empty `query_string` to browse/filter documents without
passage matching. This returns family-level results only.

---

### `GET /api/v1/documents/{slug}` — Family or document detail

Resolves a URL slug (e.g., `peru-law-framework-on-climate-change_1882` or
`peru-nationally-determined-contribution-ndc3-0_42b8`) to its family or document,
returning full metadata.

**Important**: This endpoint returns a **flat response**, not wrapped under `data`
or `families` keys. The response shape depends on whether the slug resolves to a
family or a single document.

**Example response** (family):
```json
{
  "organisation": "CCLW",
  "import_id": "CCLW.family.10121.0",
  "title": "Law Framework on Climate Change",
  "summary": "A framework law for climate change management in Peru.",
  "geographies": ["PER"],
  "category": "Legislative",
  "slug": "peru-law-framework-on-climate-change_1882",
  "published_date": "2018-04-17T00:00:00",
  "last_updated_date": "2024-06-01T00:00:00",
  "events": [
    {
      "title": "Passed/Approved",
      "date": "2018-04-17",
      "event_type": "Passed/Approved",
      "status": "Published"
    }
  ],
  "documents": [
    {
      "import_id": "CCLW.document.54321.0",
      "title": "Law Framework on Climate Change",
      "slug": "peru-law-framework-on-climate-change_1882",
      "source_url": "https://example.com/source.pdf",
      "cdn_object": "https://cdn.climatepolicyradar.org/...pdf",
      "content_type": "application/pdf",
      "language": "es",
      "document_type": "Law"
    }
  ],
  "collections": [...]
}
```

---

### `GET /api/v1/families/{import_id}` — Family detail from Vespa

Fetches a family with passage text from the Vespa search index. Returns a
`FamilySearchResponse` with a `families` array (even for a single family).

**Parameters**:
- `max_hits_per_family` (int, optional): Max documents to return per family. Default 10.
- `limit` (int, optional): Max passages per family.

**Use this endpoint when you need passage text for a specific family**, since the
`/documents/{slug}` endpoint may not always include passages (it reads from RDS
primarily, while this endpoint reads from the Vespa search index).

---

### `GET /api/v1/document/{import_id}` — Single document from Vespa

Same as above but for a single document import ID rather than a family.

---

### `GET /api/v1/summaries/geography/{slug}` — Geography document summary

Returns documents grouped by category for a geography. Accepts a country slug
(e.g., `peru`) or ISO alpha-3 code (e.g., `PER`).

**Response**:
```json
{
  "family_counts": {
    "Executive": 61,
    "Legislative": 12,
    "Policy": 0,
    "UNFCCC": 18,
    "Litigation": 8,
    "MCF": 78,
    "Reports": 0
  },
  "top_families": {
    "Executive": [...],
    "Legislative": [...],
    ...
  },
  "targets": []
}
```

Each category contains the top 5 families with their slugs, names, descriptions,
dates, and sources. This is the best starting point for a country-level research
overview.

> **Note**: The `targets` field is currently a placeholder (always empty). Use
> the S3 targets bucket to fetch structured policy targets instead (see
> [Supplementary Data Sources](#supplementary-data-sources)).

---

### `GET /api/v1/config` — Application configuration

Returns the full application configuration including the geographies tree,
corpus types with taxonomies, and available languages. Used by the frontend to
populate filter dropdowns.

**Response structure**:
```json
{
  "geographies": [
    {
      "node": { "id": 1, "display_value": "Africa", "value": "AF", "type": "region", "slug": "africa" },
      "children": [...]
    }
  ],
  "corpus_types": {
    "Laws and Policies": {
      "corpus_type_name": "Laws and Policies",
      "corpus_type_description": "National climate laws and policies",
      "taxonomy": { ... },
      "corpora": [...]
    }
  },
  "languages": {
    "eng": "English",
    "spa": "Spanish",
    ...
  }
}
```

---

### `GET /api/v1/geo_stats/{geography_key}` — Geography statistics

Returns climate statistics for a geography. Accepts a slug (`peru`) or ISO code
(`PER`).

**Response**:
```json
{
  "name": "Peru",
  "geography_slug": "peru",
  "legislative_process": "Peru has a unicameral Congress...",
  "federal": false,
  "federal_details": "",
  "political_groups": "G77, AOSIS, ...",
  "global_emissions_percent": "0.3",
  "climate_risk_index": "30.5",
  "worldbank_income_group": "Upper middle income",
  "visibility_status": "PUBLISHED"
}
```

---

### `GET /api/v1/latest` — Latest families

Returns the most recently added families. Default limit is 5.

---

### `GET /api/v1/homepage-counts` — Document counts

Returns the count of families by category per corpus — useful for getting a
sense of database size.

---

### `GET /api/v1/homepage-counts-latest-ingest-cycle` — Latest ingest counts

Same as above but filtered to the most recent data import cycle.

---

### Families API (`api.climatepolicyradar.org` — no auth)

These endpoints run on a separate service and require **no authentication**.

#### `GET /families/?corpus.import_id=...` — List families

Paginated listing of all families. Filterable by corpus import ID.

```bash
curl "https://api.climatepolicyradar.org/families/?corpus.import_id=CCLW.corpus.i00000001.n0000&page_size=5"
```

#### `GET /families/slugs/{slug}` — Resolve a URL slug

Resolves a URL slug to its underlying import IDs. Returns:
```json
{
  "data": {
    "name": "peru-national-communication-nc4_9104",
    "family_import_id": "UNFCCC.family.i00001086.n0000",
    "family_document_import_id": null,
    "collection_import_id": null,
    "created": "2025-04-15T09:27:15"
  }
}
```

#### `GET /families/{import_id}` — Family detail (RDS)

Returns full family metadata from the relational database (not Vespa).

#### `GET /families/documents/{import_id}` — Document detail

Returns document metadata with its parent family.

#### `GET /families/collections/{collection_id}` — Collection detail

Returns a collection with all families it contains.

#### `GET /families/aggregations/by-geography` — Document counts by geography

#### `GET /families/concepts` — All concepts used across families

### Geographies API (`api.climatepolicyradar.org/geographies` — no auth)

#### `GET /geographies/` — All geographies

Returns all regions, countries, and subdivisions. Filterable by `type` and `subconcept_of`.

#### `GET /geographies/{slug}` — Single geography with statistics

#### `GET /geographies/countries` — All countries

#### `GET /geographies/countries/{code}` — Country by ISO alpha-3

#### `GET /geographies/regions` — All regions

#### `GET /geographies/regions/{slug}/countries` — Countries in a region

#### `GET /geographies/subdivisions/{iso}` — Subdivisions by country ISO alpha-3

---

## Supplementary Data Sources

### Structured Policy Targets (public S3 bucket)

CPR stores quantitative policy targets (emission reduction, net-zero, sectoral)
per family in a public S3 bucket.

**URL pattern**:
```
https://cpr-production-targets-json-store.s3.eu-west-1.amazonaws.com/families/{family_import_id}.json
```

**Example**:
```bash
curl "https://cpr-production-targets-json-store.s3.eu-west-1.amazonaws.com/families/CCLW.family.10121.0.json"
```

**Response** (array of target objects):
```json
[
  {
    "ID": "TGT-001",
    "Target type": "Emissions reduction target",
    "Description": "Reduce GHG emissions by 40% below BAU by 2030",
    "Year": "2030",
    "Sector": "Economy-wide",
    "Geography ISO": "PER",
    "Net zero target?": "FALSE",
    ...
  }
]
```

> **Caveat**: Not all families have targets in S3. The bucket returns 403 for
> families without target files. Check error handling in your code.

### Topic/Concept Definitions (CDN)

Topic tags shown on document pages are defined as JSON on CPR's CDN:
```
https://cdn.climatepolicyradar.org/concepts/{wikibase_id}.json
```

### Hugging Face Dataset

All document text is published as passages on Hugging Face:
```
https://huggingface.co/datasets/ClimatePolicyRadar/all-document-text-data
```
License: CC BY 4.0. Each row is a passage with document metadata, ISO country
code, page number, and text block coordinates.

---

## Tutorials

### Tutorial 1: Country-level policy research

Goal: Get a structured overview of all climate policies for Peru.

```python
import requests

TOKEN = "eyJ..."
API = "https://app.climatepolicyradar.org/api/v1"
HEADERS = {"app-token": TOKEN}

# Step 1: Get geography summary
resp = requests.get(f"{API}/summaries/geography/peru", headers=HEADERS)
summary = resp.json()

print("Document counts by category:")
for cat, count in summary["family_counts"].items():
    print(f"  {cat}: {count}")

# Step 2: For each category, list top documents
for cat, families in summary["top_families"].items():
    if not families:
        continue
    print(f"\nTop {cat}:")
    for fam in families[:3]:
        print(f"  • {fam['family_name']} ({fam['family_date'][:4]})")
        print(f"    Slug: {fam['family_slug']}")

# Step 3: Get detailed info with passage text for a specific document
slug = summary["top_families"]["Legislative"][0]["family_slug"]
detail = requests.get(f"{API}/documents/{slug}", headers=HEADERS).json()
print(f"\nDocument: {detail['title']}")
print(f"Events: {[e['title'] for e in detail['events']]}")
```

### Tutorial 2: Search with filters and extract passages

```python
import requests

TOKEN = "eyJ..."
API = "https://app.climatepolicyradar.org/api/v1"
HEADERS = {"app-token": TOKEN, "Content-Type": "application/json"}

# Search for renewable energy policies in India after 2020
resp = requests.post(f"{API}/searches", headers=HEADERS, json={
    "query_string": "renewable energy",
    "exact_match": True,
    "keyword_filters": {"countries": ["IND"], "categories": ["Legislative"]},
    "year_range": [2020, None],
    "page_size": 5,
    "max_passages_per_doc": 2,
})
data = resp.json()

for family in data["families"]:
    print(f"\n{family['family_name']} ({family['family_date'][:4]})")
    for doc in family["family_documents"]:
        for passage in doc["document_passage_matches"]:
            page = passage.get("text_block_page", "?")
            text = passage["text"][:200]
            print(f"  [p.{page}] {text}...")
```

### Tutorial 3: Follow a collection (e.g., NDC versions)

```python
import requests

TOKEN = "eyJ..."
API = "https://app.climatepolicyradar.org/api/v1"
HEADERS = {"app-token": TOKEN}

# Step 1: Get a document (Peru NDC 3.0)
detail = requests.get(
    f"{API}/documents/peru-nationally-determined-contribution-ndc3-0_42b8",
    headers=HEADERS
).json()

# Step 2: Find its collections
for collection in detail.get("collections", []):
    print(f"Collection: {collection['title']}")
    # Step 3: Get collection details
    coll = requests.get(
        f"{API}/collections/{collection['slug']}",
        headers=HEADERS
    ).json()
    for fam in coll.get("families", []):
        print(f"  • {fam['title']} — slug: {fam['slug']}")
```

### Tutorial 4: End-to-end with slug resolution and targets

```python
import requests

TOKEN = "eyJ..."
API = "https://app.climatepolicyradar.org/api/v1"
FAMILIES_API = "https://api.climatepolicyradar.org"
TARGETS = "https://cpr-production-targets-json-store.s3.eu-west-1.amazonaws.com"
HEADERS = {"app-token": TOKEN}

# Step 1: Search for a topic
results = requests.post(f"{API}/searches", headers=HEADERS, json={
    "query_string": "emissions reduction",
    "page_size": 1,
}).json()

slug = results["families"][0]["family_slug"]

# Step 2: Resolve slug to family import ID (families API, no auth)
resolved = requests.get(f"{FAMILIES_API}/families/slugs/{slug}").json()
family_id = resolved["data"]["family_import_id"]

# Step 3: Fetch targets (S3, public)
try:
    targets = requests.get(f"{TARGETS}/families/{family_id}.json").json()
    for t in targets:
        print(f"  Target: {t['Description']} ({t['Year']})")
except requests.RequestException:
    print("  No targets available for this family")
```

---

## Pagination

Search results support two pagination mechanisms:

**Offset/page_size** (simple):
```json
{"query_string": "carbon", "offset": 0, "page_size": 10}
```
Max offset is 500. Change offset to get the next page.

**Continuation tokens** (deep pagination):
```json
{"query_string": "carbon", "continuation_token": "eyJ...", "page_size": 10}
```
The initial response includes a `continuation_token` when there are more results
in the search database. Pass it in the next request to get the next page.

---

## Error Handling

| HTTP Status | Meaning | How to handle |
|---|---|---|
| `200` | Success | Parse response body |
| `400` | Bad request (bad token or invalid query) | Check token validity and request body |
| `403` | Forbidden (corpora mismatch) | The token doesn't have access to the requested corpora |
| `404` | Not found | The slug or import ID doesn't exist |
| `410` | Gone | The resource has been deleted |
| `429` | Rate limited | Wait and retry (respect any Retry-After header) |
| `500` | Server error | Retry after a delay; may be transient |

---

## Known Unknowns

These areas need further exploration and may change the documentation:

### Rate limits
The backend code doesn't implement rate limiting, but there may be AWS WAF or
CloudFront rules in front of the API. I haven't stress-tested to find the practical
limit. **Recommendation**: stay at or below 1 request/second for bulk operations
until limits are known.

### Production OpenAPI spec
Swagger docs (`/api/docs`) are disabled in production. The spec I've reconstructed
comes from reading Pydantic models. The auto-generated OpenAPI JSON at `/api`
(if enabled) might reveal additional nuances. **Check**: whether staging
(`app.dev.climatepolicyradar.org`) has docs enabled.

### CSV download endpoint
`POST /api/v1/searches/download-csv` exists but I haven't tested it beyond
reading the source code. It should stream search results as a CSV file.

### "Data-in" document endpoint
The frontend BFF calls `GET /data-in/documents/{import_id}` on the concepts API
for the "new data model." I know it returns a `TDataInDocument` type but haven't
tested this endpoint against production.

### Litigation data model
The API covers litigation cases from the Sabin Center. The response model differs
slightly (case numbers, court names, etc.). I haven't explored these endpoints
in detail.

### Concept/topic API
The `concepts-api` microservice exists in the navigator-backend repo but I haven't
confirmed its production URL. Topic data may also be served through the CDN
(`cdn.climatepolicyradar.org/concepts/{id}.json`) which I have confirmed works.

### `GET /api/v1/families/{import_id}` passage text behavior
This endpoint returns passage text from Vespa, but the exact behavior of
`max_hits_per_family` vs `limit` parameters needs more testing to document clearly.

### Staging environment
CPR has a staging deployment at `app.dev.climatepolicyradar.org` with a different
token. It could be useful for testing without affecting production analytics.

---

## Python Client Library

A reusable Python client is available in the companion repository:

```bash
git clone https://github.com/fuzheado/climate-policy-radar-skill.git
cd climate-policy-radar-skill
pip install requests
python scripts/search_demo.py "carbon tax" --limit 5
```

The client (`scripts/cpr_client.py`) wraps all endpoints documented here with
error handling, retries, and a simple API.

---

## References

- [CPR Navigator Backend](https://github.com/climatepolicyradar/navigator-backend) — FastAPI source code
- [CPR Navigator Frontend](https://github.com/climatepolicyradar/navigator-frontend) — Next.js frontend (has the public token)
- [CPR SDK](https://github.com/climatepolicyradar/cpr-sdk) — Python SDK (requires Vespa credentials)
- [CPR Documentation](https://climatepolicyradar.org/documentation) — Official docs
- [Hugging Face Dataset](https://huggingface.co/datasets/ClimatePolicyRadar/all-document-text-data) — All document text (CC BY 4.0)
- [API Research Memo](API-RESEARCH.md) — How this API was discovered through codebase analysis
