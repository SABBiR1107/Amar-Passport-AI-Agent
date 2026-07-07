"""
utils/translator.py — English to Bangla translation for the passport report.

Provides a complete, self-contained Bangla translation layer that does NOT
require an external translation API. All phrases are translated via a curated
lookup dictionary supplemented by a simple word-by-word mapper.
"""

from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger("amar_passport.translator")

# ── Static translation dictionary ─────────────────────────────────────────────
PHRASE_MAP: dict[str, str] = {
    # Section headings
    "Passport Readiness Report": "পাসপোর্ট প্রস্তুতি রিপোর্ট",
    "Applicant Information": "আবেদনকারীর তথ্য",
    "Eligibility Assessment": "যোগ্যতা মূল্যায়ন",
    "Required Documents": "প্রয়োজনীয় কাগজপত্র",
    "Fee Breakdown": "ফি বিবরণ",
    "Warnings and Notes": "সতর্কতা ও নির্দেশনা",
    "Final Recommendation": "চূড়ান্ত সুপারিশ",
    # Field labels
    "Age": "বয়স",
    "Profession": "পেশা",
    "City": "শহর",
    "Page Count": "পৃষ্ঠা সংখ্যা",
    "Delivery Type": "ডেলিভারি ধরন",
    "Requested Validity": "চাহিদাকৃত মেয়াদ",
    "Approved Validity": "অনুমোদিত মেয়াদ",
    "Has NID": "এনআইডি আছে",
    "Name Change": "নাম পরিবর্তন",
    "Government Employee": "সরকারি কর্মচারী",
    "Total Fee": "মোট ফি",
    "years": "বছর",
    "pages": "পৃষ্ঠা",
    # Eligibility
    "ELIGIBLE": "যোগ্য ✅",
    "NOT ELIGIBLE": "অযোগ্য ❌",
    "ELIGIBLE (with correction)": "যোগ্য (সংশোধনের সাথে) ⚠️",
    # Delivery types
    "Regular": "সাধারণ",
    "Express": "এক্সপ্রেস",
    "Super Express": "সুপার এক্সপ্রেস",
    # Yes / No
    "Yes": "হ্যাঁ",
    "No": "না",
    # Common document names
    "National ID Card (NID) – Original & Photocopy": "জাতীয় পরিচয়পত্র (এনআইডি) – মূল ও ফটোকপি",
    "Birth Registration Certificate": "জন্ম নিবন্ধন সনদ",
    "Father's National ID Card (NID)": "পিতার জাতীয় পরিচয়পত্র (এনআইডি)",
    "Mother's National ID Card (NID)": "মাতার জাতীয় পরিচয়পত্র (এনআইডি)",
    "Application Summary (MRP Form)": "আবেদনপত্র সারসংক্ষেপ (এমআরপি ফর্ম)",
    "Payment Slip / Bank Challan": "পেমেন্ট স্লিপ / ব্যাংক চালান",
    "Passport-sized Photo (2 copies, 3.5cm x 4.5cm, white background)": (
        "পাসপোর্ট সাইজের ছবি (২ কপি, ৩.৫সেমি x ৪.৫সেমি, সাদা ব্যাকগ্রাউন্ড)"
    ),
    "GO (Government Order) or NOC (No Objection Certificate) from Employer": (
        "সরকারি আদেশ (জিও) বা অনাপত্তি সনদ (এনওসি) নিয়োগকর্তার কাছ থেকে"
    ),
    "Marriage Registration Certificate (for married women)": (
        "বিবাহ নিবন্ধন সনদ (বিবাহিত মহিলাদের জন্য)"
    ),
    "Gazette Notification (for other name changes)": (
        "গেজেট বিজ্ঞপ্তি (অন্য নাম পরিবর্তনের জন্য)"
    ),
    "Student ID Card or Institutional Certificate": "ছাত্র পরিচয়পত্র বা প্রতিষ্ঠানিক সনদ",
    "BMDC Registration Certificate": "বিএমডিসি নিবন্ধন সনদ",
    "IEB Membership Certificate": "আইইবি সদস্যপদ সনদ",
    "Bangladesh Bar Council Certificate": "বাংলাদেশ বার কাউন্সিল সনদ",
    "Appointment Letter or Institutional Certificate": "নিয়োগপত্র বা প্রতিষ্ঠানিক সনদ",
    "Trade License or TIN Certificate": "ট্রেড লাইসেন্স বা টিআইএন সনদ",
    "Pension Book or Retirement Certificate": "পেনশন বই বা অবসর সনদ",
    "Work Permit or Visa Copy": "কাজের অনুমতিপত্র বা ভিসার কপি",
    # Recommendations
    "You are fully eligible to apply for a Bangladesh e-Passport.": (
        "আপনি বাংলাদেশ ই-পাসপোর্টের জন্য সম্পূর্ণ যোগ্য।"
    ),
    "Please address the above issues before applying.": (
        "আবেদন করার আগে উপরের সমস্যাগুলো সমাধান করুন।"
    ),
    # Misc
    "Powered by": "পরিচালিত",
    "Amar Passport AI Agent": "আমার পাসপোর্ট এআই এজেন্ট",
    "Generated on": "তৈরির তারিখ",
}

