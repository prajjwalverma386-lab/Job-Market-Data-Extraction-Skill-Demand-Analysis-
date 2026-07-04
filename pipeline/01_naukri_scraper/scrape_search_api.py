import csv
import json
import time
from datetime import datetime
from html import unescape
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote_plus, urljoin, urlparse, urlunparse

import pandas as pd
import requests
from bs4 import BeautifulSoup

from noise_rules import score_domain_locks, score_noise

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
KEYWORDS_PATH = BASE_DIR / "keywords.csv"
FILTERS_PATH = BASE_DIR / "common_filters.json"
HEADERS_LOCAL_PATH = BASE_DIR / "headers_local.json"
OUTPUT_PATH = DATA_DIR / "search_results.csv"
KEYWORD_RUNS_PATH = LOGS_DIR / "keyword_runs.csv"

SEARCH_URL = "https://www.naukri.com/jobapi/v3/search"


class RecaptchaRequired(Exception):
    pass
NAUKRI_BASE = "https://www.naukri.com"

DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def slugify_keyword(keyword: str) -> str:
    value = keyword.lower().strip()
    value = value.replace("+", " plus ").replace("&", " and ")
    value = "".join(ch if ch.isalnum() else "-" for ch in value)
    value = "-".join(part for part in value.split("-") if part)
    return value


def clean_html(text: Any) -> str:
    if not text:
        return ""
    soup = BeautifulSoup(str(text), "html.parser")
    return " ".join(unescape(soup.get_text(" ")).split())


def placeholder_value(placeholders: Any, wanted_type: str) -> str:
    if not isinstance(placeholders, list):
        return ""
    for item in placeholders:
        if isinstance(item, dict) and item.get("type") == wanted_type:
            return str(item.get("label", ""))
    return ""


def normalize_job_url(url: str) -> str:
    if not url:
        return ""
    full_url = urljoin(NAUKRI_BASE, url)
    parsed = urlparse(full_url)
    scheme = parsed.scheme or "https"
    netloc = parsed.netloc.lower()
    path = parsed.path.rstrip("/")
    return urlunparse((scheme, netloc, path, "", "", ""))


def load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_optional_local_headers() -> Dict[str, str]:
    if not HEADERS_LOCAL_PATH.exists():
        return {}
    try:
        data = load_json(HEADERS_LOCAL_PATH)
    except Exception as exc:
        print(f"Could not read headers_local.json: {exc}")
        return {}

    headers = {}
    if data.get("cookie"):
        headers["cookie"] = data["cookie"]
    if data.get("nkparam_search"):
        headers["nkparam"] = data["nkparam_search"]
    return headers


def build_search_headers(keyword: str, slug: str) -> Dict[str, str]:
    user_agent = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/149.0.0.0 Safari/537.36"
    )
    if HEADERS_LOCAL_PATH.exists():
        try:
            local = load_json(HEADERS_LOCAL_PATH)
            user_agent = local.get("user_agent") or user_agent
        except Exception:
            pass

    headers = {
        "accept": "application/json",
        "accept-language": "en-US,en;q=0.7",
        "appid": "109",
        "clientid": "d3skt0p",
        "content-type": "application/json",
        "gid": "LOCATION,INDUSTRY,EDUCATION,FAREA_ROLE",
        "referer": f"https://www.naukri.com/{slug}-jobs?k={quote_plus(keyword.lower())}",
        "systemid": "Naukri",
        "user-agent": user_agent,
    }
    headers.update(load_optional_local_headers())
    return headers


def build_params(keyword: str, page_no: int, filters: Dict[str, Any]) -> List[tuple]:
    slug = slugify_keyword(keyword)
    params: List[tuple] = [
        ("noOfResults", str(filters.get("noOfResults", 20))),
        ("urlType", filters.get("urlType", "search_by_keyword")),
        ("searchType", filters.get("searchType", "adv")),
        ("keyword", keyword.lower()),
        ("pageNo", str(page_no)),
    ]
    if filters.get("experience"):
        params.append(("experience", str(filters["experience"])))
    for ctc in filters.get("ctcFilter", []):
        params.append(("ctcFilter", str(ctc)))
    params.extend([
        ("k", keyword.lower()),
        ("seoKey", f"{slug}-jobs"),
        ("src", filters.get("src", "jobsearchDesk")),
        ("latLong", filters.get("latLong", "")),
    ])
    return params


