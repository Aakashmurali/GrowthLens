# GrowthLens 🚀

**Business Growth & Digital Marketing Intelligence Platform**  
*Analyse. Strategize. Grow.*

GrowthLens helps small and medium-sized businesses understand their online presence, measure digital marketing performance, benchmark competitors, organize leads, optimize marketing budgets, and generate actionable growth strategies.

---

## Current Status: Phase 1, Phase 2 & Phase 3 Complete

- **Phase 1 — Project Setup & Hybrid UI Shell:** Clean dark-sidebar + light SaaS workspace built with Streamlit and custom CSS (`components/theme.py`).
- **Phase 2 — Business Profile & SQLite Persistence:** Full CRUD management (`Create`, `Read`, `Update`, `Delete`), multi-business switching, URL/email/phone/budget validation, Indian Rupee (`₹`) formatting, and persistent storage in `data/growthlens.db` (starts empty by design).
- **Phase 3 — Dynamic Overview Dashboard & Monthly Metrics:** SQLite `monthly_metrics` & `traffic_sources` tables, manual metric logging, validated CSV bulk upload with downloadable template, MoM delta badges, CPL/ROAS summary strip, and interactive Plotly trend charts (Visitors & Leads, Spend vs Revenue, Conversion Rate, Traffic Sources).

---

## Project Structure

```text
GrowthLens/
├── app.py                     # Main Streamlit entry point, sidebar & router
├── requirements.txt           # Python dependencies
├── .streamlit/config.toml     # Theme & server defaults
├── database/
│   └── db.py                  # SQLite schema & CRUD (businesses, metrics, traffic)
├── components/
│   ├── theme.py               # Hybrid CSS theme (dark sidebar + light canvas)
│   ├── header.py              # Page header & pill badges
│   └── ui_cards.py            # KPI cards (with MoM deltas), hero & banner
├── views/
│   ├── dashboard.py           # Module 1: Dynamic Dashboard + Metrics & Traffic tabs
│   ├── business_profile.py    # Phase 2: Business Profile management UI
│   └── upcoming_module.py     # Roadmap preview pages for Modules 2–8
├── utils/
│   ├── modules.py             # Centralized 8-module & 10-phase catalog
│   ├── metrics.py             # KPI math, MoM deltas, CSV parser & template
│   └── validators.py          # Input validation, INR formatting & completeness
└── data/
    └── growthlens.db          # Auto-created local SQLite database (gitignored)
```

---

## Run Locally

```bash
cd GrowthLens
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

---

## 10-Phase Development Roadmap

| Phase | Milestone | Status |
|------:|-----------|--------|
| 1 | Project setup + Hybrid UI Shell | Complete |
| 2 | Business Profile + SQLite | Complete |
| 3 | Dynamic Overview Dashboard | Complete |
| 4 | Website & SEO Intelligence | Next |
| 5 | Competitor Intelligence | Upcoming |
| 6 | Social Media Insights | Upcoming |
| 7 | Lead Management CRM | Upcoming |
| 8 | Marketing Budget Optimizer | Upcoming |
| 9 | Strategy Generator | Upcoming |
| 10 | Reports (PDF/CSV) + Testing + GitHub | Upcoming |
