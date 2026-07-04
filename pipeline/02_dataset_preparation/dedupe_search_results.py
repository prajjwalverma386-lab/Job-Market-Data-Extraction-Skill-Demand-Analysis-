"""
Deduplicate append-only raw search rows into data/search_results.csv.

Input:
  data/search_results_raw_pages.csv
Output:
  data/search_results.csv

Primary key:
  Normalized_Job_URL
Fallback:
  Job_ID, then Title + Company + Location + Experience
"""

import re
from datetime import datetime
from pathlib import Path
from typing import Any, List

import pandas as pd

from scrape_search_api import DATA_DIR, OUTPUT_PATH

RAW_PATH = DATA_DIR / "search_results_raw_pages.csv"

PIPE_MERGE_COLUMNS = [
    "Matched_Keywords", "Matched_Categories", "Search_Pages_Found",
]

FIRST_NON_EMPTY_COLUMNS = [
    "Normalized_Job_URL", "Raw_Job_URL", "Job_ID", "Title", "Company", "Company_ID", "Group_ID",
    "Experience", "Min_Experience", "Max_Experience", "Salary", "Min_Salary", "Max_Salary",
    "Salary_Hidden", "Location", "Skills", "Short_JD", "Posted_Text", "Created_Date_Raw",
    "Role_Category_GID", "Mode", "Vacancy", "Consultant", "Hiring_For", "Hide_Client_Name",
    "Client_Title", "Client_Group_ID", "Walkin_Job", "Company_Apply_Job", "Questionnaire_Present",
    "Apply_Redirect_URL", "Company_Apply_URL", "Company_Rating", "Company_Reviews",
    "First_Search_Keyword", "First_Found_At", "Last_Found_At",
]

SCORING_COLUMNS = [
    "Noise_Score", "Noise_Level", "Noise_Flags", "Negative_Title_Flags", "Negative_Skill_Flags",
    "Negative_JD_Flags", "Domain_Lock_Score", "Domain_Lock_Level", "Domain_Lock_Flags",
    "Education_Lock_Score", "Education_Lock_Level", "Education_Lock_Flags",
]

OUTPUT_COLUMNS = FIRST_NON_EMPTY_COLUMNS[:]
for c in ["Matched_Keywords", "Matched_Categories", "Search_Appearances", "Search_Pages_Found"]:
    if c not in OUTPUT_COLUMNS:
        OUTPUT_COLUMNS.append(c)
for c in SCORING_COLUMNS:
    if c not in OUTPUT_COLUMNS:
        OUTPUT_COLUMNS.append(c)


def normalize_key_part(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def make_dedupe_key(row: pd.Series) -> str:
    url = normalize_key_part(row.get("Normalized_Job_URL", ""))
    if url:
        return "url:" + url
    job_id = normalize_key_part(row.get("Job_ID", ""))
    if job_id:
        return "jobid:" + job_id
    return "fuzzy:" + "|".join([
        normalize_key_part(row.get("Title", "")),
        normalize_key_part(row.get("Company", "")),
        normalize_key_part(row.get("Location", "")),
        normalize_key_part(row.get("Experience", "")),
    ])


def first_non_empty(values: List[Any]) -> str:
    for v in values:
        if pd.notna(v) and str(v).strip() != "":
            return str(v)
    return ""


def pipe_unique(values: List[Any]) -> str:
    seen = []
    for v in values:
        for part in str(v or "").split("|"):
            item = part.strip()
            if item and item not in seen:
                seen.append(item)
    return " | ".join(seen)


def main() -> None:
    if not RAW_PATH.exists() or RAW_PATH.stat().st_size == 0:
        print(f"No raw rows found at {RAW_PATH}")
        return

    print(f"Reading raw rows: {RAW_PATH}")
    df = pd.read_csv(RAW_PATH).fillna("")
    print(f"Raw rows: {len(df):,}")

    df["_dedupe_key"] = df.apply(make_dedupe_key, axis=1)
    grouped = df.groupby("_dedupe_key", sort=False)

    out_rows = []
    for _, g in grouped:
        row = {}
        for col in FIRST_NON_EMPTY_COLUMNS:
            row[col] = first_non_empty(g[col].tolist()) if col in g.columns else ""
        for col in PIPE_MERGE_COLUMNS:
            row[col] = pipe_unique(g[col].tolist()) if col in g.columns else ""
        row["Search_Appearances"] = len(g)
        for col in SCORING_COLUMNS:
            row[col] = ""
        out_rows.append(row)

    out = pd.DataFrame(out_rows)
    for col in OUTPUT_COLUMNS:
        if col not in out.columns:
            out[col] = ""
    out = out[OUTPUT_COLUMNS]
    out.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")
    print(f"Unique jobs: {len(out):,}")
    print(f"Saved: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
