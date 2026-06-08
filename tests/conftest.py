"""
Shared test fixtures and mock data for CPR tests.
"""

import json
import os
import sys
from pathlib import Path

# Add scripts directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import pytest


def pytest_addoption(parser):
    parser.addoption(
        "--run-integration",
        action="store_true",
        default=False,
        help="Run integration tests that hit the live CPR API",
    )


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "integration: mark test as integration test (requires network to CPR API)",
    )


def pytest_collection_modifyitems(config, items):
    if config.getoption("--run-integration"):
        return  # Run all tests
    skip_integration = pytest.mark.skip(reason="need --run-integration option to run")
    for item in items:
        if "integration" in item.keywords:
            item.add_marker(skip_integration)


@pytest.fixture
def sample_search_response():
    """A realistic mock search response from the CPR API."""
    return {
        "hits": 2,
        "total_family_hits": 47,
        "query_time_ms": 134,
        "total_time_ms": 167,
        "continuation_token": None,
        "this_continuation_token": None,
        "prev_continuation_token": None,
        "families": [
            {
                "family_slug": "peru-law-framework-on-climate-change_1882",
                "family_name": "Law Framework on Climate Change",
                "family_description": "A framework law establishing principles for climate change management in Peru.",
                "family_category": "Legislative",
                "family_date": "2018-04-17",
                "family_source": "CCLW",
                "corpus_import_id": "CCLW.corpus.i00000001.n0000",
                "corpus_type_name": "Laws and Policies",
                "family_geographies": ["PER"],
                "family_metadata": {},
                "family_title_match": False,
                "family_description_match": True,
                "total_passage_hits": 8,
                "family_documents": [
                    {
                        "document_title": "Law Framework on Climate Change",
                        "document_slug": "peru-law-framework-on-climate-change_1882",
                        "document_type": "Law",
                        "document_source_url": "https://example.com/source.pdf",
                        "document_url": "https://cdn.climatepolicyradar.org/doc.pdf",
                        "document_content_type": "application/pdf",
                        "document_passage_matches": [
                            {
                                "text": "The purpose of this Law is to establish principles and approaches for climate change management.",
                                "text_block_id": "abc123",
                                "text_block_page": 1,
                                "text_block_coords": [[0.1, 0.2], [0.9, 0.3]],
                                "concepts": [],
                            }
                        ],
                    }
                ],
            },
            {
                "family_slug": "peru-nationally-determined-contribution-ndc3-0_42b8",
                "family_name": "Nationally Determined Contribution (NDC 3.0)",
                "family_description": "Peru's updated NDC 3.0 submission under the Paris Agreement.",
                "family_category": "Executive",
                "family_date": "2024-01-15",
                "family_source": "UNFCCC",
                "corpus_import_id": "UNFCCC.corpus.i00000001.n0000",
                "corpus_type_name": "UNFCCC submissions",
                "family_geographies": ["PER"],
                "family_metadata": {},
                "family_title_match": False,
                "family_description_match": True,
                "total_passage_hits": 15,
                "family_documents": [
                    {
                        "document_title": "NDC 3.0 Submission",
                        "document_slug": "peru-nationally-determined-contribution-ndc3-0_42b8",
                        "document_type": "NDC",
                        "document_source_url": "https://unfccc.int/some-doc.pdf",
                        "document_url": "https://cdn.climatepolicyradar.org/ndc.pdf",
                        "document_content_type": "application/pdf",
                        "document_passage_matches": [
                            {
                                "text": "Peru commits to reduce greenhouse gas emissions by 40% by 2030 compared to BAU.",
                                "text_block_id": "def456",
                                "text_block_page": 3,
                                "text_block_coords": [[0.2, 0.3], [0.8, 0.4]],
                                "concepts": [],
                            }
                        ],
                    }
                ],
            },
        ],
    }


