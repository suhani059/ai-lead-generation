import pytest
from backend.app.pipeline.normalization import (
    normalize_domain,
    normalize_company_name,
    normalize_person_name,
    classify_title,
)


@pytest.mark.parametrize(
    "raw_input,expected",
    [
        ("https://www.infosys.com", "infosys.com"),
        ("http://INFOSYS.COM/about/leadership", "infosys.com"),
        ("www.google.co.in/careers?lang=en", "google.co.in"),
        ("https://subdomain.example.com:8080/path", "subdomain.example.com"),
        ("microsoft.com/", "microsoft.com"),
        ("   TCS.COM   ", "tcs.com"),
        ("", ""),
    ],
)
def test_normalize_domain(raw_input, expected):
    assert normalize_domain(raw_input) == expected


@pytest.mark.parametrize(
    "raw_name,expected",
    [
        ("Infosys Limited", "infosys"),
        ("Tata Consultancy Services Ltd.", "tata consultancy"),
        ("Google India Pvt. Ltd.", "google india"),
        ("Acme Technologies, Inc.", "acme"),
        ("Meta Platforms LLC", "meta platforms"),
        ("Siemens AG, GmbH", "siemens ag"),
        ("   Reliance   Industries   Limited   ", "reliance industries"),
        ("Amazon Web Services", "amazon web"),
        ("Stripe", "stripe"),
    ],
)
def test_normalize_company_name(raw_name, expected):
    assert normalize_company_name(raw_name) == expected


@pytest.mark.parametrize(
    "raw_name,expected_display,expected_norm",
    [
        ("Dr. Priya Sharma, Ph.D.", "Priya Sharma", "priya sharma"),
        ("Mr. Rajesh Kumar", "Rajesh Kumar", "rajesh kumar"),
        ("ms. ananya roy, MBA", "Ananya Roy", "ananya roy"),
        ("Prof. Amit Verma, M.Tech", "Amit Verma", "amit verma"),
        ("  Sohan   Lal  ", "Sohan Lal", "sohan lal"),
        ("Er. Vikram Singh", "Vikram Singh", "vikram singh"),
    ],
)
def test_normalize_person_name(raw_name, expected_display, expected_norm):
    display, norm = normalize_person_name(raw_name)
    assert display == expected_display
    assert norm == expected_norm


@pytest.mark.parametrize(
    "raw_title,expected_norm,expected_family,expected_seniority",
    [
        (
            "Senior HR Manager - Talent Acquisition",
            "senior hr manager - talent acquisition",
            "Human Resources",
            "Manager",
        ),
        (
            "Chief Technology Officer & VP",
            "chief technology officer & vp",
            "Engineering",
            "C-Level",
        ),
        (
            "Head of People Operations",
            "head of people operations",
            "Human Resources",
            "Director",
        ),
        (
            "Junior Software Engineer",
            "junior software engineer",
            "Engineering",
            "Entry",
        ),
        (
            "Director of Sales & Business Development",
            "director of sales & business development",
            "Sales",
            "Director",
        ),
        (
            "Growth Marketing Lead",
            "growth marketing lead",
            "Marketing",
            "Manager",
        ),
        (
            "Chief Financial Officer",
            "chief financial officer",
            "Finance",
            "C-Level",
        ),
        (
            "Principal Product Manager",
            "principal product manager",
            "Product",
            "Senior",
        ),
        (
            "Co-Founder & CEO",
            "co-founder & ceo",
            "Executive",
            "C-Level",
        ),
    ],
)
def test_classify_title(raw_title, expected_norm, expected_family, expected_seniority):
    norm, family, seniority = classify_title(raw_title)
    assert norm == expected_norm
    assert family == expected_family
    assert seniority == expected_seniority
