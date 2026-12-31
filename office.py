"""The two office tabs. Keep planning decisions independent of the room experiment."""

from math import ceil

import pandas as pd
import streamlit as st
from brief import show_brief
from forecast import forecast, read_history
from planning import from_percent, inr, max_rate, office_plan
from scenarios import DATA, OFFICES, compare
from view import cards, heading, note


def floor_settings(city, defaults):
    with st.expander("Edit floor capacity and rent"):
        st.caption(
            "Each floor is a separate lease. Adjust these fictional monthly rents to test a scenario."
        )
        number = st.number_input("Number of floors", 1, 8, len(defaults), key=city + "count")
        floors = []
        for i in range(1, number + 1):
            initial_size, initial_rent = defaults[i - 1] if i <= len(defaults) else (100, 500000)
            left, right = st.columns(2)
            size = left.number_input(
                f"Floor {i} desks", 1, 10000, initial_size, key=f"{city}_size_{i}"
            )
            price = right.number_input(
                f"Floor {i} monthly rent (₹)",
                0,
                100000000,
                initial_rent,
                step=10000,
                key=f"{city}_rent_{i}",
            )
            floors.append((size, price))
    return floors


def future_demand(reserve, capacity, city):
    demo = DATA / OFFICES[city]["file"]
    heading(
        "Five weekdays ahead",
        "An estimate of the peak number of people expected in the office each day.",
    )
    with st.container(key="card_history"):
        left, right = st.columns([1.45, 1])
        with left:
            upload = st.file_uploader(
                "Optional attendance CSV", type=["csv"], max_upload_size=1, key=city + "history"
            )
        with right:
            st.caption(
                "One count per weekday. Include at least 30 dates and only the date and peak_people columns. Leave out employee details."
            )
            st.download_button(
                "Get example CSV", demo.read_bytes(), "demo_attendance.csv", "text/csv"
            )
        source = "Simulated office" if upload is None else "Uploaded attendance"
        if upload:
            upload.seek(0)
        try:
            history = read_history(demo if upload is None else upload)
        except (ValueError, UnicodeError, pd.errors.ParserError, OverflowError) as error:
            st.error(f"Please check the CSV. {str(error)[:220]}")
            return None, source, None
        st.caption(
            f"{source} · {len(history)} weekdays · {history.date.min():%d %b %Y} to {history.date.max():%d %b %Y}. "
            "This data is separate from the one-room sensor study."
        )
    future, check, errors = forecast(history, reserve)
    peak = future.loc[future.people.idxmax()]
    cards(
        [
            ("Busiest weekday", str(peak.weekday), f"{peak.date:%d %b %Y}"),
            ("Peak people", f"{peak.people:,}", "Weekday estimate"),
            ("Desks needed", f"{peak.desks:,}", f"With a {reserve}% reserve"),
            ("Mean absolute error", f"{errors['weekday_model']:.1f}", "People per test date"),
        ]
    )
    with st.container(key="card_future"):
        heading("Expected demand", f"{source} · Next five weekdays after the final date in the CSV")
        report = future.copy()
        report["date"] = report.date.dt.strftime("%d %b %Y")
        report["Desk balance"] = capacity - report.desks
        report.columns = ["Date", "Day", "Expected people", "Desks with reserve", "Desk balance"]
        st.dataframe(report, hide_index=True, width="stretch")
        st.caption(
            f"Desk balance uses the {capacity:,} available desks in Desk planner. Negative numbers indicate a shortage."
        )
        st.download_button(
            "Download forecast",
            report.assign(Source=source).to_csv(index=False),
            "attendance_forecast.csv",
            "text/csv",
        )
    note(
        f"<b>How well did the model do?</b> &nbsp; On the final ten dates, the weekday model missed by "
        f"{errors['weekday_model']:.1f} people per day on average. A single average for every weekday missed by "
        f"{errors['flat_average']:.1f}. Lower is better."
    )
    with st.expander("How the forecast works"):
        st.write(
            "Linear regression learns a separate average for each weekday from the earlier records. We set aside the last ten dates to measure errors, then fit again on all historical rows for the forecast. "
            "The demo has a weekday pattern built in. It cannot establish real office performance. Holidays, policy changes and special events are excluded from the model."
        )
        st.dataframe(check, hide_index=True, width="stretch")
    st.caption("To test the busiest forecast day, open Desk planner and select Forecast peak.")
    return future, source, errors


def floor_chart(plan):
    with st.container(key="card_floors"):
        heading("Seating by floor", "One possible seating arrangement after renewal")
        parts = [
            ("People", "#08786a"),
            ("Reserve", "#e6ac4e"),
            ("Spare retained", "#cddbd9"),
            ("Release at renewal", "#8f85d8"),
        ]
        legend = "".join(
            f'<span><i class="dot" style="background:{color}"></i> {name}</span>'
            for name, color in parts
        )
        bars = ""
        for row in plan["floors"]:
            track = "".join(
                f'<div title="{name} · {row[name]}" style="background:{color};width:{100 * row[name] / row["Capacity"]}%"></div>'
                for name, color in parts
                if row[name]
            )
            caption = (
                "Release"
                if row["Release at renewal"]
                else f"{row['People'] + row['Reserve']:,} / {row['Capacity']:,}"
            )
            bars += f'<div class="floorrow"><span>Floor {row["Floor"]}</span><div class="floortrack">{track}</div><span>{caption}</span></div>'
        st.html(f'<div class="keys">{legend}</div>{bars}')
        st.caption("Each bar represents one floor. Figures include reserved desks.")
        with st.expander("Show all floor numbers"):
            st.dataframe(pd.DataFrame(plan["floors"]), hide_index=True, width="stretch")


