"""PDF report generator with invoice attachment merging."""

import io
import os
from collections import defaultdict
from datetime import datetime
from typing import Any

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from filter import get_amount_ht


def generate_report(
    transactions: list[tuple[dict[str, Any], list[str]]],
    date_from: str,
    date_to: str,
    output_dir: str = "output",
    attachment_paths: list[tuple[str, str]] | None = None,
) -> str:
    """Generate a PDF expense report with optional invoice attachments.

    Args:
        transactions: List of (transaction, matched_keywords) tuples.
        date_from: Start date of the report period.
        date_to: End date of the report period.
        output_dir: Directory to save the output PDF.
        attachment_paths: Optional list of (transaction_label, pdf_path) tuples
            for invoice PDFs to append.

    Returns:
        Path to the generated PDF file.
    """
    # Create output filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"report_{date_from}_{date_to}_{timestamp}.pdf"
    output_path = os.path.join(output_dir, filename)

    # Generate the main report
    report_buffer = io.BytesIO()
    _generate_report_pages(report_buffer, transactions, date_from, date_to)
    report_buffer.seek(0)

    # If we have attachments, merge them
    if attachment_paths:
        # Generate separator page
        separator_buffer = io.BytesIO()
        _generate_separator_page(separator_buffer, attachment_paths)
        separator_buffer.seek(0)

        # Merge all PDFs using PdfWriter
        writer = PdfWriter()

        # Add report pages
        report_reader = PdfReader(report_buffer)
        for page in report_reader.pages:
            writer.add_page(page)

        # Add separator page
        separator_reader = PdfReader(separator_buffer)
        for page in separator_reader.pages:
            writer.add_page(page)

        # Add attachment PDFs
        for label, pdf_path in attachment_paths:
            try:
                attachment_reader = PdfReader(pdf_path)
                for page in attachment_reader.pages:
                    writer.add_page(page)
            except Exception as e:
                print(f"Warning: Could not append {pdf_path}: {e}")

        with open(output_path, "wb") as f:
            writer.write(f)
    else:
        # No attachments, just save the report
        with open(output_path, "wb") as f:
            f.write(report_buffer.getvalue())

    return output_path


