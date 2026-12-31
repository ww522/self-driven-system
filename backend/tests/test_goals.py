import unittest
from datetime import date
from app import goal_rules
from app.goal_models import GoalCreate


class GoalRuleTests(unittest.TestCase):
    def test_calendar_precision_and_clear(self):
        for value, precision, expected in [
            ("2028-02-01", "month", "2028-02-29"),
            ("2030-10-01", "quarter", "2030-12-31"),
            ("2026-12-31", "day", "2026-12-31"),
        ]:
            with self.subTest(precision=precision):
                fields = goal_rules.normalize_dates({"target_date": value, "target_precision": precision})
                self.assertEqual(fields["target_date"], expected)
        current = {"start_date": "2026-01-01", "target_date": "2026-12-31", "target_precision": "quarter"}
        self.assertIsNone(goal_rules.normalize_dates({"target_precision": "none"}, current)["target_date"])
        self.assertEqual(goal_rules.normalize_dates({"target_date": None}, current)["target_precision"], "none")
        with self.assertRaises(ValueError):
            goal_rules.normalize_dates({"start_date": "2027-01-01"}, current)

    def test_time_ratio_and_empty_progress(self):
        goal = {"start_date": "2026-12-31", "target_date": "2027-01-02", "status": "active"}
        for on_date, expected in [(date(2026, 12, 1), 0), (date(2027, 1, 1), 0.5), (date(2028, 1, 1), 1)]:
            result = goal_rules.derived(goal, [{"status": "done"}, {"status": "skipped"}], on_date)
            self.assertEqual(result["time_ratio"], expected)
            self.assertEqual(result["progress"], {"done": 1, "total": 1, "ratio": 1})
        self.assertIsNone(goal_rules.derived(goal, [], date(2027, 1, 1))["pace"])
        goal["target_date"] = goal["start_date"]
        self.assertIsNone(goal_rules.derived(goal, [], date(2027, 1, 1))["time_ratio"])

    def test_no_valid_nodes_does_not_achieve(self):
        value = goal_rules.progress([{"status": "skipped"}])
        self.assertEqual(value, {"done": 0, "total": 0, "ratio": 0})
        self.assertEqual(goal_rules.node_driven_status("planned", value), "planned")
