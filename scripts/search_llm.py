# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "requests>=2.31",
#   "openai>=1.0",
# ]
# ///
"""
Search for academic papers and web resources using LLMs.

Modes:
  knowledge  Query GPT-4o or Gemini for papers from training knowledge
  web        Query Gemini with Google Search grounding for live web results
             (finds recent preprints, blogs, GitHub repos, workshop papers)

Output: JSON array in the same schema as other search scripts.
Papers suggested by LLMs are marked verified=false until cross-checked.
"""

import argparse
import json
import os
import re
import sys
import time

import requests

MAX_RETRIES = 3

KNOWLEDGE_PROMPT = """\
You are a research assistant with deep knowledge of academic literature.

List all academic papers and relevant web resources you know about this topic: "{query}"

CRITICAL rules:
- Only include papers you are HIGHLY CONFIDENT actually exist with correct details
- If you are unsure about a title, author list, or year — OMIT the paper entirely
- Never fabricate or guess DOIs or arXiv IDs — leave them null if unknown
- Include workshop papers, technical reports, and thesis work if relevant
- Include up to 5 relevant blog posts, GitHub repos, or survey articles if you know them

Return ONLY a valid JSON array, no other text before or after.

Schema for each paper:
{{
  "type": "paper",
  "title": "exact paper title",
  "authors": ["First Last", ...],
  "year": 2023,
  "venue": "NeurIPS / arXiv / ACL / ICML / etc",
  "arxiv_id": "2309.12345",
  "doi": null,
  "abstract_summary": "1-2 sentence summary of contribution",
  "confidence": "high"
}}

Schema for each blog/report/repo:
{{
  "type": "web",
  "title": "title",
  "authors": ["Author or Organization"],
  "year": 2024,
  "url": "https://...",
  "abstract_summary": "1-2 sentence summary",
  "confidence": "high"
}}
"""

WEB_PROMPT = """\
Search the web for academic papers, preprints, blog posts, GitHub repos, \
and technical reports about: "{query}"

Find recent work (last 3 years preferred). For each result, extract structured info.

Return ONLY a valid JSON array, no other text.

Schema for papers/preprints:
{{
  "type": "paper",
  "title": "exact title",
  "authors": ["First Last", ...],
  "year": 2024,
  "venue": "arXiv / ACL / NeurIPS / etc",
  "arxiv_id": "2309.12345 or null",
  "doi": "10.xxxx/xxx or null",
  "url": "direct link or null",
  "abstract_summary": "1-2 sentence summary",
  "confidence": "high"
}}

Schema for blogs/repos/reports:
{{
  "type": "web",
  "title": "title",
  "authors": ["Author or Organization"],
  "year": 2024,
  "url": "https://...",
  "abstract_summary": "1-2 sentence summary",
  "confidence": "high"
}}

Include up to 30 results. No other text outside the JSON array.
"""


def _extract_json(text: str) -> list:
    """Extract JSON array from LLM response text, handling markdown fences."""
    text = text.strip()
    # Strip markdown code fences if present
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    text = text.strip()
    try:
        result = json.loads(text)
        if isinstance(result, list):
            return result
    except json.JSONDecodeError:
        pass
    # Try to find a JSON array anywhere in the text
    match = re.search(r"\[.*\]", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass
    print("Warning: could not parse JSON from LLM response.", file=sys.stderr)
    return []


def _normalize(items: list, mode: str, model_name: str) -> list[dict]:
    """Normalize LLM output to the common paper schema."""
    results = []
    for item in items:
        if not isinstance(item, dict):
            continue
        item_type = item.get("type", "paper")
        results.append({
            "title": item.get("title", ""),
            "abstract": item.get("abstract_summary", ""),
            "year": item.get("year"),
            "authors": item.get("authors", []),
            "citation_count": 0,
            "doi": item.get("doi"),
            "arxiv_id": item.get("arxiv_id"),
            "url": item.get("url", ""),
            "venue": item.get("venue", "web" if item_type == "web" else ""),
            "source": f"llm_{mode}",
            "llm_model": model_name,
            "llm_type": item_type,
            "verified": False,  # Must be cross-checked against S2/arXiv
            "confidence": item.get("confidence", "medium"),
        })
    return results


# ── GPT (knowledge mode only) ─────────────────────────────────────────────────

def search_gpt(query: str, api_key: str) -> list[dict]:
    try:
        from openai import OpenAI
    except ImportError:
        print("openai package not found. Run: pip install openai", file=sys.stderr)
        return []

    client = OpenAI(api_key=api_key)
    prompt = KNOWLEDGE_PROMPT.format(query=query)

    for attempt in range(MAX_RETRIES):
        try:
            resp = client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                max_tokens=4096,
            )
            text = resp.choices[0].message.content or ""
            items = _extract_json(text)
            return _normalize(items, "knowledge", "gpt-4o")
        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                wait = 2 ** attempt
                print(f"GPT error: {e}, retrying in {wait}s...", file=sys.stderr)
                time.sleep(wait)
            else:
                print(f"GPT failed after {MAX_RETRIES} attempts: {e}", file=sys.stderr)
                return []
    return []


