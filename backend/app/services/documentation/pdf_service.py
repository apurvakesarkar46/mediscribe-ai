"""ReportLab PDF generator for OPD clinical documentation reports."""
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.core.config import get_settings

BRAND_BLUE = colors.HexColor("#0F62FE")
LIGHT_BLUE_BG = colors.HexColor("#EEF4FF")
DARK_SLATE = colors.HexColor("#0F172A")
MUTED_SLATE = colors.HexColor("#475569")
BORDER_COLOR = colors.HexColor("#CBD5E1")
WARN_BG = colors.HexColor("#FEF3C7")
WARN_TEXT = colors.HexColor("#92400E")


def _safe(value: Optional[str], default: str = "Not documented") -> str:
    txt = (value or "").strip()
    if not txt:
        return default
    return (
        txt.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
    )


def generate_consultation_pdf(
    *,
    patient: Dict[str, Any],
    consultation: Dict[str, Any],
    doctor: Dict[str, Any],
    note: Dict[str, Any],
    entities: Optional[List[Dict[str, Any]]] = None,
) -> tuple[str, str, int]:
    """Generate a polished OPD clinical report PDF stored outside public static directories."""
    settings = get_settings()
    settings.ensure_storage_dirs()

    filename = f"MediScribe_{consultation.get('consultation_code', 'OPD')}_{uuid.uuid4().hex[:6]}.pdf"
    storage_path = str(Path(settings.REPORT_STORAGE_PATH) / filename)

    doc = SimpleDocTemplate(
        storage_path,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=16 * mm,
        title=f"MediScribe AI OPD Report - {consultation.get('consultation_code', '')}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "MS_Title",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=17,
        textColor=BRAND_BLUE,
        spaceAfter=2,
    )
    subtitle_style = ParagraphStyle(
        "MS_Subtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        textColor=MUTED_SLATE,
        spaceAfter=6,
    )
    section_style = ParagraphStyle(
        "MS_Section",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        textColor=BRAND_BLUE,
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "MS_Body",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        textColor=DARK_SLATE,
        leading=14,
        spaceAfter=4,
    )
    small_style = ParagraphStyle(
        "MS_Small",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        textColor=MUTED_SLATE,
        leading=11,
    )
    warn_style = ParagraphStyle(
        "MS_Warn",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        textColor=WARN_TEXT,
        leading=12,
    )

    story = []

    # Header
    approval_status = str(note.get("status", "draft")).upper().replace("_", " ")
    header_data = [
        [
            Paragraph("MediScribe AI", title_style),
            Paragraph(
                f"<b>OPD CLINICAL DOCUMENTATION REPORT</b><br/>"
                f"<font color='#475569'>Status: {approval_status}</font>",
                ParagraphStyle("RightH", parent=subtitle_style, alignment=2),
            ),
        ]
    ]
    header_table = Table(header_data, colWidths=[95 * mm, 82 * mm])
    header_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    story.append(header_table)
    story.append(Paragraph("Multilingual AI-Powered Clinical Documentation &amp; OPD Intelligence Platform", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=BRAND_BLUE, spaceAfter=8))

    # Patient & Consultation Metadata Grid
    meta_rows = [
        [
            Paragraph("<b>Patient Name</b>", small_style),
            Paragraph(_safe(patient.get("full_name")), body_style),
            Paragraph("<b>Patient ID</b>", small_style),
            Paragraph(_safe(patient.get("patient_code")), body_style),
        ],
        [
            Paragraph("<b>Age / Gender</b>", small_style),
            Paragraph(f"{_safe(str(patient.get('age')) if patient.get('age') is not None else '', 'N/A')} / {_safe(patient.get('gender'), 'N/A')}", body_style),
            Paragraph("<b>Consultation ID</b>", small_style),
            Paragraph(_safe(consultation.get("consultation_code")), body_style),
        ],
        [
            Paragraph("<b>Attending Doctor</b>", small_style),
            Paragraph(_safe(doctor.get("full_name")), body_style),
            Paragraph("<b>Department</b>", small_style),
            Paragraph(_safe(doctor.get("department"), "OPD"), body_style),
        ],
        [
            Paragraph("<b>Consultation Date</b>", small_style),
            Paragraph(_safe(str(consultation.get("consultation_date", ""))[:19].replace("T", " ")), body_style),
            Paragraph("<b>Language</b>", small_style),
            Paragraph(_safe(str(consultation.get("primary_language", "en")).upper()), body_style),
        ],
    ]
    meta_table = Table(meta_rows, colWidths=[34 * mm, 55 * mm, 34 * mm, 54 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BLUE_BG),
                ("BOX", (0, 0), (-1, -1), 0.75, BORDER_COLOR),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER_COLOR),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 6))

    # Clinical verification warning banner for non-approved notes
    if note.get("status") != "approved":
        banner = Table(
            [[Paragraph("DRAFT / PENDING VERIFICATION: This AI-assisted clinical documentation requires review and approval by an authorized doctor before clinical use.", warn_style)]],
            colWidths=[177 * mm],
        )
        banner.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), WARN_BG),
                    ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#F59E0B")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(banner)
        story.append(Spacer(1, 4))

    # SOAP Sections
    sections = [
        ("Chief Complaint", note.get("chief_complaint")),
        ("History of Present Illness", note.get("history_of_present_illness")),
        ("S — Subjective", note.get("subjective")),
        ("O — Objective", note.get("objective")),
        ("A — Assessment", note.get("assessment")),
        ("P — Plan", note.get("plan")),
        ("Relevant Medical History", note.get("relevant_history") or patient.get("medical_history")),
        ("Allergies", note.get("allergies_text") or patient.get("known_allergies")),
        ("Follow-up Instructions", note.get("follow_up")),
    ]
    for title, content in sections:
        story.append(Paragraph(title, section_style))
        story.append(Paragraph(_safe(content), body_style))

    # Medication Table
    meds = note.get("medications_json") or []
    if meds:
        story.append(Paragraph("Medications Discussed", section_style))
        med_rows = [[
            Paragraph("<b>Medication</b>", small_style),
            Paragraph("<b>Dosage</b>", small_style),
            Paragraph("<b>Frequency</b>", small_style),
            Paragraph("<b>Duration</b>", small_style),
        ]]
        for m in meds:
            med_rows.append([
                Paragraph(_safe(m.get("name"), "-"), body_style),
                Paragraph(_safe(m.get("dosage"), "-"), body_style),
                Paragraph(_safe(m.get("frequency"), "-"), body_style),
                Paragraph(_safe(m.get("duration"), "-"), body_style),
            ])
        med_table = Table(med_rows, colWidths=[60 * mm, 38 * mm, 44 * mm, 35 * mm])
        med_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BLUE_BG),
                    ("BOX", (0, 0), (-1, -1), 0.6, BORDER_COLOR),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER_COLOR),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(med_table)

    # Footer Metadata (No false electronic signature claim)
    story.append(Spacer(1, 14))
    story.append(HRFlowable(width="100%", thickness=0.6, color=BORDER_COLOR, spaceAfter=6))
    gen_ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    approved_str = (
        f"Approved on {str(note.get('approved_at'))[:19].replace('T', ' ')}"
        if note.get("approved_at")
        else "Not yet approved"
    )
    story.append(
        Paragraph(
            f"Generated by MediScribe AI on {gen_ts} | Note Version: v{note.get('version', 1)} | "
            f"Approval Status: {approval_status} ({approved_str})<br/>"
            "Disclaimer: This document is generated by a clinical documentation support system and does not carry a cryptographic digital signature or replace physician judgment.",
            small_style,
        )
    )

    doc.build(story)
    size = Path(storage_path).stat().st_size
    return filename, storage_path, size