def costs(plan):
    with st.container(key="card_rent"):
        heading("Rent at renewal", "Illustrative amounts in Indian rupees")
        rows = [
            ("Current monthly rent", inr(plan["current_cost"])),
            ("Retained floor rent", inr(plan["cost"])),
            ("Monthly reduction", inr(plan["saving"])),
            ("Annual reduction", inr(12 * plan["saving"])),
        ]
        st.html(
            "".join(
                f'<div class="legend">{label}<span class="num">{number}</span></div>'
                for label, number in rows
            )
        )
        if plan["feasible"]:
            st.caption(
                "Gross potential savings assume whole floors can be released at renewal. Moving costs, fees and taxes are excluded."
            )
        else:
            st.caption(
                "Every floor is retained. The cost of additional desks is unknown and excluded."
            )


def office(planner_tab, forecast_tab, brief_tab, city):
    config = OFFICES[city]
    with planner_tab:
        heading(
            "Desk planner",
            "The controls below set both columns in the Decision brief. Plan from selects the detailed floor plan on this tab.",
        )
        floors = floor_settings(city, config["floors"])
        capacity = sum(size for size, _ in floors)
        with st.container(key="card_controls"):
            a, b, c = st.columns([1, 1.35, 1.35])
            with a:
                staff = st.number_input("Employees", 1, 100000, config["staff"], key=city + "staff")
            with b:
                share = st.slider(
                    "Peak attendance (%)", 0, 100, config["share"], key=city + "percent"
                )
            with c:
                reserve = st.slider("Extra desks (%)", 0, 50, 10, key=city + "reserve")
            switch = st.radio(
                "Plan from",
                ["Attendance slider", "Forecast peak"],
                horizontal=True,
                index=1,
                key=city + "mode",
            )
    with forecast_tab:
        future, source, errors = future_demand(reserve, capacity, city)
    peak = None
    with brief_tab:
        if future is None:
            st.warning(
                "Choose a valid CSV in Attendance forecast or clear the uploaded file to use demo data."
            )
        else:
            info = compare(city, source, staff, share, reserve, floors, future, errors)
            peak = info["peak"]
            show_brief(info)
    with planner_tab:
        if switch == "Forecast peak":
            if peak is None:
                st.warning("Check your CSV under Attendance forecast or select Attendance slider.")
                return
            people = int(peak.people)
            scenario = f"{source} · {peak.date:%d %b %Y}"
            st.caption(
                f"Using {scenario}. The forecast supplies the headcount directly. The percentage slider and employee count only affect manual scenarios."
            )
        else:
            people = ceil(staff * share / 100)
            scenario = f"Manual · {staff} employees at {share}%"
        plan = office_plan(people, reserve, floors)
        gap = plan["gap"]
        cards(
            [
                ("Desks needed", f"{plan['required']:,}", f"Of {capacity:,} available"),
                ("Peak attendance", f"{people:,}", "Expected people"),
                ("Reserve", f"{plan['reserve']:,}", f"Extra desks at {reserve}%"),
                (
                    "Spare desks" if gap >= 0 else "Desk shortage",
                    f"{abs(gap):,}",
                    "After the reserve",
                ),
            ]
        )
        release = [str(i + 1) for i in range(len(floors)) if i not in plan["keep"]]
        if gap < 0:
            st.warning(
                f"The office falls short by {-gap:,} desks. {plan['unseated']:,} expected attendees would lack a desk and {plan['unfilled']:,} reserve desks would be missing."
                if plan["unseated"]
                else f"Everyone has a seat. The reserve is short by {plan['unfilled']:,} desks."
            )
        elif release:
            note(
                "<b>Renewal option</b> &nbsp; Floors available to release under these assumptions — "
                + ", ".join(release)
                + f". The retained space still has {plan['retained']:,} desks."
            )
        else:
            note(
                f"<b>Keep every floor.</b> &nbsp; Spare desks after the reserve amount to {gap:,}. Releasing the smallest floor would remove {min(f[0] for f in floors):,} desks. Rent stays the same."
            )
        x, y = st.columns([1.42, 1])
        with x:
            floor_chart(plan)
        with y:
            costs(plan)
        with st.container(key="card_scenarios"):
            limit = max_rate(staff, reserve, capacity)
            heading(
                "What if more employees come in?",
                f"With {staff:,} employees and {reserve}% reserve, {limit}% is the highest whole attendance percentage that fits.",
            )
            scenarios = []
            for rate in sorted({50, 65, 80, share, limit, min(100, limit + 1)}):
                s = from_percent(staff, rate, reserve, floors)
                scenarios.append(
                    {
                        "Attendance": f"{rate}%",
                        "People": s["people"],
                        "Desks needed": s["required"],
                        "Desk balance": s["gap"],
                        "Floors retained": len(s["keep"]),
                        "Monthly reduction": inr(s["saving"]),
                    }
                )
            st.dataframe(pd.DataFrame(scenarios), hide_index=True, width="stretch")
            st.caption(
                "These comparisons use the manual employee count. We try every floor combination and pick the lowest rent that covers demand. The model assumes flexible seating and interchangeable floors."
            )
        export = pd.DataFrame(plan["floors"]).assign(
            Office=city,
            Scenario=scenario,
            Reserve_percent=reserve,
            Total_needed=plan["required"],
            Desk_balance=gap,
            Floor_monthly_reduction_INR=lambda d: d["Rent INR"] - d["Retained rent INR"],
        )
        st.download_button(
            "Download floor plan as CSV",
            export.to_csv(index=False),
            "office_plan.csv",
            "text/csv",
            icon=":material/download:",
        )
