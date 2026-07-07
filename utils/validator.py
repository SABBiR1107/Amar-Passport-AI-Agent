"""
utils/validator.py — Input validation for applicant profiles.

Validates every field of the applicant profile before crew execution,
returning structured error messages that are user-friendly.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

from config import (
    VALID_PAGE_COUNTS,
    VALID_VALIDITIES,
    VALID_DELIVERY_TYPES,
    MINOR_AGE_THRESHOLD,
    SENIOR_AGE_THRESHOLD,
)

logger = logging.getLogger("amar_passport.validator")


@dataclass
class ValidationResult:
    """Holds validation outcome with individual field errors."""

    is_valid: bool = True
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    corrected_validity: Optional[int] = None

    def add_error(self, message: str) -> None:
        self.errors.append(message)
        self.is_valid = False

    def add_warning(self, message: str) -> None:
        self.warnings.append(message)

    def summary(self) -> str:
        lines: list[str] = []
        if self.errors:
            lines.append("❌ Validation Errors:")
            for e in self.errors:
                lines.append(f"  • {e}")
        if self.warnings:
            lines.append("⚠️  Warnings:")
            for w in self.warnings:
                lines.append(f"  • {w}")
        if not lines:
            lines.append("✅ All inputs are valid.")
        return "\n".join(lines)


def validate_applicant(profile: dict) -> ValidationResult:
    """
    Validate an applicant's profile dict against business rules.

    Args:
        profile: Dictionary with keys matching ApplicantProfile fields.

    Returns:
        ValidationResult with is_valid flag, errors, warnings, and
        an optional corrected_validity when auto-correction is possible.
    """
    result = ValidationResult()
    logger.info("Starting validation for profile: %s", profile)

    # ── Age ────────────────────────────────────────────────────────────────────
    age = profile.get("age")
    if age is None:
        result.add_error("Age is required.")
    else:
        try:
            age = int(age)
            if age <= 0 or age > 120:
                result.add_error(f"Age '{age}' is invalid. Must be between 1 and 120.")
        except (ValueError, TypeError):
            result.add_error(f"Age must be a whole number. Got: '{age}'.")
            age = None

    # ── Profession ────────────────────────────────────────────────────────────
    profession = profile.get("profession", "").strip()
    if not profession:
        result.add_error("Profession is required.")

    # ── City ──────────────────────────────────────────────────────────────────
    city = profile.get("city", "").strip()
    if not city:
        result.add_error("City is required.")

    # ── Page Count ────────────────────────────────────────────────────────────
    pages = profile.get("page_count")
    if pages is None:
        result.add_error("Passport page count is required (48 or 64).")
    else:
        try:
            pages = int(pages)
            if pages not in VALID_PAGE_COUNTS:
                result.add_error(
                    f"Invalid page count '{pages}'. Choose either 48 or 64 pages."
                )
        except (ValueError, TypeError):
            result.add_error(f"Page count must be a number (48 or 64). Got: '{pages}'.")

    # ── Delivery Type ─────────────────────────────────────────────────────────
    delivery = profile.get("delivery_type", "").strip()
    if not delivery:
        result.add_error("Delivery type is required.")
    elif delivery not in VALID_DELIVERY_TYPES:
        result.add_error(
            f"Invalid delivery type '{delivery}'. "
            f"Choose one of: {', '.join(VALID_DELIVERY_TYPES)}."
        )

    # ── Requested Validity ────────────────────────────────────────────────────
    validity = profile.get("validity_years")
    if validity is None:
        result.add_error("Passport validity is required (5 or 10 years).")
    else:
        try:
            validity = int(validity)
            if validity not in VALID_VALIDITIES:
                result.add_error(
                    f"Invalid validity '{validity}'. Choose either 5 or 10 years."
                )
            elif age is not None:
                # Auto-correct or reject invalid validity for age group
                if age < MINOR_AGE_THRESHOLD and validity != 5:
                    result.add_warning(
                        f"Applicants under {MINOR_AGE_THRESHOLD} can only get a "
                        f"5-year passport. Correcting from {validity} to 5 years."
                    )
                    result.corrected_validity = 5
                elif age > SENIOR_AGE_THRESHOLD and validity != 5:
                    result.add_warning(
                        f"Applicants above {SENIOR_AGE_THRESHOLD} can only get a "
                        f"5-year passport. Correcting from {validity} to 5 years."
                    )
                    result.corrected_validity = 5
        except (ValueError, TypeError):
            result.add_error(
                f"Validity must be a number (5 or 10). Got: '{validity}'."
            )

    # ── NID ───────────────────────────────────────────────────────────────────
    has_nid = profile.get("has_nid")
    if has_nid is None:
        result.add_error("Please indicate whether you have a National ID (NID).")
    elif age is not None and age >= MINOR_AGE_THRESHOLD and not has_nid:
        result.add_error(
            "Adults (18+) must have a National ID Card (NID) to apply for a passport. "
            "Please obtain your NID before proceeding."
        )

    # ── Name Change ───────────────────────────────────────────────────────────
    name_change = profile.get("name_change")
    if name_change is None:
        result.add_error("Please indicate whether you require a name change.")

    # ── Government Employee ───────────────────────────────────────────────────
    is_govt = profile.get("is_government_employee")
    if is_govt is None:
        result.add_error("Please indicate whether you are a government employee.")

    logger.info("Validation complete. Valid: %s, Errors: %d", result.is_valid, len(result.errors))
    return result
