# Project Structure Explanation

This repo is arranged in the same order as the actual workflow.

## 1. `pipeline/`
This is the main working flow.

- `01_naukri_scraper/` = data collection layer.
- `02_dataset_preparation/` = cleaning, dedupe, merge, and metric repair layer.
- `03_skill_moat_analysis/` = decision-analysis layer.

The numbering makes it easy for a recruiter or interviewer to understand the sequence without reading the code first.

## 2. `config_examples/`
This contains only safe example config files.

Real local headers, cookies, login/session data, and browser profiles should never be uploaded to GitHub.

## 3. `data_reference/`
This replaces raw data with safe references.

- `schemas/` explains the structure of the excluded full datasets.
- `sample_outputs/` gives a small public-safe sample for quick review.

## 4. `results/`
This contains final aggregate outputs that are safe to show publicly.

These are useful for GitHub because they show what the project produced without exposing raw scraped job descriptions.

## 5. `reports/`
This contains explanation files: methodology, confidence tests, metric patches, safety notes, and AI-assisted workflow disclosure.

## 6. `scripts/`
This contains helper scripts, especially the public-safety check to reduce the chance of accidentally committing private files.

## Why this is simpler than the earlier version

The earlier structure was more like a software-engineering repo: `src/`, `docs/`, `outputs/aggregated/`, `data/schema/`, etc.

This version is easier for a CV/GitHub portfolio because the folder names are more direct:

```text
pipeline -> what I built
config_examples -> safe setup examples
data_reference -> what the private data looked like
results -> what came out
reports -> how I made decisions
scripts -> helper checks
```