def parse_job(job: Dict[str, Any], keyword_row: Dict[str, str], page_no: int, position: int) -> Dict[str, Any]:
    keyword = keyword_row["keyword"]
    category = keyword_row.get("category", "")

    raw_jd_url = job.get("jdURL", "")
    normalized_url = normalize_job_url(raw_jd_url)
    raw_full_url = urljoin(NAUKRI_BASE, raw_jd_url) if raw_jd_url else ""

    salary_detail = job.get("salaryDetail") or {}
    ambition = job.get("ambitionBoxData") or {}
    short_jd = clean_html(job.get("jobDescription", ""))
    title = job.get("title", "")
    skills = job.get("tagsAndSkills", "")
    company = job.get("companyName", "")

    noise = score_noise(title=title, skills=skills, jd=short_jd)
    locks = score_domain_locks(title=title, skills=skills, jd=short_jd)

    return {
        "Normalized_Job_URL": normalized_url,
        "Raw_Job_URL": raw_full_url,
        "Job_ID": job.get("jobId", ""),
        "Title": title,
        "Company": company,
        "Company_ID": job.get("companyId", ""),
        "Group_ID": job.get("groupId", ""),
        "Experience": job.get("experienceText", ""),
        "Min_Experience": job.get("minimumExperience", ""),
        "Max_Experience": job.get("maximumExperience", ""),
        "Salary": placeholder_value(job.get("placeholders"), "salary"),
        "Min_Salary": salary_detail.get("minimumSalary", ""),
        "Max_Salary": salary_detail.get("maximumSalary", ""),
        "Salary_Hidden": salary_detail.get("hideSalary", ""),
        "Location": placeholder_value(job.get("placeholders"), "location"),
        "Skills": skills,
        "Short_JD": short_jd,
        "Posted_Text": job.get("footerPlaceholderLabel", ""),
        "Created_Date_Raw": job.get("createdDate", ""),
        "Role_Category_GID": job.get("roleCategoryGid", ""),
        "Mode": job.get("mode", ""),
        "Vacancy": job.get("vacancy", ""),
        "Consultant": bool(job.get("consultant", False)),
        "Hiring_For": job.get("hiringFor", ""),
        "Hide_Client_Name": job.get("hideClientName", ""),
        "Client_Title": job.get("clientTitleString", ""),
        "Client_Group_ID": job.get("clientGroupId", ""),
        "Walkin_Job": bool(job.get("walkinJob", False)),
        "Company_Apply_Job": bool(job.get("companyApplyJob", False)),
        "Questionnaire_Present": bool(job.get("questionnaireIdPresent", False)),
        "Apply_Redirect_URL": job.get("applyRedirectUrl", ""),
        "Company_Apply_URL": job.get("companyApplyUrl", ""),
        "Company_Rating": ambition.get("AggregateRating", ""),
        "Company_Reviews": ambition.get("ReviewsCount", ""),
        "Matched_Keywords": keyword,
        "Matched_Categories": category,
        "Search_Appearances": 1,
        "Search_Pages_Found": f"{keyword}:page{page_no}:pos{position}",
        "First_Search_Keyword": keyword,
        "First_Found_At": now_iso(),
        "Last_Found_At": now_iso(),
        **noise,
        **locks,
    }


def merge_duplicate(existing: Dict[str, Any], new_row: Dict[str, Any]) -> None:
    for col in ["Matched_Keywords", "Matched_Categories", "Search_Pages_Found"]:
        old_values = [x.strip() for x in str(existing.get(col, "")).split("|") if x.strip()]
        new_values = [x.strip() for x in str(new_row.get(col, "")).split("|") if x.strip()]
        combined = []
        for item in old_values + new_values:
            if item not in combined:
                combined.append(item)
        existing[col] = " | ".join(combined)
    existing["Search_Appearances"] = int(existing.get("Search_Appearances", 1) or 1) + 1
    existing["Last_Found_At"] = now_iso()

    # Preserve stronger warning signals if duplicate rows differ.
    for score_col in ["Noise_Score", "Domain_Lock_Score", "Education_Lock_Score"]:
        existing[score_col] = max(int(existing.get(score_col, 0) or 0), int(new_row.get(score_col, 0) or 0))


def load_existing_rows() -> Dict[str, Dict[str, Any]]:
    rows: Dict[str, Dict[str, Any]] = {}
    if not OUTPUT_PATH.exists():
        return rows
    df = pd.read_csv(OUTPUT_PATH).fillna("")
    for _, row in df.iterrows():
        key = str(row.get("Normalized_Job_URL", "")).strip()
        if key:
            rows[key] = row.to_dict()
    return rows


def save_rows(rows_by_url: Dict[str, Dict[str, Any]]) -> None:
    df = pd.DataFrame(list(rows_by_url.values()))
    if not df.empty:
        df = df.sort_values(["First_Search_Keyword", "Title"], na_position="last")
    df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")


