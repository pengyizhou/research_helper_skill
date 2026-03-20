# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "requests>=2.31",
# ]
# ///
"""Download open-access PDFs from arXiv, Unpaywall, or direct URL."""

import argparse
import os
import re
import sys
import time

import requests

MAX_RETRIES = 3
OUTPUT_DIR = "/tmp/research-helper"
ARXIV_RATE_LIMIT = 3  # seconds


def fetch_from_arxiv(arxiv_id: str, output_dir: str) -> str | None:
    """Download PDF from arXiv."""
    # Clean the ID
    arxiv_id = arxiv_id.strip().rstrip("/")
    url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
    return _download(url, output_dir, f"arxiv_{arxiv_id.replace('/', '_')}.pdf", rate_limit=ARXIV_RATE_LIMIT)


def fetch_from_unpaywall(doi: str, email: str, output_dir: str) -> str | None:
    """Look up OA PDF via Unpaywall API."""
    url = f"https://api.unpaywall.org/v2/{doi}"
    params = {"email": email}

    for attempt in range(MAX_RETRIES):
        try:
            resp = requests.get(url, params=params, timeout=15)
            if resp.status_code == 404:
                print(f"DOI not found in Unpaywall: {doi}", file=sys.stderr)
                return None
            if resp.status_code == 429:
                wait = 2 ** attempt
                print(f"Unpaywall rate limited, retrying in {wait}s...", file=sys.stderr)
                time.sleep(wait)
                continue
            resp.raise_for_status()
            data = resp.json()

            # Check best OA location
            best_oa = data.get("best_oa_location")
            if best_oa:
                pdf_url = best_oa.get("url_for_pdf") or best_oa.get("url")
                if pdf_url:
                    safe_doi = re.sub(r"[^\w]", "_", doi)
                    return _download(pdf_url, output_dir, f"doi_{safe_doi}.pdf")

            # Check other OA locations
            for loc in data.get("oa_locations", []):
                pdf_url = loc.get("url_for_pdf") or loc.get("url")
                if pdf_url and pdf_url.endswith(".pdf"):
                    safe_doi = re.sub(r"[^\w]", "_", doi)
                    return _download(pdf_url, output_dir, f"doi_{safe_doi}.pdf")

            print(f"No OA PDF found via Unpaywall for DOI: {doi}", file=sys.stderr)
            return None
        except requests.exceptions.RequestException as e:
            if attempt < MAX_RETRIES - 1:
                wait = 2 ** attempt
                print(f"Unpaywall error: {e}, retrying in {wait}s...", file=sys.stderr)
                time.sleep(wait)
            else:
                print(f"Unpaywall failed after {MAX_RETRIES} attempts: {e}", file=sys.stderr)
                return None
    return None


def fetch_from_url(url: str, output_dir: str) -> str | None:
    """Download PDF from a direct URL."""
    # Generate filename from URL
    filename = re.sub(r"[^\w.]", "_", url.split("/")[-1])
    if not filename.endswith(".pdf"):
        filename += ".pdf"
    return _download(url, output_dir, filename)


def _download(url: str, output_dir: str, filename: str, rate_limit: int = 0) -> str | None:
    """Download a file with retries."""
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, filename)

    # Skip if already downloaded
    if os.path.exists(output_path) and os.path.getsize(output_path) > 1000:
        print(f"Already downloaded: {output_path}", file=sys.stderr)
        return output_path

    for attempt in range(MAX_RETRIES):
        try:
            if rate_limit > 0:
                time.sleep(rate_limit)

            resp = requests.get(url, timeout=60, stream=True, headers={
                "User-Agent": "research-helper/1.0 (academic research tool)"
            })
            if resp.status_code == 429:
                wait = 2 ** attempt
                print(f"Rate limited on {url}, retrying in {wait}s...", file=sys.stderr)
                time.sleep(wait)
                continue
            resp.raise_for_status()

            with open(output_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    f.write(chunk)

            size = os.path.getsize(output_path)
            if size < 1000:
                print(f"Downloaded file too small ({size} bytes), may not be a valid PDF.", file=sys.stderr)
                os.remove(output_path)
                return None

            print(f"Downloaded {size} bytes to {output_path}", file=sys.stderr)
            return output_path
        except requests.exceptions.RequestException as e:
            if attempt < MAX_RETRIES - 1:
                wait = 2 ** attempt
                print(f"Download error: {e}, retrying in {wait}s...", file=sys.stderr)
                time.sleep(wait)
            else:
                print(f"Download failed after {MAX_RETRIES} attempts: {e}", file=sys.stderr)
                return None
    return None


def main():
    parser = argparse.ArgumentParser(description="Fetch open-access paper PDFs")
    parser.add_argument("--arxiv-id", help="arXiv paper ID (e.g., 2009.14794)")
    parser.add_argument("--doi", help="Paper DOI for Unpaywall lookup")
    parser.add_argument("--url", help="Direct PDF URL")
    parser.add_argument("--email", default=None, help="Email for Unpaywall (or set UNPAYWALL_EMAIL env)")
    parser.add_argument("--output-dir", default=OUTPUT_DIR, help=f"Output directory (default: {OUTPUT_DIR})")
    args = parser.parse_args()

    if not any([args.arxiv_id, args.doi, args.url]):
        parser.error("At least one of --arxiv-id, --doi, or --url is required")

    result = None

    # Try arXiv first
    if args.arxiv_id:
        print(f"Fetching from arXiv: {args.arxiv_id}", file=sys.stderr)
        result = fetch_from_arxiv(args.arxiv_id, args.output_dir)

    # Try Unpaywall via DOI
    if not result and args.doi:
        email = args.email or os.environ.get("UNPAYWALL_EMAIL")
        if not email:
            print("No email provided for Unpaywall (set UNPAYWALL_EMAIL env or use --email).", file=sys.stderr)
        else:
            print(f"Looking up OA version via Unpaywall: {args.doi}", file=sys.stderr)
            result = fetch_from_unpaywall(args.doi, email, args.output_dir)

    # Try direct URL
    if not result and args.url:
        print(f"Fetching from URL: {args.url}", file=sys.stderr)
        result = fetch_from_url(args.url, args.output_dir)

    if result:
        # Print path to stdout for the caller
        print(result)
    else:
        print("No open-access PDF available.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
