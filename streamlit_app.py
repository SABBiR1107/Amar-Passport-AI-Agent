"""
streamlit_app.py — Beautiful Streamlit UI for the Amar Passport AI Agent.

Features:
  - Sidebar applicant form
  - Real-time validation feedback
  - Report preview with tabs (English / Bangla / JSON)
  - Download buttons (Markdown / JSON / PDF)
  - Dark-mode friendly design
"""

from __future__ import annotations

import json
import io
import logging
from datetime import datetime
from pathlib import Path

import streamlit as st

from config import setup_logging, REPORTS_DIR
from crew import PassportCrew
from utils.validator import validate_applicant
from utils.translator import generate_bangla_report

# ── Logging ────────────────────────────────────────────────────────────────────
logger = logging.getLogger("amar_passport.streamlit")

# ── Page Config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Amar Passport AI Agent",
    page_icon="🇧🇩",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help": "https://www.epassport.gov.bd",
        "Report a bug": None,
        "About": "# Amar Passport AI Agent\nPowered by CrewAI Multi-Agent System",
    },
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ─── Google Font ─────────────────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* ─── Root variables ──────────────────────────────────────────── */
:root {
    --primary:    #1a7f5a;
    --primary-lt: #22a370;
    --accent:     #f4a61d;
    --danger:     #e05252;
    --warn:       #e8943a;
    --surface:    #1c1c2e;
    --surface2:   #252538;
    --border:     #32325a;
    --text:       #e8e8f0;
    --text-muted: #9090b0;
}