def _generate_report_pages(
    buffer: io.BytesIO,
    transactions: list[tuple[dict[str, Any], list[str]]],
    date_from: str,
    date_to: str,
) -> None:
    """Generate the main report pages.

    Args:
        buffer: BytesIO buffer to write the PDF to.
        transactions: List of (transaction, matched_keywords) tuples.
        date_from: Start date of the report period.
        date_to: End date of the report period.
    """
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Heading1"],
        fontSize=18,
        spaceAfter=20,
        alignment=1,  # Center
    )
    heading_style = ParagraphStyle(
        "CustomHeading",
        parent=styles["Heading2"],
        fontSize=14,
        spaceBefore=15,
        spaceAfter=10,
    )
    normal_style = styles["Normal"]

    elements = []

    # Title
    elements.append(Paragraph("Expense Report", title_style))
    elements.append(Paragraph(f"Period: {date_from} to {date_to}", normal_style))
    elements.append(Spacer(1, 0.5 * cm))

    # Summary section
    elements.append(Paragraph("Summary", heading_style))

    total_ht = sum(get_amount_ht(t) for t, _ in transactions)
    num_transactions = len(transactions)

    # Breakdown by keyword
    keyword_totals: dict[str, float] = defaultdict(float)
    keyword_counts: dict[str, int] = defaultdict(int)
    for transaction, matched_keywords in transactions:
        amount_ht = get_amount_ht(transaction)
        for kw in matched_keywords:
            keyword_totals[kw] += amount_ht
            keyword_counts[kw] += 1

    summary_data = [
        ["Total Transactions", str(num_transactions)],
        ["Total Amount HT", f"{total_ht:.2f} EUR"],
    ]

    summary_table = Table(summary_data, colWidths=[8 * cm, 6 * cm])
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.lightgrey),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 0.3 * cm))

    # Keyword breakdown
    if keyword_totals:
        elements.append(Paragraph("Breakdown by Keyword", heading_style))

        keyword_data = [["Keyword", "Count", "Amount HT (EUR)"]]
        for kw in sorted(keyword_totals.keys()):
            keyword_data.append([
                kw.capitalize(),
                str(keyword_counts[kw]),
                f"{keyword_totals[kw]:.2f}",
            ])

        keyword_table = Table(keyword_data, colWidths=[6 * cm, 4 * cm, 4 * cm])
        keyword_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4472C4")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("PADDING", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#E8EEF7")]),
        ]))
        elements.append(keyword_table)

    # Transaction details
    elements.append(Spacer(1, 0.5 * cm))
    elements.append(Paragraph("Transaction Details", heading_style))

    if transactions:
        # Table header
        detail_data = [["Date", "Label", "Category", "Amount HT (EUR)"]]

        for transaction, matched_keywords in transactions:
            settled_at = transaction.get("settled_at", "")
            if settled_at:
                # Parse and format date
                try:
                    dt = datetime.fromisoformat(settled_at.replace("Z", "+00:00"))
                    date_str = dt.strftime("%Y-%m-%d")
                except ValueError:
                    date_str = settled_at[:10]
            else:
                date_str = "N/A"

            label = transaction.get("label", "N/A") or "N/A"
            # Truncate long labels
            if len(label) > 35:
                label = label[:32] + "..."

            category = transaction.get("category", "N/A") or "N/A"
            category = category.replace("_", " ").title()

            amount_ht = get_amount_ht(transaction)

            detail_data.append([date_str, label, category, f"{amount_ht:.2f}"])

        # Add total row
        detail_data.append(["", "", "TOTAL HT", f"{total_ht:.2f}"])

        detail_table = Table(detail_data, colWidths=[2.5 * cm, 7 * cm, 3.5 * cm, 3.5 * cm])
        detail_table.setStyle(TableStyle([
            # Header row
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4472C4")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            # Body
            ("FONTNAME", (0, 1), (-1, -2), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ALIGN", (-1, 0), (-1, -1), "RIGHT"),
            # Alternating row colors
            ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#E8EEF7")]),
            # Total row
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#2F5496")),
            ("TEXTCOLOR", (0, -1), (-1, -1), colors.white),
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ]))
        elements.append(detail_table)
    else:
        elements.append(Paragraph("No transactions found matching the criteria.", normal_style))

    doc.build(elements)


def _generate_separator_page(
    buffer: io.BytesIO,
    attachment_paths: list[tuple[str, str]],
) -> None:
    """Generate a separator page listing the attached invoices.

    Args:
        buffer: BytesIO buffer to write the PDF to.
        attachment_paths: List of (transaction_label, pdf_path) tuples.
    """
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Heading1"],
        fontSize=18,
        spaceAfter=20,
        alignment=1,
    )
    heading_style = ParagraphStyle(
        "CustomHeading",
        parent=styles["Heading2"],
        fontSize=14,
        spaceBefore=15,
        spaceAfter=10,
    )
    normal_style = styles["Normal"]

    elements = []

    elements.append(Paragraph("Appendix: Invoice Attachments", title_style))
    elements.append(Spacer(1, 0.5 * cm))
    elements.append(Paragraph(
        f"The following pages contain {len(attachment_paths)} invoice PDF(s) "
        "attached to the transactions in this report.",
        normal_style,
    ))
    elements.append(Spacer(1, 0.5 * cm))

    elements.append(Paragraph("Attached Invoices", heading_style))

    # List the attachments
    list_data = [["#", "Transaction"]]
    for i, (label, _) in enumerate(attachment_paths, 1):
        # Truncate long labels
        if len(label) > 60:
            label = label[:57] + "..."
        list_data.append([str(i), label])

    list_table = Table(list_data, colWidths=[1.5 * cm, 14 * cm])
    list_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4472C4")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#E8EEF7")]),
    ]))
    elements.append(list_table)

    doc.build(elements)
