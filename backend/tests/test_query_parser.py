import json
import pytest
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
    # Mock LLM returns perfect JSON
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
    # Mock LLM wraps JSON in ```json ... ```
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
            # First attempt returns invalid JSON syntax
            return "{invalid_json: true"
        # Second attempt (retry) returns valid JSON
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
    # Mock LLM fails on both attempts
    def mock_broken_llm(system_prompt, user_prompt):
        return "Sorry, I cannot fulfill this request."

    parser = LLMQueryParser(llm_callable=mock_broken_llm)
    # Heuristic fallback handles the query gracefully
    parsed = parser.parse("Find Chief Technology Officers in India")

    assert parsed.country == "India"
    assert parsed.seniority == "C-Level"
    assert parsed.limit == 10
