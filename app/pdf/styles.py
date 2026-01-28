"""ReportLab styles for PDF generation."""

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY


def get_styles():
    """Get custom paragraph styles for the PDF."""
    styles = getSampleStyleSheet()

    # Title style
    styles.add(
        ParagraphStyle(
            name="CustomTitle",
            parent=styles["Title"],
            fontSize=24,
            spaceAfter=30,
            textColor=colors.HexColor("#0f172a"),
        )
    )

    # Section heading
    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            parent=styles["Heading1"],
            fontSize=16,
            spaceBefore=20,
            spaceAfter=10,
            textColor=colors.HexColor("#1e293b"),
            borderWidth=0,
            borderColor=colors.HexColor("#e2e8f0"),
            borderPadding=5,
        )
    )

    # Subsection heading
    styles.add(
        ParagraphStyle(
            name="SubsectionHeading",
            parent=styles["Heading2"],
            fontSize=12,
            spaceBefore=15,
            spaceAfter=8,
            textColor=colors.HexColor("#334155"),
        )
    )

    # Body text
    styles.add(
        ParagraphStyle(
            name="BodyText",
            parent=styles["Normal"],
            fontSize=10,
            leading=14,
            spaceAfter=8,
            alignment=TA_JUSTIFY,
            textColor=colors.HexColor("#475569"),
        )
    )

    # Warning box text
    styles.add(
        ParagraphStyle(
            name="WarningText",
            parent=styles["Normal"],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#854d0e"),
            backColor=colors.HexColor("#fef3c7"),
            borderWidth=1,
            borderColor=colors.HexColor("#fbbf24"),
            borderPadding=8,
        )
    )

    # Evidence badge
    styles.add(
        ParagraphStyle(
            name="EvidenceBadge",
            parent=styles["Normal"],
            fontSize=8,
            textColor=colors.HexColor("#6b7280"),
        )
    )

    # Decision style (for final memo)
    styles.add(
        ParagraphStyle(
            name="Decision",
            parent=styles["Heading1"],
            fontSize=14,
            alignment=TA_CENTER,
            spaceBefore=10,
            spaceAfter=20,
        )
    )

    return styles


# Table styles
TABLE_STYLE = [
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#334155")),
    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, 0), 9),
    ("FONTSIZE", (0, 1), (-1, -1), 8),
    ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
    ("TOPPADDING", (0, 0), (-1, -1), 6),
    ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
]
