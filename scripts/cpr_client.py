"""
Climate Policy Radar — Python Client Library

Provides a reusable client wrapping all public CPR API endpoints.

Usage:
    from cpr_client import CPRClient

    client = CPRClient()
    results = client.search("carbon tax")
    for family in results["families"]:
        print(family["family_name"])
"""

import os
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Optional

try:
    import requests
except ImportError:
    print(
        "Missing required dependency: 'requests'.\n"
        "Install it with:\n"
        "  pip install requests\n"
        "Or set up a virtual environment:\n"
        "  python3 -m venv .venv && source .venv/bin/activate && pip install -r scripts/requirements.txt",
        file=sys.stderr,
    )
    sys.exit(1)

# Public token from the open-source frontend repo (navigator-frontend/.env.example)
# Covers CCLW, UNFCCC, MCF, CPR, and other corpora. Expires 2093.
_DEFAULT_TOKEN = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
    "eyJhbGxvd2VkX2NvcnBvcmFfaWRzIjpbIkFjYWRlbWljLmNvcnB1cy5MaXRpZ2F0aW9uLm4wMDAwIiwi"
    "Q0NMVy5jb3JwdXMuaTAwMDAwMDAxLm4wMDAwIiwiQ1BSLmNvcnB1cy5Hb2xkc3RhbmRhcmQubjAwMDAi"
    "LCJDUFIuY29ycHVzLmkwMDAwMDAwMS5uMDAwMCIsIkNQUi5jb3JwdXMuaTAwMDAwMDAyLm4wMDAwIiwi"
    "Q1BSLmNvcnB1cy5pMDAwMDA1ODkubjAwMDAiLCJDUFIuY29ycHVzLmkwMDAwMDU5MS5uMDAwMCIsIkNQ"
    "Ui5jb3JwdXMuaTAwMDAwNTkyLm4wMDAwIiwiSUNDTi5jb3JwdXMuaTAwMDAwMDAxLm4wMDAwIiwiTUNG"
    "LmNvcnB1cy5BRi5HdWlkYW5jZSIsIk1DRi5jb3JwdXMuQUYubjAwMDAiLCJNQ0YuY29ycHVzLkNJRi5H"
    "dWlkYW5jZSIsIk1DRi5jb3JwdXMuQ0lGLm4wMDAwIiwiTUNGLmNvcnB1cy5HQ0YuR3VpZGFuY2UiLCJN"
    "Q0YuY29ycHVzLkdDRi5uMDAwMCIsIk1DRi5jb3JwdXMuR0VGLkd1aWRhbmNlIiwiTUNGLmNvcnB1cy5H"
    "RUYubjAwMDAiLCJPRVAuY29ycHVzLmkwMDAwMDAwMS5uMDAwMCIsIlVOLmNvcnB1cy5VTkNCRC5uMDAw"
    "MCIsIlVOLmNvcnB1cy5VTkNDRC5uMDAwMCIsIlVORkNDQy5jb3JwdXMuaTAwMDAwMDAxLm4wMDAwIl0s"
    "InN1YiI6IkNQUiIsImF1ZCI6ImxvY2FsaG9zdCIsImlzcyI6IkNsaW1hdGUgUG9saWN5IFJhZGFyIiwi"
    "ZXhwIjoyMDkzMDk5MzU4LjAsImlhdCI6MTc3NzQ4MDE1OH0."
    "Wqjqom_X4AnM9sdFni3WROIK6-_D8ssJuYTZXVdxLM4"
)

BACKEND_API = "https://app.climatepolicyradar.org/api/v1"
FAMILIES_API = "https://api.climatepolicyradar.org"
TARGETS_BUCKET = "https://cpr-production-targets-json-store.s3.eu-west-1.amazonaws.com"
CDN = "https://cdn.climatepolicyradar.org"


class CPRRateLimitError(Exception):
    """Raised when the API returns a 429 rate-limit response."""


class CPRAuthError(Exception):
    """Raised when the API returns a 401/403 auth error."""


class CPRNotFoundError(Exception):
    """Raised when a resource returns 404."""


