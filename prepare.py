"""Lesson 2. Make a smaller, tidy table, then save it as CSV and SQLite."""

import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "data" / "Occupancy_Estimation.csv"
OUTPUT = ROOT / "output"

HOURLY_SQL = """
SELECT strftime('%H', timestamp) AS hour,
       COUNT(*) AS readings,
       SUM(occupied) AS occupied_readings,
       ROUND(100.0 * AVG(occupied), 2) AS occupied_percent
FROM readings
GROUP BY hour
ORDER BY hour
"""


def prepare(file=SOURCE):
    raw = pd.read_csv(file)
    clean = raw.drop_duplicates().dropna().copy()
    if clean.empty:
        raise ValueError("No complete readings were found.")
    counts = clean["Room_Occupancy_Count"]
    if not counts.isin([0, 1, 2, 3]).all():
        raise ValueError("This project expects a headcount from 0 to 3.")

    # Dates in this dataset use year/month/day. Do not fill the gaps with zeros.
    timestamp = pd.to_datetime(clean["Date"] + " " + clean["Time"], format="%Y/%m/%d %H:%M:%S")
    if timestamp.duplicated().any():
        raise ValueError("Different readings have the same timestamp. Check the CSV.")

    # Four sensor nodes measure the same room. Use the average for each signal.
    def average(signal):
        columns = [f"S{i}_{signal}" for i in range(1, 5)]
        return clean[columns].mean(axis=1).round(4)

    data = (
        pd.DataFrame(
            {
                "timestamp": timestamp,
                "light_lux": average("Light"),
                "temperature_c": average("Temp"),
                "sound_v": average("Sound"),  # Amplifier voltage, not decibels.
                "motion": clean[["S6_PIR", "S7_PIR"]].max(axis=1),
                "co2_ppm": clean["S5_CO2"],
                "people": counts,
                "occupied": (counts > 0).astype(int),
            }
        )
        .sort_values("timestamp")
        .reset_index(drop=True)
    )

    gaps = data["timestamp"].diff().dt.total_seconds()
    audit = {
        "raw_rows": len(raw),
        "missing_cells": int(raw.isna().sum().sum()),
        "duplicate_rows": int(raw.duplicated().sum()),
        "gaps_over_90s": int((gaps > 90).sum()),
    }
    return data, audit


def save(data, output=OUTPUT):
    output.mkdir(parents=True, exist_ok=True)
    data.to_csv(output / "readings.csv", index=False)
    # Only replace our own generated table. Keep the original CSV unchanged.
    db = sqlite3.connect(output / "spaceiq.sqlite")
    try:
        data.to_sql("readings", db, index=False, if_exists="replace")
        hourly = pd.read_sql_query(HOURLY_SQL, db)
    finally:
        db.close()
    hourly.to_csv(output / "hourly.csv", index=False)
    return hourly


if __name__ == "__main__":
    data, audit = prepare()
    print("Quality checks:", audit)
    print(save(data).to_string(index=False))
    print("Saved clean data and SQL summary in", OUTPUT)
