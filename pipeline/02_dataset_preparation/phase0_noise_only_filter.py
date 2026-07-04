import re
from pathlib import Path
import pandas as pd

INPUT_PATH = Path("data/search_results_deduped.csv")

OUT_KEEP = Path("data/search_results_noise_clean_for_full_jd.csv")
OUT_REMOVE = Path("data/search_results_noise_removed_audit.csv")
OUT_REPORT = Path("data/noise_filter_report.csv")

MIN_ACCEPTABLE_MAX_SALARY = 400000   # visible max salary below 4 LPA = remove
MAX_ALLOWED_MIN_EXPERIENCE = 3.0     # min exp > 3 = clear entry/conversion lock

# Keep company-noise as audit only for now.
# We should not remove TI Steps by default until we inspect counts/output.
REMOVE_COMPANY_NOISE = False

TEXT_COLS = [
    "Title",
    "Company",
    "Experience",
    "Salary",
    "Location",
    "Skills",
    "Short_JD",
    "Matched_Keywords",
    "Matched_Categories",
    "First_Search_Keyword",
    "Source_Keyword",
    "Source_Category",
]

SALES_KEYWORDS = {
    "sales executive": 8,
    "sales officer": 8,
    "sales manager": 8,
    "sales representative": 8,
    "business development executive": 8,
    "business development manager": 8,
    "business development": 7,
    "bdm": 7,
    "bde": 7,
    "inside sales": 8,
    "field sales": 9,
    "enterprise sales": 8,
    "channel sales": 8,
    "retail sales": 8,
    "corporate sales": 8,
    "territory sales": 8,
    "relationship manager": 7,
    "client acquisition": 8,
    "customer acquisition": 8,
    "lead generation": 6,
    "cold calling": 8,
    "outbound calling": 7,
    "telecalling": 8,
    "telesales": 9,
    "tele sales": 9,
    "sales target": 6,
    "sales targets": 6,
    "upselling": 7,
    "cross selling": 7,
}

SOFTWARE_KEYWORDS = {
    "software engineer": 10,
    "software developer": 10,
    "full stack developer": 10,
    "full stack engineer": 10,
    "frontend developer": 10,
    "front end developer": 10,
    "backend developer": 10,
    "back end developer": 10,
    "web developer": 10,
    "application developer": 9,
    "java developer": 10,
    "react developer": 10,
    "angular developer": 10,
    "node developer": 10,
    "node.js developer": 10,
    "php developer": 10,
    ".net developer": 10,
    "dotnet developer": 10,
    "android developer": 10,
    "ios developer": 10,
    "devops engineer": 10,
    "site reliability engineer": 10,
    "sdet": 10,
    "qa automation": 8,
    "test engineer": 8,
    "automation test engineer": 9,
}

SOFTWARE_PROTECTORS = [
    "data analyst",
    "business analyst",
    "business intelligence",
    "bi developer",
    "power bi",
    "tableau",
    "dashboard",
    "reporting analyst",
    "mis analyst",
    "mis executive",
    "analytics",
    "data visualization",
    "data engineer",
    "analytics engineer",
    "etl developer",
    "sql developer",
    "python data analyst",
    "data quality",
    "data management",
]

HARD_CREDENTIAL_PATTERNS = [
    r"\bchartered accountant\b",
    r"\bca inter\b",
    r"\bca final\b",
    r"\bcfa\b",
    r"\bacca\b",
    r"\bcma\b",
    r"\bfrm\b",
    r"\bactuarial\b",
    r"\bllb\b",
    r"\bllm\b",
    r"\bmbbs\b",
    r"\bbds\b",
    r"\bnursing\b",
    r"\bpharmacist\b",
    r"\bcompany secretary\b",
]

EDUCATION_LOCK_PATTERNS = [
    r"\bmba\s+finance\b",
    r"\bm\.?com\b",
    r"\bb\.?com\b",
    r"\bmca\b",
    r"\bb\.?tech\s+(in\s+)?(cse|cs|it|ece|eee|computer science|information technology|data science|artificial intelligence)\b",
    r"\bbe\s+(in\s+)?(cse|cs|it|ece|eee|computer science|information technology|data science|artificial intelligence)\b",
]

EDU_SOFTENERS = [
    "any graduate",
    "any postgraduate",
    "any discipline",
    "any specialization",
    "or equivalent",
    "equivalent degree",
    "related field",
    "relevant field",
    "similar discipline",
]

