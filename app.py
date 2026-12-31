"""SpaceIQ. Open with python -m streamlit run app.py"""

import pandas as pd
import streamlit as st
from model import FEATURES, MOTION, NO_LIGHT, evaluate
from office import office
from prepare import HOURLY_SQL, SOURCE, prepare
from scenarios import OFFICES
from view import breakdown, cards, footer, header, heading, note, plot

st.set_page_config(page_title="SpaceIQ | Workplace planning", layout="wide")


@st.cache_data
def load(file_modified):
    data, audit = prepare()
    models, test, scores = evaluate(data)
    return data, audit, models, test, scores


data, audit, models, test, scores = load(SOURCE.stat().st_mtime_ns)
city = header(list(OFFICES))
brief_tab, planner, forecast_tab, overview, lab, records = st.tabs(
    [
        "Decision brief",
        "Desk planner",
        "Attendance forecast",
        "Room overview",
        "Model lab",
        "Data & SQL",
    ]
)
office(planner, forecast_tab, brief_tab, city)

with overview:
    title, dates, times = st.columns([2.3, 1.15, 1.3], vertical_alignment="bottom")
    with title:
        heading(
            "Room usage",
            "Independent UCI study · One test room · 7 sensor nodes · Dec 2017 to Jan 2018",
        )
    with dates:
        days = data.timestamp.dt.strftime("%d %b %Y")
        day = st.selectbox("Recorded date", ["All dates", *days.unique()])
    with times:
        window = st.selectbox("Hours", ["All hours", "09:00 – 18:00", "Outside 09:00 – 18:00"])

    sample = data if day == "All dates" else data[days == day]
    daytime = sample.timestamp.dt.hour.between(9, 17)
    if window != "All hours":
        sample = sample[daytime if window.startswith("09") else ~daytime]

    if sample.empty:
        st.info("No readings match these filters. Choose another date or time range.")
    else:
        hours = (
            sample.groupby(sample.timestamp.dt.hour)["occupied"]
            .agg(share="mean", count="size")
            .rename_axis("hour")
            .reset_index()
        )
        peak = hours.loc[hours.share.idxmax()]
        hours["peak"] = (hours.share == peak.share) & (hours.share > 0)
        hours["hour"] = hours["hour"].map(lambda h: f"{h:02d}")
        peak_text = f"{int(peak.hour):02d}:00" if peak.share > 0 else "—"
        peak_detail = (
            f"{peak.share:.1%} occupied" + (" · first tied hour" if hours.peak.sum() > 1 else "")
            if peak.share > 0
            else "No occupied readings"
        )
        present = int(sample.occupied.sum())
        empty = len(sample) - present
        empty_label = "empty reading" if empty == 1 else "empty readings"
        cards(
            [
                ("Occupied share", f"{sample.occupied.mean():.2%}", "Of selected readings"),
                (
                    "Total readings",
                    f"{len(sample):,}",
                    f"Dates with readings: {sample.timestamp.dt.date.nunique()}",
                ),
                ("Occupied readings", f"{present:,}", f"{empty:,} {empty_label}"),
                ("Peak hour", peak_text, peak_detail),
            ]
        )
        if len(sample) < 30:
            st.info(
                "Very few readings match these filters. Try a wider time range before drawing conclusions."
            )
        chart, legend = st.columns([1.85, 1])
        with chart, st.container(key="card_hourly"):
            heading(
                "Occupancy by hour",
                "Teal shows occupied readings. The darkest bars mark peak hours.",
            )
            plot(hours)
        with legend, st.container(key="card_headcount"):
            heading("People in the room", "Readings by observed headcount")
            breakdown(sample)
        note(
            "Each reading is one observation. Missing intervals are excluded. "
            "The occupied share measures samples, so it cannot be read as hours of office use."
        )
        st.download_button(
            "Download selection as CSV",
            sample.to_csv(index=False),
            "spaceiq_selection.csv",
            "text/csv",
            icon=":material/download:",
        )

