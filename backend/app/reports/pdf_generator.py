"""PDF report generation (ReportLab).

Two report types:
  - case:     investigation report for one FIR (detail + persons + AI summary
              + similar cases)
  - district: intelligence brief (KPIs, spikes, risk, top hotspots, AI brief)
"""
from __future__ import annotations

import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (HRFlowable, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

NAVY = colors.HexColor("#122341")
ACCENT = colors.HexColor("#b91c1c")
GREY = colors.HexColor("#555f6e")

_styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=_styles["Title"], fontSize=17, textColor=NAVY, spaceAfter=2)
H2 = ParagraphStyle("H2", parent=_styles["Heading2"], fontSize=12, textColor=NAVY,
                    spaceBefore=10, spaceAfter=4)
BODY = ParagraphStyle("Body", parent=_styles["Normal"], fontSize=9.5, leading=13)
META = ParagraphStyle("Meta", parent=_styles["Normal"], fontSize=8, textColor=GREY)


def _header(story: list, title: str, subtitle: str) -> None:
    story.append(Paragraph("KARNATAKA STATE POLICE", META))
    story.append(Paragraph(title, H1))
    story.append(Paragraph(subtitle, META))
    story.append(Paragraph(f"Generated: {datetime.now():%d %b %Y %H:%M} · "
                           "CONFIDENTIAL — For official use only", META))
    story.append(HRFlowable(width="100%", color=ACCENT, thickness=1.4, spaceAfter=8))


def _kv_table(pairs: list[tuple[str, str]]) -> Table:
    t = Table([[Paragraph(f"<b>{k}</b>", BODY), Paragraph(str(v), BODY)] for k, v in pairs],
              colWidths=[42 * mm, 128 * mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.whitesmoke, colors.white]),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def case_report(detail: dict, ai_summary: dict) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=16 * mm, bottomMargin=16 * mm)
    c = detail["case"]
    story: list = []
    _header(story, f"Investigation Report — FIR {c.fir_number}",
            f"{detail['district']} District · {detail['station']}")

    story.append(Paragraph("Case Details", H2))
    story.append(_kv_table([
        ("Crime Type", c.crime_type), ("Severity", f"{c.severity} / 5"),
        ("Occurred", c.occurred_at.strftime("%d %b %Y, %H:%M")),
        ("Status", c.status), ("MO Tags", c.mo_tags or "—"),
        ("Weapon", c.weapon_used or "—"),
        ("Property Value", f"Rs. {c.property_value:,.0f}" if c.property_value else "—"),
        ("Description", c.description),
    ]))

    if detail["offenders"]:
        story.append(Paragraph("Linked Persons", H2))
        rows = [["Name", "Age", "Role", "Gang Affiliation"]] + [
            [o["name"], str(o["age"]), o["role"], o["gang"] or "—"] for o in detail["offenders"]]
        t = Table(rows, colWidths=[55 * mm, 15 * mm, 30 * mm, 60 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ]))
        story.append(t)

    story.append(Paragraph("AI-Assisted Analysis", H2))
    for line in ai_summary["summary"].split("\n"):
        story.append(Paragraph(line, BODY))
    story.append(Paragraph(f"Analysis provider: {ai_summary['provider']}", META))

    if ai_summary.get("similar_cases"):
        story.append(Paragraph("Linked / Similar Cases", H2))
        rows = [["FIR", "Similarity", "Shared Elements"]] + [
            [s["fir_number"], f"{s['score']:.2f}", ", ".join(s["matched_terms"][:4])]
            for s in ai_summary["similar_cases"]]
        t = Table(rows, colWidths=[40 * mm, 25 * mm, 105 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ]))
        story.append(t)

    doc.build(story)
    return buf.getvalue()


def district_report(name: str, kpis: dict, spikes: list, risk: list,
                    hotspots: list, brief: str) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=16 * mm, bottomMargin=16 * mm)
    story: list = []
    _header(story, f"Crime Intelligence Brief — {name}",
            "State Crime Records Bureau · Strategic Intelligence Hub")

    story.append(Paragraph("Key Indicators (last 30 days)", H2))
    story.append(_kv_table([(k.replace("_", " ").title(), v) for k, v in kpis.items()]))

    story.append(Paragraph("AI Strategic Brief", H2))
    for line in brief.split("\n"):
        story.append(Paragraph(line, BODY))

    if spikes:
        story.append(Paragraph("Active Crime Spikes", H2))
        rows = [["District", "Crime Type", "30d Count", "Historical Avg", "z-score"]] + [
            [s["district"], s["crime_type"], str(s["current_30d"]),
             str(s["historical_avg_30d"]), str(s["z_score"])] for s in spikes[:8]]
        t = Table(rows)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ]))
        story.append(t)

    if risk:
        story.append(Paragraph("District Risk Ranking (top 8)", H2))
        rows = [["District", "Risk Score", "Level", "Forecast next 30d"]] + [
            [r["district"], str(r["risk_score"]), r["risk_level"],
             str(int(r["forecast_next_30d"]))] for r in risk[:8]]
        t = Table(rows)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ]))
        story.append(t)

    if hotspots:
        story.append(Paragraph("Top Hotspots", H2))
        rows = [["#", "Incidents", "Peak Window", "Dominant Types", "Avg Severity"]] + [
            [str(i + 1), str(h["incident_count"]), h["peak_window"],
             ", ".join(t["type"] for t in h["dominant_types"][:2]),
             str(h["avg_severity"])] for i, h in enumerate(hotspots[:6])]
        t = Table(rows)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ]))
        story.append(t)

    story.append(Spacer(1, 8))
    story.append(Paragraph("Auto-generated by the KSP Crime Intelligence Platform. "
                           "Figures computed from recorded FIR data.", META))
    doc.build(story)
    return buf.getvalue()
