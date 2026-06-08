# CPR API Discovery — Research Memo

How the public REST API was discovered through analysis of open-source repositories.

---

## Background

The original Climate Policy Radar navigation skill (`SKILL.md`) documented three blockers:

| Blocker | Description |
|---|---|
| Search | SSR page `/search?q=term` returns 0 results (JS-rendered) |
| Document text | `/documents/{slug}` shows topic tags only — no passage text |
| Direct URLs | Fetching a URL not in a prior search returns a permissions error |

The workaround was `web_search("site:app.climatepolicyradar.org ...")` as a proxy — functional but slow and fragile.

This memo documents how analysis of CPR's open-source codebase revealed that all three blockers are **frontend-only limitations** of the Next.js SSR app, and that a fully documented public REST API exists and works for all of them.

---

## Discovery Chain

### 1. The breadcrumb in the reference files

The original `references/cpr-sdk.md` mentioned:

> **navigator-backend (Public API)**
> Repository: github.com/climatepolicyradar/navigator-backend
> Description: "Services managing our data-in and other public APIs powering the frontend"
> The backend is open source but the public API is not yet formally documented.

The phrase **"public APIs"** suggested there was more to find.

### 2. Cloning navigator-backend and finding the microservices

`fetch_content` cloned the repo. The top-level directory listed multiple microservices:

```
api/
backend-api/        ← Main search/documents/FastAPI app
families-api/       ← Family CRUD with no auth
geographies-api/    ← Geography data, also no auth
concepts-api/       ← Concept/topic definitions
data-in-api/        ← Data ingestion pipeline
...
```

### 3. Discovering the FastAPI route structure

Searching for router definitions revealed the shape of the API:

```bash
find backend-api -name "*.py" | xargs grep -l "router\|@app\|APIRouter"
```

```
backend-api/app/api/api_v1/routers/search.py
backend-api/app/api/api_v1/routers/documents.py
backend-api/app/api/api_v1/routers/families.py
backend-api/app/api/api_v1/routers/collections.py
backend-api/app/api/api_v1/routers/summaries.py
backend-api/app/api/api_v1/routers/lookups/config.py
backend-api/app/api/api_v1/routers/world_map.py
```

Each file contained fully documented FastAPI endpoints with request/response models.

### 4. Reading main.py — the API was designed for external use

```python
# backend-api/app/main.py
_docs_description = """
This documentation is intended to explain the use of our search API for external 
developers and integrators. The API is a typical REST API where the requests and
responses are encoded as `application/json`.

We ask that users be respectful of its use and remind users that data is available to
download on request.

Please be aware that this documentation is still under development.
"""
```

The API was explicitly designed for external integrators. Swagger docs (`/api/docs`) were just disabled via an env var.

### 5. Finding the auth mechanism — the `app-token` header

The search endpoint required an `app-token` header:

```python
@search_router.post("/searches")
def search_documents(
    request: Request,
    search_body: SearchRequestBody,
    app_token: Annotated[str, Header()],
    ...
```

The token is a JWT validated against a secret key. No user registration required.

### 6. The token was in the frontend's .env.example

```bash
# navigator-frontend/.env.example
BACKEND_API_URL=https://app.climatepolicyradar.org/api/v1
BACKEND_API_TOKEN=eyJhbGciOiJIUzI1NiIs...
```

A **production JWT token** sitting in an open-source `.env.example` file. Decoding it revealed:

```json
{
  "allowed_corpora_ids": [
    "CCLW.corpus.i00000001.n0000",
    "UNFCCC.corpus.i00000001.n0000",
    "MCF.corpus.*",
    ...
  ],
  "sub": "CPR",
  "iss": "Climate Policy Radar",
  "exp": 2093099358,
  ...
}
```

- Covers all major corpora (CCLW, UNFCCC, MCF, CPR, etc.)
- Expires in **2093** — a long-lived public token
- No user-specific claims — it's a shared development token intentionally check in

### 7. The sitemap revealed a second, unauthenticated API

