"""Comprehensive automated test suite for GrowthLens v1.0.

Uses temporary SQLite databases so ``data/growthlens.db`` is never modified.
Run with: python -m unittest discover -s tests -v
"""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import database.db as db
from utils.budget_utils import (
    compute_budget_summary,
    compute_cpa,
    compute_cpc,
    compute_ctr,
    compute_roas,
    generate_starter_plan,
    suggest_reallocation,
)
from utils.competitor_intel import (
    compute_engagement_rate,
    compute_keyword_gaps,
    generate_social_comparison_template_csv,
    parse_competitor_social_csv,
)
from utils.lead_utils import (
    compute_lead_summary,
    generate_leads_csv_template,
    get_follow_up_alerts,
    parse_leads_csv,
    validate_lead_payload,
)
from utils.metrics import (
    compute_conversion_rate,
    compute_dashboard_summary,
    generate_sample_metrics_csv,
    parse_monthly_metrics_csv,
)
from utils.report_generator import build_csv_bundle_zip, build_pdf_report
from utils.seo_analyzer import analyze_html, is_safe_public_url
from utils.social_analytics import (
    compute_social_engagement_rate,
    compute_social_summary,
    generate_social_csv_template,
    parse_social_csv,
)
from utils.strategy_engine import generate_growth_strategy, strategy_to_markdown
from utils.validators import (
    compute_profile_completeness,
    format_inr,
    normalize_url,
    validate_business_payload,
)


class GrowthLensTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_db = Path(self._tmpdir.name) / "test_growthlens.db"
        db.init_db(self.tmp_db)

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def _seed_full_business(self) -> int:
        bid = db.create_business(
            {
                "name": "Fashion Hub & Co <Dindigul>",
                "industry": "Clothing & Apparel",
                "location": "Dindigul",
                "website_url": "fashionhub.in",
                "target_audience": "18-35 age shoppers",
                "monthly_budget": 15000,
                "primary_goal": "Increase Website Sales & Conversions",
                "instagram_handle": "@fashionhub.dgl",
                "contact_email": "hello@fashionhub.in",
            },
            db_path=self.tmp_db,
        )
        m_rows, _ = parse_monthly_metrics_csv(generate_sample_metrics_csv())
        db.bulk_upsert_monthly_metrics(bid, m_rows, db_path=self.tmp_db)
        db.upsert_traffic_source(bid, "2026-12", "Organic Search (Google)", 5200, 160, db_path=self.tmp_db)

        good_html = (
            "<html><head>"
            "<title>Fashion Hub Dindigul | Modern Clothing & Ethnic Wear</title>"
            "<meta name='description' content='Shop cotton shirts, silk sarees, and festive collections in Dindigul with fast delivery.'>"
            "<meta name='viewport' content='width=device-width, initial-scale=1.0'>"
            "<link rel='canonical' href='https://fashionhub.in/'>"
            "<meta property='og:title' content='Fashion Hub'>"
            "<meta property='og:description' content='Clothing store'>"
            "<meta property='og:image' content='https://fashionhub.in/og.jpg'>"
            "</head><body><h1>Fashion Hub Dindigul</h1><h2>Shirts</h2><h2>Sarees</h2>"
            "<img src='/1.jpg' alt='Cotton shirts'><p>" + ("fashion boutique clothing " * 110) + "</p></body></html>"
        )
        audit = analyze_html("https://fashionhub.in", good_html, 200, 290, links_checked=2)
        db.save_seo_audit(bid, audit, db_path=self.tmp_db)

        cid = db.add_competitor(bid, {"name": "Rival Styles & More", "website_url": "https://rival.example"}, db_path=self.tmp_db)
        db.save_competitor_seo_snapshot(cid, audit, ["dindigul", "bridal", "silk", "kurtis"], db_path=self.tmp_db)
        db.update_competitor_social_metrics(
            cid,
            {"social_platform": "Instagram", "followers": 12000, "avg_reach": 10000, "avg_engagements": 800, "posting_frequency_weekly": 4},
            db_path=self.tmp_db,
        )

        s_rows, _ = parse_social_csv(generate_social_csv_template())
        db.bulk_add_social_posts(bid, s_rows, db_path=self.tmp_db)

        l_rows, _ = parse_leads_csv(generate_leads_csv_template())
        db.bulk_add_leads(bid, l_rows, db_path=self.tmp_db)

        db.upsert_budget_item(
            bid,
            {"month": "2026-12", "platform": "Google Ads", "planned_budget": 6000, "actual_spend": 5000, "impressions": 25000, "clicks": 500, "conversions": 20, "revenue": 20000},
            db_path=self.tmp_db,
        )
        db.upsert_budget_item(
            bid,
            {"month": "2026-12", "platform": "Meta Ads", "planned_budget": 5000, "actual_spend": 5000, "impressions": 40000, "clicks": 400, "conversions": 5, "revenue": 6000},
            db_path=self.tmp_db,
        )
        return bid

    def test_validators_and_formatting(self) -> None:
        self.assertEqual(format_inr(15000), "₹15,000")
        self.assertEqual(format_inr(125000), "₹1,25,000")
        self.assertEqual(normalize_url("fashionhub.in"), "https://fashionhub.in")
        self.assertTrue(validate_business_payload({"name": "X", "industry": "", "location": "", "monthly_budget": -10}))
        score, _, _ = compute_profile_completeness({"name": "Fashion Hub", "industry": "Clothing", "location": "Dindigul"})
        self.assertEqual(score, 30)

    def test_metrics_and_csv_parser(self) -> None:
        self.assertEqual(compute_conversion_rate(386, 12450), 3.1)
        rows, errs = parse_monthly_metrics_csv(generate_sample_metrics_csv())
        self.assertFalse(errs)
        self.assertEqual(len(rows), 3)
        summary = compute_dashboard_summary(rows)
        self.assertTrue(summary["has_data"])
        self.assertGreater(summary["overall_roas"], 3.0)

    def test_seo_ssrf_guard_and_analyzer(self) -> None:
        for blocked in ("http://localhost:8501", "http://127.0.0.1", "http://169.254.169.254", "http://10.0.0.1", "file:///etc/passwd"):
            safe, _ = is_safe_public_url(blocked)
            self.assertFalse(safe, f"Should block {blocked}")
        res = analyze_html("http://example.com", "<html><body><img src='/a.jpg'></body></html>", 200, 900)
        self.assertLess(res["seo_score"], 25)

    def test_competitor_social_lead_budget_math(self) -> None:
        self.assertEqual(compute_engagement_rate(800, 10000), 8.0)
        self.assertEqual(compute_social_engagement_rate(800, 10000), 8.0)
        self.assertEqual(compute_roas(20000, 5000), 4.0)
        self.assertEqual(compute_cpc(5000, 500), 10.0)
        self.assertEqual(compute_cpa(5000, 20), 250.0)
        self.assertEqual(compute_ctr(500, 25000), 2.0)

        plan = generate_starter_plan(15000)
        self.assertEqual([int(p["amount"]) for p in plan], [6000, 5000, 2000, 2000])

        comp_rows, comp_errs = parse_competitor_social_csv(generate_social_comparison_template_csv())
        self.assertFalse(comp_errs)
        self.assertEqual(len(comp_rows), 2)

        gaps = compute_keyword_gaps(["dindigul"], [{"name": "A", "keywords": ["dindigul", "bridal"]}])
        self.assertEqual(gaps["gap_keywords"][0]["keyword"], "bridal")

        self.assertFalse(validate_lead_payload({"name": "Priya", "status": "New", "email": "p@example.com", "phone": "9876543210"}))
        overdue, due_today = get_follow_up_alerts([{"status": "New", "follow_up_date": "2026-12-01"}], today=date(2026, 12, 23))
        self.assertEqual(len(overdue), 1)
        self.assertEqual(len(due_today), 0)

    def test_end_to_end_pdf_zip_strategy_and_cascade(self) -> None:
        bid = self._seed_full_business()
        biz = db.get_active_business(db_path=self.tmp_db)
        metrics = db.get_monthly_metrics(bid, db_path=self.tmp_db)
        traffic = db.get_traffic_sources(bid, db_path=self.tmp_db)
        audits = db.get_seo_audits(bid, db_path=self.tmp_db)
        comps = db.get_competitors(bid, db_path=self.tmp_db)
        posts = db.get_social_posts(bid, db_path=self.tmp_db)
        leads = db.get_leads(bid, db_path=self.tmp_db)
        budgets = db.get_budget_items(bid, db_path=self.tmp_db)

        # Strategy
        strat = generate_growth_strategy(biz, metrics, audits, comps, posts, leads, budgets)
        self.assertGreater(strat["growth_score"], 40)
        self.assertIn("# ", strategy_to_markdown(strat))
        db.save_strategy(bid, strat, db_path=self.tmp_db)
        strategies = db.get_strategies(bid, db_path=self.tmp_db)
        self.assertEqual(len(strategies), 1)

        # PDF report (special chars < > & in business name must NOT crash ReportLab)
        pdf_bytes = build_pdf_report(biz, metrics, traffic, audits, comps, posts, leads, budgets, strategies)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertGreater(len(pdf_bytes), 4000)

        # ZIP CSV bundle
        zip_bytes = build_csv_bundle_zip(biz, metrics, traffic, audits, comps, posts, leads, budgets, strategies)
        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
            names = set(zf.namelist())
        for expected in (
            "business_profile.csv",
            "monthly_metrics.csv",
            "traffic_sources.csv",
            "seo_audits.csv",
            "competitors.csv",
            "social_posts.csv",
            "leads.csv",
            "budget_items.csv",
            "latest_strategy_actions.csv",
            "README.txt",
        ):
            self.assertIn(expected, names)

        # Budget reallocation suggestions
        bs = compute_budget_summary(budgets, target_budget=15000)
        tips = suggest_reallocation(bs["platform_rows"])
        self.assertTrue(any("Scale Up" in t["action"] for t in tips))

        # Foreign key cascade across ALL tables
        self.assertTrue(db.delete_business(bid, db_path=self.tmp_db))
        self.assertEqual(db.get_monthly_metrics(bid, db_path=self.tmp_db), [])
        self.assertEqual(db.get_traffic_sources(bid, db_path=self.tmp_db), [])
        self.assertEqual(db.get_seo_audits(bid, db_path=self.tmp_db), [])
        self.assertEqual(db.get_competitors(bid, db_path=self.tmp_db), [])
        self.assertEqual(db.get_social_posts(bid, db_path=self.tmp_db), [])
        self.assertEqual(db.get_leads(bid, db_path=self.tmp_db), [])
        self.assertEqual(db.get_budget_items(bid, db_path=self.tmp_db), [])
        self.assertEqual(db.get_strategies(bid, db_path=self.tmp_db), [])

    def test_streamlit_all_pages_render_empty_and_populated(self) -> None:
        from streamlit.testing.v1 import AppTest

        page_keys = [
            "dashboard",
            "business_profile",
            "seo_intelligence",
            "competitor_intelligence",
            "social_media",
            "lead_management",
            "budget_optimizer",
            "strategy_generator",
            "reports_insights",
        ]

        # Empty DB smoke test across all 9 routes
        orig_conn = db.get_connection
        with mock.patch.object(db, "get_connection", side_effect=lambda db_path=self.tmp_db: orig_conn(self.tmp_db)):
            at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=20)
            at.run()
            self.assertFalse(at.exception, f"Empty dashboard failed: {at.exception}")
            for key in page_keys:
                at.button(key=f"nav_{key}").click().run()
                self.assertFalse(at.exception, f"Empty {key} failed: {at.exception}")

            # Populated DB smoke test across all 9 routes
            self._seed_full_business()
            at_pop = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=20)
            at_pop.run()
            self.assertFalse(at_pop.exception, f"Populated dashboard failed: {at_pop.exception}")
            for key in page_keys:
                at_pop.button(key=f"nav_{key}").click().run()
                self.assertFalse(at_pop.exception, f"Populated {key} failed: {at_pop.exception}")


if __name__ == "__main__":
    unittest.main()
