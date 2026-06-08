# CPR Programmatic Access

## Python SDK (cpr-sdk)

Repository: `github.com/climatepolicyradar/cpr-sdk`

The SDK wraps the Vespa search backend that powers `app.climatepolicyradar.org`.
Requires Vespa credentials in `~/.vespa` — not publicly available without contacting CPR.

### What it can do
```python
from cpr_sdk.search_adaptors import VespaSearchAdaptor
from cpr_sdk.models.search import SearchParameters

adaptor = VespaSearchAdaptor()

# Basic search
request = SearchParameters(query_string="carbon tax")
results = adaptor.search(request)
# Returns: list of Families, each containing Documents and Passages

# Filtered search
request = SearchParameters(
    query_string="forest fires",
    filters={
        "language": ["English", "French"],
        "category": ["Executive"],
    },
    year_range=(2015, 2024),
    sort_by="date",
    sort_order="descending",
)

# Search within specific documents
request = SearchParameters(
    query_string="emissions trading",
    family_ids=["CCLW.family.10121.0"],
)

# Fetch single document by ID
adaptor.get_by_id(document_id="id:YOUR_NAMESPACE:YOUR_SCHEMA_NAME::SOME_DOCUMENT_ID")
```

### Result structure
- `SearchResponse.results` → list of `Family` objects
- `Family.documents` → list of `Document` objects
- `Family.passages` → list of matched `Passage` objects with text and location

---

## Open Data (No Credentials Required)

### Hugging Face Dataset
URL: `huggingface.co/datasets/ClimatePolicyRadar/all-document-text-data`
License: CC BY 4.0

Each row = one text block (passage/chunk) from a document.

Key columns:
- `text_block` — the passage text
- `document_metadata.corpus_type_name` — "Laws and policies" or "UNFCCC submissions"
- `document_metadata.geography_iso` — ISO3 country code
- `document_metadata.document_title`
- `document_metadata.document_type`
- `document_metadata.publication_date`
- `page_number` — for PDFs
- `text_block_coords` — coordinates on page (for locating in source PDF)

Two corpus types:
1. **Laws and policies** — national climate laws and policies
2. **UNFCCC submissions** — NDCs, National Communications, Biennial Reports, etc.

### CSV Download
From any search on `app.climatepolicyradar.org/search`, there is a
"Download data (.csv)" option. Covers the current search results or the
whole database (via form at `form.jotform.com/250202141318339`).

---

## navigator-backend (Public API)

Repository: `github.com/climatepolicyradar/navigator-backend`
Description: "Services managing our data-in and other public APIs powering the frontend"

The backend is open source but the public API is not yet formally documented.
The frontend app calls it for search results. Base URL pattern is likely:
`api.climatepolicyradar.org/` — worth checking if researching programmatic access.

---

## Contacting CPR for API Access

- General: `support@climatepolicyradar.org`
- Data/partnerships: `partners@climatepolicyradar.org`
- Data corrections: `form.jotform.com/233294135296359`

CPR has indicated a formal public API is "coming soon" as of mid-2025.
