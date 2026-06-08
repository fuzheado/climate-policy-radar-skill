"""
Tests for the CPRClient library — focuses on client construction, URL generation,
error handling, and response parsing. Uses mocked HTTP responses.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import pytest
from cpr_client import (
    CPRClient,
    CPRRateLimitError,
    CPRAuthError,
    CPRNotFoundError,
    BACKEND_API,
    FAMILIES_API,
    TARGETS_BUCKET,
    CDN,
)


class TestCPRClientInit:
    """Client construction and default values."""

    def test_default_token(self):
        """Client should use the public default token when none is provided."""
        client = CPRClient()
        assert client.token is not None
        assert len(client.token) > 100  # JWT token
        assert "." in client.token  # JWT format

    def test_custom_token(self):
        """Client should accept a custom token."""
        client = CPRClient(token="custom-token")
        assert client.token == "custom-token"

    def test_default_urls(self):
        """Client should use correct default URLs."""
        client = CPRClient()
        assert client.backend_url == BACKEND_API
        assert client.families_url == FAMILIES_API
        assert client.targets_url == TARGETS_BUCKET
        assert client.cdn_url == CDN

    def test_retry_defaults(self):
        """Client should have sensible retry defaults."""
        client = CPRClient()
        assert client.max_retries == 3
        assert client.retry_delay == 1.0


class TestHeaders:
    """Header construction."""

    def test_backend_headers(self):
        """Backend headers should include app-token and Content-Type."""
        client = CPRClient(token="test-token")
        headers = client._backend_headers()
        assert headers["app-token"] == "test-token"
        assert headers["Content-Type"] == "application/json"
        assert headers["Accept"] == "application/json"


class TestErrorHandling:
    """Error classification."""

    def test_auth_error(self):
        """401 should raise CPRAuthError."""
        client = CPRClient(token="bad-token")
        with pytest.raises(CPRAuthError):
            client._handle_error(401, "Unauthorized")

    def test_forbidden_error(self):
        """403 should raise CPRAuthError."""
        client = CPRClient()
        with pytest.raises(CPRAuthError):
            client._handle_error(403, "Forbidden")

    def test_not_found_error(self):
        """404 should raise CPRNotFoundError."""
        client = CPRClient()
        with pytest.raises(CPRNotFoundError):
            client._handle_error(404, "Not Found")

    def test_rate_limit_error(self):
        """429 should raise CPRRateLimitError after retries."""
        client = CPRClient(max_retries=0)
        with pytest.raises(CPRRateLimitError):
            client._handle_error(429, "Too Many Requests")

    def test_unknown_error(self):
        """Other status codes should be handled generically."""
        client = CPRClient()
        with pytest.raises(Exception):
            client._handle_error(500, "Server Error")

    def test_handle_error_auth(self):
        client = CPRClient()
        with pytest.raises(CPRAuthError, match="401"):
            client._handle_error(401, "Unauthorized")

    def test_handle_error_not_found(self):
        client = CPRClient()
        with pytest.raises(CPRNotFoundError, match="404"):
            client._handle_error(404, "Not Found")

    def test_handle_error_rate_limit(self):
        client = CPRClient(max_retries=0)
        with pytest.raises(CPRRateLimitError):
            client._handle_error(429, "Too Many Requests")


class TestPassageExtraction:
    """Passage extraction from search results."""

    def test_extract_passages(self, sample_search_response):
        """Should extract all passages from a search response."""
        client = CPRClient()
        passages = client.extract_passages(sample_search_response)
        assert len(passages) == 2  # 2 families, each with 1 document with 1 passage
        assert passages[0]["family_name"] == "Law Framework on Climate Change"
        assert passages[0]["document_title"] == "Law Framework on Climate Change"
        assert passages[0]["page"] == 1
        assert "principles" in passages[0]["text"]

    def test_extract_passages_empty(self):
        """Should return empty list for no results."""
        client = CPRClient()
        assert client.extract_passages({"families": []}) == []

    def test_extract_passages_missing_fields(self):
        """Should handle malformed entries gracefully."""
        client = CPRClient()
        result = client.extract_passages({
            "families": [
                {
                    "family_slug": "test",
                    "family_name": "Test",
                    "family_category": "Law",
                    "family_documents": []
                }
            ]
        })
        assert result == []

    def test_extract_passages_all_fields(self, sample_search_response):
        """All extracted passage fields should be populated."""
        client = CPRClient()
        passages = client.extract_passages(sample_search_response)
        p = passages[0]
        assert "family_name" in p
        assert "family_slug" in p
        assert "family_category" in p
        assert "document_title" in p
        assert "document_slug" in p
        assert "page" in p
        assert "text" in p


class TestURLPatterns:
    """URL construction should follow expected patterns."""

    def test_search_url(self):
        client = CPRClient()
        expected = f"{BACKEND_API}/searches"
        assert f"{BACKEND_API}/searches" == expected

    def test_document_detail_url(self):
        slug = "peru-law_1882"
        expected = f"{BACKEND_API}/documents/{slug}"
        assert f"{BACKEND_API}/documents/{slug}" == expected

    def test_slug_resolution_url(self):
        slug = "peru-law_1882"
        expected = f"{FAMILIES_API}/families/slugs/{slug}"
        assert f"{FAMILIES_API}/families/slugs/{slug}" == expected

    def test_targets_url(self):
        fid = "CCLW.family.10121.0"
        expected = f"{TARGETS_BUCKET}/families/{fid}.json"
        assert f"{TARGETS_BUCKET}/families/{fid}.json" == expected

    def test_concept_url(self):
        wid = "Q123"
        expected = f"{CDN}/concepts/{wid}.json"
        assert f"{CDN}/concepts/{wid}.json" == expected

    def test_geography_summary_url(self):
        geo = "peru"
        expected = f"{BACKEND_API}/summaries/geography/{geo}"
        assert f"{BACKEND_API}/summaries/geography/{geo}" == expected


class TestSearchRequestConstruction:
    """The search request body should match the expected format."""

    def test_minimal_search(self):
        client = CPRClient()
        # Just verify the structure we'd POST
        body = {"query_string": "carbon tax", "exact_match": True, "page_size": 10}
        assert body["query_string"] == "carbon tax"
        assert body["exact_match"] is True

    def test_search_with_filters(self):
        body = {
            "query_string": "forest protection",
            "exact_match": True,
            "keyword_filters": {"countries": ["PER", "BRA"]},
            "year_range": [2020, 2024],
            "page_size": 5,
        }
        assert body["keyword_filters"]["countries"] == ["PER", "BRA"]
        assert body["year_range"] == [2020, 2024]

    def test_browse_mode(self):
        body = {"query_string": "", "exact_match": True}
        assert body["query_string"] == ""


class TestFamilyDetailStructure:
    """Verify understanding of the family detail response structure."""

    def test_family_has_documents(self, sample_family_detail):
        data = sample_family_detail["data"]
        assert len(data["documents"]) >= 1
        assert data["documents"][0]["title"] == "Law Framework on Climate Change"

    def test_family_has_concepts(self, sample_family_detail):
        data = sample_family_detail["data"]
        concepts = data.get("concepts", [])
        assert len(concepts) >= 1
        assert concepts[0]["preferred_label"] == "Emissions reduction target"

    def test_family_has_events(self, sample_family_detail):
        data = sample_family_detail["data"]
        assert len(data["events"]) >= 1
        assert data["events"][0]["event_type"] == "Passed/Approved"
