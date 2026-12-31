"""Decision brief for the selected office. All numbers use the same two plans as the PDF."""

import streamlit as st
from planning import inr
from report import pdf_bytes
from view import cards, heading, note


def show_comparison(info):
    manual = info["manual"]
    forecast = info["predicted"]
    rows = [
        ("Peak people", "people"),
        ("Reserve desks", "reserve"),
        ("Total desks needed", "required"),
        ("Floors kept", "keep"),
        ("Monthly rent", "cost"),
        ("Monthly reduction", "saving"),
    ]

    def describe(plan, key):
        if key == "keep":
            return str(len(plan[key]))
        if key in ("cost", "saving"):
            return inr(plan[key])
        return f"{plan[key]:,}"

    body = "".join(
        f'<div class="comp"><span>{name}</span><span>{describe(manual, key)}</span><b>{describe(forecast, key)}</b></div>'
        for name, key in rows
    )
    st.html(
        f'<div class="comp labels"><span>Measure</span><span>Manual</span><b>Forecast</b></div>{body}'
    )


def chart(future, capacity):
    top = max(1, int(future.desks.max()), capacity)
    html = ""
    for row in future.itertuples():
        html += f"""<div class="dayrow">
        <span>{row.date:%a %d}</span>
        <div class="track" title="{row.people} people and {row.desks - row.people} reserve desks">
          <div class="actual" style="width:{100 * row.people / top}%"></div>
          <div class="more" style="width:{100 * (row.desks - row.people) / top}%"></div>
          <div class="cap" style="left:calc({100 * capacity / top}% - 1px)"></div>
        </div><b>{row.desks:,}</b></div>"""
    st.html(f"""<div class="daybox">{html}</div><div class="keys">
        <span><i class="dot actual"></i> People</span><span><i class="dot more"></i> Reserve</span>
        <span><i class="mark"></i> {capacity:,} desks available</span></div>""")


def show_brief(info):
    model = info["predicted"]
    manual = info["manual"]
    peak = info["peak"]
    future = info["future"]
    cap = model["capacity"]
    a, b = st.columns([3.6, 1.2], vertical_alignment="center")
    with a:
        st.html(f"""<div class="eyebrow">{info["city"]} &nbsp; / &nbsp; {info["source"]} &nbsp; / &nbsp; Forecast decision</div>
          <div class="decision">{info["title"]}</div>
          <div class="reason">{info["explanation"]}</div>""")
    with b:
        st.download_button(
            "Download PDF",
            pdf_bytes(info),
            file_name=f"SpaceIQ-{info['city']}.pdf",
            mime="application/pdf",
            type="primary",
            icon=":material/download:",
            width="stretch",
        )
    cards(
        [
            ("Forecast peak", f"{model['people']:,}", f"{peak.date:%A, %d %b}"),
            (
                "Desks needed",
                f"{model['required']:,}",
                f"Includes {model['reserve']:,} reserve desks",
            ),
            (
                "Spare desks" if model["feasible"] else "Desk shortage",
                f"{abs(model['gap']):,}",
                f"Against {cap:,} existing desks",
            ),
            ("Monthly reduction", inr(model["saving"]), "If floors can be released"),
        ]
    )
    a, b = st.columns([1.1, 1])
    with a, st.container(key="card_demand"):
        heading(
            "Five-day desk demand",
            f"{future.date.min():%d %b %Y} – {future.date.max():%d %b %Y} · Includes {info['reserve']}% reserve",
        )
        chart(future, cap)
    with b, st.container(key="card_side"):
        heading(
            "Two ways to plan",
            f"Manual estimate uses {info['share']}% of {info['staff']:,} employees.",
        )
        show_comparison(info)
    difference = model["required"] - manual["retained"]
    if difference > 0:
        note(
            f"<b>What if we followed the manual plan?</b> &nbsp; Its {manual['retained']:,} desks would leave a shortage of {difference:,} against the forecast target. "
            f"Of that gap, {max(0, model['people'] - manual['retained']):,} desks are for people and {min(difference, model['reserve']):,} for the reserve."
        )
    else:
        note(
            f"<b>The manual plan fits the forecast.</b> &nbsp; It would leave {-difference:,} desks beyond the forecast reserve. Compare the monthly rent for each option above."
        )
    st.caption(
        "Change employee assumptions, floor sizes and rent in Desk planner. Replace the simulated history in Attendance forecast. "
        "Rents are examples. Lease changes, costs and projected demand require independent verification."
    )
