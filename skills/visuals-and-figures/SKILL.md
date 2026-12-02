---
name: visuals-and-figures
description: How to choose, verify, generate and embed data graphs and tables directly inside the annual report. Covers which chart fits which data, the evidence rule for chart values, captions, and placement. Use whenever a chapter has comparable figures and during report planning.
---

# Visuals and Figures

A good annual report shows what matters visually: trends, comparisons, and composition, embedded directly inside the chapters where they are discussed. Every visual must earn its place, be verifiable, and appear inside the final report (never left as an unreferenced file).

## Graphs: `make_data_chart`
Call `make_data_chart(title, chart_type, labels, series, unit, source_chunk_ids, caption)`.
- **Evidence rule.** Every value must appear literally in a cited chunk. Copy figures exactly as the source states them and pass the `chunk_id` values from `search_evidence`. Code refuses any value that is not in those chunks. Do not round, convert units or estimate. If refused, fix the value from the chunk.
- **Choosing the chart:**
  | Data | chart_type |
  |---|---|
  | Change over years or quarters | `line` (several series allowed) |
  | Compare categories or segments, or two periods side by side | `bar` (up to 4 series) |
  | Ranked list (regions, clients, products) | `barh` (one series) |
  | Shares of a whole that add up (revenue mix) | `pie` (one series, 2-8 slices) |
- Title includes what, unit, scope (Consolidated/Standalone) and period. Labels are short. Use 2-12 labels.
- **Where graphs help:** year at a glance (KPI bars), segment revenue & EBITDA mix, multi-year revenue and profit trajectory, margin/return ratio trends, regional split, capex/debt evolution, workforce and attrition, emissions and energy. Aim for **1-2 charts in every data-rich chapter** (4-10+ charts across a full report). No decorative charts; a chart needs at least two comparable figures.
- **Mandatory Embedding Rule:** Always paste the returned `markdown` line (`![...](fig_xxx.png)`) on its own line inside your drafted chapter right after the paragraph it supports, and explain in the prose what the chart shows. Never generate a chart without embedding it in the report.
- A table is better than a chart when readers need exact values or there are more than 12 items.

## External Pictures
Do NOT download external photos/logos via `fetch_image`. Focus exclusively on verified, data-driven graphs (`make_data_chart`, `make_charts`) and structured Markdown tables embedded directly inside the annual report.

## Tables
Use Markdown tables for exact figures: no blank cells, currency, unit, scope, and period in the header, and a source line under the table when it is not obvious.

## Placement and captions
Graphs sit next to the text that discusses them inside the relevant chapter. Each has a caption stating what it shows and its source (the tool builds this). When `assemble_report` exports `.docx` and `.pdf`, every embedded chart is rendered directly inside the document pages.