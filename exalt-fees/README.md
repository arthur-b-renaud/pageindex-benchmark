# Exalt Fees - Qonto Invoice Generator

Generate expense reports from Qonto transactions for reinvoicing costs. Filters transactions by keywords, calculates HT (Hors Taxe) amounts, and produces a PDF report with attached invoices.

## Features

- Fetch transactions from Qonto API with date range filtering
- Filter by configurable keywords (matches label, note, reference)
- Calculate HT amounts (excluding VAT) in EUR
- Generate PDF report with summary and detailed breakdown
- Automatically download and append invoice PDFs from transaction attachments

## Setup

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) package manager
- Qonto account with API access

### Installation

```bash
# Clone the repository
cd exalt-fees

# Install dependencies
uv sync
```

### Configuration

1. **API Credentials** - Edit `.env` with your Qonto credentials:

```env
QONTO_LOGIN=your-organization-slug
QONTO_SECRET_KEY=your-secret-key
QONTO_IBAN=FR76XXXXXXXXXXXXXXXXXXXXXXXXX
```

Get these from: Qonto web app > Integrations and Partnerships > API key

2. **Keywords** - Edit `config.yaml` to set which transactions to include:

```yaml
keywords:
  - "hotel"
  - "taxi"
  - "restaurant"
  - "train"
  - "flight"
```

Transactions matching any keyword (case-insensitive) in their label, note, or reference will be included.

## Usage

```bash
# Generate report for a date range
uv run python main.py --from 2026-01-01 --to 2026-01-31

# Skip downloading invoice attachments
uv run python main.py --from 2026-01-01 --to 2026-01-31 --no-attachments

# Use a custom config file
uv run python main.py --from 2026-01-01 --to 2026-01-31 --config custom.yaml

# Specify output directory
uv run python main.py --from 2026-01-01 --to 2026-01-31 --output reports/
```

### Options

| Option | Description |
|--------|-------------|
| `--from` | Start date (YYYY-MM-DD format, required) |
| `--to` | End date (YYYY-MM-DD format, required) |
| `--config` | Path to config file (default: `config.yaml`) |
| `--output` | Output directory (default: `output/`) |
| `--no-attachments` | Skip downloading invoice PDFs |

## Output

The generated PDF includes:

1. **Summary** - Total transactions and HT amount
2. **Keyword breakdown** - Amounts grouped by matched keyword
3. **Transaction details** - Table with date, label, category, and HT amount
4. **Appendix** - List of attached invoices
5. **Invoice PDFs** - All PDF attachments from matching transactions

Reports are saved to `output/report_YYYY-MM-DD_YYYY-MM-DD_TIMESTAMP.pdf`

## Project Structure

```
exalt-fees/
├── .env                 # Qonto API credentials (not committed)
├── .env.example         # Credentials template
├── config.yaml          # Keywords configuration
├── pyproject.toml       # Project dependencies
├── main.py              # CLI entrypoint
├── qonto_client.py      # Qonto API wrapper
├── filter.py            # Keyword filtering logic
├── pdf_generator.py     # PDF report generation
└── output/              # Generated reports
```
