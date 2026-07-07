"""
tests/test_passport.py — Pytest test suite for the Amar Passport AI Agent.

Tests cover:
  - Eligibility validation
  - Fee calculation
  - Document checklist generation
  - Translator module
  - Scraper fallback behaviour
"""

from __future__ import annotations

import json
import pytest
from pathlib import Path

# Adjust path so imports work from the tests/ directory
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.validator import validate_applicant, ValidationResult
from utils.fee_calculator import FeeCalculator
from utils.translator import translate, to_bangla_digits, generate_bangla_report


# ═══════════════════════════════════════════════════════════════════════════════
# FIXTURES
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def fee_calc() -> FeeCalculator:
    return FeeCalculator()


@pytest.fixture
def valid_adult_profile() -> dict:
    return {
        "age": 28,
        "profession": "Engineer",
        "city": "Dhaka",
        "page_count": 48,
        "delivery_type": "Regular",
        "validity_years": 10,
        "has_nid": True,
        "name_change": False,
        "is_government_employee": False,
    }


@pytest.fixture
def valid_minor_profile() -> dict:
    return {
        "age": 15,
        "profession": "Student",
        "city": "Chittagong",
        "page_count": 48,
        "delivery_type": "Regular",
        "validity_years": 5,
        "has_nid": False,
        "name_change": False,
        "is_government_employee": False,
    }


