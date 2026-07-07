"""
tools.py — Custom CrewAI tools for the Amar Passport AI Agent.

Each tool is a self-contained callable that agents can invoke.
Tools include fee lookup, policy lookup, document checklist generation,
web scraping, and report formatting.
"""

from __future__ import annotations

import json
import logging
from typing import Optional, Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from config import PASSPORT_DB_PATH, POLICY_DB_PATH
from utils.fee_calculator import FeeCalculator
from utils.scraper import scrape_fees, scrape_policy_summary

logger = logging.getLogger("amar_passport.tools")

# Singleton fee calculator
_fee_calc = FeeCalculator()


# ── Input Schemas ──────────────────────────────────────────────────────────────

class FeeInput(BaseModel):
    pages: int = Field(..., description="Passport pages: 48 or 64")
    validity_years: int = Field(..., description="Validity in years: 5 or 10")
    delivery_type: str = Field(..., description="Delivery type: Regular, Express, or Super Express")


class PolicyInput(BaseModel):
    age: int = Field(..., description="Applicant's age in years")
    has_nid: bool = Field(..., description="Whether applicant has NID")


class DocChecklistInput(BaseModel):
    age: int = Field(..., description="Applicant's age")
    profession: str = Field(default="Other", description="Applicant's profession")
    is_government_employee: bool = Field(default=False, description="Government employee?")
    has_name_change: bool = Field(default=False, description="Name change required?")


class ScrapeFeeInput(BaseModel):
    refresh: bool = Field(default=True, description="Force fresh scrape attempt")


# ── Tools ──────────────────────────────────────────────────────────────────────

class FeeCalculatorTool(BaseTool):
    """Calculate the exact passport fee from the 2026 fee schedule."""

    name: str = "fee_calculator"
    description: str = (
        "Calculate the exact Bangladesh passport fee in BDT. "
        "Requires: pages (48 or 64), validity_years (5 or 10), "
        "and delivery_type (Regular / Express / Super Express)."
    )
    args_schema: Type[BaseModel] = FeeInput

    def _run(self, pages: int, validity_years: int, delivery_type: str) -> str:
        logger.info("FeeCalculatorTool called: pages=%d, validity=%d, delivery=%s", pages, validity_years, delivery_type)
        fee = _fee_calc.calculate(pages, validity_years, delivery_type)
        if fee is None:
            return (
                f"ERROR: Fee not found for {pages} pages, {validity_years}-year validity, "
                f"{delivery_type} delivery. Please check the parameters."
            )
        return (
            f"Passport Fee: BDT {fee:,}\n"
            f"  • Pages: {pages}\n"
            f"  • Validity: {validity_years} years\n"
            f"  • Delivery: {delivery_type}\n"
            f"  • Source: Official 2026 Fee Schedule (Local DB)"
        )


class PolicyLookupTool(BaseTool):
    """Look up passport eligibility policy for an applicant's age and NID status."""

    name: str = "policy_lookup"
    description: str = (
        "Look up Bangladesh passport eligibility rules based on applicant's age and NID status. "
        "Returns allowed validity, required ID, and relevant policy notes."
    )
    args_schema: Type[BaseModel] = PolicyInput

    def _run(self, age: int, has_nid: bool) -> str:
        logger.info("PolicyLookupTool called: age=%d, has_nid=%s", age, has_nid)
        try:
            with open(POLICY_DB_PATH, encoding="utf-8") as fh:
                policy = json.load(fh)

            rules = policy.get("eligibility_rules", [])
            matched_rule: Optional[dict] = None

            for rule in rules:
                condition = rule.get("condition", "")
                if "age < 18" in condition and age < 18:
                    matched_rule = rule
                    break
                elif "18 <= age <= 65" in condition and 18 <= age <= 65:
                    matched_rule = rule
                    break
                elif "age > 65" in condition and age > 65:
                    matched_rule = rule
                    break

            if not matched_rule:
                return f"ERROR: No policy rule found for age {age}."

            # Adult without NID
            if age >= 18 and not has_nid:
                special = policy.get("special_conditions", [])
                for cond in special:
                    if cond.get("condition_id") == "NO_NID_ADULT":
                        return (
                            f"REJECTION: {cond.get('notes')}\n"
                            f"Rule: {cond.get('condition_id')}"
                        )

            validities = matched_rule.get("allowed_validity", [])
            required_id = matched_rule.get("required_id", "Unknown")
            notes = matched_rule.get("notes", "")
            additional = matched_rule.get("additional_docs", [])

            result = (
                f"Eligibility Rule: {matched_rule.get('rule_id')}\n"
                f"Allowed Validity: {', '.join(str(v) + '-year' for v in validities)}\n"
                f"Required ID: {required_id}\n"
                f"Additional Docs: {', '.join(additional) if additional else 'None'}\n"
                f"Notes: {notes}"
            )
            return result

        except Exception as exc:
            logger.error("PolicyLookupTool error: %s", exc)
            return f"ERROR: Could not load policy database. Details: {exc}"


