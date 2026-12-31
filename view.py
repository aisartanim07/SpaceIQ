"""Display helpers. The data work stays in prepare.py and model.py."""

from base64 import b64encode

import altair as alt
import streamlit as st
from prepare import ROOT


def art(name):
    content = (ROOT / "assets" / f"{name}.svg").read_bytes()
    return "data:image/svg+xml;base64," + b64encode(content).decode()


def header(names):
    st.html(ROOT / "style.css")
    left, right = st.columns([3.4, 1], vertical_alignment="center")
    with left:
        st.html(f"""<div class="topbar"><div class="brand"><img class="symbol" src="{art("symbol")}" alt="">SpaceIQ</div>
        <div class="divider"></div>Workplace planning<span class="tag">Office scenarios</span></div>""")
    with right:
        return st.selectbox(
            "Office profile",
            names,
            format_func=lambda name: f"{name} office",
            label_visibility="collapsed",
            help="Switching profiles resets the office inputs and uploaded file. All profiles are fictional.",
        )


def heading(title, subtitle=""):
    st.html(f'<div class="row-title">{title}</div><div class="small">{subtitle}</div>')


def note(message):
    st.html(f'<div class="note">{message}</div>')


def cards(items):
    parts = [
        f'<div class="kpi"><div class="kpi-label">{label}</div>'
        f'<strong>{number}</strong><div class="small">{caption}</div></div>'
        for label, number, caption in items
    ]
    st.html('<div class="kpi-grid">' + "".join(parts) + "</div>")


def breakdown(sample):
    counts = sample["people"].value_counts().reindex(range(4), fill_value=0)
    colors = ["#ccdcd9", "#82c8b2", "#278f7f", "#054e48"]
    names = ["Empty", "1 person", "2 people", "3 people"]
    bar, rows = "", ""
    for i, count in counts.items():
        share = count / len(sample)
        if count:
            bar += f'<div style="flex:{count};background:{colors[i]}"></div>'
        rows += f"""<div class="legend"><span class="dot" style="background:{colors[i]}"></span>
             {names[i]}<span class="num">{count:,}</span>
             <span class="pct">{share:.1%}</span></div>"""
    st.html(f'<div class="rail">{bar}</div>{rows}')


def plot(hours):
    # Omit hours without readings. Bars in soft gray represent empty readings.
    base = alt.Chart(hours).encode(
        x=alt.X(
            "hour:O", title=None, axis=alt.Axis(labelAngle=0, labelPadding=9, labelOverlap=True)
        ),
        tooltip=[
            alt.Tooltip("hour:O", title="Hour starting"),
            alt.Tooltip("share:Q", title="Occupied", format=".1%"),
            alt.Tooltip("count:Q", title="Readings", format=","),
        ],
    )
    grid = base.mark_bar(color="#edf2f1", cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        y=alt.datum(1.0)
    )
    bars = base.mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        y=alt.Y(
            "share:Q",
            title=None,
            scale=alt.Scale(domain=[0, 1]),
            axis=alt.Axis(format=".0%", values=[0, 0.25, 0.5, 0.75, 1], labelPadding=8),
        ),
        color=alt.condition("datum.peak", alt.value("#084e47"), alt.value("#26a78b")),
    )
    chart = (
        (grid + bars)
        .properties(height=207)
        .configure_view(stroke=None)
        .configure_axis(
            ticks=False, domain=False, grid=False, labelColor="#56716f", labelFontSize=11
        )
        .configure(background="transparent")
    )
    st.altair_chart(
        chart,
        theme=None,
        width="stretch",
        alt="Fraction of occupied readings by recorded hour, from 0 to 100 percent.",
    )


def footer():
    st.html("""<div class="source">SpaceIQ &nbsp; / &nbsp; Room sensor data from Singh &amp; Chaudhari (2018),
    <a href="https://doi.org/10.24432/C5P605" target="_blank">UCI Room Occupancy Estimation</a>
    &nbsp; · &nbsp; <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank">CC BY 4.0</a>
    &nbsp; · &nbsp; Sensor averages and occupancy groups derived for this project.</div>""")