/* ─── Global ──────────────────────────────────────────────────── */
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* ─── Hero banner ─────────────────────────────────────────────── */
.hero-banner {
    background: linear-gradient(135deg, #0d3b2a 0%, #1a7f5a 50%, #0d3b2a 100%);
    border-radius: 16px;
    padding: 2.5rem 2rem;
    margin-bottom: 1.5rem;
    text-align: center;
    border: 1px solid #22a370;
    box-shadow: 0 8px 32px rgba(26, 127, 90, 0.3);
}
.hero-banner h1 {
    font-size: 2.4rem;
    font-weight: 700;
    color: #ffffff;
    margin: 0 0 0.4rem 0;
    letter-spacing: -0.5px;
}
.hero-banner p {
    font-size: 1.05rem;
    color: #a8e6cf;
    margin: 0;
}
.hero-flag { font-size: 3rem; margin-bottom: 0.5rem; }

/* ─── Metric cards ────────────────────────────────────────────── */
.metric-card {
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.2rem 1rem;
    text-align: center;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.metric-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 6px 20px rgba(26, 127, 90, 0.25);
}
.metric-label { font-size: 0.75rem; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.08em; }
.metric-value { font-size: 1.6rem; font-weight: 700; color: var(--primary-lt); }

/* ─── Status badges ───────────────────────────────────────────── */
.badge {
    display: inline-block;
    padding: 0.3rem 0.9rem;
    border-radius: 999px;
    font-size: 0.82rem;
    font-weight: 600;
    letter-spacing: 0.03em;
}
.badge-success { background: rgba(26,127,90,0.2); color: #4ade80; border: 1px solid #22a370; }
.badge-danger  { background: rgba(224,82,82,0.18); color: #f87171; border: 1px solid #e05252; }
.badge-warn    { background: rgba(232,148,58,0.18); color: #fbbf24; border: 1px solid #e8943a; }

/* ─── Section headings ────────────────────────────────────────── */
.section-head {
    font-size: 1.1rem;
    font-weight: 600;
    color: var(--primary-lt);
    border-bottom: 2px solid var(--border);
    padding-bottom: 0.4rem;
    margin: 1.2rem 0 0.8rem 0;
}

/* ─── Info box ────────────────────────────────────────────────── */
.info-box {
    background: rgba(26,127,90,0.1);
    border-left: 4px solid var(--primary);
    border-radius: 0 8px 8px 0;
    padding: 0.9rem 1.2rem;
    margin: 0.6rem 0;
    font-size: 0.93rem;
}
.warn-box {
    background: rgba(232,148,58,0.1);
    border-left: 4px solid var(--warn);
    border-radius: 0 8px 8px 0;
    padding: 0.9rem 1.2rem;
    margin: 0.6rem 0;
    font-size: 0.93rem;
}
.error-box {
    background: rgba(224,82,82,0.1);
    border-left: 4px solid var(--danger);
    border-radius: 0 8px 8px 0;
    padding: 0.9rem 1.2rem;
    margin: 0.6rem 0;
    font-size: 0.93rem;
}

/* ─── Sidebar ─────────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f1e16 0%, #1c2a22 100%);
}
[data-testid="stSidebar"] .stSelectbox label,
[data-testid="stSidebar"] .stSlider label,
[data-testid="stSidebar"] .stCheckbox label,
[data-testid="stSidebar"] .stTextInput label {
    color: #a8e6cf !important;
    font-weight: 500;
}

/* ─── Buttons ─────────────────────────────────────────────────── */
.stButton > button {
    background: linear-gradient(135deg, #1a7f5a, #22a370);
    color: white;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    padding: 0.6rem 1.5rem;
    transition: all 0.2s ease;
}
.stButton > button:hover {
    background: linear-gradient(135deg, #22a370, #1a7f5a);
    transform: translateY(-1px);
    box-shadow: 0 4px 15px rgba(34,163,112,0.4);
}

/* ─── Download button ─────────────────────────────────────────── */
.stDownloadButton > button {
    background: var(--surface2);
    color: var(--primary-lt);
    border: 1px solid var(--primary);
    border-radius: 8px;
    font-weight: 500;
}
.stDownloadButton > button:hover {
    background: rgba(26,127,90,0.15);
}

/* ─── Report box ──────────────────────────────────────────────── */
.report-container {
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.5rem;
    max-height: 600px;
    overflow-y: auto;
}

/* ─── Spinner override ────────────────────────────────────────── */
div[data-testid="stSpinner"] > div { border-top-color: var(--primary) !important; }

/* ─── Timeline step ───────────────────────────────────────────── */
.step-item {
    display: flex;
    align-items: flex-start;
    gap: 1rem;
    padding: 0.7rem 0;
}
.step-circle {
    width: 36px; height: 36px;
    border-radius: 50%;
    background: var(--primary);
    color: white;
    font-weight: 700;
    font-size: 0.85rem;
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0;
}
.step-text { font-size: 0.93rem; color: var(--text); }
.step-sub  { font-size: 0.8rem; color: var(--text-muted); }
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
# SESSION STATE INITIALISATION
# ═══════════════════════════════════════════════════════════════════════════════
if "result" not in st.session_state:
    st.session_state.result = None
if "profile" not in st.session_state:
    st.session_state.profile = None
if "running" not in st.session_state:
    st.session_state.running = False


# ═══════════════════════════════════════════════════════════════════════════════
# HERO BANNER
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<div class="hero-banner">
    <div class="hero-flag">🇧🇩</div>
    <h1>Amar Passport AI Agent</h1>
    <p>Bangladesh e-Passport Readiness Assessment · Powered by CrewAI Multi-Agent System</p>
</div>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
# SIDEBAR — APPLICANT FORM
# ═══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## 📋 Applicant Profile")
    st.markdown("Fill in your details below to generate your personalised Passport Readiness Report.")

    st.markdown('<div class="section-head">Personal Details</div>', unsafe_allow_html=True)

    age = st.slider("Age (years)", min_value=1, max_value=100, value=28, step=1)
    profession = st.selectbox(
        "Profession",
        ["Student", "Doctor", "Engineer", "Lawyer", "Teacher", "Business", "Retired", "Expatriate", "Other"],
        index=2,
    )
    city = st.text_input("City of Residence", value="Dhaka", placeholder="e.g. Dhaka, Chittagong...")

    st.markdown('<div class="section-head">Passport Details</div>', unsafe_allow_html=True)

    page_count = st.radio("Passport Pages", options=[48, 64], horizontal=True, index=0)
    delivery_type = st.selectbox(
        "Delivery Type",
        ["Regular", "Express", "Super Express"],
        help="Regular: 15-21 days | Express: 7-10 days | Super Express: 2-3 days",
    )
    validity_years = st.radio(
        "Requested Validity",
        options=[5, 10],
        format_func=lambda x: f"{x} Years",
        horizontal=True,
        index=1,
    )

    st.markdown('<div class="section-head">Additional Information</div>', unsafe_allow_html=True)

    has_nid = st.checkbox("I have a National ID Card (NID)", value=True)
    name_change = st.checkbox("I require a name change", value=False)
    is_government_employee = st.checkbox("I am a government employee", value=False)

    st.markdown("---")

    # Real-time validation preview
    profile_preview = {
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
    pre_val = validate_applicant(profile_preview)

    if pre_val.is_valid:
        if pre_val.warnings:
            st.warning(f"⚠️ Auto-correction will apply:\n" + "\n".join(f"• {w}" for w in pre_val.warnings))
        else:
            st.success("✅ Profile looks valid")
    else:
        for err in pre_val.errors:
            st.error(f"❌ {err}")

    generate_btn = st.button(
        "🚀 Generate Passport Report",
        use_container_width=True,
        disabled=not pre_val.is_valid,
        type="primary",
    )


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN AREA — TWO COLUMNS LAYOUT
# ═══════════════════════════════════════════════════════════════════════════════
col_info, col_report = st.columns([1, 2], gap="large")

# ── Left column: info & workflow ───────────────────────────────────────────────
with col_info:
    st.markdown("### 🤖 How It Works")

    steps = [
        ("Policy Guardian", "Validates eligibility, checks age rules & NID requirements"),
        ("Fee Auditor", "Calculates exact fee from 2026 official schedule"),
        ("Document Architect", "Generates personalised checklist & bilingual report"),
    ]
    for i, (title, desc) in enumerate(steps, 1):
        st.markdown(f"""
        <div class="step-item">
            <div class="step-circle">{i}</div>
            <div>
                <div class="step-text"><strong>{title}</strong></div>
                <div class="step-sub">{desc}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 📊 Quick Fee Preview")

    from utils.fee_calculator import FeeCalculator
    fc = FeeCalculator()
    preview_fee = fc.calculate(page_count, validity_years, delivery_type)
    if profile_preview.get("age", 0) < 18 or profile_preview.get("age", 0) > 65:
        preview_fee = fc.calculate(page_count, 5, delivery_type)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Estimated Fee</div>
            <div class="metric-value">৳{preview_fee:,}</div>
        </div>
        """, unsafe_allow_html=True)
    with c2:
        elig_label = "✅ Eligible" if pre_val.is_valid else "❌ Issues Found"
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Quick Status</div>
            <div class="metric-value" style="font-size:1.1rem">{elig_label}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### ℹ️ Delivery Times")
    st.markdown("""
    | Type | Duration |
    |------|----------|
    | Regular | 15-21 days |
    | Express | 7-10 days |
    | Super Express | 2-3 days |
    """)

    st.markdown("---")
    st.caption("Data source: Bangladesh Department of Immigration and Passports (DIP) · 2026 Schedule")

# ── Right column: report area ──────────────────────────────────────────────────
with col_report:
    if generate_btn:
        st.session_state.profile = profile_preview
        st.session_state.result = None

        with st.spinner("🤖 Multi-agent crew is analysing your profile... Please wait."):
            passport_crew = PassportCrew()
            result = passport_crew.run(profile_preview)
            st.session_state.result = result

    result = st.session_state.result

    if result is None:
        st.markdown("""
        <div class="info-box">
            <strong>👈 Fill in your profile in the sidebar and click <em>Generate Passport Report</em></strong>
            <br><br>
            The AI agents will analyse your profile and produce a complete bilingual
            Passport Readiness Report covering eligibility, fees, and required documents.
        </div>
        """, unsafe_allow_html=True)

        # Placeholder feature cards
        feat_cols = st.columns(2)
        features = [
            ("🛡️", "Policy Validation", "Checks all Bangladesh passport rules"),
            ("💰", "Exact Fee", "2026 official fee schedule"),
            ("📋", "Document Checklist", "Personalised for your profile"),
            ("🇧🇩", "Bangla Report", "Full report in professional Bangla"),
        ]
        for i, (icon, title, desc) in enumerate(features):
            with feat_cols[i % 2]:
                st.markdown(f"""
                <div class="metric-card" style="margin-bottom:1rem;text-align:left;padding:1rem;">
                    <div style="font-size:1.8rem">{icon}</div>
                    <div style="font-weight:600;color:#e8e8f0;margin:0.3rem 0">{title}</div>
                    <div style="font-size:0.83rem;color:#9090b0">{desc}</div>
                </div>
                """, unsafe_allow_html=True)

    elif not result["success"]:
        st.markdown("### ❌ Validation Issues Found")
        for err in result.get("errors", []):
            st.markdown(f'<div class="error-box">❌ {err}</div>', unsafe_allow_html=True)
        if result.get("warnings"):
            for w in result.get("warnings", []):
                st.markdown(f'<div class="warn-box">⚠️ {w}</div>', unsafe_allow_html=True)

    else:
        # ── Success ────────────────────────────────────────────────────────────
        report_text = result.get("report", "")
        profile_used = result.get("profile", st.session_state.profile or {})
        elapsed = result.get("elapsed_sec", 0)

        # Warnings
        if result.get("warnings"):
            for w in result["warnings"]:
                st.markdown(f'<div class="warn-box">⚠️ {w}</div>', unsafe_allow_html=True)

        # Status bar
        status_cols = st.columns(3)
        with status_cols[0]:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Status</div>
                <div class="metric-value" style="font-size:1rem">✅ Complete</div>
            </div>""", unsafe_allow_html=True)
        with status_cols[1]:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Processing Time</div>
                <div class="metric-value" style="font-size:1.1rem">{elapsed}s</div>
            </div>""", unsafe_allow_html=True)
        with status_cols[2]:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Generated At</div>
                <div class="metric-value" style="font-size:0.85rem">{result.get('timestamp','')}</div>
            </div>""", unsafe_allow_html=True)

        st.markdown("---")

        # ── Tabs: English | Bangla | JSON ──────────────────────────────────────
        tab_en, tab_bn, tab_json = st.tabs(["📄 English Report", "🇧🇩 Bangla Report", "🔧 JSON Data"])

        with tab_en:
            st.markdown(report_text)

        with tab_bn:
            age_used = profile_used.get("age", 0)
            approved_validity = (
                5 if (age_used < 18 or age_used > 65)
                else profile_used.get("validity_years", 5)
            )
            fc2 = FeeCalculator()
            fee_amt = fc2.calculate(
                profile_used.get("page_count", 48),
                approved_validity,
                profile_used.get("delivery_type", "Regular"),
            )
            from utils.validator import validate_applicant as _val
            report_data_bn = {
                "applicant": profile_used,
                "eligibility": {
                    "status": "ELIGIBLE" if result["success"] else "NOT ELIGIBLE",
                    "approved_validity": approved_validity,
                    "required_id": (
                        "Birth Registration Certificate"
                        if age_used < 18
                        else "National ID Card (NID)"
                    ),
                    "notes": (
                        "আপনি বাংলাদেশ ই-পাসপোর্টের জন্য সম্পূর্ণ যোগ্য।"
                        if result["success"]
                        else "আবেদন করার আগে সমস্যাগুলো সমাধান করুন।"
                    ),
                },
                "fee": {
                    "total": fee_amt,
                    "pages": profile_used.get("page_count", 48),
                    "validity": approved_validity,
                    "delivery": profile_used.get("delivery_type", "Regular"),
                },
                "documents": [],
                "warnings": result.get("warnings", []),
                "recommendation": (
                    "আপনি এখনই বাংলাদেশ ই-পাসপোর্টের জন্য আবেদন করতে পারেন।"
                    if result["success"]
                    else "প্রথমে সমস্যাগুলো সমাধান করুন।"
                ),
            }
            bangla_text = generate_bangla_report(report_data_bn)
            st.markdown(bangla_text)

        with tab_json:
            json_display = {
                "timestamp": result.get("timestamp"),
                "success": result.get("success"),
                "elapsed_seconds": result.get("elapsed_sec"),
                "profile": profile_used,
                "validation": result.get("validation"),
                "warnings": result.get("warnings"),
                "report_preview": (report_text[:500] + "...") if len(report_text) > 500 else report_text,
            }
            st.json(json_display)

        # ── Download Buttons ───────────────────────────────────────────────────
        st.markdown("---")
        st.markdown("### 📥 Download Report")
        dl_cols = st.columns(3)

        # Markdown download
        with dl_cols[0]:
            st.download_button(
                label="⬇️ Download Markdown",
                data=report_text.encode("utf-8"),
                file_name=f"passport_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                mime="text/markdown",
                use_container_width=True,
            )

        # JSON download
        with dl_cols[1]:
            json_export = json.dumps(result, ensure_ascii=False, indent=2, default=str)
            st.download_button(
                label="⬇️ Download JSON",
                data=json_export.encode("utf-8"),
                file_name=f"passport_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json",
                use_container_width=True,
            )

        # PDF download (via ReportLab)
        with dl_cols[2]:
            try:
                from reportlab.lib.pagesizes import A4
                from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
                from reportlab.lib.units import cm
                from reportlab.lib import colors
                from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
                from reportlab.lib.enums import TA_CENTER, TA_LEFT

                def _build_pdf(report_md: str, prof: dict) -> bytes:
                    buf = io.BytesIO()
                    doc = SimpleDocTemplate(
                        buf,
                        pagesize=A4,
                        rightMargin=2*cm, leftMargin=2*cm,
                        topMargin=2*cm, bottomMargin=2*cm,
                    )
                    styles = getSampleStyleSheet()
                    title_style = ParagraphStyle(
                        "Title2", parent=styles["Title"],
                        fontSize=20, textColor=colors.HexColor("#1a7f5a"),
                        spaceAfter=12, alignment=TA_CENTER,
                    )
                    h2_style = ParagraphStyle(
                        "H2", parent=styles["Heading2"],
                        fontSize=13, textColor=colors.HexColor("#1a7f5a"),
                        spaceBefore=12, spaceAfter=6,
                    )
                    body_style = ParagraphStyle(
                        "Body2", parent=styles["Normal"],
                        fontSize=10, leading=14,
                    )
                    story = [
                        Paragraph("🇧🇩 Amar Passport AI Agent", title_style),
                        Paragraph("Bangladesh e-Passport Readiness Report", styles["Heading3"]),
                        Spacer(1, 0.4*cm),
                        HRFlowable(width="100%", thickness=1, color=colors.HexColor("#1a7f5a")),
                        Spacer(1, 0.4*cm),
                    ]
                    # Basic info table
                    info_data = [
                        ["Field", "Value"],
                        ["Age", f"{prof.get('age')} years"],
                        ["Profession", prof.get('profession', 'N/A')],
                        ["City", prof.get('city', 'N/A')],
                        ["Page Count", f"{prof.get('page_count')} pages"],
                        ["Delivery Type", prof.get('delivery_type', 'N/A')],
                        ["Validity", f"{prof.get('validity_years')} years"],
                        ["Has NID", "Yes" if prof.get('has_nid') else "No"],
                        ["Name Change", "Yes" if prof.get('name_change') else "No"],
                        ["Govt Employee", "Yes" if prof.get('is_government_employee') else "No"],
                    ]
                    tbl = Table(info_data, colWidths=[7*cm, 10*cm])
                    tbl.setStyle(TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a7f5a")),
                        ("TEXTCOLOR",  (0, 0), (-1, 0), colors.white),
                        ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE",   (0, 0), (-1, -1), 10),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f5f5f5"), colors.white]),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
                        ("PADDING", (0, 0), (-1, -1), 6),
                    ]))
                    story.append(tbl)
                    story.append(Spacer(1, 0.5*cm))

                    # Report content (strip markdown formatting for PDF)
                    story.append(Paragraph("Full Report", h2_style))
                    for line in report_md.split("\n"):
                        line = line.strip()
                        if not line:
                            story.append(Spacer(1, 0.2*cm))
                        elif line.startswith("# "):
                            story.append(Paragraph(line[2:], title_style))
                        elif line.startswith("## "):
                            story.append(Paragraph(line[3:], h2_style))
                        elif line.startswith("### "):
                            story.append(Paragraph(line[4:], styles["Heading3"]))
                        elif line.startswith("- ") or line.startswith("* "):
                            story.append(Paragraph(f"• {line[2:]}", body_style))
                        elif line.startswith("|"):
                            pass  # skip markdown tables in PDF
                        else:
                            story.append(Paragraph(line, body_style))

                    story.append(Spacer(1, 0.5*cm))
                    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
                    story.append(Paragraph(
                        f"Generated by Amar Passport AI Agent · {datetime.now().strftime('%Y-%m-%d %H:%M')}",
                        ParagraphStyle("footer", parent=styles["Normal"], fontSize=8,
                                       textColor=colors.grey, alignment=TA_CENTER),
                    ))
                    doc.build(story)
                    return buf.getvalue()

                pdf_bytes = _build_pdf(report_text, profile_used)
                st.download_button(
                    label="⬇️ Download PDF",
                    data=pdf_bytes,
                    file_name=f"passport_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
            except ImportError:
                st.button("⬇️ PDF (install reportlab)", disabled=True, use_container_width=True)
            except Exception as e:
                st.button(f"⬇️ PDF Error: {str(e)[:30]}", disabled=True, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
# FOOTER
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("---")
st.markdown("""
<div style="text-align:center;padding:1rem;color:#9090b0;font-size:0.85rem;">
    <strong style="color:#22a370">Amar Passport AI Agent</strong> ·
    Powered by <strong>CrewAI</strong> Multi-Agent System ·
    Data: <a href="https://www.epassport.gov.bd" style="color:#22a370">epassport.gov.bd</a> ·
    2026 Fee Schedule
</div>
""", unsafe_allow_html=True)
