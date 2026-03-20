# research-helper

An [OpenClaw](https://openclaw.ai) skill for structured academic literature reviews in CS/AI research.

## What it does

Given a research topic and your proposed contribution, this skill:

1. Searches **Semantic Scholar**, **OpenAlex**, **arXiv**, and **LLM knowledge recall + live web search** in parallel
2. Deduplicates and ranks all results across sources
3. Scores every paper on three dimensions: direct overlap, supporting relevance, and foundational importance
4. Runs a **novelty risk audit** — surfaces the papers most likely to threaten your contribution first
5. Deep-reads selected papers via subagents (full PDF when available, abstract-only otherwise)
6. Produces a structured literature review report with gap analysis, novelty framing, and a comparison table

## Usage

Just talk to OpenClaw naturally:

> "Do a literature review on full-duplex spoken dialogue evaluation. My proposed contribution is a user-simulation-based adaptive evaluator."

Or trigger it explicitly:

> "research-helper: survey recent work on efficient attention mechanisms for transformers"

## Example session (The response templates may differ referring your backbone LLM used)

```
You: Do a literature review on efficient attention mechanisms for transformers.
     My idea is a hybrid sparse-dense attention approach for long-context inference.
(Or you can ask very specific questions to including your detailed idea, implementation, concepts, concerns, etc)

OpenClaw: Got it. Suggested keywords:
          - efficient attention transformers
          - sparse attention long context
          - linear attention approximation
          - long-range sequence modeling
          Papers to deep-analyze: 20? arXiv category: cs.LG + cs.CL?

You: Yes, use those. 20 papers is fine.

OpenClaw: Searching all sources... 142 found, 89 unique after dedup.
          Scored all 89 papers. Selected 20 (8 direct overlap, 8 supporting, 4 foundational).

          ⚠️ Closest Overlap Audit — top 10 by novelty risk:
          1. BigBird (2020, 3.2k citations) — direct_overlap: 5
          2. Longformer (2020, 5.1k citations) — direct_overlap: 5
          ...

OpenClaw: Done. Report saved to:
          ~/literature-review-efficient-attention-transformers.md
          ~/literature-review-efficient-attention-transformers.references.json
```

## Output

Every run saves two files:

| File | Contents |
|------|----------|
| `~/literature-review-{topic}.md` | Full report — 9 sections including comparison table, gap analysis, novelty framing |
| `~/literature-review-{topic}.references.json` | All papers as structured JSON — for programmatic use or import into reference managers |

## Directory structure

```
research-helper/
├── SKILL.md                        # OpenClaw skill definition and agent workflow
├── README.md                       # This file
├── scripts/
│   ├── search_semantic_scholar.py  # Search Semantic Scholar API
│   ├── search_openalex.py          # Search OpenAlex API
│   ├── search_arxiv.py             # Search arXiv API
│   ├── search_llm.py               # Gemini knowledge recall + Google Search grounding
│   ├── deduplicate.py              # Merge and deduplicate results across sources
│   └── fetch_paper_pdf.py          # Download OA PDFs (arXiv, Unpaywall, direct URL)
├── references/
│   └── report-format.md            # Section-by-section format specification
└── assets/
    └── report-template.md          # Fillable report template
```

All scripts use [PEP 723](https://peps.python.org/pep-0723/) inline metadata and run via `uv run` — no manual dependency installation needed.

## API keys

All APIs work without keys. Keys improve rate limits and unlock additional search sources.

Set them in `~/Library/LaunchAgents/ai.openclaw.gateway.plist` under `EnvironmentVariables` so OpenClaw and all spawned scripts inherit them:

| Variable | Service | Without key | Get one |
|----------|---------|-------------|---------|
| `S2_API_KEY` | Semantic Scholar | 1 req/sec | [semanticscholar.org/product/api](https://www.semanticscholar.org/product/api) |
| `OPENALEX_MAILTO` | OpenAlex | Default pool (slower) | Use your email |
| `UNPAYWALL_EMAIL` | Unpaywall (PDF lookup) | DOI-based PDF fetch disabled | Use your email |
| `OPENAI_API_KEY` | GPT-4o (knowledge mode) | GPT search skipped | [platform.openai.com](https://platform.openai.com) |
| `GEMINI_API_KEY` | Gemini + Google Search | LLM/web search skipped | [aistudio.google.com](https://aistudio.google.com) |

After editing the plist, reload the gateway:

```bash
launchctl unload ~/Library/LaunchAgents/ai.openclaw.gateway.plist
launchctl load ~/Library/LaunchAgents/ai.openclaw.gateway.plist
```

## Requirements

- [OpenClaw](https://openclaw.ai) (gateway running)
- [uv](https://docs.astral.sh/uv/) — for running scripts without manual installs (`brew install uv`)
- Python 3.10+
