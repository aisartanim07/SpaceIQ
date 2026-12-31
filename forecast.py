"""Predict weekday attendance using aggregate peak counts only."""

from datetime import timedelta

import pandas as pd
from planning import desks_for
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error


def read_history(source):
    frame = pd.read_csv(source)
    if set(frame.columns) != {"date", "peak_people"}:
        raise ValueError("Use only date and peak_people columns, without names or IDs.")
    frame["date"] = pd.to_datetime(frame.date, format="%Y-%m-%d", errors="coerce")
    count = pd.to_numeric(frame.peak_people, errors="coerce")
    if frame.date.isna().any() or frame.date.duplicated().any():
        raise ValueError("Use one unique YYYY-MM-DD date per row.")
    if (frame.date.dt.dayofweek > 4).any():
        raise ValueError("This version expects Monday to Friday readings only.")
    if not (count.between(0, 100000) & (count % 1 == 0)).all():
        raise ValueError("Use whole counts between 0 and 100,000.")
    if len(frame) < 30 or len(frame) > 5000:
        raise ValueError("Supply 30 to 5,000 weekdays, with one peak count per date.")
    frame["peak_people"] = count.astype(int)
    frame = frame.sort_values("date").reset_index(drop=True)
    if set(frame.date.iloc[:-10].dt.dayofweek) != set(range(5)):
        raise ValueError(
            "Include all five weekdays in the training rows before the last ten dates."
        )
    return frame


def estimate(train, dates):
    # One column per weekday. Each fitted value is the weekday's mean headcount.
    def weekdays(days):
        return pd.get_dummies(days.dt.dayofweek, dtype=int).reindex(columns=range(5), fill_value=0)

    model = LinearRegression(fit_intercept=False)
    model.fit(weekdays(train.date), train.peak_people)
    # Remove tiny numerical errors before rounding exact halves to the nearest even count.
    return model.predict(weekdays(dates)).round(8).round().astype(int)


def forecast(history, reserve):
    train = history.iloc[:-10]
    check = history.iloc[-10:].copy()
    check["weekday_model"] = estimate(train, check.date)
    check["flat_average"] = round(train.peak_people.mean())
    errors = {
        name: mean_absolute_error(check.peak_people, check[name])
        for name in ["weekday_model", "flat_average"]
    }
    last_day = history.date.iloc[-1].date()
    week = [last_day + timedelta(days=n) for n in range(1, 8)]
    days = pd.to_datetime([day for day in week if day.weekday() < 5])
    future = pd.DataFrame({"date": days, "weekday": days.day_name()})
    future["people"] = estimate(history, future.date)
    future["desks"] = [desks_for(n, reserve) for n in future.people]
    return future, check, errors
