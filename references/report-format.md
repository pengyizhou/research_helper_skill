# Literature Review Report Format

This document defines the structure and content expectations for each section of the research helper report.

## 1. Search Summary

- **Keywords used**: List all keyword variants searched
- **Sources queried**: Which APIs were searched (Semantic Scholar, OpenAlex, arXiv)
- **Paper counts**: Total found per source, total after deduplication
- **Date range**: Earliest and latest publication years in results
- **Any API failures or limitations**: Note if any source was unavailable

## 2. Top Papers (Deep Analysis)

For each deeply analyzed paper, include:

- **Title** and citation info (authors, year, venue)
- **Citation count** and sources found in
- **Key Contribution**: 1-2 sentence summary of the paper's main contribution
- **Methodology**: Approach, model architecture, or technique used
- **Key Results**: Main quantitative or qualitative findings
- **Limitations**: Acknowledged or identified weaknesses
- **Relevance to Research Question**: How this paper relates to the user's topic (1-5 score with explanation)
- **Overlap Rating**: `High` / `Medium` / `Low` — conceptual overlap with user's proposed work
  - **High**: Addresses the same core problem with a similar approach
  - **Medium**: Related problem or different approach to the same problem
  - **Low**: Tangentially related, different problem space
- **Gap/Opportunity**: What this paper leaves open that the user could address
- **Analysis basis**: Full-text or abstract-only (note if PDF was unavailable)

## 3. Comparison Table

**Always rendered as a markdown table — never as bullet lists or prose.**

- One row per deeply analyzed paper
- Columns are the key boolean dimensions relevant to the user's research question — choose columns based on what matters for the specific topic
- Typical columns: Title, Year, and 4–6 feature dimensions (e.g., Spoken, Full-Duplex, User Simulation, Profile-Conditioned, Adaptive Eval, Overlap)
- Cell values: ✓ (yes), ✗ (no), ? (unclear/partial)
- Overlap column: High / Medium / Low / Background
- Sort rows by Overlap (High → Medium → Low → Background), then year descending

## 4. Thematic Summary

- Group papers into thematic clusters (e.g., "attention efficiency", "sparse methods", "hardware-aware optimization")
- Identify trends: growing areas, declining interest, emerging directions
- Note methodological patterns across papers

## 5. Gap Analysis

- **Well-explored areas**: Topics with extensive coverage and strong results
- **Underexplored areas**: Topics with few papers or weak results
- **Overlap distribution**: Summary count of High/Medium/Low overlap papers
- **Methodological gaps**: Approaches that haven't been tried
- **Dataset/benchmark gaps**: Missing evaluations
- **Theoretical gaps**: Missing formal analysis or proofs

## 6. Suggested Contribution & Novelty Framing

- How to position the user's work relative to existing literature
- Specific novelty claims supported by the gap analysis
- Suggested framing for introduction/related work sections
- Potential differentiators: methodology, scale, domain, theoretical contribution

## 7. Additional Considerations

- **Key research groups**: Active groups/labs to be aware of and cite
- **Datasets and benchmarks**: Standard evaluation setups in this area
- **Upcoming venues**: Relevant conferences with approaching deadlines
- **Risks**: Potential concurrent work, rapidly evolving areas

## 8. Limitations of This Review

- APIs that failed or returned errors
- Papers analyzed from abstract only (no full text)
- Coverage gaps: sources not searched, languages not covered
- Date limitations: very recent preprints may be missing
- Citation counts may be incomplete for recent papers

## 9. Full Paper List

A table of ALL deduplicated papers (not just deeply analyzed ones):

| # | Title | Authors | Year | Venue | Citations | Relevance | Selected | Overlap | Sources |
|---|-------|---------|------|-------|-----------|-----------|----------|---------|---------|

- Sorted by relevance score (descending), then citation count
- Include relevance score (1-5) from abstract screening
- Include overlap rating where assessed
- "Selected" column: ✓ if chosen for deep analysis, blank otherwise

## Companion File: `.references.json`

Saved alongside the `.md` report. Contains the same paper list as Section 9 but as a structured JSON array — useful for programmatic access, importing into reference managers, or follow-up scripts. Includes all fields: title, authors, year, venue, citation_count, doi, arxiv_id, url, sources, relevance_score, overlap_rating, deep_analyzed, verified.
