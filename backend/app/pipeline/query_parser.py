import json
import logging
import re
from typing import Callable, Optional, Dict, Any
from pydantic import ValidationError

from backend.app.schemas.query import ParsedQuery
from backend.app.pipeline.normalization import classify_title

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an expert AI parser for a B2B Lead Generation platform.
Extract structured search criteria from the user's natural language request.
Output ONLY a valid JSON object matching the following JSON schema:
{
  "role": "string (the target job title or role, e.g. HR Manager, Software Engineer)",
  "seniority": "string or null (e.g. Manager, Director, C-Level, Senior, Entry)",
  "industry": "string or null (e.g. Technology, Finance, Healthcare, E-commerce)",
  "location": "string or null (city/state, e.g. Bengaluru, Mumbai, London, San Francisco)",
  "country": "string (country name, e.g. India, United States, or 'Global')",
  "limit": "integer between 1 and 50 (default to 10 if unspecified)"
}
Do not include any explanations or markdown backticks in the response. Return raw JSON only."""


class HeuristicQueryParser:
    """Deterministic, rule-based fallback parser using regular expressions."""

    INDIAN_CITIES = [
        "bengaluru", "bangalore", "mumbai", "delhi", "hyderabad",
        "pune", "chennai", "kolkata", "noida", "gurugram", "gurgaon", "ahmedabad",
    ]
    GLOBAL_CITIES = [
        "london", "new york", "san francisco", "austin", "seattle", "singapore", "dubai", "toronto",
    ]
    INDUSTRIES = [
        ("technology", ["technology", "tech", "software", "it services", "saas", "it"]),
        ("finance", ["finance", "fintech", "banking", "investment", "financial"]),
        ("healthcare", ["healthcare", "healthtech", "medical", "biotech"]),
        ("e-commerce", ["ecommerce", "e-commerce", "retail"]),
        ("education", ["education", "edtech"]),
    ]

    @classmethod
    def parse(cls, query: str) -> ParsedQuery:
        norm = query.lower()

        # 1. Extract Limit (e.g. "top 15", "10 leads", "25 ")
        limit = 10
        limit_match = re.search(r"\b(?:top\s+|find\s+|get\s+)?(\d{1,2})\b(?:\s+(?:leads|people|profiles))?", norm)
        if limit_match:
            try:
                found_limit = int(limit_match.group(1))
                if 1 <= found_limit <= 50:
                    limit = found_limit
            except ValueError:
                pass

        # 2. Extract Country & Location
        country = "Global"
        location = None

        if re.search(r"\b(in\s+)?(india|bharat)\b", norm):
            country = "India"
        elif re.search(r"\b(in\s+)?(usa?|united\s+states)\b", norm):
            country = "United States"
        elif re.search(r"\b(in\s+)?(uk|united\s+kingdom)\b", norm):
            country = "United Kingdom"

        for city in cls.INDIAN_CITIES:
            if re.search(r"\b" + re.escape(city) + r"\b", norm):
                location = city.title()
                country = "India"
                break

        if not location:
            for city in cls.GLOBAL_CITIES:
                if re.search(r"\b" + re.escape(city) + r"\b", norm):
                    location = city.title()
                    break

        # 3. Extract Industry
        industry = None
        for canonical, kws in cls.INDUSTRIES:
            if any(re.search(r"\b" + re.escape(kw) + r"\b", norm) for kw in kws):
                industry = canonical.title()
                break

        # 4. Extract Role & Seniority using our normalization classifier
        # Strip common prefixes like "find", "get", "looking for", "at ...", "in ..."
        clean_role_text = re.sub(
            r"\b(find|search|get|looking\s+for|leads|professionals|companies)\b",
            "",
            norm,
        )
        clean_role_text = re.sub(r"\b(at|in|for)\s+.*$", "", clean_role_text).strip()
        if not clean_role_text:
            clean_role_text = "Professional"

        _, detected_family, detected_seniority = classify_title(clean_role_text)

        return ParsedQuery(
            role=clean_role_text.title(),
            seniority=detected_seniority,
            industry=industry,
            location=location,
            country=country,
            limit=limit,
            raw_query=query,
        )


class LLMQueryParser:
    """
    LLM-powered query parser with strict JSON validation and single-shot retry.
    Falls back gracefully to HeuristicQueryParser if external API fails.
    """

    def __init__(self, llm_callable: Optional[Callable[[str, str], str]] = None):
        """
        llm_callable signature: (system_prompt: str, user_prompt: str) -> str
        """
        self.llm_callable = llm_callable
        self.heuristic = HeuristicQueryParser()

    @staticmethod
    def _clean_json_response(raw_text: str) -> str:
        """Strip markdown fences (```json ... ```) or whitespace."""
        text = raw_text.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        return text

    def parse(self, query: str) -> ParsedQuery:
        raw_query = query.strip()
        if not raw_query:
            return self.heuristic.parse("Professional")

        # If no LLM callable configured, use heuristic
        if not self.llm_callable:
            return self.heuristic.parse(raw_query)

        # First Attempt with LLM
        prompt = f"Parse this search query: '{raw_query}'"
        last_error = None

        for attempt in range(2):  # 1 initial attempt + 1 retry
            try:
                if attempt == 0:
                    current_prompt = prompt
                else:
                    current_prompt = (
                        f"{prompt}\n\nYour previous response failed validation with error: {last_error}\n"
                        "Please fix the error and output strictly valid JSON conforming to the schema."
                    )

                raw_output = self.llm_callable(SYSTEM_PROMPT, current_prompt)
                cleaned_output = self._clean_json_response(raw_output)
                data = json.loads(cleaned_output)
                data["raw_query"] = raw_query
                return ParsedQuery(**data)

            except (json.JSONDecodeError, ValidationError) as e:
                last_error = str(e)
                logger.warning("Query parsing attempt %d failed: %s", attempt + 1, e)

            except Exception as e:
                logger.error("LLM call failed with unexpected exception: %s", e)
                break

        # If retries exhausted or exception raised, invoke fallback
        logger.info("Falling back to HeuristicQueryParser for query: %s", raw_query)
        return self.heuristic.parse(raw_query)