with lab:
    heading(
        "Can sensors tell when someone is present?",
        "Train on December 2017 and test on January 2018. Room overview filters do not change this experiment.",
    )
    with st.container(key="card_comparison"):
        st.markdown(
            f"**{len(data) - len(test):,} training readings** &nbsp; / &nbsp; "
            f"**{len(test):,} test readings** &nbsp; / &nbsp; "
            f"**{test.occupied.sum()} occupied test readings**"
        )
        table = scores.copy()
        for col in ["Accuracy", "Recall", "Precision"]:
            table[col] = table[col].map(lambda n: f"{n:.1%}")
        st.dataframe(table.reset_index(), hide_index=True, width="stretch")
        st.caption(
            "Recall measures how many occupied readings the method found. "
            "Precision measures how often an occupied prediction was correct. "
            "A false alarm means the room was empty."
        )
    left = scores.loc[MOTION]
    right = scores.loc[NO_LIGHT]
    note(
        f"<b>The trade-off</b> &nbsp; Removing light from the tree gave better results on this split. "
        f"Compared with the motion rule, it missed {int(left.Missed - right.Missed)} fewer occupied readings "
        f"but produced {int(right['False alarms'] - left['False alarms'])} more false alarms. "
        "A second room would be needed to check whether this holds elsewhere."
    )
    with st.container(key="card_play"):
        heading(
            "Try a sensor reading",
            "Load a real example, then change a value to compare all three methods.",
        )
        examples = {
            "People present without motion": test[
                (test.occupied == 1) & (test.motion == 0) & (test[NO_LIGHT] == 1)
            ],
            "Empty room": test[(test.occupied == 0) & (test[NO_LIGHT] == 0)],
            "False alarm": test[(test.occupied == 0) & (test[NO_LIGHT] == 1)],
            "Missed occupancy": test[(test.occupied == 1) & (test[NO_LIGHT] == 0)],
        }
        pick = st.selectbox(
            "Recorded example", [key for key, rows in examples.items() if len(rows)]
        )
        row = examples[pick].iloc[0]
        st.caption(
            f"Original observation on {row.timestamp:%d %b %Y at %H:%M:%S}  ·  "
            f"People present: {int(row.people)}. Edited inputs have no known answer."
        )
        a, b, c = st.columns(3)
        with a:
            temp = st.number_input(
                "Temperature (°C)",
                20.0,
                32.0,
                float(row.temperature_c),
                step=0.1,
                format="%.4f",
                key=pick + "t",
            )
            light = st.number_input(
                "Light (lux)", 0.0, 300.0, float(row.light_lux), step=5.0, key=pick + "l"
            )
        with b:
            sound = st.number_input(
                "Sound sensor (V)",
                0.0,
                4.0,
                float(row.sound_v),
                step=0.01,
                format="%.4f",
                key=pick + "s",
            )
            co2 = st.number_input("CO₂ (ppm)", 300, 1500, int(row.co2_ppm), step=10, key=pick + "c")
        with c:
            motion = int(st.toggle("Motion detected", bool(row.motion), key=pick + "m"))
            st.caption(
                "These models estimate current presence. They do not predict future bookings."
            )
        reading = pd.DataFrame([[light, temp, sound, motion, co2]], columns=FEATURES)
        results = {MOTION: motion}
        for name, tree in models.items():
            results[name] = tree.predict(reading[tree.feature_names_in_])[0]
        for col, (name, choice) in zip(st.columns(3), results.items()):
            col.metric(name, "Occupied" if choice else "Empty", border=True)
        if any(reading.iloc[0][name] != row[name] for name in FEATURES):
            st.caption("Edited scenario. Switch examples and back to restore the recorded values.")
    with st.expander("Why might a useful sensor become misleading?"):
        st.write(
            "The median light level for occupied samples dropped from 90.5 lux in December "
            "to 25.375 lux in January. The first tree split on light, so many occupied readings "
            "in January looked empty to it. This comparison is exploratory and covers only one room."
        )
        st.download_button(
            "Download test predictions",
            test.to_csv(index=False),
            "spaceiq_predictions.csv",
            "text/csv",
        )

with records:
    heading("Data quality", "Full dataset before the Room overview filters")
    cards(
        [
            ("Original rows", f"{audit['raw_rows']:,}", "UCI source file"),
            ("Missing cells", str(audit["missing_cells"]), "Before cleaning"),
            ("Duplicate rows", str(audit["duplicate_rows"]), "Exact matches"),
            ("Long gaps", str(audit["gaps_over_90s"]), "Over 90 seconds"),
        ]
    )
    with st.container(key="card_data"):
        st.markdown("**Cleaned readings**")
        st.caption(
            "The three averages use four sensors each. Motion is 1 if either detector fired. "
            "People is the observed count. Occupied is 1 when this count exceeds zero."
        )
        st.dataframe(data, hide_index=True, height=275)
        st.download_button(
            "Download cleaned CSV", data.to_csv(index=False), "readings.csv", "text/csv"
        )
    with st.expander("Read the SQL behind the hourly summary"):
        st.write(
            "Run prepare.py to create output/spaceiq.sqlite and output/hourly.csv. "
            "The launcher runs this step for you."
        )
        st.code(HOURLY_SQL, language="sql")
footer()
