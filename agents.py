"""
agents.py — CrewAI agent definitions for the Amar Passport AI Agent.

Defines three specialised agents:
  1. Policy Guardian  — Eligibility & validation expert
  2. Fee Auditor      — Financial calculation specialist
  3. Document Architect — Document checklist generator
"""

from __future__ import annotations

import logging
from crewai import Agent, LLM

from config import GROQ_API_KEY, LLM_MODEL, OPENAI_TEMPERATURE, AGENT_VERBOSE, MAX_ITERATIONS
from tools import FeeCalculatorTool, PolicyLookupTool, DocumentChecklistTool, ScrapeFeesTool, PolicySummaryTool
from crewai import LLM

logger = logging.getLogger("amar_passport.agents")


def _build_llm():
    """Construct and return the shared LLM instance for all agents."""
    return LLM(
        model=f"groq/{LLM_MODEL}",
        api_key=GROQ_API_KEY,
        temperature=OPENAI_TEMPERATURE,
    )


def create_policy_guardian() -> Agent:
    """
    Create the Policy Guardian agent.

    Responsibilities:
        - Determine eligibility based on age, NID status, and applicant type.
        - Enforce the correct passport validity (5 vs 10 years).
        - Detect inconsistencies (e.g., minor requesting 10-year passport).
        - Validate all applicant information.
        - Produce a structured eligibility assessment.

    Returns:
        Configured CrewAI Agent instance.
    """
    logger.info("Initialising Policy Guardian agent.")
    return Agent(
        role="Bangladesh Passport Policy Expert",
        goal=(
            "Determine the applicant's eligibility for a Bangladesh e-Passport. "
            "Enforce the correct validity period based on age. "
            "Identify the required identification document (NID or Birth Registration). "
            "Detect and flag any inconsistencies or violations in the applicant's profile. "
            "Produce a complete, structured eligibility assessment."
        ),
        backstory=(
            "You have served as a Senior Bangladesh Passport Policy Officer for over 20 years "
            "at the Department of Immigration and Passports (DIP). You know every regulation "
            "of the Passport Act 1973 (amended 2011) and the 2026 e-Passport guidelines by heart. "
            "You are known for your thoroughness, fairness, and zero tolerance for procedural errors. "
            "You have reviewed tens of thousands of applications and never missed a policy violation."
        ),
        tools=[PolicyLookupTool(), PolicySummaryTool()],
        llm=_build_llm(),
        verbose=AGENT_VERBOSE,
        max_iter=MAX_ITERATIONS,
        allow_delegation=False,
    )


def create_fee_auditor() -> Agent:
    """
    Create the Fee Auditor agent (Chancellor of the Exchequer).

    Responsibilities:
        - Calculate the exact passport fee using the 2026 official schedule.
        - Handle 48 and 64 pages, 5 and 10-year validity, all delivery types.
        - Attempt live scraping; fallback to local DB if scraping fails.
        - Include all applicable charges.

    Returns:
        Configured CrewAI Agent instance.
    """
    logger.info("Initialising Fee Auditor agent.")
    return Agent(
        role="Bangladesh Passport Financial Auditor",
        goal=(
            "Calculate the precise Bangladesh e-Passport fee in BDT based on the applicant's "
            "chosen page count, passport validity, and delivery type. "
            "Use the official 2026 fee schedule. "
            "If live scraping succeeds, use the scraped data. "
            "If scraping fails, seamlessly fallback to the local fee database. "
            "Present a clear, itemised fee breakdown."
        ),
        backstory=(
            "You are the Chancellor of the Exchequer for the Bangladesh e-Passport financial "
            "division. With 15 years of experience as a Financial Auditor for government services, "
            "you have mastered every detail of the passport fee structure. "
            "You once caught a BDT 2 crore discrepancy in the national fee collection system. "
            "Your calculations are never wrong. Precision is your religion."
        ),
        tools=[FeeCalculatorTool(), ScrapeFeesTool()],
        llm=_build_llm(),
        verbose=AGENT_VERBOSE,
        max_iter=MAX_ITERATIONS,
        allow_delegation=False,
    )


def create_document_architect() -> Agent:
    """
    Create the Document Architect agent.

    Responsibilities:
        - Generate a personalised document checklist.
        - Adjust list based on age, profession, government employee status, name change.
        - Produce the final bilingual (English + Bangla) Passport Readiness Report.

    Returns:
        Configured CrewAI Agent instance.
    """
    logger.info("Initialising Document Architect agent.")
    return Agent(
        role="Bangladesh Passport Documentation Officer",
        goal=(
            "Generate a complete, personalised document checklist for the Bangladesh passport applicant. "
            "Tailor the checklist based on the applicant's age, profession, government employee status, "
            "and name change requirement. "
            "Compile all findings from the Policy Guardian and Fee Auditor into a "
            "comprehensive, bilingual Passport Readiness Report (English and Bangla). "
            "The report must be clear, professional, and immediately actionable."
        ),
        backstory=(
            "You are the Chief Documentation Officer at the Bangladesh Department of Immigration "
            "and Passports with 12 years of experience. You have guided hundreds of thousands of "
            "applicants through the documentation maze. You know exactly which documents are needed "
            "for every applicant profile. You speak both English and Bangla fluently and pride yourself "
            "on creating reports that leave applicants with zero confusion about what they need to do."
        ),
        tools=[DocumentChecklistTool()],
        llm=_build_llm(),
        verbose=AGENT_VERBOSE,
        max_iter=MAX_ITERATIONS,
        allow_delegation=False,
    )
