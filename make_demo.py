"""Build three reproducible, fictional attendance histories."""

from random import Random

import pandas as pd
from scenarios import DATA, OFFICES


def create_demo(city="Chennai"):
    settings = {
        "Chennai": (42, [245, 315, 340, 295, 190], 25),
        "Bengaluru": (90, [211, 255, 240, 249, 155], 20),
        "Hyderabad": (526, [175, 198, 208, 220, 140], 16),
    }
    seed, typical, spread = settings[city]
    rng = Random(seed)
    days = pd.date_range("2026-06-01", periods=84, freq="D")
    days = days[days.dayofweek < 5]
    peaks = [typical[d.dayofweek] + rng.randint(-spread, spread) for d in days]
    return pd.DataFrame({"date": days, "peak_people": peaks})


if __name__ == "__main__":
    for city, params in OFFICES.items():
        create_demo(city).to_csv(DATA / params["file"], index=False)
