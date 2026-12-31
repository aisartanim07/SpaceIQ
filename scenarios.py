"""Independent fictional office examples. All prices are illustrative monthly INR."""

from pathlib import Path

from planning import from_percent, office_plan

DATA = Path(__file__).parent / "data"
OFFICES = {
    "Chennai": {
        "staff": 500,
        "share": 50,
        "floors": [(100, 500000)] * 4,
        "file": "demo_attendance.csv",
    },
    "Bengaluru": {
        "staff": 420,
        "share": 75,
        "floors": [(120, 585000), (90, 470000), (100, 515000), (60, 325000)],
        "file": "demo_bengaluru.csv",
    },
    "Hyderabad": {
        "staff": 300,
        "share": 60,
        "floors": [(85, 375000), (80, 330000), (65, 285000)],
        "file": "demo_hyderabad.csv",
    },
}


def compare(city, source, staff, share, reserve, floors, future, errors):
    """Calculate both plans even when the user is looking at only one of them."""
    peak = future.loc[future.people.idxmax()]
    manual = from_percent(staff, share, reserve, floors)
    predicted = office_plan(int(peak.people), reserve, floors)
    kept = len(predicted["keep"])
    total = len(floors)
    if not predicted["feasible"]:
        title = f"Capacity falls short by {-predicted['gap']:,} desks"
        if predicted["unseated"]:
            explanation = f"{predicted['unseated']:,} people would have no seat. The reserve also needs {predicted['unfilled']:,} desks."
        else:
            explanation = f"All {predicted['people']:,} people can sit, but the reserve is short by {predicted['unfilled']:,} desks."
    elif kept == total:
        title = f"Keep all {total} floors" if total > 1 else "Keep the one floor"
        smallest = min(size for size, _ in floors)
        remaining = predicted["capacity"] - smallest
        explanation = f"Giving up the smallest floor leaves {remaining:,} desks. That is {predicted['required'] - remaining:,} below the forecast target including reserve."
    else:
        title = (
            f"Keep {kept} of {total} floors" if total > 1 else "No floor needed in this scenario"
        )
        removed = ", ".join(str(i + 1) for i in range(total) if i not in predicted["keep"])
        explanation = f"Floors eligible for release at renewal include {removed}. The remaining {predicted['retained']:,} desks cover the forecast with {predicted['retained'] - predicted['required']:,} to spare."
    return {
        "city": city,
        "source": source,
        "staff": staff,
        "share": share,
        "reserve": reserve,
        "floors": floors,
        "future": future,
        "peak": peak,
        "manual": manual,
        "predicted": predicted,
        "errors": errors,
        "title": title,
        "explanation": explanation,
    }
