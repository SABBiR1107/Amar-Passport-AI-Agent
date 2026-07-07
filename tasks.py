"""
tasks.py — CrewAI task definitions for the Amar Passport AI Agent.

Defines three sequential tasks that together produce the complete
Passport Readiness Report.
"""

from __future__ import annotations

import logging
from crewai import Task

from agents import create_policy_guardian, create_fee_auditor, create_document_architect

logger = logging.getLogger("amar_passport.tasks")


def _profile_to_context(profile: dict) -> str:
    """
    Serialise an applicant profile dict to a human-readable context string.

    Args:
        profile: Applicant profile dictionary.

    Returns:
        Multi-line string describing the applicant's details.
    """
    has_nid = "Yes" if profile.get("has_nid") else "No"
    name_change = "Yes" if profile.get("name_change") else "No"
    is_govt = "Yes" if profile.get("is_government_employee") else "No"

    return (
        f"Applicant Profile:\n"
        f"  • Age: {profile.get('age')} years\n"
        f"  • Profession: {profile.get('profession')}\n"
        f"  • City: {profile.get('city')}\n"
        f"  • Requested Page Count: {profile.get('page_count')} pages\n"
        f"  • Delivery Type: {profile.get('delivery_type')}\n"
        f"  • Requested Passport Validity: {profile.get('validity_years')} years\n"
        f"  • Has NID: {has_nid}\n"
        f"  • Name Change Required: {name_change}\n"
        f"  • Government Employee: {is_govt}\n"
    )


def create_eligibility_task(profile: dict) -> Task:
    """
    Task 1 — Policy Guardian validates eligibility.

    Args:
        profile: Applicant's profile dictionary.

    Returns:
        Configured CrewAI Task.
    """
    profile_ctx = _profile_to_context(profile)
    logger.info("Creating eligibility task.")

    return Task(
        description=(
            f"Analyse the following applicant profile and produce a comprehensive "
            f"eligibility assessment for a Bangladesh e-Passport application.\n\n"
            f"{profile_ctx}\n"
            f"Your assessment must include:\n"
            f"1. ELIGIBILITY STATUS: ELIGIBLE / NOT ELIGIBLE / ELIGIBLE (with correction)\n"
            f"2. APPROVED VALIDITY: The legally allowed passport validity (5 or 10 years)\n"
            f"3. REQUIRED IDENTIFICATION: NID or Birth Registration Certificate\n"
            f"4. POLICY VIOLATIONS: Any rules being broken (e.g., minor requesting 10-year passport)\n"
            f"5. SPECIAL CONDITIONS: Government employee GO/NOC, name change documents, etc.\n"
            f"6. WARNINGS: Any issues the applicant must address\n"
            f"7. NOTES: Explanations and guidance\n\n"
            f"Use the policy_lookup tool with age={profile.get('age')} and "
            f"has_nid={'true' if profile.get('has_nid') else 'false'} to retrieve the applicable policy rules.\n"
            f"Be strict but fair. Cite the exact policy rule for each decision."
        ),
        expected_output=(
            "A structured eligibility report containing:\n"
            "- Eligibility Status (ELIGIBLE / NOT ELIGIBLE / ELIGIBLE with correction)\n"
            "- Approved Passport Validity (years)\n"
            "- Required ID Document\n"
            "- List of policy violations (if any)\n"
            "- Special conditions (government employee, name change, etc.)\n"
            "- Warnings and guidance notes\n"
            "- Final eligibility recommendation"
        ),
        agent=create_policy_guardian(),
    )


