from pathlib import Path
import re
import pandas as pd

CARD_FILE = Path("data/search_results_full_jd_full_plus_review.csv")
JD_FILE = Path("data/job_details_api_raw_full_plus_review.csv")

OUT_FILE = Path("data/job_market_full_jd_enriched_v2.csv")
AUDIT_FILE = Path("data/job_market_full_jd_merge_audit_v2.csv")
UNMATCHED_CARD_FILE = Path("data/job_market_unmatched_card_rows_v2.csv")
UNMATCHED_JD_FILE = Path("data/job_market_unmatched_jd_rows_v2.csv")

def clean_str(x):
    if pd.isna(x):
        return ""
    return str(x).strip()

def norm_url(x):
    s = clean_str(x)
    if not s:
        return ""
    s = s.split("?")[0].split("#")[0]
    return s.rstrip("/").lower()

def extract_job_id(x):
    s = clean_str(x)
    if not s:
        return ""

    patterns = [
        r"-(\d{8,})(?:$|[/?#])",
        r"jobid[=/:\s]+(\d{8,})",
        r"job_id[=/:\s]+(\d{8,})",
        r"jobId[=/:\s]+(\d{8,})",
        r'"jobId"\s*:\s*"?(\d{8,})"?',
        r'"job_id"\s*:\s*"?(\d{8,})"?',
        r"\b(\d{8,})\b",
    ]

    for pat in patterns:
        m = re.search(pat, s, flags=re.IGNORECASE)
        if m:
            return m.group(1)

    return ""

def build_merge_keys(df, label):
    df = df.copy()

    id_like_cols = [
        c for c in df.columns
        if any(token in c.lower() for token in ["job", "id", "url", "link"])
    ]

    df["Merge_Job_ID"] = ""

    for c in id_like_cols:
        extracted = df[c].map(extract_job_id)
        mask = df["Merge_Job_ID"].eq("") & extracted.ne("")
        df.loc[mask, "Merge_Job_ID"] = extracted[mask]

    url_like_cols = [
        c for c in df.columns
        if any(token in c.lower() for token in ["url", "link"])
    ]

    df[f"Merge_{label}_URL"] = ""
    for c in url_like_cols:
        normalized = df[c].map(norm_url)
        mask = df[f"Merge_{label}_URL"].eq("") & normalized.ne("")
        df.loc[mask, f"Merge_{label}_URL"] = normalized[mask]

    print(f"\n{label} key build")
    print("Rows:", len(df))
    print("ID-like columns used:", id_like_cols)
    print("URL-like columns used:", url_like_cols)
    print("Rows with Merge_Job_ID:", int(df["Merge_Job_ID"].ne("").sum()))
    print("Blank Merge_Job_ID:", int(df["Merge_Job_ID"].eq("").sum()))
    print("Sample IDs:", df["Merge_Job_ID"].dropna().astype(str).loc[lambda s: s.ne("")].head(10).tolist())

    return df

def prefix_columns(df, prefix, keep_cols):
    rename_map = {}
    for c in df.columns:
        if c not in keep_cols:
            rename_map[c] = f"{prefix}_{c}"
    return df.rename(columns=rename_map)

def first_nonblank_rowwise(df, cols):
    existing = [c for c in cols if c in df.columns]
    if not existing:
        return ""
    out = pd.Series([""] * len(df), index=df.index, dtype="object")
    for c in existing:
        vals = df[c].fillna("").astype(str)
        mask = out.str.strip().eq("") & vals.str.strip().ne("")
        out.loc[mask] = vals.loc[mask]
    return out

print("="*80)
print("ROBUST MERGE: FULL JD + CARD DATA")
print("="*80)

card = pd.read_csv(CARD_FILE)
jd = pd.read_csv(JD_FILE)

print("Card rows:", len(card))
print("JD rows:", len(jd))

card = build_merge_keys(card, "Card")
jd = build_merge_keys(jd, "JD")

# Keep only rows with valid job IDs for ID merge
card_valid = card[card["Merge_Job_ID"].ne("")].copy()
jd_valid = jd[jd["Merge_Job_ID"].ne("")].copy()

# Deduplicate safely
card_dupes = card_valid["Merge_Job_ID"].duplicated().sum()
jd_dupes = jd_valid["Merge_Job_ID"].duplicated().sum()

card_valid = card_valid.drop_duplicates(subset=["Merge_Job_ID"], keep="first").copy()
jd_valid = jd_valid.drop_duplicates(subset=["Merge_Job_ID"], keep="first").copy()

print("\nAfter valid-ID filtering/dedupe:")
print("Card valid unique:", len(card_valid), "| duplicate IDs removed:", int(card_dupes))
print("JD valid unique:", len(jd_valid), "| duplicate IDs removed:", int(jd_dupes))

card_pref = prefix_columns(
    card_valid,
    "Card",
    keep_cols=["Merge_Job_ID", "Merge_Card_URL"]
)

jd_pref = prefix_columns(
    jd_valid,
    "JD",
    keep_cols=["Merge_Job_ID", "Merge_JD_URL"]
)

merged = card_pref.merge(
    jd_pref,
    on="Merge_Job_ID",
    how="left",
    indicator=True
)

merged["Has_Full_JD"] = merged["_merge"].eq("both")
merged["Merge_Status"] = merged["_merge"].map({
    "both": "matched_full_jd",
    "left_only": "card_only_no_full_jd",
    "right_only": "jd_only_no_card",
})
merged = merged.drop(columns=["_merge"])

# Friendly unified columns. This uses many possible names.
merged["Final_Title"] = first_nonblank_rowwise(merged, [
    "JD_Title", "JD_title", "JD_Job_Title", "JD_job_title",
    "Card_Title", "Card_title", "Card_Job_Title", "Card_job_title"
])

