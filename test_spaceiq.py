"""Reproduce the checks with .venv/bin/python -m unittest -v."""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from model import MOTION, NO_LIGHT, evaluate
from prepare import prepare, save


class TestSpaceIQ(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.audit = prepare()

    def test_labels_and_cleaning(self):
        self.assertEqual(self.audit["raw_rows"], 10129)
        self.assertEqual(self.audit["gaps_over_90s"], 8)
        self.assertTrue(self.data.timestamp.is_monotonic_increasing)
        self.assertEqual(self.data.occupied.sum(), 1901)
        self.assertTrue((self.data.occupied == (self.data.people > 0)).all())

    def test_daytime(self):
        day = self.data[self.data.timestamp.dt.hour.between(9, 17)]
        self.assertEqual((len(day), day.occupied.sum()), (3182, 1505))

    def test_sql(self):
        with tempfile.TemporaryDirectory() as folder:
            hours = save(self.data, Path(folder))
            self.assertEqual(hours.readings.sum(), len(self.data))
            self.assertEqual(hours.occupied_readings.sum(), 1901)
            self.assertEqual(hours.loc[hours.occupied_percent.idxmax(), "hour"], "16")
            db = sqlite3.connect(Path(folder) / "spaceiq.sqlite")
            try:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM readings").fetchone()[0], 10129)
            finally:
                db.close()

    def test_chronological_comparison(self):
        trees, test, scores = evaluate(self.data)
        self.assertEqual(len(test), 2045)
        self.assertTrue((test.timestamp.dt.year == 2018).all())
        for tree in trees.values():
            self.assertFalse(set(tree.feature_names_in_) & {"people", "occupied", "timestamp"})
        self.assertEqual(scores.loc[MOTION, "Missed"], 59)
        self.assertEqual(scores.loc[NO_LIGHT, "Missed"], 13)
        self.assertEqual(scores.loc[NO_LIGHT, "False alarms"], 22)
