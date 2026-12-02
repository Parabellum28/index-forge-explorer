"""PDF report generation for Ask IndexForge answers."""

from __future__ import annotations

import io
import logging
from datetime import datetime, timezone
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

logger = logging.getLogger("indexforge.pdf")

_BRAND = colors.HexColor("#1f6feb")
_MUTED = colors.HexColor("#6b7280")
_BORDER = colors.HexColor("#d1d5db")


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "brand": ParagraphStyle(
            "brand", parent=base["Title"], fontSize=20, textColor=_BRAND, spaceAfter=2
        ),
        "subtitle": ParagraphStyle(
            "subtitle", parent=base["Normal"], fontSize=9, textColor=_MUTED
        ),
        "h2": ParagraphStyle(
            "h2", parent=base["Heading2"], fontSize=12, textColor=_BRAND, spaceBefore=14
        ),
        "body": ParagraphStyle(
            "body", parent=base["BodyText"], fontSize=10, leading=14, spaceAfter=6
        ),
        "meta": ParagraphStyle(
            "meta", parent=base["Normal"], fontSize=9, textColor=_MUTED
        ),
        "cell": ParagraphStyle(
            "cell", parent=base["Normal"], fontSize=8, leading=10
        ),
    }


def _esc(text: str) -> str:
    """Escape text for ReportLab Paragraph markup."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _wrap(text: str, width: int = 110) -> str:
    """Hard-wrap plain text so Paragraph flows predictably."""
    lines = []
    for line in text.split("\n"):
        while len(line) > width:
            lines.append(line[:width])
            line = line[width:]
        lines.append(line)
    return "<br/>".join(_esc(l) for l in lines)


def build_answer_pdf(report: dict[str, Any]) -> bytes:
    """Render an Ask IndexForge report to PDF bytes."""
    styles = _styles()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="IndexForge Answer Report",
    )

    story: list[Any] = [
        Paragraph("IndexForge", styles["brand"]),
        Paragraph("Answer Report", styles["subtitle"]),
        Spacer(1, 8),
        Paragraph("Question", styles["h2"]),
        Paragraph(_wrap(report.get("query", "")), styles["body"]),
        Paragraph("Answer", styles["h2"]),
        Paragraph(_wrap(report.get("answer", "")), styles["body"]),
    ]

    sources = report.get("sources") or []
    story.append(Paragraph("Sources", styles["h2"]))
    if sources:
        rows = [["#", "Document", "Chunk", "Chunk ID"]]
        for index, src in enumerate(sources, start=1):
            rows.append(
                [
                    str(index),
                    _esc(str(src.get("filename", ""))),
                    str(src.get("chunk_index", "")),
                    _esc(str(src.get("chunk_id", ""))[:13] + "…"),
                ]
            )
        table = Table(rows, colWidths=[10 * mm, 70 * mm, 20 * mm, 70 * mm])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), _BRAND),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, _BORDER),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        story.append(table)
    else:
        story.append(Paragraph("No sources retrieved.", styles["body"]))

    generated_at = report.get("generated_at") or datetime.now(timezone.utc).isoformat()
    story.append(Spacer(1, 14))
    story.append(Paragraph("Report details", styles["h2"]))
    details = [
        f"Strategy: {report.get('strategy', 'hybrid')}",
        f"Top K: {report.get('top_k', '')}",
        f"Reranking: {'enabled' if report.get('rerank') else 'disabled'}"
        + (" (applied)" if report.get("rerank_applied") else ""),
        f"Context chunks: {report.get('context_chunks', len(sources))}",
        f"LLM model: {report.get('llm_model') or 'n/a'}",
        f"Generated: {generated_at}",
    ]
    for line in details:
        story.append(Paragraph(_esc(line), styles["meta"]))

    doc.build(story)
    pdf_bytes = buffer.getvalue()
    logger.info("pdf.generate complete bytes=%d", len(pdf_bytes))
    return pdf_bytes