def append_keyword_log(record: Dict[str, Any]) -> None:
    exists = KEYWORD_RUNS_PATH.exists()
    with KEYWORD_RUNS_PATH.open("a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(record.keys()))
        if not exists:
            writer.writeheader()
        writer.writerow(record)


def fetch_page(session: requests.Session, keyword: str, page_no: int, filters: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    slug = slugify_keyword(keyword)
    response = session.get(
        SEARCH_URL,
        params=build_params(keyword, page_no, filters),
        headers=build_search_headers(keyword, slug),
        timeout=30,
    )
    if response.status_code != 200:
        body = response.text[:500]
        print(f"ERROR {response.status_code}: {keyword} page {page_no} :: {body[:200]}")
        if response.status_code == 406 and "recaptcha" in body.lower():
            raise RecaptchaRequired(f"Recaptcha required at keyword={keyword!r}, page={page_no}")
        return None
    try:
        return response.json()
    except Exception as exc:
        print(f"JSON parse error for {keyword} page {page_no}: {exc}")
        return None


def load_keywords() -> List[Dict[str, str]]:
    df = pd.read_csv(KEYWORDS_PATH).fillna("")
    df = df[df["enabled"].astype(str).str.lower().isin(["yes", "true", "1"])]
    return df.to_dict("records")


def main() -> None:
    filters = load_json(FILTERS_PATH)
    max_pages = int(filters.get("max_pages_per_keyword", 5))
    delay = float(filters.get("search_delay_seconds", 15.0))
    keyword_delay = float(filters.get("keyword_delay_seconds", 30.0))
    stop_on_recaptcha = bool(filters.get("stop_on_recaptcha", True))
    max_keywords_per_run = int(filters.get("max_keywords_per_run", 0) or 0)

    keywords = load_keywords()
    if max_keywords_per_run > 0:
        keywords = keywords[:max_keywords_per_run]
    rows_by_url = load_existing_rows()

    session = requests.Session()
    print(f"Loaded {len(keywords)} enabled keywords. Existing rows: {len(rows_by_url)}")
    print(f"Search filters: experience={filters.get('experience')} ctcFilter={filters.get('ctcFilter')} pages={max_pages}")

    for idx, kw_row in enumerate(keywords, start=1):
        keyword = str(kw_row["keyword"]).strip()
        if not keyword:
            continue
        keyword_new = 0
        keyword_duplicates = 0
        keyword_status = "ok"
        no_of_jobs = ""

        print(f"\n[{idx}/{len(keywords)}] Keyword: {keyword}")
        for page_no in range(1, max_pages + 1):
            try:
                data = fetch_page(session, keyword, page_no, filters)
            except RecaptchaRequired as exc:
                keyword_status = "recaptcha_required"
                append_keyword_log({
                    "Run_At": now_iso(),
                    "Keyword": keyword,
                    "Category": kw_row.get("category", ""),
                    "Priority": kw_row.get("priority", ""),
                    "Status": keyword_status,
                    "No_Of_Jobs": no_of_jobs,
                    "New_Unique_Jobs": keyword_new,
                    "Duplicate_Hits": keyword_duplicates,
                    "Total_Unique_So_Far": len(rows_by_url),
                })
                save_rows(rows_by_url)
                print("\nStopped because Naukri requested reCAPTCHA. Open Naukri in Brave, complete any challenge, refresh headers_local.json if needed, then resume later.")
                if stop_on_recaptcha:
                    raise SystemExit(406) from exc
                break
            if not data:
                keyword_status = "failed_or_blocked"
                break
            if page_no == 1:
                no_of_jobs = data.get("noOfJobs", "")
            jobs = data.get("jobDetails") or []
            print(f"  page {page_no}: {len(jobs)} jobs | noOfJobs={no_of_jobs}")
            if not jobs:
                break

            for pos, job in enumerate(jobs, start=1):
                row = parse_job(job, kw_row, page_no, pos)
                key = row.get("Normalized_Job_URL") or f"jobid:{row.get('Job_ID')}"
                if key in rows_by_url:
                    merge_duplicate(rows_by_url[key], row)
                    keyword_duplicates += 1
                else:
                    rows_by_url[key] = row
                    keyword_new += 1

            save_rows(rows_by_url)
            time.sleep(delay)

        append_keyword_log({
            "Run_At": now_iso(),
            "Keyword": keyword,
            "Category": kw_row.get("category", ""),
            "Priority": kw_row.get("priority", ""),
            "Status": keyword_status,
            "No_Of_Jobs": no_of_jobs,
            "New_Unique_Jobs": keyword_new,
            "Duplicate_Hits": keyword_duplicates,
            "Total_Unique_So_Far": len(rows_by_url),
        })
        save_rows(rows_by_url)
        if idx < len(keywords):
            time.sleep(keyword_delay)

    print(f"\nDone. Saved {len(rows_by_url)} unique jobs to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
