# GrowthLens 🚀

**Business Growth & Digital Marketing Intelligence Platform**  
*Analyse. Strategize. Grow.*

GrowthLens helps small and medium-sized businesses understand their online presence, measure digital marketing performance, benchmark competitors, organize leads, optimize marketing budgets, and generate actionable growth strategies.

---

## Current Status: Phase 1–9 Complete

- **Phase 1 — Project Setup & Hybrid UI Shell:** Clean dark-sidebar + light SaaS workspace built with Streamlit and custom CSS (`components/theme.py`).
- **Phase 2 — Business Profile & SQLite Persistence:** Full CRUD management (`Create`, `Read`, `Update`, `Delete`), multi-business switching, URL/email/phone/budget validation, Indian Rupee (`₹`) formatting, and persistent storage in `data/growthlens.db` (starts empty by design).
- **Phase 3 — Dynamic Overview Dashboard & Monthly Metrics:** SQLite `monthly_metrics` & `traffic_sources` tables, manual metric logging, validated CSV bulk upload with downloadable template, MoM delta badges, CPL/ROAS summary strip, and interactive Plotly trend charts.
- **Phase 4 — Website & SEO Intelligence:** SSRF-safe live URL analyzer (`requests` + `beautifulsoup4`), weighted SEO Health Score (0–100) gauge, meta/heading/alt/canonical/OG checks, broken-link sampling, Problem → Suggestion fixes, SQLite audit history, and CSV export.
- **Phase 5 — Competitor Intelligence:** SQLite `competitors` table, live & batch SEO audits, side-by-side comparison matrix (`Your Business` vs rivals), Plotly SEO/content/social benchmark charts, keyword gap discovery, social comparison CSV import/template, automated takeaways, and CSV report export.
- **Phase 6 — Social Media Insights:** SQLite `social_posts` table across Instagram, Facebook, LinkedIn & YouTube, automatic Engagement Rate `(Likes+Comments+Shares)/Reach × 100`, manual post logging + bulk CSV import/template, Plotly trend/platform/content-type charts, top posts leaderboard, and CSV report export.
- **Phase 7 — Lead Management CRM:** SQLite `leads` table with pipeline stages (`New`, `Contacted`, `Interested`, `Converted`, `Lost`), follow-up date overdue/due-today reminders, quick stage updater, search/filters, edit/delete, Plotly stage & source conversion charts, and CSV import/template/export.
- **Phase 8 — Marketing Budget Optimizer:** SQLite `budget_items` table, automatic **CPC, CPA, CTR & ROAS** calculations, Planned vs Actual & ROAS benchmark Plotly charts, automated reallocation insights, interactive budget allocator sliders saved to SQLite, standalone ROI calculator, and CSV export.
- **Phase 9 — Marketing Strategy Generator:** Cross-module rule engine synthesizing live signals from all 7 previous areas, industry playbooks, Growth Readiness Score (0–100) gauge & pillar breakdown, prioritized recommendations, 30/90-day roadmap, SQLite history, and Markdown/CSV export.

---

## Project Structure

```text
GrowthLens/
├── app.py                     # Main Streamlit entry point, sidebar & router
├── requirements.txt           # Python dependencies
├── .streamlit/config.toml     # Theme & server defaults
├── database/
│   └── db.py                  # SQLite schema & CRUD (all Phase 2–9 tables)
├── components/
│   ├── theme.py               # Hybrid CSS theme (dark sidebar + light canvas)
│   ├── header.py              # Page header & pill badges
│   └── ui_cards.py            # KPI cards (with MoM deltas), hero & banner
├── views/
│   ├── dashboard.py           # Module 1: Dynamic Dashboard + Metrics & Traffic tabs
│   ├── business_profile.py    # Phase 2: Business Profile management UI
│   ├── seo_intelligence.py    # Module 2: Website & SEO Intelligence + History
│   ├── competitor_intelligence.py # Module 3: Competitor Benchmarks & Keyword Gaps
│   ├── social_media.py        # Module 4: Social Media Insights & Content Analytics
│   ├── lead_management.py     # Module 5: Lead Management CRM & Pipeline
│   ├── budget_optimizer.py    # Module 6: Budget Optimizer & ROI Calculator
│   ├── strategy_generator.py  # Module 7: Strategy Generator & 30/90-Day Roadmap
│   └── upcoming_module.py     # Roadmap preview page for Module 8 (Reports)
├── utils/
│   ├── modules.py             # Centralized 8-module & 10-phase catalog
│   ├── metrics.py             # KPI math, MoM deltas, CSV parser & template
│   ├── seo_analyzer.py        # SSRF-safe HTML SEO analyzer & link checker
│   ├── competitor_intel.py    # Keyword gaps, benchmarking, takeaways & social CSV
│   ├── social_analytics.py    # Social engagement math, breakdowns & CSV parser
│   ├── lead_utils.py          # CRM pipeline stats, follow-up alerts & CSV parser
│   ├── budget_utils.py        # CPC/CPA/CTR/ROAS math, allocator & reallocation rules
│   ├── strategy_engine.py     # Cross-module strategy generator & MD/CSV export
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
| 4 | Website & SEO Intelligence | Complete |
| 5 | Competitor Intelligence | Complete |
| 6 | Social Media Insights | Complete |
| 7 | Lead Management CRM | Complete |
| 8 | Marketing Budget Optimizer | Complete |
| 9 | Strategy Generator | Complete |
| 10 | Reports (PDF/CSV) + Testing + GitHub | Next |