@pytest.fixture
def sample_geography_summary():
    """A realistic geography summary response."""
    return {
        "family_counts": {
            "Executive": 12,
            "Legislative": 3,
            "Policy": 8,
            "UNFCCC": 2,
        },
        "top_families": {
            "Executive": [
                {
                    "family_slug": "peru-supreme-decree-123_abc1",
                    "family_name": "Supreme Decree No. 123",
                    "family_description": "Executive decree on climate adaptation",
                    "family_category": "Executive",
                    "family_date": "2023-06-01",
                    "family_source": "CCLW",
                    "corpus_import_id": "CCLW.corpus.i00000001.n0000",
                    "corpus_type_name": "Laws and Policies",
                    "family_geographies": ["PER"],
                    "total_passage_hits": 5,
                    "family_documents": [],
                },
            ],
            "Legislative": [
                {
                    "family_slug": "peru-law-framework-on-climate-change_1882",
                    "family_name": "Law Framework on Climate Change",
                    "family_description": "Framework for climate governance",
                    "family_category": "Legislative",
                    "family_date": "2018-04-17",
                    "family_source": "CCLW",
                    "corpus_import_id": "CCLW.corpus.i00000001.n0000",
                    "corpus_type_name": "Laws and Policies",
                    "family_geographies": ["PER"],
                    "total_passage_hits": 8,
                    "family_documents": [],
                },
            ],
            "Policy": [],
            "UNFCCC": [
                {
                    "family_slug": "peru-nationally-determined-contribution-ndc3-0_42b8",
                    "family_name": "Nationally Determined Contribution (NDC 3.0)",
                    "family_description": "Updated NDC under Paris Agreement",
                    "family_category": "UNFCCC",
                    "family_date": "2024-01-15",
                    "family_source": "UNFCCC",
                    "corpus_import_id": "UNFCCC.corpus.i00000001.n0000",
                    "corpus_type_name": "UNFCCC submissions",
                    "family_geographies": ["PER"],
                    "total_passage_hits": 15,
                    "family_documents": [],
                },
            ],
        },
        "targets": [],
    }


@pytest.fixture
def sample_slug_resolution():
    """A realistic slug resolution response."""
    return {
        "data": {
            "name": "peru-law-framework-on-climate-change_1882",
            "family_import_id": "CCLW.family.10121.0",
            "family_document_import_id": None,
            "collection_import_id": None,
            "created": "2024-01-15T10:30:00",
        }
    }


@pytest.fixture
def sample_targets():
    """A realistic targets response from the S3 bucket."""
    return [
        {
            "ID": "TGT-001",
            "Target type": "Emissions reduction target",
            "Source": "Law Framework on Climate Change",
            "Description": "Reduce GHG emissions by 40% below BAU by 2030",
            "GHG target": "TRUE",
            "Year": "2030",
            "Base year period": "BAU",
            "Single year": "TRUE",
            "Geography": "Peru",
            "Geography ISO": "PER",
            "Sector": "Economy-wide",
            "CCLW legislation ID": "CCLW.family.10121.0",
            "Scopes": "",
            "Visibility status": "PUBLISHED",
            "CPR family ID": "CCLW.family.10121.0",
            "Net zero target?": "FALSE",
            "Comment": "",
            "family-slug": "peru-law-framework-on-climate-change_1882",
            "family-name": "Law Framework on Climate Change",
        },
        {
            "ID": "TGT-002",
            "Target type": "Net-zero target",
            "Source": "Law Framework on Climate Change",
            "Description": "Achieve carbon neutrality by 2050",
            "GHG target": "TRUE",
            "Year": "2050",
            "Base year period": "",
            "Single year": "TRUE",
            "Geography": "Peru",
            "Geography ISO": "PER",
            "Sector": "Economy-wide",
            "CCLW legislation ID": "CCLW.family.10121.0",
            "Net zero target?": "TRUE",
            "Comment": "",
            "family-slug": "peru-law-framework-on-climate-change_1882",
            "family-name": "Law Framework on Climate Change",
        },
    ]


@pytest.fixture
def sample_family_detail():
    """A realistic family detail response from the families API."""
    return {
        "data": {
            "import_id": "CCLW.family.10121.0",
            "title": "Law Framework on Climate Change",
            "slug": "peru-law-framework-on-climate-change_1882",
            "summary": "A framework law for climate change management in Peru.",
            "category": "Legislative",
            "geographies": ["PER"],
            "published_date": "2018-04-17",
            "last_updated_date": "2024-06-01",
            "corpus_id": "CCLW.corpus.i00000001.n0000",
            "corpus_type_name": "Laws and Policies",
            "organisation": "CCLW",
            "documents": [
                {
                    "import_id": "CCLW.document.54321.0",
                    "title": "Law Framework on Climate Change",
                    "slug": "peru-law-framework-on-climate-change_1882",
                    "source_url": "https://example.com/source.pdf",
                    "content_type": "application/pdf",
                    "language": "es",
                    "languages": ["es"],
                    "document_type": "Law",
                    "variant_name": "Original",
                }
            ],
            "events": [
                {
                    "title": "Passed/Approved",
                    "date": "2018-04-17",
                    "event_type": "Passed/Approved",
                    "status": "Published",
                }
            ],
            "collections": [],
            "concepts": [
                {
                    "id": "Q123",
                    "ids": ["Q123"],
                    "type": "target",
                    "relation": "Target",
                    "preferred_label": "Emissions reduction target",
                    "subconcept_of_labels": ["Target"],
                }
            ],
        }
    }
