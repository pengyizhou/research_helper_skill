# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "requests>=2.31",
# ]
# ///
"""Search Semantic Scholar for academic papers."""

import argparse
import json
import os
import sys
import time

import requests

API_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
FIELDS = "title,abstract,year,authors,citationCount,externalIds,url,venue"
MAX_RETRIES = 3
RATE_LIMIT_DELAY = 1.1  # 5 req/sec with API key


def search(query: str, limit: int, api_key: str | None, cs_only: bool) -> list[dict]:
    params = {
        "query": query,
        "limit": min(limit, 100),
        "fields": FIELDS,
    }
    if cs_only:
        params["fieldsOfStudy"] = "Computer Science"

    headers = {}
    if api_key:
        headers["x-api-key"] = api_key

    for attempt in range(MAX_RETRIES):
        try:
            time.sleep(RATE_LIMIT_DELAY)
            resp = requests.get(API_URL, params=params, headers=headers, timeout=30)
            if resp.status_code == 429:
                wait = 2 ** attempt
                print(f"Rate limited, retrying in {wait}s...", file=sys.stderr)
                time.sleep(wait)
                continue
            resp.raise_for_status()
            data = resp.json()
            papers = data.get("data", [])
            results = []
            for p in papers:
                ext = p.get("externalIds") or {}
                results.append({
                    "title": p.get("title", ""),
                    "abstract": p.get("abstract", ""),
                    "year": p.get("year"),
                    "authors": [a.get("name", "") for a in (p.get("authors") or [])],
                    "citation_count": p.get("citationCount", 0),
                    "doi": ext.get("DOI"),
                    "arxiv_id": ext.get("ArXiv"),
                    "url": p.get("url", ""),
                    "venue": p.get("venue", ""),
                    "source": "semantic_scholar",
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


def main():
    parser = argparse.ArgumentParser(description="Search Semantic Scholar")
    parser.add_argument("--query", required=True, help="Search query")
    parser.add_argument("--limit", type=int, default=50, help="Max results (default: 50)")
    parser.add_argument("--api-key", default=None, help="S2 API key (or set S2_API_KEY env)")
    parser.add_argument("--cs-only", action="store_true", help="Restrict to CS papers")
    args = parser.parse_args()

    api_key = args.api_key or os.environ.get("S2_API_KEY")
    if not api_key:
        print("No S2_API_KEY set — searches may be rate-limited.", file=sys.stderr)

    results = search(args.query, args.limit, api_key, args.cs_only)
    print(f"Found {len(results)} papers from Semantic Scholar.", file=sys.stderr)
    json.dump(results, sys.stdout, indent=2)


if __name__ == "__main__":
    main()
