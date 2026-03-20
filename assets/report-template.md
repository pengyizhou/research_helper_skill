# Literature Review: {{RESEARCH_TOPIC}}

**Generated**: {{DATE}}
**Research Question**: {{RESEARCH_QUESTION}}
**User's Contribution/Novelty Claim**: {{NOVELTY_CLAIM}}

---

## 1. Search Summary

- **Keywords**: {{KEYWORDS}}
- **Sources**: {{SOURCES_SEARCHED}}
- **Results**:
  - Semantic Scholar: {{S2_COUNT}} papers
  - OpenAlex: {{OA_COUNT}} papers
  - arXiv: {{ARXIV_COUNT}} papers
  - **After deduplication**: {{DEDUP_COUNT}} unique papers
- **Date range**: {{YEAR_MIN}}–{{YEAR_MAX}}
- **Notes**: {{SEARCH_NOTES}}

---

## 2. Top Papers (Deep Analysis)

{{FOR_EACH_PAPER}}

### 2.{{N}}. {{PAPER_TITLE}}

- **Authors**: {{AUTHORS}}
- **Year**: {{YEAR}} | **Venue**: {{VENUE}} | **Citations**: {{CITATION_COUNT}}
- **Sources**: {{SOURCES}}
- **Analysis basis**: {{FULL_TEXT_OR_ABSTRACT}}

**Key Contribution**: {{CONTRIBUTION}}

**Methodology**: {{METHODOLOGY}}

**Key Results**: {{RESULTS}}

**Limitations**: {{LIMITATIONS}}

**Relevance** ({{RELEVANCE_SCORE}}/5): {{RELEVANCE_EXPLANATION}}

**Overlap Rating**: {{OVERLAP_RATING}}
{{OVERLAP_EXPLANATION}}

**Gap/Opportunity**: {{GAP}}

{{END_FOR_EACH}}

---

## 3. Comparison Table

**IMPORTANT: render this as a markdown table. One row per paper. Use ✓, ✗, or ? for boolean columns.**

| # | Title | Year | Bucket | Novelty Risk | [feature cols per topic] | Overlap |
|---|-------|------|--------|--------------|--------------------------|---------|
{{COMPARISON_TABLE_ROWS}}

*(Feature columns are chosen based on the research topic — replace [feature cols per topic] with the 4–6 dimensions most relevant to the user's area)*

---

## 4. Thematic Summary

{{THEMATIC_CLUSTERS}}

### Trends

{{TRENDS}}

---

## 5. Gap Analysis

### Well-Explored Areas
{{WELL_EXPLORED}}

### Underexplored Areas
{{UNDEREXPLORED}}

### Overlap Distribution
- **High overlap**: {{HIGH_COUNT}} papers
- **Medium overlap**: {{MEDIUM_COUNT}} papers
- **Low overlap**: {{LOW_COUNT}} papers

### Methodological Gaps
{{METHOD_GAPS}}

### Dataset/Benchmark Gaps
{{DATA_GAPS}}

---

## 6. Suggested Contribution & Novelty Framing

{{NOVELTY_FRAMING}}

### Recommended Positioning
{{POSITIONING}}

### Potential Differentiators
{{DIFFERENTIATORS}}

---

## 7. Additional Considerations

### Key Research Groups
{{RESEARCH_GROUPS}}

### Datasets & Benchmarks
{{DATASETS}}

### Risks
{{RISKS}}

---

## 8. Limitations of This Review

{{LIMITATIONS_LIST}}

---

## 9. Full Paper List

| # | Title | Authors | Year | Citations | Direct Overlap | Supporting | Foundation | Bucket | Novelty Risk | Deep Read | Overlap Rating | Sources |
|---|-------|---------|------|-----------|---------------|------------|------------|--------|--------------|-----------|----------------|---------|
{{PAPER_TABLE_ROWS}}
