![Project Overview](assets/project_overview.png)
# Job Market Skill Moat Engine

AI-assisted analytics project that combines a Naukri job-information scraper with a skill-moat analysis workflow.

The goal was to answer one practical question:

> For a BI / SQL / Excel / reporting candidate profile, which add-on skills have better interview-conversion potential based on real job-market evidence?

This is a public-safe portfolio version. It does not include raw scraped job descriptions, cookies, browser profiles, private headers, contact details, or large raw datasets.

## Project in one line

Scraped Naukri job-market data → cleaned and enriched job records → analyzed skill demand, competition, domain lock, education lock, experience lock, and bundle dependency → ranked add-on skill moats by likely conversion value.

## Simple folder map

```text
pipeline/
  01_naukri_scraper/          # collects job cards and full job details
  02_dataset_preparation/     # dedupe, noise filtering, merge, applicant/opening fixes
  03_skill_moat_analysis/     # converts enriched job data into skill-moat ranking logic

config_examples/              # safe example configs only, no real cookies/headers
data_reference/               # schemas and small sample outputs, not raw scraped data
results/                      # final aggregate decision outputs
reports/                      # methodology, confidence checks, AI-assisted disclosure
scripts/                      # public-safety check before GitHub upload
```

## What each stage does

### 1. `pipeline/01_naukri_scraper/`
Collects job information from Naukri search pages and job-detail pages. It covers keyword-driven scraping, resume-safe logging, skipped-job tracking, and full-JD capture where available.

### 2. `pipeline/02_dataset_preparation/`
Turns raw scraped outputs into a cleaner market dataset. It includes URL/job-ID deduplication, title-noise filtering, score tagging, full-JD/card-data merge, applicant extraction, opening extraction, and metric fixes.

### 3. `pipeline/03_skill_moat_analysis/`
Represents the analytical bridge from enriched job data to final moat ranking. The full internal analysis evaluated demand quality, company breadth, applicant pressure, domain lock, education lock, experience lock, required-along co-skills, bundle dependency, and profile fit.

## Main outputs

| File | Purpose |
|---|---|
| `results/final_moat_ranking_patched_no_rerank.csv` | Final ranked skill-moat decision table |
| `results/scoring_formula_component_weights.csv` | Scoring weight reference |
| `data_reference/sample_outputs/final_moat_ranking_top10_sample.csv` | Small top-10 sample for quick viewing |
| `data_reference/schemas/` | Column schemas for excluded full datasets |

## Final top-ranked moats from this run

| Rank | Moat | Score | Tier | Clean target jobs | Unique companies |
|---:|---|---:|---|---:|---:|
| 1 | Jira / Agile Product Analytics | 84.81 | Tier A | 228 | 182 |
| 2 | Power Automate / Power Platform | 77.03 | Tier B | 83 | 73 |
| 3 | SAP Analytics / SAP BI | 76.26 | Tier B | 54 | 40 |
| 4 | Forecasting / Time-Series Analytics | 75.02 | Tier B | 75 | 66 |
| 5 | Salesforce Reporting / CRM Analytics | 72.41 | Tier B | 37 | 30 |

## AI-assisted development disclosure

This project was built with AI assistance. My primary contribution was analytical problem framing, prompt-driven workflow design, rule definition, output validation, debugging direction, and interpretation of results. I can read and understand the Python workflow, explain the logic, inspect outputs, and modify/debug with guidance, but I do not position this as a pure hand-coded software engineering project.

AI was used as a coding and reasoning assistant for script generation, edge-case handling, refactoring, and documentation. I owned the business question, scoring logic, data-quality checks, target-job definitions, metric corrections, and final analytical decisions.

## Tech stack

Python, pandas, Playwright, requests, BeautifulSoup, CSV/JSON pipelines, rule-based text classification, audit tables, scoring formulas, and Excel/CSV outputs.

## Before uploading publicly

Run:

```bash
python scripts/public_safety_check.py
```

Also manually confirm that no private browser profile, cookies, raw job dumps, private headers, or employer contact details are present.