def create_fee_task(profile: dict) -> Task:
    """
    Task 2 — Fee Auditor calculates the exact passport fee.

    Args:
        profile: Applicant's profile dictionary.

    Returns:
        Configured CrewAI Task.
    """
    # Determine the correct validity (may have been corrected by eligibility task)
    age = profile.get("age", 0)
    requested_validity = profile.get("validity_years", 5)

    # Apply auto-correction rules
    if age < 18 or age > 65:
        approved_validity = 5
    else:
        approved_validity = requested_validity

    logger.info("Creating fee calculation task. Approved validity: %d years.", approved_validity)

    return Task(
        description=(
            f"Calculate the exact Bangladesh e-Passport fee for the following application:\n\n"
            f"  • Page Count: {profile.get('page_count')} pages\n"
            f"  • Approved Passport Validity: {approved_validity} years\n"
            f"  • Delivery Type: {profile.get('delivery_type')}\n\n"
            f"Steps:\n"
            f"1. First attempt to retrieve live fee data using the scrape_fees tool.\n"
            f"2. If scraping fails or returns no data, use the fee_calculator tool directly.\n"
            f"3. Use the fee_calculator tool with:\n"
            f"   - pages={profile.get('page_count')}\n"
            f"   - validity_years={approved_validity}\n"
            f"   - delivery_type='{profile.get('delivery_type')}'\n"
            f"4. Present a clear itemised fee breakdown.\n"
            f"5. State the data source (live scrape or local database).\n\n"
            f"Note: VAT is NOT applicable on Bangladesh passport fees as of 2026."
        ),
        expected_output=(
            "A precise fee calculation report containing:\n"
            "- Total fee amount in BDT (with comma formatting)\n"
            "- Page count used\n"
            "- Validity period used\n"
            "- Delivery type used\n"
            "- Data source (live or local)\n"
            "- Any relevant fee notes or caveats"
        ),
        agent=create_fee_auditor(),
    )


def create_document_task(profile: dict) -> Task:
    """
    Task 3 — Document Architect generates the full checklist and final report.

    Args:
        profile: Applicant's profile dictionary.

    Returns:
        Configured CrewAI Task.
    """
    age = profile.get("age", 0)
    approved_validity = 5 if (age < 18 or age > 65) else profile.get("validity_years", 5)
    logger.info("Creating document checklist and final report task.")

    return Task(
        description=(
            f"Using the eligibility assessment and fee calculation from the previous tasks, "
            f"generate a complete, personalised Passport Readiness Report for:\n\n"
            f"  • Age: {profile.get('age')} years\n"
            f"  • Profession: {profile.get('profession')}\n"
            f"  • City: {profile.get('city')}\n"
            f"  • Pages: {profile.get('page_count')}\n"
            f"  • Delivery: {profile.get('delivery_type')}\n"
            f"  • Approved Validity: {approved_validity} years\n"
            f"  • Government Employee: {'Yes' if profile.get('is_government_employee') else 'No'}\n"
            f"  • Name Change Required: {'Yes' if profile.get('name_change') else 'No'}\n\n"
            f"Steps:\n"
            f"1. Use the document_checklist tool with:\n"
            f"   - age={profile.get('age')}\n"
            f"   - profession='{profile.get('profession')}'\n"
            f"   - is_government_employee={'true' if profile.get('is_government_employee') else 'false'}\n"
            f"   - has_name_change={'true' if profile.get('name_change') else 'false'}\n"
            f"2. Compile ALL information into the final English report.\n"
            f"3. After the English report, generate the same content in professional Bangla.\n\n"
            f"The final report MUST contain TWO complete sections:\n"
            f"## SECTION 1: ENGLISH REPORT\n"
            f"  - Applicant Info table (Markdown)\n"
            f"  - Eligibility Assessment (from Task 1)\n"
            f"  - Fee Breakdown (from Task 2)\n"
            f"  - Required Documents (numbered list)\n"
            f"  - Warnings & Notes\n"
            f"  - Final Recommendation\n\n"
            f"## SECTION 2: BANGLA REPORT (বাংলা রিপোর্ট)\n"
            f"  - Same structure as English but in professional, natural Bangla\n"
            f"  - Use Bangla numerals where appropriate\n"
            f"  - Keep document names transliterated where no Bangla equivalent exists\n"
        ),
        expected_output=(
            "A complete bilingual Passport Readiness Report with:\n"
            "SECTION 1 (English):\n"
            "- Markdown-formatted applicant info table\n"
            "- Eligibility status with reasoning\n"
            "- Approved validity period\n"
            "- Exact fee in BDT\n"
            "- Numbered document checklist\n"
            "- Warnings and notes\n"
            "- Clear recommendation (apply / resolve issues first)\n\n"
            "SECTION 2 (Bangla):\n"
            "- The same report fully translated into professional Bangla\n"
            "- Natural Bangla phrasing (not word-for-word translation)\n"
            "- Bangla numerals used appropriately"
        ),
        agent=create_document_architect(),
    )