@dataclass
class CPRClient:
    """Client for the Climate Policy Radar API."""

    token: str = field(default_factory=lambda: os.environ.get("CPR_TOKEN", _DEFAULT_TOKEN))
    backend_url: str = BACKEND_API
    families_url: str = FAMILIES_API
    targets_url: str = TARGETS_BUCKET
    cdn_url: str = CDN
    max_retries: int = 3
    retry_delay: float = 1.0

    def _backend_headers(self) -> dict[str, str]:
        return {
            "app-token": self.token,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    @staticmethod
    def _handle_error(status_code: int, reason: str, url: str = "", response_text: str = "") -> None:
        """Classify an HTTP error by status code and raise the appropriate exception."""
        if status_code == 401 or status_code == 403:
            raise CPRAuthError(f"{status_code} {reason}: {url}")
        if status_code == 404:
            raise CPRNotFoundError(f"404: {url}")
        if status_code == 429:
            raise CPRRateLimitError(f"429 {reason}: {url}")
        # Bad token can return 400 from the backend API
        if status_code == 400 and "token" in response_text.lower():
            raise CPRAuthError(f"400 {reason}: {url} — likely bad token")
        raise Exception(f"{status_code} {reason}: {url}")

    def _request(
        self,
        method: str,
        url: str,
        headers: Optional[dict] = None,
        json: Optional[dict] = None,
        params: Optional[dict] = None,
    ) -> requests.Response:
        """Make an HTTP request with retries and error handling."""
        last_error = None
        for attempt in range(self.max_retries):
            try:
                resp = requests.request(
                    method=method,
                    url=url,
                    headers=headers,
                    json=json,
                    params=params,
                    timeout=30,
                )
                if resp.status_code == 429:
                    time.sleep(self.retry_delay * (attempt + 1))
                    continue
                if resp.status_code >= 400:
                    self._handle_error(
                        resp.status_code, resp.reason, url, resp.text[:500]
                    )
                resp.raise_for_status()
                return resp
            except (CPRAuthError, CPRNotFoundError):
                raise
            except requests.RequestException as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
        raise CPRRateLimitError(
            f"Request failed after {self.max_retries} retries"
        ) from last_error

    # ── Backend API ──────────────────────────────────────────────────────

    def search(
        self,
        query_string: str,
        *,
        exact_match: bool = True,
        keyword_filters: Optional[dict] = None,
        year_range: Optional[list] = None,
        sort_field: str = "date",
        sort_order: str = "desc",
        offset: int = 0,
        page_size: int = 10,
        limit: int = 100,
        max_passages_per_doc: int = 3,
    ) -> dict[str, Any]:
        """Full-text search across CPR documents.

        Returns structured results with families, documents, and passage matches.
        """
        body: dict[str, Any] = {
            "query_string": query_string,
            "exact_match": exact_match,
            "offset": offset,
            "page_size": page_size,
            "limit": limit,
            "max_passages_per_doc": max_passages_per_doc,
            "sort_field": sort_field,
            "sort_order": sort_order,
        }
        if keyword_filters:
            body["keyword_filters"] = keyword_filters
        if year_range:
            body["year_range"] = year_range

        resp = self._request(
            "POST",
            f"{self.backend_url}/searches",
            headers=self._backend_headers(),
            json=body,
        )
        return resp.json()

    def browse(self, **kwargs) -> dict[str, Any]:
        """Browse documents (search with empty query_string)."""
        return self.search("", **kwargs)

    def document_detail(self, slug: str) -> dict[str, Any]:
        """Get family or document detail by URL slug.

        Returns full metadata + passage text from Vespa.
        """
        resp = self._request(
            "GET",
            f"{self.backend_url}/documents/{slug}",
            headers=self._backend_headers(),
        )
        return resp.json()

    def family_detail(self, import_id: str, max_hits: int = 100) -> dict[str, Any]:
        """Get family detail from Vespa by import ID."""
        resp = self._request(
            "GET",
            f"{self.backend_url}/families/{import_id}",
            headers=self._backend_headers(),
            params={"max_hits_per_family": max_hits},
        )
        return resp.json()

    def document_detail_by_id(self, import_id: str) -> dict[str, Any]:
        """Get document detail from Vespa by import ID."""
        resp = self._request(
            "GET",
            f"{self.backend_url}/document/{import_id}",
            headers=self._backend_headers(),
        )
        return resp.json()

    def geography_summary(self, geography: str) -> dict[str, Any]:
        """Get documents grouped by category for a geography.

        Accepts slug (e.g., 'peru') or ISO alpha-3 (e.g., 'PER').
        """
        resp = self._request(
            "GET",
            f"{self.backend_url}/summaries/geography/{geography}",
            headers=self._backend_headers(),
        )
        return resp.json()

    def collection_detail(self, slug: str) -> dict[str, Any]:
        """Get collection details by slug."""
        resp = self._request(
            "GET",
            f"{self.backend_url}/collections/{slug}",
            headers=self._backend_headers(),
        )
        return resp.json()

    def config(self) -> dict[str, Any]:
        """Get app configuration (geographies, corpus types, languages)."""
        resp = self._request(
            "GET",
            f"{self.backend_url}/config",
            headers=self._backend_headers(),
        )
        return resp.json()

    def latest_families(self, limit: int = 5) -> dict[str, Any]:
        """Get most recently added families."""
        resp = self._request(
            "GET",
            f"{self.backend_url}/latest",
            headers=self._backend_headers(),
            params={"limit": limit},
        )
        return resp.json()

    def geo_stats(self, geography_key: str) -> dict[str, Any]:
        """Get climate statistics for a geography by slug or ISO code."""
        resp = self._request(
            "GET",
            f"{self.backend_url}/geo_stats/{geography_key}",
            headers=self._backend_headers(),
        )
        return resp.json()

    def homepage_counts(self) -> dict[str, Any]:
        """Get document counts by category per corpus."""
        resp = self._request(
            "GET",
            f"{self.backend_url}/homepage-counts",
            headers=self._backend_headers(),
        )
        return resp.json()

    # ── Families API (no auth required) ─────────────────────────────────

    def resolve_slug(self, slug: str) -> dict[str, Any]:
        """Resolve a URL slug to its underlying import IDs."""
        resp = self._request(
            "GET",
            f"{self.families_url}/families/slugs/{slug}",
        )
        return resp.json()

    def get_family(self, import_id: str) -> dict[str, Any]:
        """Get family metadata from the families API (RDS)."""
        resp = self._request(
            "GET",
            f"{self.families_url}/families/{import_id}",
        )
        return resp.json()

    def list_families(
        self,
        corpus_import_ids: Optional[list[str]] = None,
        page: int = 1,
        page_size: int = 10,
    ) -> dict[str, Any]:
        """List families with optional corpus filter."""
        params = {"page": page, "page_size": page_size}
        if corpus_import_ids:
            params["corpus.import_id"] = corpus_import_ids
        resp = self._request(
            "GET",
            f"{self.families_url}/families/",
            params=params,
        )
        return resp.json()

    # ── Supplementary data sources ──────────────────────────────────────

    def fetch_targets(self, family_import_id: str) -> list[dict[str, Any]]:
        """Fetch structured policy targets from the public S3 bucket."""
        try:
            resp = self._request(
                "GET",
                f"{self.targets_url}/families/{family_import_id}.json",
            )
            data = resp.json()
            return data if isinstance(data, list) else [data]
        except (CPRNotFoundError, CPRAuthError):
            # Not all families have targets; some families may not have public
            # S3 access for their targets file
            return []

    def fetch_concept(self, wikibase_id: str) -> dict[str, Any]:
        """Fetch a topic/concept definition from the CDN."""
        resp = self._request(
            "GET",
            f"{self.cdn_url}/concepts/{wikibase_id}.json",
        )
        return resp.json()

    # ── Utilities ───────────────────────────────────────────────────────

    def extract_passages(
        self, search_result: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """Extract all passage matches from a search response."""
        passages = []
        for family in search_result.get("families", []):
            for doc in family.get("family_documents", []):
                for passage in doc.get("document_passage_matches", []):
                    passages.append({
                        "family_name": family["family_name"],
                        "family_slug": family["family_slug"],
                        "family_category": family["family_category"],
                        "document_title": doc["document_title"],
                        "document_slug": doc["document_slug"],
                        "page": passage.get("text_block_page"),
                        "text": passage["text"],
                    })
        return passages
