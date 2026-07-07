"""
utils/fee_calculator.py — Offline fee calculation engine.

Calculates exact passport fees from the local JSON database.
Used as the primary calculator and as fallback when scraping fails.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

from config import PASSPORT_DB_PATH

logger = logging.getLogger("amar_passport.fee_calculator")


class FeeCalculator:
    """
    Calculates Bangladesh e-Passport fees using the 2026 official fee schedule.

    Attributes:
        _fee_data: Loaded fee structure from passport_db.json.
    """

    def __init__(self) -> None:
        self._fee_data: dict = self._load_fee_data()

    def _load_fee_data(self) -> dict:
        """Load fee data from local JSON database."""
        try:
            with open(PASSPORT_DB_PATH, encoding="utf-8") as fh:
                data = json.load(fh)
            fees = data.get("fees_2026", {})
            logger.info("Fee data loaded from %s", PASSPORT_DB_PATH)
            return fees
        except FileNotFoundError:
            logger.error("passport_db.json not found at %s. Using empty fee table.", PASSPORT_DB_PATH)
            return {}
        except json.JSONDecodeError as exc:
            logger.error("JSON decode error in passport_db.json: %s. Using empty fee table.", exc)
            return {}

    def calculate(
        self,
        pages: int,
        validity_years: int,
        delivery_type: str,
    ) -> Optional[int]:
        """
        Return the fee in BDT for the given passport parameters.

        Args:
            pages:          Passport page count (48 or 64).
            validity_years: Passport validity (5 or 10).
            delivery_type:  One of 'Regular', 'Express', 'Super Express'.

        Returns:
            Fee in BDT as an integer, or None if the combination is not found.
        """
        try:
            fee = (
                self._fee_data
                .get(str(pages), {})
                .get(str(validity_years), {})
                .get(delivery_type)
            )
            if fee is None:
                logger.warning(
                    "Fee not found for pages=%s, validity=%s, delivery=%s",
                    pages,
                    validity_years,
                    delivery_type,
                )
            else:
                logger.info(
                    "Fee calculated: BDT %d (pages=%s, validity=%s, delivery=%s)",
                    fee,
                    pages,
                    validity_years,
                    delivery_type,
                )
            return fee
        except (KeyError, TypeError) as exc:
            logger.error("Fee calculation error: %s", exc)
            return None

    def get_all_fees_for_pages(self, pages: int) -> dict:
        """
        Return the full fee matrix for a given page count.

        Args:
            pages: 48 or 64.

        Returns:
            Nested dict {validity: {delivery_type: fee}}.
        """
        return self._fee_data.get(str(pages), {})

    def format_fee(self, fee: Optional[int]) -> str:
        """
        Format a fee integer as a human-readable BDT string.

        Args:
            fee: Fee amount in BDT.

        Returns:
            Formatted string like 'BDT 4,025' or 'N/A'.
        """
        if fee is None:
            return "N/A"
        return f"BDT {fee:,}"
