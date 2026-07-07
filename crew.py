"""
crew.py — Crew orchestration for the Amar Passport AI Agent.

Assembles agents and tasks into a sequential CrewAI Crew,
executes the pipeline, and returns structured output.
"""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime
from typing import Optional

from crewai import Crew, Process

from agents import create_policy_guardian, create_fee_auditor, create_document_architect
from tasks import create_eligibility_task, create_fee_task, create_document_task
from config import CREW_VERBOSE
from utils.validator import validate_applicant, ValidationResult

logger = logging.getLogger("amar_passport.crew")


class PassportCrew:
    """
    Orchestrates the three-agent sequential crew for passport readiness assessment.

    Usage:
        crew = PassportCrew()
        result = crew.run(profile)
    """

    def __init__(self) -> None:
        logger.info("PassportCrew initialised.")

    def run(self, profile: dict) -> dict:
        """
        Validate the applicant profile and execute the three-agent crew pipeline.

        Args:
            profile: Dictionary with applicant data fields.

        Returns:
            Result dictionary with keys:
                - 'success'     : bool
                - 'report'      : str (full bilingual report)
                - 'validation'  : dict (validation summary)
                - 'errors'      : list[str]
                - 'warnings'    : list[str]
                - 'elapsed_sec' : float
                - 'timestamp'   : str
        """
        start_time = time.time()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        logger.info("=" * 60)
        logger.info("Passport crew run started at %s", timestamp)
        logger.info("Profile: %s", json.dumps(profile, ensure_ascii=False))

        # ── Step 1: Validate Input ─────────────────────────────────────────────
        validation: ValidationResult = validate_applicant(profile)

        if not validation.is_valid:
            elapsed = round(time.time() - start_time, 2)
            logger.error("Validation failed with %d error(s).", len(validation.errors))
            return {
                "success": False,
                "report": None,
                "validation": {
                    "is_valid": False,
                    "errors": validation.errors,
                    "warnings": validation.warnings,
                },
                "errors": validation.errors,
                "warnings": validation.warnings,
                "elapsed_sec": elapsed,
                "timestamp": timestamp,
            }

        # Apply any auto-corrections from validation
        if validation.corrected_validity is not None:
            logger.warning(
                "Auto-correcting validity from %d to %d years.",
                profile.get("validity_years"),
                validation.corrected_validity,
            )
            profile = {**profile, "validity_years": validation.corrected_validity}

        # ── Step 2: Build Tasks ────────────────────────────────────────────────
        logger.info("Building tasks...")
        eligibility_task = create_eligibility_task(profile)
        fee_task = create_fee_task(profile)
        document_task = create_document_task(profile)

        # Pass previous outputs as context
        fee_task.context = [eligibility_task]
        document_task.context = [eligibility_task, fee_task]

        # ── Step 3: Assemble Crew ─────────────────────────────────────────────
        logger.info("Assembling crew...")
        crew = Crew(
            agents=[
                create_policy_guardian(),
                create_fee_auditor(),
                create_document_architect(),
            ],
            tasks=[eligibility_task, fee_task, document_task],
            process=Process.sequential,
            verbose=CREW_VERBOSE,
        )

        # ── Step 4: Execute ───────────────────────────────────────────────────
        logger.info("Kicking off crew execution...")
        try:
            crew_output = crew.kickoff()
            report_text = str(crew_output)
            elapsed = round(time.time() - start_time, 2)
            logger.info("Crew execution completed in %.2f seconds.", elapsed)

            return {
                "success": True,
                "report": report_text,
                "validation": {
                    "is_valid": True,
                    "errors": [],
                    "warnings": validation.warnings,
                },
                "errors": [],
                "warnings": validation.warnings,
                "elapsed_sec": elapsed,
                "timestamp": timestamp,
                "profile": profile,
            }

        except Exception as exc:
            elapsed = round(time.time() - start_time, 2)
            error_msg = f"Crew execution failed: {exc}"
            logger.error(error_msg, exc_info=True)
            return {
                "success": False,
                "report": None,
                "validation": {
                    "is_valid": True,
                    "errors": [],
                    "warnings": validation.warnings,
                },
                "errors": [error_msg],
                "warnings": validation.warnings,
                "elapsed_sec": elapsed,
                "timestamp": timestamp,
            }
