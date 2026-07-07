"""
config.py — Central configuration for Amar Passport AI Agent.

Loads environment variables, defines constants, and provides
a single source of truth for project-wide settings.
"""

import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# ── Load .env ─────────────────────────────────────────────────────────────────
load_dotenv()

# Drop unsupported params (fixes CrewAI cache_breakpoint bug with Groq)
os.environ["LITELLM_DROP_PARAMS"] = "True"
os.environ["LITELLM_LOGGING"] = "False"

import litellm
original_completion = litellm.completion

def patched_completion(*args, **kwargs):
    if "messages" in kwargs:
        for msg in kwargs["messages"]:
            if "cache_breakpoint" in msg:
                del msg["cache_breakpoint"]
    return original_completion(*args, **kwargs)

litellm.completion = patched_completion

# ── Base Paths ─────────────────────────────────────────────────────────────────
BASE_DIR: Path = Path(__file__).parent.resolve()
DATABASE_DIR: Path = BASE_DIR / "database"
REPORTS_DIR: Path = BASE_DIR / "reports"
LOGS_DIR: Path = BASE_DIR / "logs"

# Ensure directories exist
LOGS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# ── Database Files ─────────────────────────────────────────────────────────────
PASSPORT_DB_PATH: Path = DATABASE_DIR / "passport_db.json"
POLICY_DB_PATH: Path = DATABASE_DIR / "policy.json"

# ── API Keys & Models ──────────────────────────────────────────────────────────
GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
LLM_MODEL: str = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
OPENAI_TEMPERATURE: float = float(os.getenv("OPENAI_TEMPERATURE", "0.1"))

# ── Agent Settings ─────────────────────────────────────────────────────────────
AGENT_VERBOSE: bool = os.getenv("AGENT_VERBOSE", "true").lower() == "true"
CREW_VERBOSE: bool = os.getenv("CREW_VERBOSE", "true").lower() == "true"
MAX_ITERATIONS: int = int(os.getenv("MAX_ITERATIONS", "5"))
MAX_RPM: int = int(os.getenv("MAX_RPM", "10"))

# ── Scraping Settings ──────────────────────────────────────────────────────────
SCRAPING_TIMEOUT: int = int(os.getenv("SCRAPING_TIMEOUT", "10"))
SCRAPING_ENABLED: bool = os.getenv("SCRAPING_ENABLED", "true").lower() == "true"
OFFICIAL_PASSPORT_URL: str = "https://www.epassport.gov.bd"
FEE_PAGE_URL: str = "https://www.epassport.gov.bd/instructions/fees"

# ── Passport Constants ─────────────────────────────────────────────────────────
VALID_PAGE_COUNTS: list[int] = [48, 64]
VALID_VALIDITIES: list[int] = [5, 10]
VALID_DELIVERY_TYPES: list[str] = ["Regular", "Express", "Super Express"]
MINOR_AGE_THRESHOLD: int = 18
SENIOR_AGE_THRESHOLD: int = 65

# ── Logging Configuration ──────────────────────────────────────────────────────
LOG_FILE: Path = LOGS_DIR / "app.log"
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
LOG_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"


def setup_logging() -> logging.Logger:
    """
    Configure root logger to write to both file and console.

    Returns:
        logging.Logger: Configured root logger.
    """
    numeric_level = getattr(logging, LOG_LEVEL.upper(), logging.INFO)

    logging.basicConfig(
        level=numeric_level,
        format=LOG_FORMAT,
        datefmt=LOG_DATE_FORMAT,
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    logger = logging.getLogger("amar_passport")
    logger.info("Logging initialised. Log file: %s", LOG_FILE)
    return logger


# ── Singleton logger ───────────────────────────────────────────────────────────
logger: logging.Logger = setup_logging()
