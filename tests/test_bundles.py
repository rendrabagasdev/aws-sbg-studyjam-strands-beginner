"""Tes offline untuk data contoh November 2026 dan kasus batas."""

import json
import unittest
from unittest.mock import patch

from agent.agent import build_agent
from tools.my_tool import suggest_bundles


class BundleTests(unittest.TestCase):
    def test_strands_invocation(self):
        with patch.dict("os.environ", LLM_API_KEY="offline", LLM_BASE_URL="http://localhost"):
            agent = build_agent()
        result = agent.tool.suggest_bundles(limit=1)
        self.assertEqual(result["status"], "success")
        data = json.loads(result["content"][0]["text"])
        self.assertEqual(data["total_member_orders"], 78)
        self.assertEqual(data["bundles"], [{
            "prices_rp": {"Ayam Bakar Kecap": 28000, "Wedang Jahe": 10000},
            "regular_total_rp": 38000,
            "orders_together": 14,
            "distinct_members": 7,
            "percent_of_all_orders": 17.95,
        }])

    def test_budget_and_categories(self):
        result = suggest_bundles(max_price=23000, food_and_drink=True, limit=1)
        best = result["bundles"][0]
        self.assertEqual(best["prices_rp"], {"Bakso Sapi": 15000, "Es Jeruk": 8000})
        self.assertEqual(best["orders_together"], 8)
        self.assertEqual(suggest_bundles(max_price=1000)["bundles"], [])

    def test_dish_filter_and_tie_break(self):
        first, second = suggest_bundles("  SOTO ", limit=2)["bundles"]
        self.assertEqual(first["orders_together"], second["orders_together"])
        self.assertGreater(first["distinct_members"], second["distinct_members"])
        self.assertIn("Soto Ayam", first["prices_rp"])
        self.assertIn("Soto Ayam", second["prices_rp"])

    def test_clarification_and_invalid_input(self):
        self.assertIn("Ayam Bakar Kecap", suggest_bundles("ayam")["choices"])
        self.assertIn("tidak ditemukan", suggest_bundles("Pizza")["message"])
        self.assertIn("message", suggest_bundles(limit=0))
        self.assertIn("message", suggest_bundles(max_price=-1))

    @patch("tools.my_tool.MEMBERS_FILE")
    def test_count_receipts_once_and_skip_other_months(self, member_file):
        items = [{"name": "Es Jeruk", "qty": 3}, {"name": "Bakso Sapi", "qty": 1}]
        orders = [
            {"date": "2026-11-01", "items": items + items},
            {"date": "2026-11-30", "items": items},
            {"date": "2026-12-01", "items": items},
            {"date": "2026-11-15", "items": items[:1]},
        ]
        data = {
            "program": {"period": {"from": "2026-11-01", "to": "2026-11-30"}},
            "members": [{"member_id": "A", "transactions": orders}],
        }
        member_file.read_text.return_value = json.dumps(data)
        result = suggest_bundles()
        self.assertEqual(result["total_member_orders"], 3)
        self.assertEqual(len(result["bundles"]), 1)
        pair = result["bundles"][0]
        self.assertEqual(pair["orders_together"], 2)
        self.assertEqual(pair["distinct_members"], 1)
        self.assertEqual(pair["percent_of_all_orders"], 66.67)
        data["members"] = []
        member_file.read_text.return_value = json.dumps(data)
        self.assertEqual(suggest_bundles()["bundles"], [])
