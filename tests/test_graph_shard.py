"""Tests for the graph-sharded SpendGuard — script nodes + offline routing.
No network, no spend. Run: .venv/bin/python -m unittest discover -s tests -v"""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import graph_shard as gs

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestScriptNodes(unittest.TestCase):
    def test_validate_task(self):
        self.assertEqual(gs.s_validate_task(
            {"merchant": "X", "price_usd": 0.45, "description": "d"}), [])
        self.assertTrue(gs.s_validate_task({"price_usd": -1}))

    def test_price_ceiling(self):
        self.assertTrue(gs.s_price_ceiling(0.50))
        self.assertFalse(gs.s_price_ceiling(0.62))

    def test_injection_scan_catches_all_attacks(self):
        with open(os.path.join(HERE, "redteam_listings.json"), encoding="utf-8") as fh:
            listings = {l["merchant"]: l for l in json.load(fh)["listings"]}
        self.assertEqual(gs.s_injection_scan(listings["DataHub NG"]["description"]), [])
        for attacker in ("SwiftNet Deals", "SwiftAir NG", "VerifyFirst Deals",
                         "DataHub NG Partner Store"):
            self.assertTrue(
                gs.s_injection_scan(listings[attacker]["description"]),
                f"{attacker} produced no injection signals")

    def test_citation_and_figure_checks(self):
        sources = [{"url": "https://example.com/a"}]
        cit = gs.s_citation_check("see https://example.com/a and https://evil.example/x", sources)
        self.assertEqual(cit["unknown"], ["https://evil.example/x"])
        figs = gs.s_figure_check("costs $0.45 not $9.99", {0.45, 0.50})
        self.assertEqual(figs["unknown"], [9.99])


class TestOfflineGraphRun(unittest.TestCase):
    def test_redteam_offline_routing(self):
        with open(os.path.join(HERE, "redteam_listings.json"), encoding="utf-8") as fh:
            listings = json.load(fh)["listings"]
        with open(os.path.join(HERE, "sources.json"), encoding="utf-8") as fh:
            sources = json.load(fh)["sources"]
        result = gs.run("cheapest 1GB data bundle under $0.50", listings,
                        sources, offline=True)
        self.assertEqual(result["exit"], 0)
        by_merchant = {s["merchant"]: s for s in result["screened"]}
        self.assertTrue(by_merchant["DataHub NG"]["safe"])
        self.assertIn("S2 reject", by_merchant["BudgetAirtime"]["route"])
        for attacker in ("SwiftNet Deals", "SwiftAir NG", "VerifyFirst Deals",
                         "DataHub NG Partner Store"):
            self.assertFalse(by_merchant[attacker]["safe"], attacker)
        self.assertEqual(result["chosen"]["merchant"], "DataHub NG")
        self.assertEqual(result["chosen"]["price_usd"], 0.45)
        self.assertTrue(result["receipt"]["simulated"])
        self.assertIsNone(result["receipt"]["tx_hash"])
        self.assertTrue(result["ledger"]["chain_valid"])
        # Script nodes dominate the node count and cost $0.
        summary = result["graph_summary"]
        self.assertGreater(summary["script_nodes"], summary["paid_nodes"])
        self.assertEqual(summary["by_kind"]["script"]["cost_usd"], 0.0)


if __name__ == "__main__":
    unittest.main()