@pytest.fixture
def valid_senior_profile() -> dict:
    return {
        "age": 70,
        "profession": "Retired",
        "city": "Sylhet",
        "page_count": 48,
        "delivery_type": "Regular",
        "validity_years": 5,
        "has_nid": True,
        "name_change": False,
        "is_government_employee": False,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# VALIDATION TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestValidation:
    """Tests for the applicant profile validator."""

    def test_valid_adult_profile(self, valid_adult_profile: dict) -> None:
        result = validate_applicant(valid_adult_profile)
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_valid_minor_profile(self, valid_minor_profile: dict) -> None:
        result = validate_applicant(valid_minor_profile)
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_valid_senior_profile(self, valid_senior_profile: dict) -> None:
        result = validate_applicant(valid_senior_profile)
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_missing_age(self) -> None:
        profile = {
            "profession": "Doctor",
            "city": "Dhaka",
            "page_count": 48,
            "delivery_type": "Regular",
            "validity_years": 5,
            "has_nid": True,
            "name_change": False,
            "is_government_employee": False,
        }
        result = validate_applicant(profile)
        assert result.is_valid is False
        assert any("Age" in e for e in result.errors)

    def test_invalid_age_string(self) -> None:
        profile = {
            "age": "abc",
            "profession": "Doctor",
            "city": "Dhaka",
            "page_count": 48,
            "delivery_type": "Regular",
            "validity_years": 5,
            "has_nid": True,
            "name_change": False,
            "is_government_employee": False,
        }
        result = validate_applicant(profile)
        assert result.is_valid is False

    def test_invalid_page_count(self, valid_adult_profile: dict) -> None:
        profile = {**valid_adult_profile, "page_count": 32}
        result = validate_applicant(profile)
        assert result.is_valid is False
        assert any("page" in e.lower() for e in result.errors)

    def test_invalid_delivery_type(self, valid_adult_profile: dict) -> None:
        profile = {**valid_adult_profile, "delivery_type": "Ultra Fast"}
        result = validate_applicant(profile)
        assert result.is_valid is False
        assert any("delivery" in e.lower() for e in result.errors)

    def test_adult_without_nid_rejected(self, valid_adult_profile: dict) -> None:
        profile = {**valid_adult_profile, "has_nid": False}
        result = validate_applicant(profile)
        assert result.is_valid is False
        assert any("NID" in e for e in result.errors)

    def test_minor_requesting_10_year_gets_corrected(self) -> None:
        profile = {
            "age": 15,
            "profession": "Student",
            "city": "Dhaka",
            "page_count": 48,
            "delivery_type": "Regular",
            "validity_years": 10,  # Invalid for minor
            "has_nid": False,
            "name_change": False,
            "is_government_employee": False,
        }
        result = validate_applicant(profile)
        # Should be valid with a warning and corrected validity
        assert result.is_valid is True
        assert result.corrected_validity == 5
        assert len(result.warnings) > 0

    def test_senior_requesting_10_year_gets_corrected(self) -> None:
        profile = {
            "age": 70,
            "profession": "Retired",
            "city": "Dhaka",
            "page_count": 48,
            "delivery_type": "Regular",
            "validity_years": 10,  # Invalid for senior
            "has_nid": True,
            "name_change": False,
            "is_government_employee": False,
        }
        result = validate_applicant(profile)
        assert result.is_valid is True
        assert result.corrected_validity == 5

    def test_invalid_validity(self, valid_adult_profile: dict) -> None:
        profile = {**valid_adult_profile, "validity_years": 7}
        result = validate_applicant(profile)
        assert result.is_valid is False

    def test_empty_city(self, valid_adult_profile: dict) -> None:
        profile = {**valid_adult_profile, "city": ""}
        result = validate_applicant(profile)
        assert result.is_valid is False

    def test_empty_profession(self, valid_adult_profile: dict) -> None:
        profile = {**valid_adult_profile, "profession": ""}
        result = validate_applicant(profile)
        assert result.is_valid is False

    def test_missing_all_fields(self) -> None:
        result = validate_applicant({})
        assert result.is_valid is False
        assert len(result.errors) >= 5


# ═══════════════════════════════════════════════════════════════════════════════
# FEE CALCULATION TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestFeeCalculation:
    """Tests for the FeeCalculator class."""

    def test_48_5_regular(self, fee_calc: FeeCalculator) -> None:
        fee = fee_calc.calculate(48, 5, "Regular")
        assert fee == 4025

    def test_48_5_express(self, fee_calc: FeeCalculator) -> None:
        fee = fee_calc.calculate(48, 5, "Express")
        assert fee == 6325

    def test_48_5_super_express(self, fee_calc: FeeCalculator) -> None:
        fee = fee_calc.calculate(48, 5, "Super Express")
        assert fee == 8625

    def test_48_10_regular(self, fee_calc: FeeCalculator) -> None:
        fee = fee_calc.calculate(48, 10, "Regular")
        assert fee == 5750

    def test_48_10_express(self, fee_calc: FeeCalculator) -> None:
        fee = fee_calc.calculate(48, 10, "Express")
        assert fee == 8050

    def test_48_10_super_express(self, fee_calc: FeeCalculator) -> None:
        fee = fee_calc.calculate(48, 10, "Super Express")
        assert fee == 10350

    def test_64_5_regular(self, fee_calc: FeeCalculator) -> None:
        fee = fee_calc.calculate(64, 5, "Regular")
        assert fee == 6325

    def test_64_5_express(self, fee_calc: FeeCalculator) -> None:
        fee = fee_calc.calculate(64, 5, "Express")
        assert fee == 8625

    def test_64_5_super_express(self, fee_calc: FeeCalculator) -> None:
        fee = fee_calc.calculate(64, 5, "Super Express")
        assert fee == 12075

    def test_64_10_regular(self, fee_calc: FeeCalculator) -> None:
        fee = fee_calc.calculate(64, 10, "Regular")
        assert fee == 8050

    def test_64_10_express(self, fee_calc: FeeCalculator) -> None:
        fee = fee_calc.calculate(64, 10, "Express")
        assert fee == 10350

    def test_64_10_super_express(self, fee_calc: FeeCalculator) -> None:
        fee = fee_calc.calculate(64, 10, "Super Express")
        assert fee == 13800

    def test_invalid_pages_returns_none(self, fee_calc: FeeCalculator) -> None:
        fee = fee_calc.calculate(32, 5, "Regular")
        assert fee is None

    def test_invalid_delivery_returns_none(self, fee_calc: FeeCalculator) -> None:
        fee = fee_calc.calculate(48, 5, "Ultra Fast")
        assert fee is None

    def test_format_fee(self, fee_calc: FeeCalculator) -> None:
        assert fee_calc.format_fee(4025) == "BDT 4,025"
        assert fee_calc.format_fee(13800) == "BDT 13,800"
        assert fee_calc.format_fee(None) == "N/A"

    def test_all_fees_for_48_pages(self, fee_calc: FeeCalculator) -> None:
        fees = fee_calc.get_all_fees_for_pages(48)
        assert "5" in fees
        assert "10" in fees
        assert fees["5"]["Regular"] == 4025

    def test_express_more_than_regular(self, fee_calc: FeeCalculator) -> None:
        for pages in [48, 64]:
            for validity in [5, 10]:
                regular = fee_calc.calculate(pages, validity, "Regular")
                express = fee_calc.calculate(pages, validity, "Express")
                super_express = fee_calc.calculate(pages, validity, "Super Express")
                assert regular < express < super_express, (
                    f"Fee ordering violated for pages={pages}, validity={validity}"
                )


# ═══════════════════════════════════════════════════════════════════════════════
# TRANSLATOR TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestTranslator:
    """Tests for the Bangla translator module."""

    def test_translate_known_phrase(self) -> None:
        result = translate("Age")
        assert result == "বয়স"

    def test_translate_unknown_returns_original(self) -> None:
        result = translate("Some Unknown Phrase XYZ")
        assert result == "Some Unknown Phrase XYZ"

    def test_bangla_digits(self) -> None:
        assert to_bangla_digits("12345") == "১২৩৪৫"
        assert to_bangla_digits("0") == "০"
        assert to_bangla_digits("9") == "৯"

    def test_bangla_digits_mixed(self) -> None:
        result = to_bangla_digits("BDT 4025")
        assert "৪০২৫" in result

    def test_translate_delivery_types(self) -> None:
        assert translate("Regular") == "সাধারণ"
        assert translate("Express") == "এক্সপ্রেস"
        assert translate("Super Express") == "সুপার এক্সপ্রেস"

    def test_translate_yes_no(self) -> None:
        assert translate("Yes") == "হ্যাঁ"
        assert translate("No") == "না"

    def test_generate_bangla_report_contains_sections(self) -> None:
        report_data = {
            "applicant": {
                "age": 28,
                "profession": "Engineer",
                "city": "Dhaka",
                "page_count": 48,
                "delivery_type": "Regular",
                "validity_years": 10,
                "has_nid": True,
                "name_change": False,
                "is_government_employee": False,
            },
            "eligibility": {
                "status": "ELIGIBLE",
                "approved_validity": 10,
                "required_id": "NID",
                "notes": "Test note",
            },
            "fee": {"total": 5750, "pages": 48, "validity": 10, "delivery": "Regular"},
            "documents": ["National ID Card (NID) – Original & Photocopy"],
            "warnings": [],
            "recommendation": "Apply now.",
        }
        report = generate_bangla_report(report_data)
        assert "পাসপোর্ট প্রস্তুতি রিপোর্ট" in report
        assert "আবেদনকারীর তথ্য" in report
        assert "যোগ্যতা মূল্যায়ন" in report
        assert "ফি বিবরণ" in report
        assert "প্রয়োজনীয় কাগজপত্র" in report


# ═══════════════════════════════════════════════════════════════════════════════
# SCRAPER TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestScraper:
    """Tests for the scraper module fallback behaviour."""

    def test_scrape_fees_returns_dict(self) -> None:
        from utils.scraper import scrape_fees
        result = scrape_fees()
        assert isinstance(result, dict)
        assert "fees_2026" in result

    def test_scrape_fees_has_valid_structure(self) -> None:
        from utils.scraper import scrape_fees
        result = scrape_fees()
        fees = result["fees_2026"]
        assert "48" in fees
        assert "64" in fees
        assert "5" in fees["48"]
        assert "10" in fees["48"]
        assert "Regular" in fees["48"]["5"]

    def test_scrape_fees_values_are_positive_integers(self) -> None:
        from utils.scraper import scrape_fees
        result = scrape_fees()
        fees = result["fees_2026"]
        for pages, validities in fees.items():
            for validity, deliveries in validities.items():
                for dtype, amount in deliveries.items():
                    assert isinstance(amount, int), f"Fee for {pages}/{validity}/{dtype} is not int"
                    assert amount > 0, f"Fee for {pages}/{validity}/{dtype} is not positive"


# ═══════════════════════════════════════════════════════════════════════════════
# INTEGRATION — VALIDATION + FEE
# ═══════════════════════════════════════════════════════════════════════════════

class TestIntegration:
    """Integration tests combining validation and fee calculation."""

    def test_valid_profile_and_correct_fee(self, valid_adult_profile: dict, fee_calc: FeeCalculator) -> None:
        validation = validate_applicant(valid_adult_profile)
        assert validation.is_valid

        fee = fee_calc.calculate(
            valid_adult_profile["page_count"],
            valid_adult_profile["validity_years"],
            valid_adult_profile["delivery_type"],
        )
        assert fee == 5750  # 48 pages, 10 years, Regular

    def test_minor_profile_corrected_validity_fee(self) -> None:
        profile = {
            "age": 12,
            "profession": "Student",
            "city": "Dhaka",
            "page_count": 64,
            "delivery_type": "Express",
            "validity_years": 10,  # Will be corrected to 5
            "has_nid": False,
            "name_change": False,
            "is_government_employee": False,
        }
        validation = validate_applicant(profile)
        assert validation.is_valid
        assert validation.corrected_validity == 5

        # Fee with corrected validity
        fc = FeeCalculator()
        fee = fc.calculate(64, 5, "Express")
        assert fee == 8625

    def test_govt_employee_profile_valid(self) -> None:
        profile = {
            "age": 35,
            "profession": "Teacher",
            "city": "Rajshahi",
            "page_count": 48,
            "delivery_type": "Regular",
            "validity_years": 10,
            "has_nid": True,
            "name_change": False,
            "is_government_employee": True,
        }
        validation = validate_applicant(profile)
        assert validation.is_valid

    def test_name_change_profile_valid(self) -> None:
        profile = {
            "age": 30,
            "profession": "Other",
            "city": "Dhaka",
            "page_count": 48,
            "delivery_type": "Express",
            "validity_years": 5,
            "has_nid": True,
            "name_change": True,
            "is_government_employee": False,
        }
        validation = validate_applicant(profile)
        assert validation.is_valid
