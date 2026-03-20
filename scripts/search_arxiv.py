# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "requests>=2.31",
# ]
# ///
"""Search arXiv for academic papers."""

import argparse
import json
import sys
import time
import xml.etree.ElementTree as ET

import requests

API_URL = "http://export.arxiv.org/api/query"
ARXIV_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
MAX_RETRIES = 3
RATE_LIMIT_DELAY = 3  # arXiv asks for 3s between requests


def search(query: str, limit: int, category: str, sort_by: str) -> list[dict]:
    # Build arXiv query
    search_query = f"all:{query}"
    if category:
        search_query = f"cat:{category} AND {search_query}"

    params = {
        "search_query": search_query,
        "start": 0,
        "max_results": min(limit, 100),
        "sortBy": sort_by,
        "sortOrder": "descending",
    }

    for attempt in range(MAX_RETRIES):
        try:
            resp = requests.get(API_URL, params=params, timeout=30)
            resp.raise_for_status()
            return _parse_response(resp.text)
        except requests.exceptions.RequestException as e:
            if attempt < MAX_RETRIES - 1:
                wait = max(2 ** attempt, RATE_LIMIT_DELAY)
                print(f"Error: {e}, retrying in {wait}s...", file=sys.stderr)
                time.sleep(wait)
            else:
                print(f"Failed after {MAX_RETRIES} attempts: {e}", file=sys.stderr)
                return []
    return []


def _parse_response(xml_text: str) -> list[dict]:
    root = ET.fromstring(xml_text)
    results = []
    for entry in root.findall("atom:entry", ARXIV_NS):
        # Extract arXiv ID from the entry id URL
        entry_id = entry.findtext("atom:id", "", ARXIV_NS)
        arxiv_id = entry_id.split("/abs/")[-1] if "/abs/" in entry_id else entry_id

        # Remove version suffix for clean ID
        arxiv_id_clean = arxiv_id.split("v")[0] if "v" in arxiv_id else arxiv_id

        # Extract DOI if present
        doi = entry.findtext("arxiv:doi", None, ARXIV_NS)

        # Extract authors
        authors = []
        for author in entry.findall("atom:author", ARXIV_NS):
            name = author.findtext("atom:name", "", ARXIV_NS)
            if name:
                authors.append(name)

        # Extract categories
        categories = []
        for cat in entry.findall("atom:category", ARXIV_NS):
            term = cat.get("term", "")
            if term:
                categories.append(term)

        # Find PDF link
        pdf_url = ""
        for link in entry.findall("atom:link", ARXIV_NS):
            if link.get("title") == "pdf":
                pdf_url = link.get("href", "")
                break

        title = entry.findtext("atom:title", "", ARXIV_NS).strip().replace("\n", " ")
        abstract = entry.findtext("atom:summary", "", ARXIV_NS).strip().replace("\n", " ")

        # Parse published date for year
        published = entry.findtext("atom:published", "", ARXIV_NS)
        year = int(published[:4]) if published and len(published) >= 4 else None

        results.append({
            "title": title,
            "abstract": abstract,
            "year": year,
            "authors": authors,
            "citation_count": 0,  # arXiv doesn't provide citation counts
            "doi": doi,
            "arxiv_id": arxiv_id_clean,
            "url": entry_id,
            "venue": "arXiv",
            "pdf_url": pdf_url,
            "categories": categories,
            "source": "arxiv",
        })
    return results


def main():
    parser = argparse.ArgumentParser(description="Search arXiv")
    parser.add_argument("--query", required=True, help="Search query")
    parser.add_argument("--limit", type=int, default=50, help="Max results (default: 50)")
    parser.add_argument("--category", default="cs.*", help="arXiv category (default: cs.*)")
    parser.add_argument("--sort-by", default="relevance", choices=["relevance", "lastUpdatedDate", "submittedDate"],
                        help="Sort order (default: relevance)")
    args = parser.parse_args()

    results = search(args.query, args.limit, args.category, args.sort_by)
    print(f"Found {len(results)} papers from arXiv.", file=sys.stderr)
    json.dump(results, sys.stdout, indent=2)


if __name__ == "__main__":
    main()
