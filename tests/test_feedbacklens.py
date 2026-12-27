import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from feedbacklens.analyze import analyze
from feedbacklens.cli import main
from feedbacklens.evaluate import run_eval
from feedbacklens.export import to_html, to_json, to_markdown, to_text
from feedbacklens.ingest import Refusal, parse_feedback
from feedbacklens.redact import redact
from feedbacklens.sample import sample_json
from feedbacklens.sentiment import sentiment, urgency
from feedbacklens.themes import classify, discover_emergent


class IngestTests(unittest.TestCase):
    def test_rejects_non_finite_amounts_and_unusable_vote_counts(self):
        for field, value in [("mrr", "NaN"), ("mrr", "inf"), ("mrr", "1e400"),
                             ("votes", "Infinity"), ("votes", 2.25), ("votes", True)]:
            with self.subTest(field=field, value=value), self.assertRaises(Refusal):
                parse_feedback(json.dumps([{"text": "slow", field: value}]))
        with self.assertRaises(Refusal):
            parse_feedback("text,mrr\nfast,1e308\nslow,1e308\n")
        self.assertEqual(parse_feedback("text,votes\nfast,9007199254740993\n")[0].votes,
                         9007199254740993)

    def test_annual_amount_is_monthly_only_when_no_monthly_field(self):
        items = parse_feedback("text,arr,mrr\nslow,1200,\nfast,600,25\nnormal,480,0\n")
        self.assertEqual([item.monthly_revenue for item in items], [100, 25, 0])
        self.assertEqual(analyze(items).revenue_total, 125)

    def test_nested_bad_rows_report_positions(self):
        with self.assertRaises(Refusal) as caught:
            parse_feedback('{"feedback":[null,{"text":"fast"},7]}')
        self.assertEqual(caught.exception.problems,
                         ["row 1: expected an object", "row 3: expected an object"])

    def test_numeric_zero_is_an_id(self):
        with self.assertRaises(Refusal):
            parse_feedback('[{"id":0,"text":"first"},{"id":0,"text":"second"}]')

    def test_csv_aliases_and_types(self):
        items = parse_feedback(
            "date,plan,source,company,mrr,stars,comment\n"
            "2026-11-01,enterprise,support,Acme,2500,2,The price is expensive\n"
        )
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].segment, "enterprise")
        self.assertEqual(items[0].monthly_revenue, 2500)
        self.assertEqual(items[0].rating, 2)

    def test_json_list_and_lines(self):
        self.assertEqual(len(parse_feedback('[{"text": "slow loading"}]')), 1)
        self.assertEqual(len(parse_feedback('{"text": "slow"}\n{"text": "fast"}\n')), 2)

    def test_refusal_lists_every_problem(self):
        with self.assertRaises(Refusal) as caught:
            parse_feedback(json.dumps([
                {"rating": 9},
                {"text": "fine", "mrr": -1, "created_at": "soon"},
            ]))
        self.assertGreaterEqual(len(caught.exception.problems), 3)

    def test_duplicate_ids_refused(self):
        with self.assertRaises(Refusal):
            parse_feedback(json.dumps([
                {"id": "a", "text": "one"}, {"id": "a", "text": "two"},
            ]))

    def test_empty_input_refused(self):
        with self.assertRaises(Refusal):
            parse_feedback("   ")