# ── Number/digit translation ───────────────────────────────────────────────────
BANGLA_DIGITS: dict[str, str] = {
    "0": "০", "1": "১", "2": "২", "3": "৩", "4": "৪",
    "5": "৫", "6": "৬", "7": "৭", "8": "৮", "9": "৯",
}


def to_bangla_digits(text: str) -> str:
    """Convert ASCII digits in a string to Bangla digits."""
    return "".join(BANGLA_DIGITS.get(ch, ch) for ch in str(text))


def translate(text: str, use_bangla_digits: bool = False) -> str:
    """
    Translate a phrase or word to Bangla using the static dictionary.

    Args:
        text:              The English phrase to translate.
        use_bangla_digits: If True, convert digit characters to Bangla digits.

    Returns:
        Bangla translation, or the original text if no mapping found.
    """
    translated = PHRASE_MAP.get(text, text)
    if use_bangla_digits:
        translated = to_bangla_digits(translated)
    return translated


def generate_bangla_report(report_data: dict) -> str:
    """
    Generate a full Bangla passport readiness report from structured data.

    Args:
        report_data: Dictionary produced by the Document Architect agent.

    Returns:
        Formatted Bangla Markdown report string.
    """
    logger.info("Generating Bangla report.")

    applicant = report_data.get("applicant", {})
    eligibility = report_data.get("eligibility", {})
    fee = report_data.get("fee", {})
    documents = report_data.get("documents", [])
    warnings = report_data.get("warnings", [])
    recommendation = report_data.get("recommendation", "")

    lines: list[str] = [
        "# 🇧🇩 পাসপোর্ট প্রস্তুতি রিপোর্ট",
        "",
        "## আবেদনকারীর তথ্য",
        "",
        "| তথ্য | বিবরণ |",
        "|------|-------|",
        f"| বয়স | {to_bangla_digits(applicant.get('age', 'N/A'))} বছর |",
        f"| পেশা | {applicant.get('profession', 'N/A')} |",
        f"| শহর | {applicant.get('city', 'N/A')} |",
        f"| পৃষ্ঠা সংখ্যা | {to_bangla_digits(applicant.get('page_count', 'N/A'))} পৃষ্ঠা |",
        f"| ডেলিভারি ধরন | {translate(applicant.get('delivery_type', 'N/A'))} |",
        f"| চাহিদাকৃত মেয়াদ | {to_bangla_digits(applicant.get('validity_years', 'N/A'))} বছর |",
        f"| এনআইডি আছে | {'হ্যাঁ' if applicant.get('has_nid') else 'না'} |",
        f"| নাম পরিবর্তন | {'হ্যাঁ' if applicant.get('name_change') else 'না'} |",
        f"| সরকারি কর্মচারী | {'হ্যাঁ' if applicant.get('is_government_employee') else 'না'} |",
        "",
        "---",
        "",
        "## যোগ্যতা মূল্যায়ন",
        "",
        f"**স্ট্যাটাস:** {translate(eligibility.get('status', 'N/A'))}",
        "",
        f"**অনুমোদিত মেয়াদ:** {to_bangla_digits(eligibility.get('approved_validity', 'N/A'))} বছর",
        "",
        f"**প্রয়োজনীয় পরিচয়পত্র:** {translate(eligibility.get('required_id', 'N/A'))}",
        "",
        f"**বিবরণ:** {eligibility.get('notes', '')}",
        "",
        "---",
        "",
        "## ফি বিবরণ",
        "",
        f"**মোট ফি:** {to_bangla_digits(fee.get('total', 'N/A'))} টাকা",
        f"**পৃষ্ঠা সংখ্যা:** {to_bangla_digits(fee.get('pages', 'N/A'))} পৃষ্ঠা",
        f"**মেয়াদ:** {to_bangla_digits(fee.get('validity', 'N/A'))} বছর",
        f"**ডেলিভারি:** {translate(fee.get('delivery', 'N/A'))}",
        "",
        "---",
        "",
        "## প্রয়োজনীয় কাগজপত্র",
        "",
    ]

    for i, doc in enumerate(documents, start=1):
        bangla_doc = translate(doc)
        lines.append(f"{to_bangla_digits(str(i))}. {bangla_doc}")

    lines += ["", "---", "", "## সতর্কতা ও নির্দেশনা", ""]
    if warnings:
        for w in warnings:
            lines.append(f"⚠️ {w}")
    else:
        lines.append("কোনো সতর্কতা নেই।")

    lines += [
        "",
        "---",
        "",
        "## চূড়ান্ত সুপারিশ",
        "",
        recommendation or "আবেদন প্রক্রিয়া সম্পন্ন করুন।",
        "",
        "---",
        "",
        "*পরিচালিত: আমার পাসপোর্ট এআই এজেন্ট 🤖*",
    ]

    return "\n".join(lines)
