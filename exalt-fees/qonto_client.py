"""Qonto API client for fetching transactions and attachments."""

import os
from typing import Any

import requests


class QontoClient:
    """Client for interacting with the Qonto API v2."""

    BASE_URL = "https://thirdparty.qonto.com/v2"

    def __init__(self, login: str, secret_key: str, iban: str):
        """Initialize the Qonto client.

        Args:
            login: Organization slug (login identifier).
            secret_key: API secret key.
            iban: IBAN of the bank account to query.
        """
        self.login = login
        self.secret_key = secret_key
        self.iban = iban
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"{login}:{secret_key}",
            "Content-Type": "application/json",
        })

    @classmethod
    def from_env(cls) -> "QontoClient":
        """Create a QontoClient from environment variables.

        Expects QONTO_LOGIN, QONTO_SECRET_KEY, and QONTO_IBAN to be set.
        """
        login = os.environ.get("QONTO_LOGIN")
        secret_key = os.environ.get("QONTO_SECRET_KEY")
        iban = os.environ.get("QONTO_IBAN")

        if not all([login, secret_key, iban]):
            missing = []
            if not login:
                missing.append("QONTO_LOGIN")
            if not secret_key:
                missing.append("QONTO_SECRET_KEY")
            if not iban:
                missing.append("QONTO_IBAN")
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")

        return cls(login, secret_key, iban)

    def get_organization(self) -> dict[str, Any]:
        """Fetch organization info to validate credentials.

        Returns:
            Organization data from the API.

        Raises:
            requests.HTTPError: If the API request fails.
        """
        response = self.session.get(f"{self.BASE_URL}/organization")
        response.raise_for_status()
        return response.json()

    def get_transactions(
        self,
        settled_at_from: str | None = None,
        settled_at_to: str | None = None,
    ) -> list[dict[str, Any]]:
        """Fetch all transactions for the configured IBAN.

        Args:
            settled_at_from: Start date filter (ISO 8601 format).
            settled_at_to: End date filter (ISO 8601 format).

        Returns:
            List of all transactions matching the filters.

        Raises:
            requests.HTTPError: If the API request fails.
        """
        all_transactions = []
        page = 1

        while True:
            params: dict[str, Any] = {
                "iban": self.iban,
                "status[]": "completed",
                "sort_by": "settled_at:asc",
                "page": page,
                "per_page": 100,
            }

            if settled_at_from:
                params["settled_at_from"] = settled_at_from
            if settled_at_to:
                params["settled_at_to"] = settled_at_to

            response = self.session.get(f"{self.BASE_URL}/transactions", params=params)
            response.raise_for_status()
            data = response.json()

            transactions = data.get("transactions", [])
            all_transactions.extend(transactions)

            meta = data.get("meta", {})
            current_page = meta.get("current_page", 1)
            total_pages = meta.get("total_pages", 1)

            if current_page >= total_pages:
                break

            page += 1

        return all_transactions

    def get_attachments(self, transaction_id: str) -> list[dict[str, Any]]:
        """Fetch attachments for a specific transaction.

        Args:
            transaction_id: The transaction ID (uuid format).

        Returns:
            List of attachment metadata including download URLs.
            URLs are valid for 30 minutes.

        Raises:
            requests.HTTPError: If the API request fails.
        """
        response = self.session.get(
            f"{self.BASE_URL}/transactions/{transaction_id}/attachments"
        )
        response.raise_for_status()
        return response.json().get("attachments", [])

    def download_attachment(self, url: str, dest_path: str) -> bool:
        """Download an attachment from its temporary URL.

        Args:
            url: The temporary S3 URL for the attachment.
            dest_path: Local path to save the file.

        Returns:
            True if download succeeded, False otherwise.
        """
        try:
            # Replace escaped ampersands if present
            clean_url = url.replace("\\u0026", "&")
            response = requests.get(clean_url, timeout=30)
            response.raise_for_status()

            with open(dest_path, "wb") as f:
                f.write(response.content)

            return True
        except (requests.RequestException, OSError) as e:
            print(f"Warning: Failed to download attachment: {e}")
            return False

    def download_pdf_attachments(
        self, transaction_id: str, dest_dir: str, prefix: str = ""
    ) -> list[str]:
        """Download all PDF attachments for a transaction.

        Args:
            transaction_id: The transaction ID.
            dest_dir: Directory to save downloaded PDFs.
            prefix: Optional prefix for filenames.

        Returns:
            List of paths to downloaded PDF files.
        """
        attachments = self.get_attachments(transaction_id)
        downloaded_paths = []

        for i, attachment in enumerate(attachments):
            if attachment is None:
                continue

            # Check for PDF attachments (regular or probative)
            pdf_url = None
            file_name = None

            # Check probative attachment first (PAdES compliant)
            probative = attachment.get("probative_attachment")
            if probative and probative.get("status") == "available":
                if probative.get("file_content_type") == "application/pdf":
                    pdf_url = probative.get("url")
                    file_name = probative.get("file_name", f"probative_{i}.pdf")

            # Fall back to regular attachment if no probative PDF
            if not pdf_url and attachment.get("file_content_type") == "application/pdf":
                pdf_url = attachment.get("url")
                file_name = attachment.get("file_name", f"attachment_{i}.pdf")

            if pdf_url and file_name:
                # Ensure .pdf extension
                if not file_name.lower().endswith(".pdf"):
                    file_name += ".pdf"

                # Create safe filename
                safe_name = f"{prefix}_{i}_{file_name}" if prefix else f"{i}_{file_name}"
                safe_name = "".join(c if c.isalnum() or c in "._-" else "_" for c in safe_name)
                dest_path = os.path.join(dest_dir, safe_name)

                if self.download_attachment(pdf_url, dest_path):
                    downloaded_paths.append(dest_path)

        return downloaded_paths
