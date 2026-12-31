"""Release checks for the dashboard entry point and consistent tie rounding."""

import unittest
from pathlib import Path

from forecast import forecast, read_history
from scenarios import DATA, OFFICES
from streamlit.testing.v1 import AppTest


class ReleaseTests(unittest.TestCase):
    def test_half_counts(self):
        history = read_history(DATA / OFFICES["Hyderabad"]["file"])
        future, check, errors = forecast(history, 10)
        self.assertEqual(future.people.tolist(), [174, 198, 206, 224, 139])
        self.assertEqual(check.weekday_model.iloc[0], 178)
        self.assertAlmostEqual(errors["weekday_model"], 11.8)

    def test_entrypoint_without_launcher(self):
        app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=30).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.tabs), 6)
        self.assertIn("Keep all 4 floors", str([x.proto.body for x in app.get("html")]))