class DocumentChecklistTool(BaseTool):
    """Generate a personalised document checklist for the applicant."""

    name: str = "document_checklist"
    description: str = (
        "Generate a personalised list of required documents for a Bangladesh passport application "
        "based on applicant's age, profession, government employee status, and name change requirement."
    )
    args_schema: Type[BaseModel] = DocChecklistInput

    def _run(
        self,
        age: int,
        profession: str = "Other",
        is_government_employee: bool = False,
        has_name_change: bool = False,
    ) -> str:
        logger.info(
            "DocumentChecklistTool called: age=%d, profession=%s, govt=%s, name_change=%s",
            age, profession, is_government_employee, has_name_change,
        )
        try:
            with open(PASSPORT_DB_PATH, encoding="utf-8") as fh:
                db = json.load(fh)

            req_docs = db.get("required_docs", {})
            checklist: list[str] = []

            # Universal docs
            checklist.extend(req_docs.get("all_applicants", []))

            # Age-based ID
            if age < 18:
                checklist.extend(req_docs.get("minor", []))
            elif age > 65:
                checklist.extend(req_docs.get("senior", []))
            else:
                checklist.extend(req_docs.get("adult", []))

            # Government employee
            if is_government_employee:
                checklist.extend(req_docs.get("government_employee", []))

            # Name change
            if has_name_change:
                checklist.extend(req_docs.get("name_change", []))

            # Profession-specific
            prof_docs = req_docs.get("profession_docs", {})
            matched_prof = prof_docs.get(profession, prof_docs.get("Other", []))
            checklist.extend(matched_prof)

            # Deduplicate while preserving order
            seen: set[str] = set()
            unique_docs: list[str] = []
            for doc in checklist:
                if doc not in seen:
                    seen.add(doc)
                    unique_docs.append(doc)

            formatted = "\n".join(f"  {i}. {doc}" for i, doc in enumerate(unique_docs, 1))
            return f"Required Documents ({len(unique_docs)} items):\n{formatted}"

        except Exception as exc:
            logger.error("DocumentChecklistTool error: %s", exc)
            return f"ERROR: Could not generate document checklist. Details: {exc}"


class ScrapeFeesTool(BaseTool):
    """Attempt to scrape live fees from the official Bangladesh e-Passport website."""

    name: str = "scrape_fees"
    description: str = (
        "Attempt to scrape the latest passport fees from the official Bangladesh e-Passport "
        "website. Falls back to local database automatically on failure."
    )
    args_schema: Type[BaseModel] = ScrapeFeeInput

    def _run(self, refresh: bool = True) -> str:
        logger.info("ScrapeFeesTool called (refresh=%s).", refresh)
        data = scrape_fees()
        fees = data.get("fees_2026", {})
        if not fees:
            return "ERROR: Could not retrieve fee data from any source."

        lines = ["Fee Data Source: Official 2026 Schedule (validated local copy)", ""]
        for pages, validities in fees.items():
            lines.append(f"📋 {pages} Pages:")
            for validity, deliveries in validities.items():
                lines.append(f"  {validity} Years:")
                for dtype, amount in deliveries.items():
                    lines.append(f"    • {dtype}: BDT {amount:,}")
        return "\n".join(lines)


class PolicySummaryInput(BaseModel):
    query: str = Field(default="policy", description="Dummy query argument to satisfy schema validation.")

class PolicySummaryTool(BaseTool):
    """Return a summary of official Bangladesh passport policy."""

    name: str = "policy_summary"
    description: str = (
        "Return an official summary of Bangladesh e-Passport policy, "
        "scraped from the government website or from the local policy database."
    )
    args_schema: Type[BaseModel] = PolicySummaryInput

    def _run(self, query: str = "policy") -> str:
        logger.info("PolicySummaryTool called.")
        return scrape_policy_summary()


# ── Tool registry ──────────────────────────────────────────────────────────────
ALL_TOOLS: list = [
    FeeCalculatorTool(),
    PolicyLookupTool(),
    DocumentChecklistTool(),
    ScrapeFeesTool(),
    PolicySummaryTool(),
]
