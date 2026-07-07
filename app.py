"""
app.py — Command-line interface for the Amar Passport AI Agent.

Provides an interactive CLI that collects applicant information,
runs the multi-agent crew, and outputs the Passport Readiness Report
in multiple formats (console, Markdown file, JSON file).
"""

from __future__ import annotations

import json
import sys
import argparse
import logging
from datetime import datetime
from pathlib import Path

from config import setup_logging, REPORTS_DIR
from crew import PassportCrew
from utils.validator import validate_applicant

# Ensure logging is initialised
logger = logging.getLogger("amar_passport.app")


# ── ANSI colour helpers ────────────────────────────────────────────────────────
class C:
    RESET  = "\033[0m"
    BOLD   = "\033[1m"
    GREEN  = "\033[92m"
    YELLOW = "\033[93m"
    RED    = "\033[91m"
    CYAN   = "\033[96m"
    BLUE   = "\033[94m"
    MAGENTA= "\033[95m"


def _print_banner() -> None:
    banner = f"""
{C.CYAN}{C.BOLD}
╔══════════════════════════════════════════════════════════════╗
║          🇧🇩  AMAR PASSPORT AI AGENT  🤖                     ║
║      Bangladesh e-Passport Readiness Assessment System       ║
║              Powered by CrewAI Multi-Agent System            ║
╚══════════════════════════════════════════════════════════════╝
{C.RESET}"""
    print(banner)


def _ask(prompt: str, options: list[str] | None = None, default: str | None = None) -> str:
    """Prompt the user for input with optional validation."""
    while True:
        if options:
            opts_str = " / ".join(f"[{o}]" for o in options)
            full_prompt = f"  {C.CYAN}{prompt}{C.RESET} {opts_str}: "
        elif default:
            full_prompt = f"  {C.CYAN}{prompt}{C.RESET} (default: {default}): "
        else:
            full_prompt = f"  {C.CYAN}{prompt}{C.RESET}: "

        value = input(full_prompt).strip()

        if not value and default is not None:
            return default

        if options and value not in options:
            print(f"  {C.RED}Invalid choice. Please select from: {', '.join(options)}{C.RESET}")
            continue

        if value:
            return value

        print(f"  {C.RED}This field is required.{C.RESET}")


def _ask_bool(prompt: str, default: bool = False) -> bool:
    """Ask a yes/no question."""
    default_str = "yes" if default else "no"
    result = _ask(prompt, options=["yes", "no", "y", "n"], default=default_str)
    return result.lower() in ("yes", "y")


def _ask_int(prompt: str, min_val: int = 1, max_val: int = 120, default: int | None = None) -> int:
    """Ask for an integer within a range."""
    default_str = str(default) if default is not None else None
    while True:
        raw = _ask(prompt, default=default_str)
        try:
            value = int(raw)
            if min_val <= value <= max_val:
                return value
            print(f"  {C.RED}Please enter a number between {min_val} and {max_val}.{C.RESET}")
        except ValueError:
            print(f"  {C.RED}Please enter a valid whole number.{C.RESET}")


def collect_profile_interactive() -> dict:
    """
    Interactively collect the applicant profile via CLI prompts.

    Returns:
        Populated applicant profile dictionary.
    """
    print(f"\n{C.BOLD}{C.BLUE}📋 Applicant Information{C.RESET}")
    print("─" * 50)

    age = _ask_int("Age (years)", min_val=1, max_val=120)
    profession = _ask(
        "Profession",
        options=["Student", "Doctor", "Engineer", "Lawyer", "Teacher", "Business", "Retired", "Expatriate", "Other"],
    )
    city = _ask("City of Residence")

    print(f"\n{C.BOLD}{C.BLUE}📄 Passport Details{C.RESET}")
    print("─" * 50)

    page_count = int(_ask("Passport Page Count", options=["48", "64"]))
    delivery_type = _ask("Delivery Type", options=["Regular", "Express", "Super Express"])
    validity_years = int(_ask("Requested Validity (years)", options=["5", "10"]))

    print(f"\n{C.BOLD}{C.BLUE}🔍 Additional Information{C.RESET}")
    print("─" * 50)

    has_nid = _ask_bool("Do you have a National ID Card (NID)?", default=True)
    name_change = _ask_bool("Are you requesting a name change?", default=False)
    is_government_employee = _ask_bool("Are you a government employee?", default=False)

    return {
        "age": age,
        "profession": profession,
        "city": city,
        "page_count": page_count,
        "delivery_type": delivery_type,
        "validity_years": validity_years,
        "has_nid": has_nid,
        "name_change": name_change,
        "is_government_employee": is_government_employee,
    }


