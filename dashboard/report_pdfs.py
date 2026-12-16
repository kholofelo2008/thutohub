from io import BytesIO

from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def term_report_pdf(learner, marks, attendance_counts, comment, school, year, term):
    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm)
    styles = getSampleStyleSheet()
    story = []
    if school.logo:
        try:
            school.logo.open("rb")
            logo_bytes = BytesIO(school.logo.read())
            school.logo.close()
            logo = Image(logo_bytes, width=38 * mm, height=20 * mm, kind="proportional")
            logo.hAlign = "LEFT"
            story.extend([logo, Spacer(1, 3 * mm)])
        except (OSError, ValueError):
            pass
    story.extend([
        Paragraph(school.name, styles["Title"]),
        Paragraph("Term report card", styles["Heading2"]),
        Paragraph(f"Learner: {learner.get_full_name() or learner.username}", styles["Normal"]),
        Paragraph(f"Grade: {learner.get_grade_display() or 'Not set'} · Academic year: {year} · Term: {term}", styles["Normal"]),
        Paragraph(school.address.replace("\n", "<br/>") if school.address else "", styles["Normal"]),
        Paragraph(school.phone, styles["Normal"]),
        Spacer(1, 6 * mm),
    ])
    rows = [["Subject", "Assessment", "Mark", "Percentage"]]
    for mark in marks:
        percentage = mark.percentage or 0
        rows.append([mark.assessment.subject, mark.assessment.title, f"{mark.mark}/{mark.assessment.max_mark}", f"{percentage:.1f}%"])
    if len(rows) == 1:
        rows.append(["No marks recorded", "", "", ""])
    table = Table(rows, repeatRows=1, colWidths=[45 * mm, 75 * mm, 32 * mm, 30 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#173b66")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#ccd5df")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f6f9")]),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.extend([Paragraph("Marks by subject", styles["Heading3"]), table, Spacer(1, 7 * mm)])
    attendance = [["Attendance summary", "Days"]]
    attendance.extend([[label, attendance_counts.get(key, 0)] for key, label in [("present", "Present"), ("absent", "Absent"), ("late", "Late")]])
    attendance_table = Table(attendance, colWidths=[120 * mm, 30 * mm])
    attendance_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e7eef5")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#ccd5df")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.extend([attendance_table, Spacer(1, 7 * mm), Paragraph("Teacher comment", styles["Heading3"]), Paragraph((comment.comment if comment else "No teacher comment has been added.").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br/>"), styles["Normal"])])
    document.build(story)
    response = HttpResponse(output.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{learner.username}-term-{term}-{year}-report.pdf"'
    return response
