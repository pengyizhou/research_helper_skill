# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Deduplicate and merge paper results from multiple sources."""

import argparse
import json
import re
import sys


def normalize_title(title: str) -> set[str]:
    """Normalize title to a set of lowercase words for Jaccard similarity."""
    title = re.sub(r"[^\w\s]", "", title.lower())
    return set(title.split())


def jaccard_similarity(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def merge_papers(existing: dict, new: dict) -> dict:
    """Merge metadata from two records of the same paper."""
    merged = dict(existing)
    sources = set()
    for s in (existing.get("sources") or [existing.get("source", "unknown")]):
        sources.add(s)
    for s in (new.get("sources") or [new.get("source", "unknown")]):
        sources.add(s)
    merged["sources"] = sorted(sources)

    # Prefer Semantic Scholar for citation counts
    if "semantic_scholar" in (new.get("sources") or [new.get("source", "")]):
        merged["citation_count"] = new.get("citation_count", merged.get("citation_count", 0))
    else:
        merged["citation_count"] = max(
            existing.get("citation_count", 0) or 0,
            new.get("citation_count", 0) or 0,
        )

    # Prefer arXiv for PDF links
    if new.get("pdf_url") and not existing.get("pdf_url"):
        merged["pdf_url"] = new["pdf_url"]

    # Fill in missing fields
    for field in ("doi", "arxiv_id", "abstract", "url", "venue"):
        if not merged.get(field) and new.get(field):
            merged[field] = new[field]

    # Merge categories if present
    existing_cats = set(existing.get("categories") or [])
    new_cats = set(new.get("categories") or [])
    if existing_cats or new_cats:
        merged["categories"] = sorted(existing_cats | new_cats)

    # Remove singular 'source' field, replaced by 'sources'
    merged.pop("source", None)

    return merged


def deduplicate(papers: list[dict], similarity_threshold: float) -> list[dict]:
    """Deduplicate papers by DOI, arXiv ID, then title similarity."""
    # Index by DOI
    by_doi: dict[str, dict] = {}
    # Index by arXiv ID
    by_arxiv: dict[str, dict] = {}
    # All unique papers
    unique: list[dict] = []

    for paper in papers:
        doi = paper.get("doi")
        arxiv_id = paper.get("arxiv_id")

        # Check DOI match
        if doi and doi in by_doi:
            idx = by_doi[doi]["_idx"]
            unique[idx] = merge_papers(unique[idx], paper)
            # Also register arXiv ID if newly available
            if arxiv_id and arxiv_id not in by_arxiv:
                by_arxiv[arxiv_id] = {"_idx": idx}
            continue

        # Check arXiv ID match
        if arxiv_id and arxiv_id in by_arxiv:
            idx = by_arxiv[arxiv_id]["_idx"]
            unique[idx] = merge_papers(unique[idx], paper)
            if doi and doi not in by_doi:
                by_doi[doi] = {"_idx": idx}
            continue

        # Check title similarity
        title_words = normalize_title(paper.get("title", ""))
        matched = False
        for i, existing in enumerate(unique):
            existing_words = normalize_title(existing.get("title", ""))
            if jaccard_similarity(title_words, existing_words) >= similarity_threshold:
                unique[i] = merge_papers(existing, paper)
                if doi:
                    by_doi[doi] = {"_idx": i}
                if arxiv_id:
                    by_arxiv[arxiv_id] = {"_idx": i}
                matched = True
                break

        if not matched:
            idx = len(unique)
            unique.append(paper)
            # Ensure 'sources' field
            if "source" in unique[idx] and "sources" not in unique[idx]:
                unique[idx]["sources"] = [unique[idx].pop("source")]
            if doi:
                by_doi[doi] = {"_idx": idx}
            if arxiv_id:
                by_arxiv[arxiv_id] = {"_idx": idx}

    # Sort by citation count descending
    unique.sort(key=lambda p: p.get("citation_count", 0) or 0, reverse=True)
    return unique


def main():
    parser = argparse.ArgumentParser(description="Deduplicate paper results")
    parser.add_argument("--files", nargs="+", required=True, help="JSON result files to merge")
    parser.add_argument("--similarity-threshold", type=float, default=0.85,
                        help="Title Jaccard similarity threshold (default: 0.85)")
    args = parser.parse_args()

    all_papers = []
    for filepath in args.files:
        try:
            with open(filepath) as f:
                papers = json.load(f)
                if isinstance(papers, list):
                    all_papers.extend(papers)
                    print(f"Loaded {len(papers)} papers from {filepath}", file=sys.stderr)
                else:
                    print(f"Warning: {filepath} does not contain a JSON array, skipping.", file=sys.stderr)
        except (json.JSONDecodeError, FileNotFoundError) as e:
            print(f"Warning: Could not load {filepath}: {e}", file=sys.stderr)

    print(f"Total papers before dedup: {len(all_papers)}", file=sys.stderr)
    unique = deduplicate(all_papers, args.similarity_threshold)
    print(f"Unique papers after dedup: {len(unique)}", file=sys.stderr)

    json.dump(unique, sys.stdout, indent=2)


if __name__ == "__main__":
    main()
