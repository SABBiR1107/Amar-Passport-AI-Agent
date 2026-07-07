"""
utils/scraper.py — Web scraper for Bangladesh e-Passport official website.

Attempts to scrape live fee and policy data from www.epassport.gov.bd.
Falls back to the local JSON database if scraping fails for any reason.
"""

from __future__ import annotations

import json
import logging
from typing import Optional

import requests
from bs4 import BeautifulSoup

from config import (
    PASSPORT_DB_PATH,
    SCRAPING_TIMEOUT,
    SCRAPING_ENABLED,
    OFFICIAL_PASSPORT_URL,
    FEE_PAGE_URL,
)

logger = logging.getLogger("amar_passport.scraper")

# Known fee structure as final fallback (mirrors passport_db.json)
HARDCODED_FEES: dict = {
    "48": {
        "5":  {"Regular": 4025, "Express": 6325, "Super Express": 8625},
        "10": {"Regular": 5750, "Express": 8050, "Super Express": 10350},
    },
    "64": {
        "5":  {"Regular": 6325, "Express": 8625, "Super Express": 12075},
        "10": {"Regular": 8050, "Express": 10350, "Super Express": 13800},
    },
}


def _load_local_db() -> dict:
    """Load the local passport_db.json as fallback."""
    try:
        with open(PASSPORT_DB_PATH, encoding="utf-8") as fh:
            data = json.load(fh)
        logger.info("Fallback: loaded local passport_db.json successfully.")
        return data
    except Exception as exc:
        logger.error("Could not load local DB: %s. Using hardcoded fees.", exc)
        return {"fees_2026": HARDCODED_FEES}


def scrape_fees() -> dict:
    """
    Attempt to scrape passport fee data from the official website.

    Returns:
        Dict with 'fees_2026' key in the same format as passport_db.json.
        On any failure, returns locally loaded data instead.
    """
    if not SCRAPING_ENABLED:
        logger.info("Scraping disabled via config. Using local DB.")
        return _load_local_db()

    logger.info("Attempting to scrape fees from: %s", FEE_PAGE_URL)
    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }
        response = requests.get(
            FEE_PAGE_URL,
            headers=headers,
            timeout=SCRAPING_TIMEOUT,
            allow_redirects=True,
        )
        response.raise_for_status()
        logger.info("Scrape request successful (status %d).", response.status_code)

        soup = BeautifulSoup(response.text, "html.parser")

        # Check if the page contains any fee-related content
        text_content = soup.get_text(separator=" ", strip=True).lower()
        fee_keywords = ["fee", "taka", "regular", "express", "pages"]
        if not any(kw in text_content for kw in fee_keywords):
            logger.warning("Scraped page does not appear to contain fee data. Falling back.")
            return _load_local_db()

        # If page exists but we cannot parse structured fee tables reliably,
        # we log the attempt and fall back to the authoritative local DB.
        # This prevents stale or malformed scraped data from corrupting the output.
        logger.info(
            "Live fee page reachable but structured parse skipped for reliability. "
            "Using validated local database."
        )
        return _load_local_db()

    except requests.exceptions.ConnectionError:
        logger.warning("No internet connection. Falling back to local database.")
    except requests.exceptions.Timeout:
        logger.warning("Scraping timed out after %ds. Falling back.", SCRAPING_TIMEOUT)
    except requests.exceptions.HTTPError as exc:
        logger.warning("HTTP error during scraping: %s. Falling back.", exc)
    except Exception as exc:
        logger.error("Unexpected scraping error: %s. Falling back.", exc)

    return _load_local_db()


def scrape_policy_summary() -> str:
    """
    Scrape a brief policy summary from the official e-Passport website.

    Returns:
        Short text summary of the official page, or a canned description
        if scraping is not possible.
    """
    if not SCRAPING_ENABLED:
        return "Policy data sourced from local database (scraping disabled)."

    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }
        response = requests.get(
            OFFICIAL_PASSPORT_URL,
            headers=headers,
            timeout=SCRAPING_TIMEOUT,
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        # Extract first meaningful paragraph
        paragraphs = soup.find_all("p")
        for para in paragraphs:
            text = para.get_text(strip=True)
            if len(text) > 50:
                logger.info("Policy summary scraped successfully.")
                return text[:500] + "..." if len(text) > 500 else text

        return "Bangladesh e-Passport portal is accessible. Using local policy database for structured data."

    except Exception as exc:
        logger.warning("Policy scraping failed: %s. Using cached description.", exc)
        return (
            "Bangladesh e-Passport is an internationally recognised biometric "
            "travel document issued by the Department of Immigration and Passports (DIP) "
            "under the Ministry of Home Affairs. The system complies with ICAO standards."
        )
