---
name: visuals-and-figures
description: How to choose, verify and place graphs, data tables and pictures in a report. Covers which chart fits which data, the evidence rule for chart values, permitted picture sources, captions and placement. Use whenever a chapter has comparable figures or a planned picture, and during planning of figures.
---

# Visuals and Figures

A good annual report shows what matters: trends, comparisons, composition, and the faces and places behind the numbers. Every visual must earn its place and be verifiable.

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
- Title includes what, unit and period. Labels are short. Use 2-12 labels.
- **Where graphs help:** year at a glance (KPI bars), segment revenue mix, multi-year revenue and profit, margin trend, regional split, workforce and attrition, emissions and energy, shareholder returns.
- Put the returned `markdown` line on its own line right after the paragraph it supports. Say in the text what the graph shows.
- A table is better than a chart when readers need exact values or there are more than 12 items.
- Aim for one or two graphs in each data-rich chapter. No decorative charts. A chart needs at least two comparable figures.

## Pictures: `fetch_image`
Call `fetch_image(url, caption)`.
- **Permitted sources only:** the company's own website, an official regulator or exchange site (approved domain), and Wikimedia Commons (`upload.wikimedia.org/wikipedia/commons/...`). Never search-engine images, social media, stock sites, or Wikipedia's local fair-use files. JPEG or PNG; for a logo use the PNG thumbnail URL.
- **Which pictures matter:** logo, headquarters, leadership team (named public officers), flagship products or platforms, major facilities. About 4-12 per report. No decorative stock pictures.
- Find candidate image URLs on the company's own pages found via `search_company_sources`, or on Commons. If a picture is refused or unavailable, skip it and do not mention it.
- Use the returned `markdown` line as it is. It carries the credit. Never write an image link by hand.
- Pictures can be protected by copyright. The tool records the source and credit. The user must confirm usage rights before publishing.

## Tables
Use Markdown tables for exact figures: no blank cells, currency, unit and period in the header, a source line under the table when it is not obvious.

## Placement and captions
Graphs and pictures sit next to the text that discusses them. Each has a caption stating what it shows and its source or credit (the tools build this).