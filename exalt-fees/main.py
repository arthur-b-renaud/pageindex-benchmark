#!/usr/bin/env python3
"""CLI entrypoint for the Qonto expense report generator."""

import argparse
import os
import shutil
import sys
import tempfile
from datetime import datetime

from dotenv import load_dotenv

from filter import filter_transactions, get_amount_ht, load_keywords
from pdf_generator import generate_report
from qonto_client import QontoClient


def parse_date(date_str: str) -> str:
    """Parse and validate a date string.

    Args:
        date_str: Date in YYYY-MM-DD format.

    Returns:
        ISO 8601 formatted datetime string for the start of the day.

    Raises:
        argparse.ArgumentTypeError: If the date format is invalid.
    """
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return dt.strftime("%Y-%m-%dT00:00:00.000Z")
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"Invalid date format: {date_str}. Use YYYY-MM-DD."
        )


def parse_date_end(date_str: str) -> str:
    """Parse and validate an end date string.

    Args:
        date_str: Date in YYYY-MM-DD format.

    Returns:
        ISO 8601 formatted datetime string for the end of the day.

    Raises:
        argparse.ArgumentTypeError: If the date format is invalid.
    """
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return dt.strftime("%Y-%m-%dT23:59:59.999Z")
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"Invalid date format: {date_str}. Use YYYY-MM-DD."
        )


def main() -> int:
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        description="Generate expense reports from Qonto transactions.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --from 2026-01-01 --to 2026-01-31
  python main.py --from 2026-01-01 --to 2026-01-31 --config custom_config.yaml
        """,
    )
    parser.add_argument(
        "--from",
        dest="date_from",
        required=True,
        help="Start date (YYYY-MM-DD format)",
    )
    parser.add_argument(
        "--to",
        dest="date_to",
        required=True,
        help="End date (YYYY-MM-DD format)",
    )
    parser.add_argument(
        "--config",
        default="config.yaml",
        help="Path to the configuration file (default: config.yaml)",
    )
    parser.add_argument(
        "--output",
        default="output",
        help="Output directory for generated PDFs (default: output)",
    )
    parser.add_argument(
        "--no-attachments",
        action="store_true",
        help="Skip downloading and attaching invoice PDFs",
    )

    args = parser.parse_args()

    # Load environment variables
    load_dotenv()

    # Validate and parse dates
    try:
        date_from_iso = parse_date(args.date_from)
        date_to_iso = parse_date_end(args.date_to)
    except argparse.ArgumentTypeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    # Load keywords
    try:
        keywords = load_keywords(args.config)
        print(f"Loaded {len(keywords)} keywords from {args.config}")
    except FileNotFoundError:
        print(f"Error: Configuration file not found: {args.config}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Error loading configuration: {e}", file=sys.stderr)
        return 1

    if not keywords:
        print("Warning: No keywords configured. All transactions will be excluded.")

    # Initialize Qonto client
    try:
        client = QontoClient.from_env()
        print("Qonto client initialized")
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        print("Make sure to set QONTO_LOGIN, QONTO_SECRET_KEY, and QONTO_IBAN in your .env file.")
        return 1

    # Validate credentials by fetching organization info
    try:
        org = client.get_organization()
        org_name = org.get("organization", {}).get("name", "Unknown")
        print(f"Connected to organization: {org_name}")
    except Exception as e:
        print(f"Error: Failed to connect to Qonto API: {e}", file=sys.stderr)
        return 1

    # Fetch transactions
    print(f"Fetching transactions from {args.date_from} to {args.date_to}...")
    try:
        transactions = client.get_transactions(
            settled_at_from=date_from_iso,
            settled_at_to=date_to_iso,
        )
        print(f"Fetched {len(transactions)} transactions")
    except Exception as e:
        print(f"Error fetching transactions: {e}", file=sys.stderr)
        return 1

    # Filter transactions by keywords
    filtered = filter_transactions(transactions, keywords)
    print(f"Found {len(filtered)} transactions matching keywords")

    if not filtered:
        print("No transactions match the configured keywords. No report generated.")
        return 0

    # Calculate totals
    total_ht = sum(get_amount_ht(t) for t, _ in filtered)
    print(f"Total HT amount: {total_ht:.2f} EUR")

    # Download attachments if requested
    attachment_paths: list[tuple[str, str]] = []
    temp_dir = None

    if not args.no_attachments:
        temp_dir = tempfile.mkdtemp(prefix="qonto_invoices_")
        print(f"Downloading invoice attachments to {temp_dir}...")

        for transaction, _ in filtered:
            tx_id = transaction.get("id")
            tx_label = transaction.get("label", "Unknown")

            if tx_id:
                # Create a safe prefix from the transaction label
                safe_prefix = "".join(
                    c if c.isalnum() else "_" for c in tx_label[:20]
                )
                downloaded = client.download_pdf_attachments(
                    tx_id, temp_dir, prefix=safe_prefix
                )
                for path in downloaded:
                    attachment_paths.append((tx_label, path))

        print(f"Downloaded {len(attachment_paths)} invoice PDF(s)")

    # Ensure output directory exists
    os.makedirs(args.output, exist_ok=True)

    # Generate the report
    print("Generating PDF report...")
    try:
        output_path = generate_report(
            transactions=filtered,
            date_from=args.date_from,
            date_to=args.date_to,
            output_dir=args.output,
            attachment_paths=attachment_paths if attachment_paths else None,
        )
        print(f"\nReport generated: {output_path}")
    except Exception as e:
        print(f"Error generating report: {e}", file=sys.stderr)
        return 1
    finally:
        # Clean up temp directory
        if temp_dir and os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)

    # Print summary
    print("\n" + "=" * 50)
    print("SUMMARY")
    print("=" * 50)
    print(f"Period: {args.date_from} to {args.date_to}")
    print(f"Transactions: {len(filtered)}")
    print(f"Total HT: {total_ht:.2f} EUR")
    print(f"Invoices attached: {len(attachment_paths)}")
    print(f"Output: {output_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
