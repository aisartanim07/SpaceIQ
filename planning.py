"""Desk arithmetic and whole-floor planning. The inputs are assumptions."""

from itertools import combinations
from math import ceil


def inr(value):
    """Group whole rupees using Indian commas."""
    text = str(int(value))
    last = text[-3:]
    head = text[:-3]
    while head:
        last = head[-2:] + "," + last
        head = head[:-2]
    return "₹" + last


def desks_for(people, reserve):
    return ceil(people * (100 + reserve) / 100)


def office_plan(people, reserve, floors):
    """Each tuple is (number of desks, monthly rent). The list is small, so try all subsets."""
    required = desks_for(people, reserve)
    total = sum(size for size, cost in floors)
    current_cost = sum(cost for size, cost in floors)
    ids = tuple(range(len(floors)))
    options = []
    for length in range(len(floors) + 1):
        for group in combinations(ids, length):
            desks = sum(floors[i][0] for i in group)
            cost = sum(floors[i][1] for i in group)
            if desks >= required:
                options.append((cost, desks, group))
    # If nothing fits, keep all floors and show unmet demand separately.
    cost, retained, keep = min(options) if options else (current_cost, total, ids)
    rows = []
    remaining_people = people
    remaining_reserve = required - people
    for i, (size, rent) in enumerate(floors):
        available = size if i in keep else 0
        seating = min(remaining_people, available)
        extra = min(remaining_reserve, available - seating)
        remaining_people -= seating
        remaining_reserve -= extra
        rows.append(
            {
                "Floor": i + 1,
                "Capacity": size,
                "People": seating,
                "Reserve": extra,
                "Spare retained": available - seating - extra,
                "Release at renewal": size - available,
                "Rent INR": rent,
                "Retained rent INR": rent if available else 0,
            }
        )
    return {
        "people": people,
        "required": required,
        "reserve": required - people,
        "capacity": total,
        "gap": total - required,
        "keep": keep,
        "retained": retained,
        "floors": rows,
        "current_cost": current_cost,
        "cost": cost,
        "saving": current_cost - cost,
        "feasible": bool(options),
        "unseated": remaining_people,
        "unfilled": remaining_reserve,
    }


def from_percent(staff, percent, reserve, floors):
    return office_plan(ceil(staff * percent / 100), reserve, floors)


def max_rate(staff, reserve, capacity):
    """Greatest whole attendance percentage that meets the desk target."""
    max_people = capacity * 100 // (100 + reserve)
    return min(100, max_people * 100 // staff)