merged["Final_Company"] = first_nonblank_rowwise(merged, [
    "JD_Company", "JD_company", "JD_Company_Name", "JD_companyName",
    "Card_Company", "Card_company", "Card_Company_Name", "Card_companyName"
])

merged["Final_Experience"] = first_nonblank_rowwise(merged, [
    "JD_Experience", "JD_experience", "JD_Experience_Text", "JD_experienceText",
    "Card_Experience", "Card_experience"
])

merged["Final_Salary"] = first_nonblank_rowwise(merged, [
    "JD_Salary", "JD_salary", "JD_Salary_Text", "JD_salaryText",
    "Card_Salary", "Card_salary"
])

merged["Final_Location"] = first_nonblank_rowwise(merged, [
    "JD_Location", "JD_location", "JD_Locations", "JD_locations",
    "Card_Location", "Card_location", "Card_Locations"
])

merged["Final_Applicants"] = first_nonblank_rowwise(merged, [
    "JD_Applicants", "JD_applicants", "JD_Apply_Count", "JD_applyCount",
    "JD_ApplyCount", "JD_apply_count",
    "Card_Applicants", "Card_applicants"
])

merged["Final_Key_Skills"] = first_nonblank_rowwise(merged, [
    "JD_Key_Skills", "JD_keySkills", "JD_KeySkills", "JD_Skills", "JD_skills",
    "Card_Key_Skills", "Card_keySkills", "Card_Skills", "Card_skills"
])

merged["Final_Education"] = first_nonblank_rowwise(merged, [
    "JD_Education", "JD_education",
    "Card_Education", "Card_education"
])

merged["Final_Description"] = first_nonblank_rowwise(merged, [
    "JD_Description_Text", "JD_descriptionText", "JD_Description", "JD_description",
    "JD_Full_Description", "JD_Page_Text",
    "Card_Description", "Card_description", "Card_Short_JD", "Card_shortJD"
])

# Also compute description char length for audit
merged["Final_Description_Chars"] = merged["Final_Description"].fillna("").astype(str).str.len()

front_cols = [
    "Merge_Job_ID",
    "Has_Full_JD",
    "Merge_Status",
    "Final_Title",
    "Final_Company",
    "Final_Experience",
    "Final_Salary",
    "Final_Location",
    "Final_Applicants",
    "Final_Key_Skills",
    "Final_Education",
    "Final_Description_Chars",
    "Final_Description",
    "Merge_Card_URL",
    "Merge_JD_URL",
]
front_cols = [c for c in front_cols if c in merged.columns]
rest_cols = [c for c in merged.columns if c not in front_cols]
merged = merged[front_cols + rest_cols]

card_ids = set(card_valid["Merge_Job_ID"].astype(str))
jd_ids = set(jd_valid["Merge_Job_ID"].astype(str))
matched_ids = card_ids & jd_ids

unmatched_card = card_valid[~card_valid["Merge_Job_ID"].astype(str).isin(jd_ids)].copy()
unmatched_jd = jd_valid[~jd_valid["Merge_Job_ID"].astype(str).isin(card_ids)].copy()

audit = pd.DataFrame([
    {"Metric": "Card/search input rows", "Value": len(card)},
    {"Metric": "Full JD input rows", "Value": len(jd)},
    {"Metric": "Card valid unique Job IDs", "Value": len(card_valid)},
    {"Metric": "JD valid unique Job IDs", "Value": len(jd_valid)},
    {"Metric": "Matched Job IDs", "Value": len(matched_ids)},
    {"Metric": "Merged output rows", "Value": len(merged)},
    {"Metric": "Rows with full JD matched", "Value": int(merged["Has_Full_JD"].sum())},
    {"Metric": "Rows without full JD", "Value": int((~merged["Has_Full_JD"]).sum())},
    {"Metric": "JD rows not found in card file", "Value": len(unmatched_jd)},
    {"Metric": "Card rows not matched with JD", "Value": len(unmatched_card)},
    {"Metric": "Full JD match rate %", "Value": round(float(merged["Has_Full_JD"].mean() * 100), 2) if len(merged) else 0},
    {"Metric": "Rows with nonblank final description", "Value": int(merged["Final_Description"].fillna("").astype(str).str.strip().ne("").sum())},
    {"Metric": "Rows with applicants nonblank", "Value": int(merged["Final_Applicants"].fillna("").astype(str).str.strip().ne("").sum())},
    {"Metric": "Average final description chars", "Value": round(float(merged["Final_Description_Chars"].mean()), 2) if len(merged) else 0},
])

OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
merged.to_csv(OUT_FILE, index=False)
audit.to_csv(AUDIT_FILE, index=False)
unmatched_card.to_csv(UNMATCHED_CARD_FILE, index=False)
unmatched_jd.to_csv(UNMATCHED_JD_FILE, index=False)

print("\n" + "="*80)
print("MERGE COMPLETE")
print("="*80)
print(audit.to_string(index=False))

print("\nSaved:")
print(OUT_FILE)
print(AUDIT_FILE)
print(UNMATCHED_CARD_FILE)
print(UNMATCHED_JD_FILE)

print("\nSample matched rows:")
sample = merged[merged["Has_Full_JD"]].head(20)
cols = ["Merge_Job_ID", "Has_Full_JD", "Final_Title", "Final_Company", "Final_Applicants", "Final_Description_Chars"]
print(sample[cols].to_string(index=False))

print("\nSample unmatched card rows:")
sample2 = merged[~merged["Has_Full_JD"]].head(10)
print(sample2[cols].to_string(index=False))
