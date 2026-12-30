import json
import logging
import re
from typing import Callable, Optional
import httpx
from pydantic import ValidationError

from backend.app.core.config import settings
from backend.app.schemas.query import ParsedQuery
from backend.app.pipeline.normalization import classify_title

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an expert AI parser for a B2B Lead Generation platform.
Extract structured search criteria from the user's natural language request.
Output ONLY a valid JSON object matching the following JSON schema:
{
  "role": "string (the target job title or role, e.g. HR Manager, Software Engineer)",
  "role_family": "string or null (Human Resources, Engineering, Sales, Marketing, Finance, Executive, Product)",
  "seniority": "string or null (e.g. Manager, Director, C-Level, VP, Senior, Entry)",
  "company": "string or null (specific company name or domain if explicitly named, else null)",
  "industry": "string or null (e.g. Technology, Finance, Healthcare, E-commerce)",
  "location": "string or null (city/state, e.g. Bengaluru, Mumbai, London, San Francisco)",
  "country": "string (country name, e.g. India, United States, or 'Global')",
  "limit": "integer between 1 and 50 (default to 10 if unspecified)"
}
Do not include any explanations or markdown backticks in the response. Return raw JSON only."""


def call_gemini_generate_content(
    system_prompt: str,
    user_prompt: str,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
) -> str:
    """
    Calls Google Gemini REST generateContent endpoint directly using httpx.
    Requires GEMINI_API_KEY configured on the backend.
    """
    key = api_key or settings.GEMINI_API_KEY
    model_name = model or settings.GEMINI_MODEL
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": key,
    }
    body = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
        },
    }

    with httpx.Client(timeout=15.0) as client:
        res = client.post(url, headers=headers, json=body)
        res.raise_for_status()
        payload = res.json()

    candidates = payload.get("candidates") or []
    if not candidates:
        raise ValueError("Gemini API returned no candidates")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    if not parts or "text" not in parts[0]:
        raise ValueError("Gemini API response missing text part")
    return parts[0]["text"]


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

        # 1. Extract Limit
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

        # 4. Extract optional explicit domain if user typed one (e.g., "at stripe.com")
        company = None
        domain_match = re.search(r"\b([a-z0-9-]+\.(?:com|io|in|co\.in|org|net|ai))\b", norm)
        if domain_match:
            company = domain_match.group(1)

        # 5. Extract Role & Seniority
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
            role_family=detected_family,
            seniority=detected_seniority,
            company=company,
            industry=industry,
            location=location,
            country=country,
            limit=limit,
            raw_query=query,
        )


class LLMQueryParser:
    """
    LLM-powered query parser with real Gemini API support, strict JSON validation,
    and single-shot retry. Falls back gracefully to HeuristicQueryParser if no key is configured or API fails.
    """

    def __init__(
        self,
        llm_callable: Optional[Callable[[str, str], str]] = None,
        api_key: Optional[str] = None,
    ):
        self.api_key = settings.GEMINI_API_KEY if api_key is None else api_key
        if llm_callable is not None:
            self.llm_callable = llm_callable
            self._mode_name = "custom_llm"
        elif self.api_key:
            self.llm_callable = lambda sys_p, usr_p: call_gemini_generate_content(
                sys_p, usr_p, api_key=self.api_key
            )
            self._mode_name = "gemini_llm"
        else:
            self.llm_callable = None
            self._mode_name = "heuristic_fallback"

        self.heuristic = HeuristicQueryParser()
        self.last_parser_used = self._mode_name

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
            self.last_parser_used = "heuristic_fallback"
            logger.info("Query parsed using %s (empty query)", self.last_parser_used)
            return self.heuristic.parse("Professional")

        if not self.llm_callable:
            self.last_parser_used = "heuristic_fallback"
            logger.info(
                "Query parsed using %s (regex fallback; no GEMINI_API_KEY configured) for query=%r",
                self.last_parser_used,
                raw_query,
            )
            return self.heuristic.parse(raw_query)

        prompt = f"Parse this search query: '{raw_query}'"
        last_error = None

        for attempt in range(2):
            try:
                current_prompt = (
                    prompt
                    if attempt == 0
                    else (
                        f"{prompt}\n\nYour previous response failed validation with error: {last_error}\n"
                        "Please fix the error and output strictly valid JSON conforming to the schema."
                    )
                )

                raw_output = self.llm_callable(SYSTEM_PROMPT, current_prompt)
                cleaned_output = self._clean_json_response(raw_output)
                data = json.loads(cleaned_output)
                data["raw_query"] = raw_query
                parsed = ParsedQuery(**data)
                self.last_parser_used = self._mode_name
                logger.info(
                    "Query parsed using %s (model=%s) on attempt %d for query=%r",
                    self.last_parser_used,
                    settings.GEMINI_MODEL if self._mode_name == "gemini_llm" else "custom",
                    attempt + 1,
                    raw_query,
                )
                return parsed

            except (json.JSONDecodeError, ValidationError) as e:
                last_error = str(e)
                logger.warning("Query parsing attempt %d failed: %s", attempt + 1, e)

            except Exception as e:
                logger.error("LLM call failed with unexpected exception: %s", e)
                break

        self.last_parser_used = "heuristic_fallback"
        logger.info(
            "Query parsed using %s (regex fallback after LLM failure) for query=%r",
            self.last_parser_used,
            raw_query,
        )
        return self.heuristic.parse(raw_query)