class RedactionTests(unittest.TestCase):
    def test_metadata_in_reports_and_diagnostics(self):
        rows = [{"text": "Billing is broken", "id": f"id{i}@example.org",
                 "plan": "plan@example.org", "source": "source@example.org"}
                for i in range(2)]
        items = parse_feedback(json.dumps(rows))
        self.assertNotEqual(items[0].item_id, items[1].item_id)
        report = analyze(items)
        self.assertEqual(report.redactions, 6)
        for export in (to_text, to_markdown, to_html, to_json):
            self.assertNotIn("example.org", export(report))
        with self.assertRaises(Refusal) as caught:
            parse_feedback(json.dumps([rows[0], rows[0]]))
        self.assertNotIn("example.org", str(caught.exception))
        rows.append({"text": "Slow", "id": "fb-1"})
        self.assertEqual(len({i.item_id for i in parse_feedback(json.dumps(rows))}), 3)

    def test_contact_and_secret_shapes(self):
        text, count, kinds = redact(
            "mail me at a@b.example, call 415-555-0132, password=hunter2, "
            "see https://x.example/doc?token=abc123"
        )
        self.assertNotIn("a@b.example", text)
        self.assertNotIn("415-555-0132", text)
        self.assertNotIn("hunter2", text)
        self.assertNotIn("abc123", text)
        self.assertGreaterEqual(count, 4)
        self.assertIn("email", kinds)

    def test_valid_card_redacted_plain_number_kept(self):
        text, _, _ = redact("card 4242 4242 4242 4242 order 12345678")
        self.assertIn("[card]", text)
        self.assertIn("12345678", text)


class ScoringTests(unittest.TestCase):
    def test_seed_themes(self):
        self.assertEqual(classify("pricing per seat is expensive")[0], "pricing")
        self.assertEqual(classify("the dashboard export chart")[0], "reporting")
        self.assertEqual(classify("a quiet afternoon in the office"), [])

    def test_multi_theme_keeps_primary_first(self):
        themes = classify("the billing invoice export crashed and the error is broken")
        self.assertIn("reliability", themes)
        self.assertLessEqual(len(themes), 3)

    def test_emergent_discovery(self):
        found = discover_emergent([
            "offline mode for field teams without signal",
            "offline mode helps field teams on site",
            "offline mode for field teams in rural areas",
            "the cafeteria menu changed on friday",
        ])
        self.assertEqual(len(found), 3)
        self.assertTrue(all("offline" in name for name in found.values()))

    def test_sentiment_negation_and_rating(self):
        self.assertEqual(sentiment("not good, not fast")[1], "negative")
        self.assertEqual(sentiment("excellent and fast", 5)[1], "positive")
        self.assertEqual(sentiment("the meeting moved", 1)[1], "negative")

    def test_urgency_reasons(self):
        score, reasons = urgency("urgent, we will cancel, team is blocked", -0.6, 1)
        self.assertGreaterEqual(score, 80)
        self.assertIn("churn risk", reasons)
        self.assertIn("blocked work", reasons)


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.report = analyze(parse_feedback(sample_json()))

    def test_sample_shape(self):
        self.assertEqual(self.report.total, 40)
        self.assertEqual(self.report.themes[0].name, "pricing")
        self.assertEqual(self.report.unthemed, 0)
        self.assertEqual([row["period"] for row in self.report.trend],
                         ["2026-09", "2026-10", "2026-11"])

    def test_priority_order_and_reasons(self):
        priorities = [theme.priority for theme in self.report.themes]
        self.assertEqual(priorities, sorted(priorities, reverse=True))
        self.assertTrue(all(theme.priority_reasons for theme in self.report.themes))
        self.assertTrue(all(theme.action for theme in self.report.themes))

    def test_exports_carry_no_raw_contacts(self):
        for rendered in (to_text(self.report), to_markdown(self.report),
                         to_html(self.report), to_json(self.report)):
            self.assertNotIn("ops@meridian.example", rendered)
            self.assertNotIn("415-555-0132", rendered)
        self.assertIn("pricing", to_markdown(self.report))
        self.assertEqual(json.loads(to_json(self.report))["total"], 40)

    def test_html_escapes_feedback(self):
        report = analyze(parse_feedback(json.dumps([
            {"text": "<script>alert(1)</script> pricing is expensive"},
        ])))
        self.assertNotIn("<script>alert", to_html(report))

    def test_eval_gates_all_pass(self):
        gates = run_eval()
        failed = [name for name, ok, _ in gates if not ok]
        self.assertEqual(failed, [])

    def test_cli_demo_and_eval_exit_zero(self):
        self.assertEqual(main(["demo"]), 0)
        self.assertEqual(main(["eval"]), 0)


if __name__ == "__main__":
    unittest.main()
