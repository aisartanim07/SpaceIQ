import unittest
from io import StringIO
from pathlib import Path

from forecast import forecast, read_history
from planning import from_percent, inr, max_rate, office_plan

FLOORS = [(100, 500000)] * 4


class OfficeTests(unittest.TestCase):
    def test_original_example(self):
        p = from_percent(500, 65, 10, FLOORS)
        self.assertEqual((p["people"], p["reserve"], p["required"], p["gap"]), (325, 33, 358, 42))
        self.assertEqual(p["saving"], 0)
        self.assertEqual(inr(p["cost"]), "₹20,00,000")

    def test_move_one_floor(self):
        p = from_percent(500, 50, 10, FLOORS)
        self.assertEqual((p["required"], p["retained"], p["saving"]), (275, 300, 500000))
        self.assertEqual(sum(r["Spare retained"] for r in p["floors"]), 25)

    def test_expensive_small_floor(self):
        p = office_plan(150, 0, [(150, 600000), (100, 200000), (100, 200000)])
        self.assertEqual(p["keep"], (1, 2))

    def test_limits(self):
        self.assertEqual(max_rate(500, 10, 400), 72)
        for rate, gap in [(72, 4), (73, -2), (80, -40)]:
            p = from_percent(500, rate, 10, FLOORS)
            self.assertEqual(p["gap"], gap)
            self.assertEqual(p["unseated"], 0)
        self.assertEqual(from_percent(500, 90, 10, FLOORS)["unseated"], 50)

    def test_totals(self):
        for pct in range(101):
            p = from_percent(500, pct, 10, FLOORS)
            for row in p["floors"]:
                self.assertEqual(
                    row["Capacity"],
                    sum(
                        row[c]
                        for c in ["People", "Reserve", "Spare retained", "Release at renewal"]
                    ),
                )
            self.assertEqual(p["unseated"] + p["unfilled"], max(0, -p["gap"]))

    def test_forecast(self):
        df = read_history(Path(__file__).parent / "data" / "demo_attendance.csv")
        future, check, scores = forecast(df, 10)
        self.assertEqual(len(future), 5)
        self.assertTrue(future.date.min() > df.date.max())
        self.assertEqual(future.desks.max(), 370)
        self.assertEqual(len(check), 10)
        self.assertAlmostEqual(scores["weekday_model"], 12.2)
        df.loc[df.index[-10:], "peak_people"] = 0
        self.assertEqual(forecast(df, 10)[1].weekday_model.tolist(), check.weekday_model.tolist())

    def test_bad_input(self):
        for text in [
            "date,people\n2026-08-17,200",
            "date,peak_people\n2026-08-17,-1",
            "date,peak_people\n2026-08-17,5\n2026-08-17,6",
        ]:
            with self.assertRaises(ValueError):
                read_history(StringIO(text))
