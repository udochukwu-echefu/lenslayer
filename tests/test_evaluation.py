import json
import unittest
from pathlib import Path

from evaluation import aggregate, evaluate_case


class EvaluationTests(unittest.TestCase):
    def test_fixture_passes_grounding_gate(self):
        fixture = json.loads(
            (Path(__file__).parents[1] / "evaluation_fixtures" / "synthetic_lease.json").read_text()
        )
        result = evaluate_case(fixture)
        self.assertEqual(result["quote_support"], 1.0)
        self.assertEqual(result["expected_risk_recall"], 1.0)
        self.assertTrue(aggregate([result])["passed"])

    def test_empty_quotes_cannot_ground_a_finding(self):
        for quote in ("   ", "[L1]", "[PAGE 2]"):
            with self.subTest(quote=quote):
                result = evaluate_case({"source_text": "A lease", "analysis": {
                    "key_terms": [{"citation": "Line 1", "quote": quote}]
                }})
                self.assertEqual(result["citation_coverage"], 0.0)
                self.assertEqual(result["quote_support"], 0.0)
                self.assertEqual(result["unsupported_quotes"], [quote])

    def test_expected_phrases_use_the_same_normalization_as_findings(self):
        case = {"expected_risk_phrases": ["Early  Termination"], "analysis": {
            "risk_assessment": [{"title": "early [L5] termination"}]
        }}
        self.assertEqual(evaluate_case(case)["expected_risk_recall"], 1.0)
        with self.assertRaises(ValueError):
            evaluate_case({**case, "expected_risk_phrases": ["[L5]"]})

    def test_unsupported_quote_is_reported(self):
        case = {
            "source_text": "The agreement starts today.",
            "analysis": {
                "contract_type": "Agreement",
                "executive_summary": "Summary",
                "overall_attention": "Low",
                "risk_assessment": [
                    {"title": "Invented", "citation": "Line 1", "quote": "This text does not exist"}
                ],
                "missing_protections": [],
                "negotiation_priorities": [],
                "obligations": [],
                "uncertainties": [],
            },
        }
        result = evaluate_case(case)
        self.assertEqual(result["quote_support"], 0.0)
        self.assertEqual(result["unsupported_quotes"], ["This text does not exist"])


if __name__ == "__main__":
    unittest.main()