DOMAIN_LOCK_KEYWORDS = {
    "investment banking": 10,
    "investment banker": 10,
    "private equity": 10,
    "venture capital": 9,
    "hedge fund": 10,
    "asset management": 8,
    "wealth management": 8,
    "portfolio management": 8,
    "fund accounting": 9,
    "equity research": 9,
    "credit underwriting": 9,
    "loan underwriting": 9,
    "underwriting": 8,
    "taxation": 8,
    "income tax": 8,
    "gst": 7,
    "tds": 7,
    "statutory audit": 8,
    "sap fico": 8,
    "oracle financials": 8,
    "medical coding": 9,
    "clinical research": 9,
    "regulatory affairs": 9,
    "legal counsel": 9,
    "contract lawyer": 9,
}

DOMAIN_PROTECTORS = [
    "data analyst",
    "business analyst",
    "analytics",
    "power bi",
    "tableau",
    "sql",
    "python",
    "excel",
    "dashboard",
    "reporting",
    "business intelligence",
    "bi developer",
    "mis",
    "data visualization",
    "etl",
    "forecasting",
    "kpi",
    "data management",
]

REMOVE_TITLE_PATTERNS = [
    r"\bfield service engineer\b",
    r"\bsite engineer\b",
    r"\bcivil engineer\b",
    r"\bmechanical engineer\b",
    r"\belectrical engineer\b",
    r"\bproduction engineer\b",
    r"\bdesign engineer\b",
    r"\bdrafting engineer\b",
    r"\bmaintenance engineer\b",
    r"\bmanufacturing engineer\b",
    r"\bproject engineer\b",
    r"\bproposal engineer\b",
    r"\bplanning engineer\b",
    r"\bhardware engineer\b",
    r"\bnetwork engineer\b",
    r"\bdesktop support\b",
    r"\bsupport engineer\b",
    r"\bservice engineer\b",
    r"\bgraduate engineer trainee\b",
    r"\bdiploma engineer trainee\b",
    r"\bvlsi engineer\b",
    r"\bmep engineer\b",
    r"\bsafety engineer\b",

    r"\bcustomer support\b",
    r"\bcustomer care\b",
    r"\bcustomer service\b",
    r"\bchat support\b",
    r"\bvoice process\b",
    r"\bnon voice\b",
    r"\bbpo\b",
    r"\bcall center\b",
    r"\bcall centre\b",

    r"\bdata entry\b",
    r"\bcomputer operator\b",
    r"\bback office\b",
    r"\boffice assistant\b",
    r"\badministration executive\b",

    r"\brecruiter\b",
    r"\bus it recruiter\b",
    r"\btalent acquisition\b",
    r"\bhr executive\b",
    r"\bhr generalist\b",
    r"\bhuman resources\b",

    r"\bdebt management\b",
    r"\brecovery\b",
    r"\bcollections\b",
    r"\brisk containment\b",

    r"\bcontent writer\b",
    r"\bcopywriter\b",
    r"\bassistant professor\b",
    r"\bassociate professor\b",
    r"\bfaculty\b",
    r"\bteacher\b",
    r"\bmarbles mason\b",
]

TITLE_PROTECTORS = [
    "data analyst",
    "business analyst",
    "quality analyst",
    "market research analyst",
    "business intelligence analyst",
    "reporting analyst",
    "power bi developer",
    "bi developer",
    "sql developer",
    "data engineer",
    "analytics engineer",
    "automation analyst",
    "mis executive",
    "mis analyst",
]

COMPANY_NOISE = [
    "ti steps",
]


def norm(x):
    if pd.isna(x):
        return ""
    return re.sub(r"\s+", " ", str(x)).strip().lower()


def row_text(row):
    return " ".join(norm(row.get(c, "")) for c in TEXT_COLS if c in row.index)


def has_phrase(text, phrases):
    return any(p in text for p in phrases)


def has_regex(text, patterns):
    return any(re.search(p, text, flags=re.I) for p in patterns)


def weighted_score(row, keywords):
    matched = norm(row.get("Matched_Keywords", ""))
    title = norm(row.get("Title", ""))
    skills = norm(row.get("Skills", ""))
    desc = norm(row.get("Short_JD", ""))

    score = 0
    hits = []

    for kw, wt in keywords.items():
        k = kw.lower()
        hit = False

        if k in title:
            score += wt * 3
            hit = True

        if k in matched:
            score += wt * 2
            hit = True

        if k in skills:
            score += wt
            hit = True

        if k in desc:
            score += wt
            hit = True

        if hit:
            hits.append(kw)

    return score, sorted(set(hits))


