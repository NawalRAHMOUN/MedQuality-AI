from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from xml.sax.saxutils import escape
from datetime import datetime

def create_report(path, filename, doc_type, findings):
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontSize=8, leading=10))
    story = [
        Paragraph("MedDoc Compliance AI", styles["Title"]),
        Paragraph("Rapport d'analyse documentaire", styles["Heading2"]),
        Paragraph(f"Document : {escape(filename)}", styles["BodyText"]),
        Paragraph(f"Type proposé : {escape(doc_type)}", styles["BodyText"]),
        Paragraph(f"Date de génération : {datetime.now().strftime('%d/%m/%Y %H:%M')}", styles["BodyText"]),
        Spacer(1, 8*mm),
        Paragraph("Résultats et points à examiner", styles["Heading2"])
    ]
    data = [["Constat", "Niveau", "Description", "Preuve / extrait"]]
    for f in findings:
        data.append([
            Paragraph(escape(f["title"]), styles["Small"]),
            Paragraph(escape(f["level"]), styles["Small"]),
            Paragraph(escape(f["description"]), styles["Small"]),
            Paragraph(escape(f.get("evidence", "")), styles["Small"])
        ])
    table = Table(data, colWidths=[38*mm, 25*mm, 68*mm, 48*mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1d5276")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("GRID", (0,0), (-1,-1), .4, colors.HexColor("#9aaebb")),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f1f5f8")]),
        ("PADDING", (0,0), (-1,-1), 5)
    ]))
    story.append(table)
    story += [Spacer(1, 8*mm), Paragraph(
        "Limite : ce rapport présente des contrôles exploratoires fondés sur des règles lexicales. "
        "Il ne conclut pas à la conformité réglementaire et doit être revu par une personne compétente.",
        styles["Italic"])]
    SimpleDocTemplate(str(path), pagesize=A4, rightMargin=14*mm, leftMargin=14*mm,
                      topMargin=15*mm, bottomMargin=15*mm).build(story)
