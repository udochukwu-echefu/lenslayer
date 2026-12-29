import json
from io import BytesIO, StringIO


def _value(value, fallback="Not identified"):
    return fallback if value in (None, "", []) else str(value)


def csv_safe_cell(value):
    """Neutralize strings that spreadsheet programs may execute as formulas."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return f"'{value}"
    return value


def build_markdown_report(analysis, source_name, context, notes=""):
    lines = [
        f"# {_value(analysis.get('title') or analysis.get('contract_type'), 'Contract review')}",
        "",
        "> LensLayer provides education and first-pass triage, not legal advice.",
        "",
        f"- Source: {_value(source_name)}",
        f"- Contract type: {_value(analysis.get('contract_type'))}",
        f"- Governing law: {_value(analysis.get('governing_law'))}",
        f"- Reviewing as: {_value(context.get('party_role'))}",
        f"- Review goal: {_value(context.get('goal'))}",
        "",
        "## Executive summary",
        "",
        _value(analysis.get("executive_summary"), "No summary returned."),
        "",
        "## Priority risks",
        "",
    ]
    for index, risk in enumerate(analysis.get("risk_assessment", []), start=1):
        lines.extend(
            [
                f"### {index}. {_value(risk.get('title'), 'Clause finding')} ({_value(risk.get('risk_level'), 'Low')})",
                "",
                _value(risk.get("explanation")),
                "",
                f"- Next step: {_value(risk.get('recommendation'))}",
                f"- Evidence: {_value(risk.get('citation'))}",
                f"> {_value(risk.get('quote'), 'No exact excerpt returned')}",
                "",
            ]
        )
        if risk.get("suggested_language"):
            lines.extend(["Suggested language to discuss:", "", risk["suggested_language"], ""])

    lines.extend(["## Negotiation plan", ""])
    for item in analysis.get("negotiation_priorities", []):
        lines.extend(
            [
                f"### {_value(item.get('priority'), '•')}. {_value(item.get('title'))}",
                "",
                f"- Ask: {_value(item.get('ask'))}",
                f"- Fallback: {_value(item.get('fallback'))}",
                f"- Evidence: {_value(item.get('citation'))}",
                "",
            ]
        )

    lines.extend(["## Possible protection gaps", ""])
    for item in analysis.get("missing_protections", []):
        lines.extend([f"- **{_value(item.get('issue'))}:** {_value(item.get('explanation'))}"])

    lines.extend(["", "## Obligations", ""])
    for item in analysis.get("obligations", []):
        lines.append(
            f"- **{_value(item.get('party'))}:** {_value(item.get('obligation'))} · {_value(item.get('timing'))} · {_value(item.get('citation'))}"
        )

    if analysis.get("uncertainties"):
        lines.extend(["", "## Items to verify", ""])
        lines.extend(f"- {item}" for item in analysis["uncertainties"])
    if notes.strip():
        lines.extend(["", "## Review notes", "", notes.strip()])
    return "\n".join(lines).strip() + "\n"


def build_docx_report(analysis, source_name, context, notes=""):
    from docx import Document

    document = Document()
    document.add_heading(_value(analysis.get("title") or analysis.get("contract_type"), "Contract review"), 0)
    document.add_paragraph("LensLayer provides education and first-pass triage, not legal advice.")
    for label, value in [
        ("Source", source_name),
        ("Contract type", analysis.get("contract_type")),
        ("Governing law", analysis.get("governing_law")),
        ("Reviewing as", context.get("party_role")),
        ("Review goal", context.get("goal")),
    ]:
        paragraph = document.add_paragraph()
        paragraph.add_run(f"{label}: ").bold = True
        paragraph.add_run(_value(value))

    document.add_heading("Executive summary", 1)
    document.add_paragraph(_value(analysis.get("executive_summary"), "No summary returned."))
    document.add_heading("Priority risks", 1)
    for risk in analysis.get("risk_assessment", []):
        document.add_heading(f"{_value(risk.get('title'), 'Clause finding')} · {_value(risk.get('risk_level'))}", 2)
        document.add_paragraph(_value(risk.get("explanation")))
        document.add_paragraph(f"Next step: {_value(risk.get('recommendation'))}")
        document.add_paragraph(f"Evidence: {_value(risk.get('citation'))} — “{_value(risk.get('quote'))}”")
        if risk.get("suggested_language"):
            document.add_paragraph(f"Example language: {risk['suggested_language']}")

    document.add_heading("Negotiation plan", 1)
    for item in analysis.get("negotiation_priorities", []):
        document.add_heading(f"{_value(item.get('priority'), '•')}. {_value(item.get('title'))}", 2)
        document.add_paragraph(f"Ask: {_value(item.get('ask'))}")
        document.add_paragraph(f"Fallback: {_value(item.get('fallback'))}")

    document.add_heading("Obligations", 1)
    for item in analysis.get("obligations", []):
        document.add_paragraph(
            f"{_value(item.get('party'))}: {_value(item.get('obligation'))} · {_value(item.get('timing'))}",
            style="List Bullet",
        )
    if notes.strip():
        document.add_heading("Review notes", 1)
        document.add_paragraph(notes.strip())
    output = BytesIO()
    document.save(output)
    return output.getvalue()


def build_pdf_report(analysis, source_name, context, notes=""):
    from html import escape
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    output = BytesIO()
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(output, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm)
    def pdf_value(value, fallback="Not identified"):
        return escape(_value(value, fallback))

    story = [Paragraph(pdf_value(analysis.get("title") or analysis.get("contract_type"), "Contract review"), styles["Title"])]
    story.append(Paragraph("LensLayer provides education and first-pass triage, not legal advice.", styles["Italic"]))
    story.append(Spacer(1, 8))
    story.append(Paragraph(f"Source: {pdf_value(source_name)}<br/>Reviewing as: {pdf_value(context.get('party_role'))}<br/>Governing law: {pdf_value(analysis.get('governing_law'))}", styles["BodyText"]))
    story.extend([Spacer(1, 10), Paragraph("Executive summary", styles["Heading1"]), Paragraph(pdf_value(analysis.get("executive_summary")), styles["BodyText"])])
    story.append(Paragraph("Priority risks", styles["Heading1"]))
    for risk in analysis.get("risk_assessment", []):
        story.append(Paragraph(f"{pdf_value(risk.get('title'))} · {pdf_value(risk.get('risk_level'))}", styles["Heading2"]))
        story.append(Paragraph(pdf_value(risk.get("explanation")), styles["BodyText"]))
        story.append(Paragraph(f"Next step: {pdf_value(risk.get('recommendation'))}", styles["BodyText"]))
        story.append(Paragraph(f"Evidence: {pdf_value(risk.get('citation'))} — {pdf_value(risk.get('quote'))}", styles["BodyText"]))
    if notes.strip():
        story.extend([Paragraph("Review notes", styles["Heading1"]), Paragraph(escape(notes.strip()), styles["BodyText"])])
    doc.build(story)
    return output.getvalue()


def build_csv(items):
    import csv

    output = StringIO()
    rows = items or []
    if not rows:
        return ""
    fields = list(dict.fromkeys(key for row in rows for key in row.keys()))
    writer = csv.writer(output)
    writer.writerow([csv_safe_cell(field) for field in fields])
    for row in rows:
        writer.writerow([csv_safe_cell(row.get(field)) for field in fields])
    return output.getvalue()


def build_json_report(analysis, context, quality):
    return json.dumps({"review_context": context, "extraction": quality, "analysis": analysis}, indent=2, ensure_ascii=False)