# ── Gemini (knowledge + web grounding) ────────────────────────────────────────

GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def search_gemini_knowledge(query: str, api_key: str) -> list[dict]:
    url = f"{GEMINI_BASE}/gemini-3-flash-preview:generateContent"
    prompt = KNOWLEDGE_PROMPT.format(query=query)
    payload = {
        "contents": [{"parts": [{"text": prompt}], "role": "user"}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 4096},
    }
    return _gemini_request(url, payload, api_key, "knowledge", "gemini-3-flash-preview")


def search_gemini_web(query: str, api_key: str) -> list[dict]:
    """Gemini with Google Search grounding — finds live web results."""
    url = f"{GEMINI_BASE}/gemini-3-flash-preview:generateContent"
    prompt = WEB_PROMPT.format(query=query)
    payload = {
        "contents": [{"parts": [{"text": prompt}], "role": "user"}],
        "tools": [{"google_search": {}}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 4096},
    }
    return _gemini_request(url, payload, api_key, "web", "gemini-3-flash-preview")


def _gemini_request(url: str, payload: dict, api_key: str, mode: str, model_name: str) -> list[dict]:
    headers = {"Content-Type": "application/json"}
    params = {"key": api_key}

    for attempt in range(MAX_RETRIES):
        try:
            resp = requests.post(url, json=payload, headers=headers, params=params, timeout=60)
            if resp.status_code == 429:
                wait = 2 ** attempt
                print(f"Gemini rate limited, retrying in {wait}s...", file=sys.stderr)
                time.sleep(wait)
                continue
            resp.raise_for_status()
            data = resp.json()
            # Extract text from response
            candidates = data.get("candidates", [])
            if not candidates:
                print("Gemini returned no candidates.", file=sys.stderr)
                return []
            parts = candidates[0].get("content", {}).get("parts", [])
            text = "".join(p.get("text", "") for p in parts)
            items = _extract_json(text)
            return _normalize(items, mode, model_name)
        except requests.exceptions.RequestException as e:
            if attempt < MAX_RETRIES - 1:
                wait = 2 ** attempt
                print(f"Gemini error: {e}, retrying in {wait}s...", file=sys.stderr)
                time.sleep(wait)
            else:
                print(f"Gemini failed after {MAX_RETRIES} attempts: {e}", file=sys.stderr)
                return []
    return []


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Search for papers using LLMs")
    parser.add_argument("--query", required=True, help="Search query / topic")
    parser.add_argument(
        "--mode",
        choices=["knowledge", "web"],
        default="knowledge",
        help=(
            "knowledge: query LLM training knowledge for known papers; "
            "web: use Gemini Google Search grounding for live results (Gemini only)"
        ),
    )
    parser.add_argument(
        "--model",
        choices=["gemini"],
        default="gemini",
        help="LLM to use (gemini only; knowledge recall is handled by subagent in the main workflow)",
    )
    parser.add_argument("--gemini-key", default=None, help="Gemini API key (or set GEMINI_API_KEY env)")
    args = parser.parse_args()

    gemini_key = args.gemini_key or os.environ.get("GEMINI_API_KEY")

    results: list[dict] = []

    if args.mode == "web":
        if not gemini_key:
            print("Error: --mode web requires a Gemini API key (set GEMINI_API_KEY).", file=sys.stderr)
            sys.exit(1)
        print("Searching web via Gemini Google Search grounding...", file=sys.stderr)
        results = search_gemini_web(args.query, gemini_key)

    else:  # knowledge mode — Gemini only (GPT knowledge recall is done via subagent in the workflow)
        if gemini_key:
            print("Querying Gemini knowledge...", file=sys.stderr)
            results.extend(search_gemini_knowledge(args.query, gemini_key))
        else:
            print("No GEMINI_API_KEY — skipping Gemini knowledge search.", file=sys.stderr)

    if not results:
        print("No results returned.", file=sys.stderr)
        json.dump([], sys.stdout)
        sys.exit(0)

    print(
        f"Found {len(results)} items ({sum(1 for r in results if r['llm_type'] == 'paper')} papers, "
        f"{sum(1 for r in results if r['llm_type'] == 'web')} web resources). "
        f"All marked verified=false — cross-check before use.",
        file=sys.stderr,
    )
    json.dump(results, sys.stdout, indent=2)


if __name__ == "__main__":
    main()