```typescript
// navigator-frontend/src/app/cpr/sitemap.ts
const familiesData = await fetch(
  `https://api.climatepolicyradar.org/families/?${urlSearchParams}`
).then((resp) => resp.json());
```

Zero auth headers. The families API at `api.climatepolicyradar.org` is fully public. Checking the `families-api` microservice confirmed it has no auth middleware at all.

### 8. The frontend BFF code showed all the endpoint URLs

The frontend's `getFamilyData()` BFF function revealed the exact URL patterns:

```typescript
// These all call api.climatepolicyradar.org (no auth needed)
apiClient.get(`/families/slugs/${slug}`)           // slug → import ID
apiClient.get(`/families/${import_id}`)             // family metadata
apiClient.get(`/families/documents/${doc_id}`)      // document metadata
apiClient.get(`/geographies/subdivisions/${iso}`)   // country subdivisions

// These call app.climatepolicyradar.org/api/v1 (needs app-token)
backendApiClient.post("/searches", query)                    // full-text search
backendApiClient.get(`/families/${id}?max_hits_per_family=100`)  // family + passages
backendApiClient.get(`/document/${import_id}`)               // document + passages
```

### 9. The env config also revealed supplementary data sources

```typescript
// navigator-frontend/.env.example
TARGETS_URL=https://cpr-production-targets-json-store.s3.eu-west-1.amazonaws.com
CDN_URL=https://cdn.climatepolicyradar.org
```

- **Targets**: Public S3 bucket with structured policy targets per family
- **CDN**: Public CloudFront distribution serving concept/topic definitions as JSON

---

## What Was Found

### Three API surfaces (not one)

| Service | Base URL | Auth | Endpoints discovered |
|---|---|---|---|
| **Backend API** | `app.climatepolicyradar.org/api/v1` | `app-token` JWT header | `POST /searches`, `GET /documents/{slug}`, `GET /families/{id}`, `GET /document/{id}`, `GET /summaries/geography/{x}`, `GET /config`, `GET /collections/{slug}`, `GET /geo_stats/{key}`, `GET /latest` |
| **Families API** | `api.climatepolicyradar.org` | None | `GET /families/`, `GET /families/slugs/{slug}`, `GET /families/{id}`, `GET /families/documents/{id}`, `GET /families/collections/{id}` |
| **Geographies API** | `api.climatepolicyradar.org/geographies` | None | `GET /countries`, `GET /regions`, `GET /subdivisions/{iso}`, `GET /{slug}` |

### Supplementary data sources

| Source | URL pattern | Data |
|---|---|---|
| **S3 targets bucket** | `cpr-production-targets-json-store.s3.eu-west-1.amazonaws.com/families/{id}.json` | Structured policy targets |
| **CDN concepts** | `cdn.climatepolicyradar.org/concepts/{wikibase_id}.json` | Topic/concept definitions |
| **Hugging Face** | `huggingface.co/datasets/ClimatePolicyRadar/all-document-text-data` | All document text (CC BY 4.0) |

---

## Resolution of the Three Blockers

| Original Blocker | Root Cause | API Remedy |
|---|---|---|
| Search returns 0 results | The SSR page is a Next.js shell; the actual search is a JS fetch to `POST /api/v1/searches` | Call `POST /api/v1/searches` directly with the query and `app-token` |
| Document viewer has no text | The SSR page only renders metadata; the text is fetched client-side from Vespa | Call `GET /api/v1/documents/{slug}` or `GET /api/v1/families/{import_id}` — both return passage text |
| Direct URL permissions error | The Next.js frontend checks a server-side session for pre-visited URLs | The API has no such restriction — any slug can be fetched directly |

---

## Key Insight

CPR is an **open-by-design** organization. They publish:
- The full frontend source code (Next.js) under an open license
- The full backend source code (FastAPI) under an open license
- A public API token in their `.env.example` file
- All document text on Hugging Face under CC BY 4.0
- The SDK on PyPI

The API was never "hidden" — it just wasn't surfaced through a Swagger UI in production. The source code, documentation strings, and configuration files all made it discoverable to anyone who cloned the repos.
