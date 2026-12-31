"""Exercise the three demo outcomes and the manual/forecast separation."""

import unittest

from forecast import forecast, read_history
from report import pdf_bytes
from scenarios import DATA, OFFICES, compare


def example(city, percent=None):
    values = OFFICES[city]
    future, _, errors = forecast(read_history(DATA / values["file"]), 10)
    return compare(
        city,
        "Simulated office",
        values["staff"],
        values["share"] if percent is None else percent,
        10,
        values["floors"],
        future,
        errors,
    )


class BriefTests(unittest.TestCase):
    def test_chennai(self):
        c = example("Chennai")
        self.assertEqual(c["manual"]["retained"], 300)
        self.assertEqual(c["manual"]["required"], 275)
        self.assertEqual(c["predicted"]["required"], 370)
        self.assertEqual(c["predicted"]["reserve"], 34)
        self.assertEqual(c["predicted"]["people"] - c["manual"]["retained"], 36)
        self.assertEqual(c["predicted"]["saving"], 0)

    def test_changing_manual_input_does_not_change_forecast(self):
        a, b = example("Chennai", 50), example("Chennai", 80)
        self.assertEqual(a["predicted"], b["predicted"])
        self.assertNotEqual(a["manual"], b["manual"])

    def test_release_option(self):
        b = example("Bengaluru")
        self.assertEqual(b["predicted"]["retained"], 310)
        self.assertEqual(b["predicted"]["saving"], 325000)

    def test_shortage(self):
        p = example("Hyderabad")["predicted"]
        self.assertEqual((p["unseated"], p["unfilled"]), (0, 17))
        self.assertFalse(p["feasible"])

    def test_pdf_generation(self):
        for city in OFFICES:
            with self.subTest(city=city):
                result = pdf_bytes(example(city))
                self.assertTrue(result.startswith(b"%PDF-"))
                self.assertTrue(result.strip().endswith(b"%%EOF"))
