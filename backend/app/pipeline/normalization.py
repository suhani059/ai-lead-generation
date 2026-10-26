import re
from typing import Optional, Tuple
from urllib.parse import urlparse

# Common statutory corporate suffixes across India, US, UK, and Global jurisdictions
LEGAL_SUFFIXES = [
    r"private\s+limited",
    r"pvt\.?\s*ltd\.?",
    r"ltd\.?",
    r"limited",
    r"inc\.?",
    r"incorporated",
    r"corp\.?",
    r"corporation",
    r"llc",
    r"llp",
    r"gmbh",
    r"plc",
    r"co\.?",
    r"company",
    r"technologies",
    r"services",
    r"solutions",
]

# Precompiled regex for stripping corporate suffixes at the end of string
LEGAL_SUFFIX_REGEX = re.compile(
    r"(?:,\s*|\s+)(?:" + "|".join(LEGAL_SUFFIXES) + r")[.\s]*$",
    re.IGNORECASE,
)

# Common personal honorifics and degrees
HONORIFIC_PREFIXES = re.compile(
    r"^(mr\.?|mrs\.?|ms\.?|dr\.?|prof\.?|er\.?)\s+",
    re.IGNORECASE,
)
DEGREE_SUFFIXES = re.compile(
    r"(,\s*(ph\.?d\.?|m\.?b\.?a\.?|m\.?d\.?|b\.?tech|m\.?tech|c\.?a\.?|pmp))+$",
    re.IGNORECASE,
)

# Role family keyword mappings
ROLE_FAMILY_PATTERNS = {
    "Human Resources": [
        "human resources", "hr", "talent", "recruitment", "recruiter",
        "people ops", "people operations", "talent acquisition", "people partner",
        "chief people officer", "cpo", "head of people", "staffing",
    ],
    "Engineering": [
        "engineer", "software", "developer", "architect", "tech lead",
        "devops", "sre", "frontend", "backend", "fullstack", "cto",
        "chief technology officer", "engineering", "infrastructure",
    ],
    "Sales": [
        "sales", "account executive", "business development", "bdr", "sdr",
        "revenue", "cro", "chief revenue officer", "commercial",
    ],
    "Marketing": [
        "marketing", "cmo", "content", "growth", "seo", "brand",
        "communications", "digital marketing", "product marketing",
    ],
    "Finance": [
        "finance", "cfo", "accounting", "accountant", "controller",
        "treasurer", "financial",
    ],
    "Product": [
        "product manager", "product owner", "head of product", "cpo",
        "chief product officer", "product management",
    ],
    "Executive": [
        "chief executive officer", "ceo", "managing director", "president",
        "founder", "co-founder", "executive director", "general manager",
    ],
}

# Seniority keyword mappings:
# Principal/Staff are high-level IC titles checked before Manager,
# while generic Senior Manager maps to Manager, and Senior IC maps to Senior.
# Handles both singular and plural (e.g. manager/managers, director/directors).
SENIORITY_PATTERNS = [
    ("C-Level", [r"\bchiefs?\b", r"\bceos?\b", r"\bctos?\b", r"\bcfos?\b", r"\bcmos?\b", r"\bcpos?\b", r"\bcros?\b", r"\bfounders?\b", r"\bco-founders?\b"]),
    ("VP", [r"\bvice\s+presidents?\b", r"\bvps?\b", r"\bevps?\b", r"\bsvps?\b"]),
    ("Director", [r"\bdirectors?\b", r"\bheads?\s+of\b"]),
    ("Senior", [r"\bprincipals?\b", r"\bstaffs?\b"]),
    ("Manager", [r"\bmanagers?\b", r"\bleads?\b", r"\bsupervisors?\b", r"\bteam\s+leads?\b"]),
    ("Senior", [r"\bseniors?\b", r"\bsr\.?\b"]),
    ("Entry", [r"\bjuniors?\b", r"\bjr\.?\b", r"\bassociates?\b", r"\binterns?\b", r"\btrainees?\b", r"\banalysts?\b", r"\bassistants?\b"]),
]


def normalize_domain(url_or_domain: str) -> str:
    """
    Extracts canonical domain name from URL or string.
    Example: 'https://WWW.Infosys.Com/about?lang=en' -> 'infosys.com'
    """
    if not url_or_domain:
        return ""
    text = url_or_domain.strip().lower()
    # Add scheme if missing so urlparse parses domain into netloc
    if not text.startswith(("http://", "https://")):
        text = "https://" + text

    parsed = urlparse(text)
    domain = parsed.netloc or parsed.path
    # Strip port if present
    domain = domain.split(":")[0]
    # Strip leading www.
    if domain.startswith("www."):
        domain = domain[4:]
    # Remove any trailing slashes or path fragments
    domain = domain.split("/")[0].strip()
    return domain


def normalize_company_name(name: str) -> str:
    """
    Strips punctuation, excessive whitespace, and legal suffixes.
    Example: 'Infosys Limited' -> 'infosys'
             'Acme Corp, Inc.' -> 'acme'
    """
    if not name:
        return ""
    cleaned = name.strip()
    # Strip quotes and brackets
    cleaned = re.sub(r'[\(\)\[\]"\'\\]', "", cleaned)
    # Repeatedly strip legal suffixes
    prev = None
    while prev != cleaned:
        prev = cleaned
        cleaned = LEGAL_SUFFIX_REGEX.sub("", cleaned).strip()

    # Clean any trailing punctuation (like stray commas or dots)
    cleaned = re.sub(r"[,.\s]+$", "", cleaned).strip()

    # Normalize internal spaces and lower
    cleaned = re.sub(r"\s+", " ", cleaned).strip().lower()
    return cleaned


def normalize_person_name(name: str) -> Tuple[str, str]:
    """
    Cleans honorific prefixes and degree suffixes.
    Returns: (display_name, normalized_name)
    Example: 'Dr. Priya Sharma, Ph.D.' -> ('Priya Sharma', 'priya sharma')
    """
    if not name:
        return "", ""
    cleaned = name.strip()
    # Strip degree suffixes
    cleaned = DEGREE_SUFFIXES.sub("", cleaned).strip()
    # Strip honorific prefixes
    cleaned = HONORIFIC_PREFIXES.sub("", cleaned).strip()
    # Strip excess spaces and normalize punctuation
    cleaned = re.sub(r"[\t\r\n]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    display_name = cleaned.title()
    normalized_name = cleaned.lower()
    return display_name, normalized_name


def classify_title(title: str) -> Tuple[str, Optional[str], Optional[str]]:
    """
    Normalizes job title, determines role family, and extracts seniority level.
    Returns: (normalized_title, role_family, seniority_level)
    """
    if not title:
        return "", None, None

    clean_title = re.sub(r"\s+", " ", title).strip()
    norm_title = clean_title.lower()

    # 1. Determine Role Family
    detected_family = None
    for family, keywords in ROLE_FAMILY_PATTERNS.items():
        if any(re.search(r"\b" + re.escape(kw) + r"\b", norm_title) for kw in keywords):
            detected_family = family
            break

    # 2. Determine Seniority Level
    detected_seniority = None
    for level, patterns in SENIORITY_PATTERNS:
        if any(re.search(p, norm_title) for p in patterns):
            detected_seniority = level
            break

    return norm_title, detected_family, detected_seniority
