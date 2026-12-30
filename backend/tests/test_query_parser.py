import json
import logging
from unittest.mock import patch, MagicMock
import httpx
import pytest
from backend.app.core.config import settings
from backend.app.schemas.query import ParsedQuery
from backend.app.pipeline.query_parser import HeuristicQueryParser, LLMQueryParser


def test_heuristic_parser_standard_query():
    query = "Find HR Managers at technology companies in India"
    parsed = HeuristicQueryParser.parse(query)

    assert "Hr" in parsed.role or "Manager" in parsed.role
    assert parsed.seniority == "Manager"
    assert parsed.industry == "Technology"
    assert parsed.country == "India"
    assert parsed.limit == 10
    assert parsed.raw_query == query


def test_heuristic_parser_with_limit_and_city():
    query = "Top 15 Senior DevOps Engineers in Bengaluru"
    parsed = HeuristicQueryParser.parse(query)

    assert parsed.limit == 15
    assert parsed.location == "Bengaluru"
    assert parsed.country == "India"
    assert parsed.seniority == "Senior"


def test_llm_parser_first_attempt_success():
    def mock_llm(system_prompt, user_prompt):
        return json.dumps({
            "role": "HR Manager",
            "seniority": "Manager",
            "industry": "Technology",
            "location": "Bengaluru",
            "country": "India",
            "limit": 10,
        })

    parser = LLMQueryParser(llm_callable=mock_llm)
    parsed = parser.parse("Find HR Managers in Bangalore")

    assert parsed.role == "HR Manager"
    assert parsed.seniority == "Manager"
    assert parsed.location == "Bengaluru"
    assert parsed.country == "India"


def test_llm_parser_markdown_fence_unwrapping():
    def mock_llm(system_prompt, user_prompt):
        return "```json\n{\"role\": \"Frontend Developer\", \"country\": \"Global\", \"limit\": 5}\n```"

    parser = LLMQueryParser(llm_callable=mock_llm)
    parsed = parser.parse("Find 5 frontend developers")

    assert parsed.role == "Frontend Developer"
    assert parsed.limit == 5
    assert parsed.country == "Global"


def test_llm_parser_retry_recovery():
    call_count = 0

    def mock_llm_retry(system_prompt, user_prompt):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return "{invalid_json: true"
        return json.dumps({
            "role": "VP of Sales",
            "seniority": "VP",
            "industry": "Finance",
            "country": "United States",
            "limit": 20,
        })

    parser = LLMQueryParser(llm_callable=mock_llm_retry)
    parsed = parser.parse("VP of Sales in US finance")

    assert call_count == 2
    assert parsed.role == "VP of Sales"
    assert parsed.seniority == "VP"
    assert parsed.country == "United States"
    assert parsed.limit == 20


def test_llm_parser_fallback_on_total_failure():
    def mock_broken_llm(system_prompt, user_prompt):
        return "Sorry, I cannot fulfill this request."

    parser = LLMQueryParser(llm_callable=mock_broken_llm)
    parsed = parser.parse("Find Chief Technology Officers in India")

    assert parsed.country == "India"
    assert parser.last_parser_used == "heuristic_fallback"


def test_gemini_api_wiring_when_api_key_present():
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.raise_for_status.return_value = None
    mock_res.json.return_value = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps({
                                "role": "Head of Talent",
                                "role_family": "Human Resources",
                                "seniority": "Director",
                                "industry": "Technology",
                                "location": "Mumbai",
                                "country": "India",
                                "limit": 12,
                            })
                        }
                    ]
                }
            }
        ]
    }

    parser = LLMQueryParser(api_key="test_gemini_key")
    with patch.object(httpx.Client, "post", return_value=mock_res) as mock_post:
        parsed = parser.parse("Find Head of Talent at tech startups in Mumbai top 12")

    mock_post.assert_called_once()
    assert parser.last_parser_used == "gemini_llm"
    assert parsed.role == "Head of Talent"
    assert parsed.location == "Mumbai"
    assert parsed.limit == 12


def test_default_gemini_model_is_current_and_parser_usage_is_logged(caplog):
    """Default model must not be deprecated gemini-2.5-flash, and both Gemini & regex parses must log clearly."""
    assert settings.GEMINI_MODEL != "gemini-2.5-flash"
    assert settings.GEMINI_MODEL == "gemini-3.8-flash"

    # 1. Verify regex fallback logs heuristic_fallback
    heuristic_parser = LLMQueryParser(api_key="")
    with caplog.at_level(logging.INFO, logger="backend.app.pipeline.query_parser"):
        heuristic_parser.parse("Find HR Managers in India")
    assert any("heuristic_fallback" in rec.message for rec in caplog.records)

    caplog.clear()

    # 2. Verify Gemini LLM parse logs gemini_llm and model name
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.raise_for_status.return_value = None
    mock_res.json.return_value = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {"text": json.dumps({"role": "CTO", "country": "India", "limit": 5})}
                    ]
                }
            }
        ]
    }
    gemini_parser = LLMQueryParser(api_key="test_gemini_key")
    with patch.object(httpx.Client, "post", return_value=mock_res):
        with caplog.at_level(logging.INFO, logger="backend.app.pipeline.query_parser"):
            gemini_parser.parse("Find 5 CTOs in India")

    assert any("gemini_llm" in rec.message and "gemini-3.8-flash" in rec.message for rec in caplog.records)
