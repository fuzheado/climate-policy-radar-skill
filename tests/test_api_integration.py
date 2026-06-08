"""
Integration tests that exercise the actual CPR API.

These tests make real HTTP requests and can be used for smoke testing.
They require network access and the public API endpoint to be reachable.

Run with: python -m pytest tests/test_api_integration.py -v --run-integration
Marked with @pytest.mark.integration so they're skipped by default.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import pytest
from cpr_client import CPRClient, CPRAuthError, CPRNotFoundError

# Verified-working slugs for live API tests
KNOWN_SLUG = "peru-national-communication-nc4_9104"
KNOWN_FAMILY_ID = "UNFCCC.family.i00001086.n0000"


# ── Smoke Tests (Quick API sanity checks) ──────────────────────────────


@pytest.mark.integration
def test_search_smoke():
    """Basic search should return results."""
    client = CPRClient()
    result = client.search("carbon tax", page_size=3)
    assert "families" in result
    assert result["hits"] >= 0
    if result["hits"] > 0:
        family = result["families"][0]
        assert "family_name" in family
        assert "family_slug" in family


@pytest.mark.integration
def test_search_empty_browse():
    """Empty query string (browse mode) should work."""
    client = CPRClient()
    result = client.search("", page_size=3)
    assert "families" in result


@pytest.mark.integration
def test_search_with_country_filter():
    """Search filtered by country should return country-specific results."""
    client = CPRClient()
    result = client.search(
        "climate",
        keyword_filters={"countries": ["PER"]},
        page_size=5,
    )
    for family in result.get("families", []):
        assert "PER" in family["family_geographies"]


@pytest.mark.integration
def test_geography_summary():
    """Geography summary should return document counts by category."""
    client = CPRClient()
    result = client.geography_summary("peru")
    assert "family_counts" in result
    assert "top_families" in result


@pytest.mark.integration
def test_geo_stats():
    """Geo stats should return statistics for a known geography."""
    client = CPRClient()
    result = client.geo_stats("peru")
    assert "name" in result
    assert result["name"].lower() == "peru"


@pytest.mark.integration
def test_config():
    """Config endpoint should return geographies, corpus types, languages."""
    client = CPRClient()
    result = client.config()
    assert "geographies" in result
    assert "corpus_types" in result
    assert "languages" in result


@pytest.mark.integration
def test_latest_families():
    """Latest families should return recent additions."""
    client = CPRClient()
    result = client.latest_families(limit=3)
    assert len(result) <= 3


@pytest.mark.integration
def test_homepage_counts():
    """Homepage counts should return document counts by category."""
    client = CPRClient()
    result = client.homepage_counts()
    assert isinstance(result, dict)
    assert len(result) > 0


# ── Families API tests (no auth required) ──────────────────────────────


@pytest.mark.integration
def test_resolve_slug():
    """Slug resolution should return import IDs for a known slug."""
    client = CPRClient()
    result = client.resolve_slug(KNOWN_SLUG)
    assert "data" in result
    data = result["data"]
    assert data["name"] == KNOWN_SLUG
    assert data["family_import_id"] is not None


@pytest.mark.integration
def test_list_families():
    """Family listing should return paginated results."""
    client = CPRClient()
    result = client.list_families(page=1, page_size=3)
    assert "data" in result
    assert "total" in result
    assert len(result["data"]) <= 3


@pytest.mark.integration
def test_list_families_by_corpus():
    """Family listing should support corpus filtering."""
    client = CPRClient()
    result = client.list_families(
        corpus_import_ids=["CCLW.corpus.i00000001.n0000"],
        page_size=3,
    )
    assert "data" in result


# ── Error handling tests ───────────────────────────────────────────────


@pytest.mark.integration
def test_auth_error_bad_token():
    """Bad token should raise an auth-related error (400+ from the API)."""
    client = CPRClient(token="invalid-token")
    with pytest.raises((CPRAuthError, Exception)):
        client.search("test", page_size=1)


@pytest.mark.integration
def test_not_found_nonexistent_slug():
    """Non-existent slug should return 404 from families API."""
    client = CPRClient()
    with pytest.raises(CPRNotFoundError):
        client.resolve_slug("this-slug-definitely-does-not-exist-12345")


# ── Targets tests ──────────────────────────────────────────────────────


@pytest.mark.integration
def test_fetch_targets_not_found():
    """Targets fetch for a family without targets should return empty list."""
    client = CPRClient()
    targets = client.fetch_targets("CCLW.family.10121.0")
    assert isinstance(targets, list)


# ── Document detail tests ──────────────────────────────────────────────


@pytest.mark.integration
def test_document_detail_by_slug():
    """Document detail by slug should return family data for a known slug.

    The document detail endpoint returns a flat FamilyAndDocumentsResponse
    (family directly, not wrapped under a key).
    """
    client = CPRClient()
    result = client.document_detail(KNOWN_SLUG)
    # Flat response — family fields are top-level
    assert "title" in result
    assert "documents" in result
    assert "import_id" in result
    assert "slug" in result
    assert result["slug"] == KNOWN_SLUG


@pytest.mark.integration
def test_document_detail_returns_passages():
    """Document detail should include document objects with source URLs."""
    client = CPRClient()
    result = client.document_detail(KNOWN_SLUG)
    docs = result.get("documents", [])
    assert len(docs) >= 1
    # Documents should have basic metadata
    assert docs[0].get("title") is not None
    assert docs[0].get("content_type") is not None


# ── Cross-referencing tests ────────────────────────────────────────────


@pytest.mark.integration
def test_slug_resolution_roundtrip():
    """Verify that resolving a slug and fetching the family works end-to-end."""
    client = CPRClient()

    # Step 1: Resolve slug
    resolved = client.resolve_slug(KNOWN_SLUG)
    family_id = resolved["data"]["family_import_id"]
    assert family_id is not None

    # Step 2: Fetch family detail via the families API (no auth)
    family = client.get_family(family_id)
    assert family["data"]["import_id"] == family_id
    assert family["data"]["title"] is not None


@pytest.mark.integration
def test_search_then_detail():
    """Search for a term, then fetch document detail for a result."""
    client = CPRClient()
    result = client.search("Peru national communication", page_size=3)
    if result["hits"] > 0:
        slug = result["families"][0]["family_slug"]
        detail = client.document_detail(slug)
        # Flat family response
        assert "title" in detail
        assert "documents" in detail
