# 🇧🇩 Amar Passport AI Agent

> **A Production-Quality Multi-Agent System for Bangladesh e-Passport Readiness Assessment**
> Powered by **CrewAI** · Built with Python 3.11+

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![CrewAI](https://img.shields.io/badge/CrewAI-0.80+-green.svg)](https://crewai.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-red.svg)](https://streamlit.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 📋 Overview

**Amar Passport AI Agent** is a complete Multi-Agent System (MAS) that acts as a **Virtual Consular Officer** for the Bangladesh e-Passport system. Three specialised AI agents collaborate sequentially to:

1. ✅ **Validate eligibility** based on age, NID status, and passport rules
2. 💰 **Calculate the exact fee** using the official 2026 schedule
3. 📋 **Generate a personalised document checklist** and bilingual report

The system produces a complete **Passport Readiness Report** in both **English and Bangla**.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                  User Input (CLI / Streamlit)            │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│              Validator (Pre-flight checks)               │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│           Agent 1: Policy Guardian                       │
│  • Eligibility check    • Validity enforcement           │
│  • NID validation       • Inconsistency detection        │
│  Tools: policy_lookup, policy_summary                    │
└───────────────────────┬─────────────────────────────────┘
                        │  (output passed as context)
                        ▼
┌─────────────────────────────────────────────────────────┐
│           Agent 2: Fee Auditor                           │
│  • 2026 fee schedule    • Pages × Validity × Delivery    │
│  • Scrape → Fallback    • Itemised breakdown             │
│  Tools: fee_calculator, scrape_fees                      │
└───────────────────────┬─────────────────────────────────┘
                        │  (output passed as context)
                        ▼
┌─────────────────────────────────────────────────────────┐
│           Agent 3: Document Architect                    │
│  • Personalised checklist   • Profession-based docs      │
│  • English + Bangla report  • Final recommendation       │
│  Tools: document_checklist                               │
└─────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/SABBiR1107/Amar-Passport-AI-Agent.git
cd amar-passport-ai-agent
```

### 2. Create and activate virtual environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
# Edit .env and add your GROQ_API_KEY
```

### 5. Run the CLI

```bash
python app.py
```

Or with a pre-built profile:

```bash
python app.py --profile examples/sample_profile.json
```

### 6. Run the Streamlit UI

```bash
streamlit run streamlit_app.py
```

---

## 🔧 Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | *required* | Your OpenAI API key |
| `OPENAI_MODEL` | `gpt-4o-mini` | LLM model to use |
| `OPENAI_TEMPERATURE` | `0.1` | LLM creativity (0=deterministic) |
| `AGENT_VERBOSE` | `true` | Show agent reasoning |
| `CREW_VERBOSE` | `true` | Show crew execution logs |
| `MAX_ITERATIONS` | `5` | Max iterations per agent |
| `MAX_RPM` | `10` | Max requests per minute |
| `SCRAPING_ENABLED` | `true` | Enable live fee scraping |
| `SCRAPING_TIMEOUT` | `10` | Scrape timeout in seconds |
| `LOG_LEVEL` | `INFO` | Logging verbosity |

---

## 📁 Project Structure

```
amar-passport-ai-agent/
├── app.py                  # CLI entry point
├── streamlit_app.py        # Streamlit web UI
├── crew.py                 # Crew orchestration
├── agents.py               # Three specialised agents
├── tasks.py                # Three sequential tasks
├── tools.py                # Custom CrewAI tools
├── config.py               # Centralised configuration
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
│
├── database/
│   ├── passport_db.json    # 2026 fee schedule + document rules
│   └── policy.json         # Eligibility policy rules
│
├── utils/
│   ├── fee_calculator.py   # Offline fee computation
│   ├── validator.py        # Input validation engine
│   ├── translator.py       # English → Bangla translator
│   └── scraper.py          # Web scraper with fallback
│
├── reports/                # Auto-generated reports
├── logs/                   # app.log (auto-created)
│
├── tests/
│   └── test_passport.py    # 40+ pytest test cases
│
└── video_script.md         # 3-5 minute presentation script
```

---

## 🤖 The Three Agents

### Agent 1 — Policy Guardian
**Role**: Bangladesh Passport Policy Expert  
**Backstory**: 20+ years as a Senior DIP Policy Officer  
**Tools**: `policy_lookup`, `policy_summary`  
**Responsibilities**:
- Determine eligibility (ELIGIBLE / NOT ELIGIBLE)
- Enforce correct validity (5 vs 10 years by age)
- Identify required ID (NID vs Birth Registration)
- Detect policy violations

### Agent 2 — Fee Auditor (Chancellor of the Exchequer)
**Role**: Financial Auditor  
**Backstory**: 15 years auditing government fee structures  
**Tools**: `fee_calculator`, `scrape_fees`  
**Responsibilities**:
- Calculate exact fee from 2026 schedule
- Support 48/64 pages, 5/10 years, all delivery types
- Attempt live scrape; auto-fallback to local DB

### Agent 3 — Document Architect
**Role**: Documentation Officer  
**Backstory**: 12 years guiding applicants through documentation  
**Tools**: `document_checklist`  
**Responsibilities**:
- Generate personalised document checklist
- Adapt for age, profession, government status, name change
- Compile final bilingual (English + Bangla) report

---

## 💰 2026 Fee Schedule

| Pages | Validity | Regular | Express | Super Express |
|-------|----------|---------|---------|---------------|
| 48 | 5 years | BDT 4,025 | BDT 6,325 | BDT 8,625 |
| 48 | 10 years | BDT 5,750 | BDT 8,050 | BDT 10,350 |
| 64 | 5 years | BDT 6,325 | BDT 8,625 | BDT 12,075 |
| 64 | 10 years | BDT 8,050 | BDT 10,350 | BDT 13,800 |

*VAT is not applicable on Bangladesh passport fees.*

---

## 📋 Validation Rules

| Age | Allowed Validity | Required ID |
|-----|-----------------|-------------|
| < 18 (Minor) | 5 years only | Birth Registration + Parents' NID |
| 18–65 (Adult) | 5 or 10 years | National ID Card (NID) |
| > 65 (Senior) | 5 years only | National ID Card (NID) |

**Special Conditions:**
- 🏛️ Government employees → GO or NOC required
- 📝 Name change → Marriage Certificate or Gazette required
- 🚫 Adult without NID → Application rejected

---

## 🧪 Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage report
pytest tests/ -v --cov=. --cov-report=term-missing

# Run a specific test class
pytest tests/test_passport.py::TestFeeCalculation -v
```

---

## 📊 Example Output

```
🇧🇩 Amar Passport AI Agent — Passport Readiness Report

## Applicant Information
| Field | Details |
|-------|---------|
| Age | 28 years |
| Profession | Engineer |
| City | Dhaka |
| Page Count | 48 pages |
| Delivery | Regular |
| Validity | 10 years |

## Eligibility Assessment
✅ ELIGIBLE — Adult (18-65), NID verified, 10-year passport approved.

## Fee Breakdown
Total Fee: **BDT 5,750**
Pages: 48 | Validity: 10 years | Delivery: Regular

## Required Documents
1. Application Summary (MRP Form)
2. Payment Slip / Bank Challan
3. Passport-sized Photo (2 copies)
4. National ID Card (NID) — Original & Photocopy
5. IEB Membership Certificate

## Final Recommendation
✅ You are fully eligible to apply. Proceed to www.epassport.gov.bd
```

---

## 🌐 Data Sources

- **Bangladesh Department of Immigration and Passports (DIP)**: https://www.epassport.gov.bd
- **Fee Schedule**: Official 2026 Bangladesh e-Passport Fee Structure
- **Legal Basis**: Passport Act 1973 (amended 2011)

---

## 📝 License

MIT License — see [LICENSE](LICENSE) for details.

---

*Built with ❤️ for Bangladesh · Amar Passport AI Agent 🇧🇩*