def _save_report(result: dict) -> None:
    """Save the generated report to Markdown and JSON files."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if result.get("report"):
        md_path = REPORTS_DIR / f"passport_report_{timestamp}.md"
        md_path.write_text(result["report"], encoding="utf-8")
        print(f"\n{C.GREEN}✅ Markdown report saved to: {md_path}{C.RESET}")

    json_path = REPORTS_DIR / f"passport_report_{timestamp}.json"
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2, default=str)
    print(f"{C.GREEN}✅ JSON report saved to: {json_path}{C.RESET}")


def _print_result(result: dict) -> None:
    """Print the crew result to the console."""
    print("\n" + "═" * 70)
    if not result["success"]:
        print(f"{C.RED}{C.BOLD}❌ Assessment Failed{C.RESET}")
        print(f"\n{C.YELLOW}Errors:{C.RESET}")
        for err in result.get("errors", []):
            print(f"  • {err}")
        print(f"\n{C.YELLOW}Please correct the above issues and try again.{C.RESET}")
        return

    if result.get("warnings"):
        print(f"{C.YELLOW}⚠️  Auto-corrections applied:{C.RESET}")
        for w in result["warnings"]:
            print(f"  • {w}")

    print(f"\n{C.GREEN}{C.BOLD}✅ Passport Readiness Report Generated Successfully{C.RESET}")
    print(f"⏱️  Completed in {result['elapsed_sec']}s\n")
    print("═" * 70)
    print(result.get("report", ""))
    print("═" * 70)


def main() -> None:
    """Main entry point for CLI execution."""
    parser = argparse.ArgumentParser(
        description="Amar Passport AI Agent — Bangladesh e-Passport Readiness Assessment"
    )
    parser.add_argument(
        "--profile",
        type=str,
        help="Path to a JSON file containing the applicant profile (skips interactive prompts).",
    )
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Do not save reports to files.",
    )
    args = parser.parse_args()

    _print_banner()

    # ── Load or collect profile ────────────────────────────────────────────────
    if args.profile:
        profile_path = Path(args.profile)
        if not profile_path.exists():
            print(f"{C.RED}Error: Profile file not found: {args.profile}{C.RESET}")
            sys.exit(1)
        with open(profile_path, encoding="utf-8") as fh:
            profile = json.load(fh)
        print(f"{C.GREEN}✅ Loaded profile from: {profile_path}{C.RESET}")
    else:
        profile = collect_profile_interactive()

    # ── Preview profile ────────────────────────────────────────────────────────
    print(f"\n{C.BOLD}{C.MAGENTA}📊 Profile Summary{C.RESET}")
    print("─" * 50)
    for k, v in profile.items():
        label = k.replace("_", " ").title()
        value = "Yes" if v is True else ("No" if v is False else str(v))
        print(f"  {label}: {C.CYAN}{value}{C.RESET}")

    print(f"\n{C.YELLOW}🚀 Launching multi-agent crew pipeline...{C.RESET}\n")

    # ── Run crew ───────────────────────────────────────────────────────────────
    passport_crew = PassportCrew()
    result = passport_crew.run(profile)

    # ── Display results ────────────────────────────────────────────────────────
    _print_result(result)

    # ── Save reports ───────────────────────────────────────────────────────────
    if not args.no_save:
        _save_report(result)

    sys.exit(0 if result["success"] else 1)


if __name__ == "__main__":
    main()