def low_salary_lock(row):
    hidden = norm(row.get("Salary_Hidden", "")) == "true"

    if hidden:
        return False

    try:
        max_sal = float(row.get("Max_Salary", 0) or 0)
    except Exception:
        max_sal = 0

    if max_sal <= 0:
        return False

    return max_sal < MIN_ACCEPTABLE_MAX_SALARY


def experience_lock(row):
    try:
        min_exp = float(row.get("Min_Experience", 0) or 0)
    except Exception:
        min_exp = 0

    return min_exp > MAX_ALLOWED_MIN_EXPERIENCE


def education_lock(text):
    hard_credential = has_regex(text, HARD_CREDENTIAL_PATTERNS)

    specific_edu = has_regex(text, EDUCATION_LOCK_PATTERNS)
    softened = has_phrase(text, EDU_SOFTENERS)

    return hard_credential or (specific_edu and not softened)


def classify(row):
    title = norm(row.get("Title", ""))
    company = norm(row.get("Company", ""))
    text = row_text(row)

    reasons = []
    flags = {}

    flags["Low_Salary_Lock"] = low_salary_lock(row)
    flags["Experience_Lock"] = experience_lock(row)

    if flags["Low_Salary_Lock"]:
        reasons.append("visible_max_salary_below_4_lpa")

    if flags["Experience_Lock"]:
        reasons.append("min_experience_above_3")

    flags["Education_Credential_Lock"] = education_lock(text)
    if flags["Education_Credential_Lock"]:
        reasons.append("education_or_credential_lock")

    sales_score, sales_hits = weighted_score(row, SALES_KEYWORDS)
    flags["Sales_Score"] = sales_score
    flags["Sales_Hits"] = ", ".join(sales_hits)

    if sales_score >= 14:
        reasons.append("sales_noise")

    software_score, software_hits = weighted_score(row, SOFTWARE_KEYWORDS)
    software_protected = has_phrase(text, SOFTWARE_PROTECTORS)

    flags["Software_Score"] = software_score
    flags["Software_Hits"] = ", ".join(software_hits)
    flags["Software_Protected"] = software_protected

    if software_score >= 18 and not software_protected:
        reasons.append("pure_software_noise")

    domain_score, domain_hits = weighted_score(row, DOMAIN_LOCK_KEYWORDS)
    domain_protected = has_phrase(text, DOMAIN_PROTECTORS)

    flags["Domain_Lock_Score"] = domain_score
    flags["Domain_Lock_Hits"] = ", ".join(domain_hits)
    flags["Domain_Protected"] = domain_protected

    if domain_score >= 16 and not domain_protected:
        reasons.append("hard_domain_lock")

    title_noise = has_regex(title, REMOVE_TITLE_PATTERNS)
    title_protected = has_phrase(title, TITLE_PROTECTORS)

    flags["Title_Noise"] = title_noise
    flags["Title_Protected"] = title_protected

    if title_noise and not title_protected:
        reasons.append("title_noise")

    company_noise = has_phrase(company, COMPANY_NOISE)
    flags["Company_Noise"] = company_noise

    if REMOVE_COMPANY_NOISE and company_noise:
        reasons.append("company_noise")

    return pd.Series({
        "Noise_Removed": len(reasons) > 0,
        "Noise_Removal_Reasons": " | ".join(reasons),
        **flags
    })


def main():
    if not INPUT_PATH.exists():
        raise FileNotFoundError(INPUT_PATH)

    df = pd.read_csv(INPUT_PATH)

    classified = pd.concat([df, df.apply(classify, axis=1)], axis=1)

    keep = classified[~classified["Noise_Removed"]].copy()
    removed = classified[classified["Noise_Removed"]].copy()

    keep.to_csv(OUT_KEEP, index=False)
    removed.to_csv(OUT_REMOVE, index=False)

    reason_counts = (
        removed["Noise_Removal_Reasons"]
        .str.split(" | ", regex=False)
        .explode()
        .value_counts()
        .reset_index()
    )
    reason_counts.columns = ["Reason", "Count"]
    reason_counts.to_csv(OUT_REPORT, index=False)

    print("Input rows:", len(df))
    print("Kept for full JD:", len(keep))
    print("Removed as clear noise/lock:", len(removed))
    print()
    print("Reason counts:")
    print(reason_counts.to_string(index=False))
    print()
    print("Saved kept file:", OUT_KEEP)
    print("Saved removed audit:", OUT_REMOVE)
    print("Saved report:", OUT_REPORT)


if __name__ == "__main__":
    main()
