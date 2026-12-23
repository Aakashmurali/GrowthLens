# GrowthLens 🚀

**Business Growth & Digital Marketing Intelligence Platform**  
*Analyse. Strategize. Grow.*

GrowthLens is a full-stack Python & Streamlit portfolio platform that helps small and medium-sized businesses understand their online presence, measure digital marketing performance, benchmark competitors, analyze social media engagement, manage leads, optimize ad budgets, generate data-driven growth strategies, and export branded executive PDF/CSV reports.

> **Version:** `v1.0.0` — All 8 Modules & All 10 Development Phases Complete ✅

---

## Core Modules (All 8 Live)

| # | Module | Key Capabilities |
|---:|--------|------------------|
| 1 | **Business Overview Dashboard** | Live SQLite monthly metrics, MoM delta badges, CPL/ROAS summary, CSV bulk import, traffic sources filter, Plotly trend charts, budget split donut & profile readiness |
| 2 | **Website & SEO Intelligence** | SSRF-safe live URL analyzer (`requests` + `beautifulsoup4`), SEO Health Score (0–100) gauge, meta/heading/canonical/viewport/OG checks, missing alt text, broken-link sampling, Problem → Suggestion fixes, SQLite audit history & CSV export |
| 3 | **Competitor Intelligence** | SQLite competitor tracker, live & batch SEO audits, side-by-side benchmark matrix, SEO/content/social Plotly charts, keyword gap discovery, social CSV import/template & downloadable report |
| 4 | **Social Media Insights** | Instagram, Facebook, LinkedIn & YouTube post tracking, automatic Engagement Rate `(Likes+Comments+Shares)/Reach × 100`, manual logging + CSV import/template, trend/platform/content-type charts & top posts |
| 5 | **Lead Management CRM** | `New → Contacted → Interested → Converted → Lost` pipeline, overdue/due-today follow-up alerts, quick stage updater, search/filters, edit/delete, Plotly stage & source charts, CSV import/export |
| 6 | **Marketing Budget Optimizer** | Channel budget planner & actual spend tracker, automatic **CPC, CPA, CTR & ROAS** math, 3x target benchmark chart, reallocation insights, interactive 4-channel allocator saved to SQLite & standalone ROI calculator |
| 7 | **Marketing Strategy Generator** | Cross-module engine reading all 7 live data sources, industry playbooks, Growth Readiness Score (0–100) gauge, prioritized recommendations, 30/90-day roadmap, SQLite history & Markdown/CSV export |
| 8 | **Reports & Insights Center** | Selective **branded executive PDF report** (`ReportLab`), complete portable **CSV/ZIP data bundle**, individual CSV exports & executive summary preview |

Plus **Business Profile & Workspace** (Phase 2): multi-business SQLite CRUD with active profile switching preserved across restarts, URL/email/phone/budget validation, and Indian Rupee (`₹`) formatting. Starts with an **empty SQLite database by design** (`data/growthlens.db` is auto-created and gitignored).

---

## Tech Stack

- **Language:** Python 3.12+
- **Web App / UI:** Streamlit + custom hybrid CSS (dark slate sidebar + clean light SaaS workspace)
- **Data & Analytics:** Pandas, Plotly
- **SEO Web Analysis:** Requests, BeautifulSoup4 (with SSRF-safe public URL validation)
- **Database:** SQLite3 (9 relational tables with `FOREIGN KEY ... ON DELETE CASCADE`)
- **Reporting:** ReportLab (PDF), Python `zipfile` + CSV
- **Testing:** Python `unittest` + Streamlit `AppTest`

---

## Project Structure

```text
GrowthLens/
├── app.py                        # Main Streamlit entry point, sidebar & router
├── requirements.txt              # Python dependencies
├── .streamlit/config.toml        # Theme & server defaults
├── database/
│   └── db.py                     # SQLite schema & CRUD (all 9 relational tables)
├── components/
│   ├── theme.py                  # Hybrid CSS theme (dark sidebar + light canvas)
│   ├── header.py                 # Unified page header & pill badges
│   └── ui_cards.py               # KPI cards (with MoM deltas), hero & banner
├── views/
│   ├── dashboard.py              # Module 1: Dynamic Overview Dashboard
│   ├── business_profile.py       # Business Profile CRUD & switching
│   ├── seo_intelligence.py       # Module 2: Website & SEO Intelligence
│   ├── competitor_intelligence.py# Module 3: Competitor Intelligence
│   ├── social_media.py           # Module 4: Social Media Insights
│   ├── lead_management.py        # Module 5: Lead Management CRM
│   ├── budget_optimizer.py       # Module 6: Marketing Budget Optimizer
│   ├── strategy_generator.py     # Module 7: Strategy Generator
│   ├── reports_insights.py       # Module 8: Reports & Exports (PDF/CSV/ZIP)
│   └── upcoming_module.py        # Legacy fallback view
├── utils/
│   ├── modules.py                # Centralized module & roadmap catalog
│   ├── metrics.py                # Dashboard KPI math & CSV parser
│   ├── seo_analyzer.py           # SSRF-safe HTML SEO analyzer & link checker
│   ├── competitor_intel.py       # Keyword gaps, benchmarks & social CSV parser
│   ├── social_analytics.py       # Engagement math, breakdowns & CSV parser
│   ├── lead_utils.py             # CRM stats, follow-up alerts & CSV parser
│   ├── budget_utils.py           # CPC/CPA/CTR/ROAS math & reallocation rules
│   ├── strategy_engine.py        # Cross-module strategy generator & MD/CSV export
│   ├── report_generator.py       # ReportLab executive PDF & ZIP bundle builder
│   └── validators.py             # Validation, INR formatter & completeness
├── tests/
│   └── test_growthlens.py        # Automated unit, DB, PDF/ZIP & AppTest suite
└── data/
    └── .gitkeep                  # growthlens.db auto-created locally (gitignored)
```

---

## Run Locally

```bash
git clone https://github.com/Aakashmurali/GrowthLens.git
cd GrowthLens
python -m venv .venv
```

**Windows (PowerShell):**
```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

**Mac / Linux:**
```bash
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

---

## Run Automated Tests

```bash
python -m unittest discover -s tests -v
```

*(All tests run against temporary SQLite databases, leaving `data/growthlens.db` completely untouched.)*

---

## 10-Phase Development Roadmap

| Phase | Milestone | Status |
|------:|-----------|--------|
| 1 | Project setup + Hybrid UI Shell | Complete |
| 2 | Business Profile + SQLite | Complete |
| 3 | Dynamic Overview Dashboard | Complete |
| 4 | Website & SEO Intelligence | Complete |
| 5 | Competitor Intelligence | Complete |
| 6 | Social Media Insights | Complete |
| 7 | Lead Management CRM | Complete |
| 8 | Marketing Budget Optimizer | Complete |
| 9 | Strategy Generator | Complete |
| 10 | Reports (PDF/CSV) + Testing + GitHub Polish | Complete |

---

## Interview Introduction

> "GrowthLens is a Business Growth and Digital Marketing Intelligence Platform developed using Python and Streamlit. It helps small and medium-sized businesses understand their digital marketing performance and identify growth opportunities through modules for website SEO analysis, competitor intelligence, social media analytics, lead management CRM, marketing budget optimization, strategy generation, and executive PDF/CSV reporting. The platform persists business data in SQLite, computes key marketing KPIs (Engagement Rate, Conversion Rate, CPL, CPC, CPA, CTR, ROAS), and delivers actionable recommendations through interactive Plotly dashboards and downloadable reports."
