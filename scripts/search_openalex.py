# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "requests>=2.31",
# ]
# ///
"""Search OpenAlex for academic papers."""

import argparse
import json
import os
import sys
import time

import requests

API_URL = "https://api.openalex.org/works"
MAX_RETRIES = 3


def search(query: str, limit: int, mailto: str | None) -> list[dict]:
    params: dict = {
        "search": query,
        "filter": "type:article",
        "per_page": min(limit, 200),
        "sort": "cited_by_count:desc",
    }
    if mailto:
        params["mailto"] = mailto

    headers = {"Accept": "application/json"}

    for attempt in range(MAX_RETRIES):
        try:
            resp = requests.get(API_URL, params=params, headers=headers, timeout=30)
            if resp.status_code == 429:
                wait = 2 ** attempt
                print(f"Rate limited, retrying in {wait}s...", file=sys.stderr)
                time.sleep(wait)
                continue
            resp.raise_for_status()
            data = resp.json()
            works = data.get("results", [])
            results = []
            for w in works:
                # Extract DOI from the full URL
                doi_raw = w.get("doi") or ""
                doi = doi_raw.replace("https://doi.org/", "") if doi_raw else None

                # Extract arXiv ID from locations
                arxiv_id = None
                for loc in w.get("locations", []):
                    landing = loc.get("landing_page_url") or ""
                    if "arxiv.org/abs/" in landing:
                        arxiv_id = landing.split("arxiv.org/abs/")[-1]
                        break

                # Extract authors
                authors = []
                for authorship in w.get("authorships", []):
                    author = authorship.get("author", {})
                    name = author.get("display_name", "")
                    if name:
                        authors.append(name)

                results.append({
                    "title": w.get("title", ""),
                    "abstract": _reconstruct_abstract(w.get("abstract_inverted_index")),
                    "year": w.get("publication_year"),
                    "authors": authors,
                    "citation_count": w.get("cited_by_count", 0),
                    "doi": doi,
                    "arxiv_id": arxiv_id,
                    "url": w.get("id", ""),
                    "venue": (((w.get("primary_location") or {}).get("source") or {}).get("display_name", "")) if w.get("primary_location") else "",
                    "source": "openalex",
                })
            return results
        except requests.exceptions.RequestException as e:
            if attempt < MAX_RETRIES - 1:
                wait = 2 ** attempt
                print(f"Error: {e}, retrying in {wait}s...", file=sys.stderr)
                time.sleep(wait)
            else:
                print(f"Failed after {MAX_RETRIES} attempts: {e}", file=sys.stderr)
                return []
    return []


def _reconstruct_abstract(inverted_index: dict | None) -> str:
    """Reconstruct abstract from OpenAlex inverted index format."""
    if not inverted_index:
        return ""
    word_positions: list[tuple[int, str]] = []
    for word, positions in inverted_index.items():
        for pos in positions:
            word_positions.append((pos, word))
    word_positions.sort()
    return " ".join(w for _, w in word_positions)


def main():
    parser = argparse.ArgumentParser(description="Search OpenAlex")
    parser.add_argument("--query", required=True, help="Search query")
    parser.add_argument("--limit", type=int, default=50, help="Max results (default: 50)")
    parser.add_argument("--mailto", default=None, help="Email for polite pool (or set OPENALEX_MAILTO env)")
    args = parser.parse_args()

    mailto = args.mailto or os.environ.get("OPENALEX_MAILTO")
    if not mailto:
        print("No OPENALEX_MAILTO set — using default pool (slower).", file=sys.stderr)

    results = search(args.query, args.limit, mailto)
    print(f"Found {len(results)} papers from OpenAlex.", file=sys.stderr)
    json.dump(results, sys.stdout, indent=2)


if __name__ == "__main__":
    main()
