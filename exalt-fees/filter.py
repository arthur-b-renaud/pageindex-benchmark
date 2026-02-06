"""Keyword filtering for Qonto transactions."""

from typing import Any

import yaml


def load_keywords(config_path: str = "config.yaml") -> list[str]:
    """Load keywords from the configuration file.

    Args:
        config_path: Path to the YAML configuration file.

    Returns:
        List of keywords (lowercase) to match against transactions.

    Raises:
        FileNotFoundError: If the config file doesn't exist.
        yaml.YAMLError: If the config file is invalid.
    """
    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    keywords = config.get("keywords", [])
    # Normalize to lowercase for case-insensitive matching
    return [kw.lower() for kw in keywords if isinstance(kw, str)]


def matches_keywords(transaction: dict[str, Any], keywords: list[str]) -> list[str]:
    """Check if a transaction matches any of the keywords.

    Performs case-insensitive substring matching on the transaction's
    label, note, and reference fields.

    Args:
        transaction: Transaction data from the Qonto API.
        keywords: List of lowercase keywords to match.

    Returns:
        List of keywords that matched (empty if no match).
    """
    # Fields to search in
    label = (transaction.get("label") or "").lower()
    note = (transaction.get("note") or "").lower()
    reference = (transaction.get("reference") or "").lower()

    searchable_text = f"{label} {note} {reference}"

    matched = []
    for keyword in keywords:
        if keyword in searchable_text:
            matched.append(keyword)

    return matched


def filter_transactions(
    transactions: list[dict[str, Any]], keywords: list[str]
) -> list[tuple[dict[str, Any], list[str]]]:
    """Filter transactions by keywords.

    Args:
        transactions: List of transactions from the Qonto API.
        keywords: List of lowercase keywords to match.

    Returns:
        List of tuples (transaction, matched_keywords) for transactions
        that matched at least one keyword.
    """
    results = []

    for transaction in transactions:
        matched = matches_keywords(transaction, keywords)
        if matched:
            results.append((transaction, matched))

    return results


def get_amount_ht(transaction: dict[str, Any]) -> float:
    """Calculate the HT (Hors Taxe) amount for a transaction.

    HT = amount - vat_amount. If vat_amount is not available,
    returns the full amount.

    Args:
        transaction: Transaction data from the Qonto API.

    Returns:
        The HT amount in EUR (always positive).
    """
    amount = abs(transaction.get("amount", 0) or 0)
    vat_amount = transaction.get("vat_amount")

    if vat_amount is not None:
        return abs(amount - abs(vat_amount))

    return amount
