"""Lesson 1. Run this file first. It only reads the original CSV."""

from pathlib import Path

import pandas as pd

# One row = one sensor reading, with a person manually recording the headcount.
file = Path(__file__).parent / "data" / "Occupancy_Estimation.csv"
df = pd.read_csv(file)

print("Rows and columns:", df.shape)
print("Missing values:", df.isna().sum().sum())
print("Duplicate rows:", df.duplicated().sum())

# Start with only three columns. Change 5 to 10 to see more readings.
print(df[["Date", "Time", "Room_Occupancy_Count"]].head(5))

# True counts as 1 and False counts as 0, so the mean is the occupied share.
people = df["Room_Occupancy_Count"]
occupied = people > 0
print("\nReadings by number of people:")
print(people.value_counts().sort_index().to_string())
print(f"Someone present: {occupied.sum():,} of {len(df):,} readings ({occupied.mean():.2%})")

# Try this next: How many readings had at least two people?
# print((people >= 2).sum())
