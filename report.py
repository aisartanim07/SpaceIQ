"""One-page PDF that the app generates in memory for the selected office."""

from io import BytesIO

from planning import inr
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

INK = "#123734"
TEAL = "#047666"
DIM = "#455F60"
GOLD = "#E0A549"
LINE = "#D7E4E2"
MINT = "#E3F4EB"


def pdf_bytes(info):
    stream = BytesIO()
    pdf = canvas.Canvas(stream, pagesize=A4)
    width, height = A4
    pdf.setTitle(f"SpaceIQ | {info['city']} office capacity")
    pdf.setAuthor("SpaceIQ")

    def box(x, y, w, h, fill):
        pdf.setFillColor(HexColor(fill))
        pdf.rect(x, height - y - h, w, h, fill=1, stroke=0)

    def text(x, y, value, size=10, color=INK, bold=False, right=False, limit=None):
        value = str(value)
        font = "Helvetica-Bold" if bold else "Helvetica"
        if limit and pdf.stringWidth(value, font, size) > limit:
            size *= limit / pdf.stringWidth(value, font, size)
        pdf.setFont(font, size)
        pdf.setFillColor(HexColor(color))
        fn = pdf.drawRightString if right else pdf.drawString
        fn(x, height - y, value)

    def paragraph(y, s, wrap=519, size=10, leading=14):
        for line in simpleSplit(s, "Helvetica", size, wrap):
            text(38, y, line, size, DIM)
            y += leading

    def cash(value):
        return "INR " + inr(value)[1:]

    man = info["manual"]
    model = info["predicted"]
    days = info["future"]
    peak = info["peak"]
    source = info["source"]
    box(0, 0, width, 102, INK)
    box(38, 24, 6, 14, "#BDEF9A")
    text(50, 36, "SpaceIQ", 14, "#FFFFFF", True)
    text(width - 38, 35, source.upper(), 9, "#BDEF9A", True, True)
    text(38, 72, info["city"] + " office capacity", 25, "#FFFFFF", True)
    text(
        width - 38,
        71,
        f"{days.date.min():%d %b} - {days.date.max():%d %b %Y}",
        10,
        "#CFE5DF",
        False,
        True,
    )
    text(38, 129, "FORECAST DECISION", 9, TEAL, True)
    text(38, 155, info["title"], 21, INK, True)
    paragraph(174, info["explanation"])
    box(38, 207, width - 76, 58, MINT)
    figures = [
        ("Peak people", model["people"]),
        ("Reserve desks", model["reserve"]),
        ("Desks needed", model["required"]),
        ("Current capacity", model["capacity"]),
    ]
    for i, (label, n) in enumerate(figures):
        x = 49 + i * 130
        text(x, 225, label, 9, DIM)
        text(x, 249, f"{n:,}", 17, TEAL, True)

    text(38, 293, "Manual assumption vs. weekday forecast", 14, INK, True)
    text(
        38,
        309,
        f"Manual plan uses {info['staff']:,} employees at {info['share']}% attendance. Both plans include {info['reserve']}% extra desks.",
        9.5,
        DIM,
    )
    for x, head in [
        (38, "Plan"),
        (170, "People"),
        (234, "Desks"),
        (303, "Floors kept"),
        (430, "Monthly rent"),
        (557, "Rent saved / month"),
    ]:
        text(x, 332, head, 9, DIM, True, x != 38)
    box(38, 339, 519, 1, LINE)
    for y, label, plan in [(355, "Manual", man), (380, "Forecast", model)]:
        color = INK if label == "Manual" else TEAL
        text(38, y, label, 10, color, True)
        for x, item, limit in [
            (170, f"{plan['people']:,}", 61),
            (234, f"{plan['required']:,}", 60),
            (303, str(len(plan["keep"])), 42),
            (430, cash(plan["cost"]), 122),
            (557, cash(plan["saving"]), 122),
        ]:
            text(x, y, item, 10, color, True, True, limit)
        box(38, y + 8, 519, 0.65, LINE)
    rent_note = (
        f"Under the forecast plan, annual rent could fall by {cash(model['saving'] * 12)}."
        if model["saving"]
        else "The forecast plan keeps every floor, so rent stays the same."
    )
    paragraph(404, f"Current monthly rent is {cash(model['current_cost'])}. " + rent_note, size=9.5)
    text(38, 446, "Desk demand for the next five weekdays", 14, INK, True)
    box(38, 458, 8, 8, TEAL)
    text(52, 466, "Expected people", 9, DIM)
    box(147, 458, 8, 8, GOLD)
    text(161, 466, "Reserve", 9, DIM)
    text(557, 466, "Labels show total desks needed", 9, DIM, False, True)
    top = max(int(days.desks.max()), 1)
    for i, r in enumerate(days.itertuples()):
        y = 486 + i * 28
        x = 125
        step = 368 / top
        text(38, y + 10, r.date.strftime("%a %d %b"), 10, INK, True)
        box(x, y, 368, 12, "#EDF2F2")
        box(x, y, step * r.people, 12, TEAL)
        box(x + step * r.people, y, step * (r.desks - r.people), 12, GOLD)
        text(557, y + 10, f"{r.desks:,}", 10, INK, True, True)
    text(38, 648, "What changed?", 13, INK, True)
    change = model["required"] - man["required"]
    delta = (
        f"{abs(change):,} more desks"
        if change > 0
        else f"{abs(change):,} fewer desks"
        if change < 0
        else "the same desk count"
    )
    paragraph(
        667,
        f"The peak on {peak.date:%A, %d %B} requires {delta} than the manual estimate.".replace(
            "the same desk count than", "the same desk count as"
        )
        + f" On the final ten test dates, the weekday model missed by {info['errors']['weekday_model']:.1f} people on average. A single overall average missed by {info['errors']['flat_average']:.1f}.",
    )
    box(38, 706, 519, 1, LINE)
    text(38, 727, "Scope and assumptions", 10, INK, True)
    data_note = (
        "The demo uses simulated attendance."
        if source == "Simulated office"
        else "The model uses uploaded aggregate headcounts."
    )
    paragraph(
        744,
        data_note
        + " Linear regression estimates average daily peaks by weekday. These five dates follow the last observation. The model does not account for holidays, special events or policy changes. Rents are scenario inputs. Reductions assume whole floors can be released at renewal. Fees, moves, taxes and any extra space costs are excluded.",
        size=9,
        leading=12,
    )
    text(38, 817, "SPACEIQ    /    WORKPLACE PLANNING", 8, TEAL, True)
    text(557, 817, "Scenario analysis    /    1 of 1", 8, DIM, False, True)
    pdf.showPage()
    pdf.save()
    return stream.getvalue()
