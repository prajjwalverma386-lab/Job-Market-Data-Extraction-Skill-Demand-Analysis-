import json
import re
import time
import hashlib
from datetime import datetime
from html import unescape
from pathlib import Path

import pandas as pd
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


DATA_DIR = Path("data")
LOG_DIR = Path("logs")

INPUT_PATH = DATA_DIR / "search_results_full_jd_full_plus_review.csv"

OUTPUT_PATH = DATA_DIR / "job_details_api_raw_full_plus_review.csv"
COMPLETED_PATH = LOG_DIR / "job_details_api_completed_full_plus_review.csv"
SKIPPED_PATH = LOG_DIR / "job_details_api_skipped_full_plus_review.csv"

RAW_JSON_DIR = DATA_DIR / "job_details_api_json_full_plus_review"
BROWSER_PROFILE_DIR = Path("browser_profile_job_details_chromium_full_plus_review")

MAX_JOBS_PER_RUN = 500

API_CAPTURE_WAIT_MAX_SEC = 15
PAGE_DELAY_SEC = 0.75

COOLDOWN_EVERY = 200
COOLDOWN_SEC = 35

RESTART_BROWSER_EVERY = 200

CAPTCHA_RETRY_LIMIT = 1
CAPTCHA_COOLDOWN_SEC = 15
MAX_CONSECUTIVE_CAPTCHA_SKIPS = 5

NAV_TIMEOUT_MS = 25000

OUTPUT_COLUMNS = [
    "Scraped_At",
    "Job_URL",
    "Final_URL",
    "Job_ID",
    "API_URL",
    "Title",
    "Company",
    "Experience",
    "Salary",
    "Location",
    "Posted",
    "Openings",
    "Applicants",
    "Role",
    "Industry_Type",
    "Department",
    "Employment_Type",
    "Education",
    "Key_Skills",
    "Description",
    "Description_HTML",
    "Description_Text",
    "Raw_JSON_File",
    "Status",
    "Error",
]


def now():
    return datetime.now().isoformat(timespec="seconds")


def norm(x):
    if pd.isna(x):
        return ""
    return re.sub(r"\s+", " ", str(x)).strip()


def strip_html(x):
    if not x:
        return ""
    s = str(x)
    s = re.sub(r"(?i)<br\s*/?>", "\n", s)
    s = re.sub(r"(?i)</p\s*>", "\n", s)
    s = re.sub(r"(?i)</li\s*>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = unescape(s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def safe_text(x):
    if x is None:
        return ""
    if isinstance(x, str):
        return norm(x)
    if isinstance(x, (int, float, bool)):
        return str(x)
    if isinstance(x, list):
        return ", ".join([safe_text(i) for i in x if safe_text(i)])
    if isinstance(x, dict):
        preferred = []
        for k in ["label", "name", "title", "value", "text", "displayText"]:
            if k in x and x[k] not in [None, ""]:
                preferred.append(safe_text(x[k]))
        if preferred:
            return ", ".join(preferred)
        return ", ".join([safe_text(v) for v in x.values() if safe_text(v)])
    return norm(x)


def extract_job_id_from_url(url):
    u = str(url)
    m = re.search(r"-(\d{8,})(?:$|[/?#])", u)
    if m:
        return m.group(1)
    m = re.search(r"(?:jobid|jobId)[=/](\d+)", u)
    if m:
        return m.group(1)
    return ""


def find_url_column(df):
    candidates = [
        "Normalized_Job_URL",
        "Raw_Job_URL",
        "Job_URL",
        "jdURL",
        "url",
        "URL",
        "Link",
    ]
    for c in candidates:
        if c in df.columns:
            return c
    raise ValueError(f"No URL column found. Columns: {list(df.columns)}")


def load_done_urls():
    done = set()

    for p in [OUTPUT_PATH, COMPLETED_PATH, SKIPPED_PATH]:
        if p.exists():
            try:
                df = pd.read_csv(p)
                if "Job_URL" in df.columns:
                    done.update(df["Job_URL"].fillna("").astype(str).str.strip())
            except Exception:
                pass

    return {x for x in done if x}


def append_csv(path, row, columns=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame([row])

    if columns:
        for c in columns:
            if c not in df.columns:
                df[c] = ""
        df = df[columns]

    header = not path.exists()
    df.to_csv(path, mode="a", header=header, index=False, encoding="utf-8")


def log_completed(job_url, job_id, status="captured"):
    append_csv(
        COMPLETED_PATH,
        {
            "Scraped_At": now(),
            "Job_URL": job_url,
            "Job_ID": job_id,
            "Status": status,
        },
    )


def log_skipped(job_url, job_id, reason, attempt_count=0, error=""):
    append_csv(
        SKIPPED_PATH,
        {
            "Scraped_At": now(),
            "Job_URL": job_url,
            "Job_ID": job_id,
            "Reason": reason,
            "Attempt_Count": attempt_count,
            "Error": str(error)[:1000],
        },
    )


def get_job_details_obj(obj):
    if not isinstance(obj, dict):
        return {}

    if isinstance(obj.get("jobDetails"), dict):
        return obj["jobDetails"]

    data = obj.get("data")
    if isinstance(data, dict) and isinstance(data.get("jobDetails"), dict):
        return data["jobDetails"]

    return obj


def get_salary(jd):
    s = jd.get("salaryDetail") or jd.get("salary") or jd.get("salaryText")
    return safe_text(s)


def get_company(jd):
    c = jd.get("companyDetail") or jd.get("company") or {}
    if isinstance(c, dict):
        return safe_text(c.get("name") or c.get("companyName") or c.get("label") or c)
    return safe_text(c)


def get_location(jd):
    loc = jd.get("locations") or jd.get("location") or jd.get("placeholders")
    return safe_text(loc)


def get_skills(jd):
    skills = jd.get("keySkills") or jd.get("skills") or jd.get("tagsAndSkills")
    return safe_text(skills)


def get_education(jd):
    edu = jd.get("education") or jd.get("educationDetail") or jd.get("ugEducation") or jd.get("pgEducation")
    return safe_text(edu)


def parse_job_payload(obj, job_url, final_url, api_url):
    jd = get_job_details_obj(obj)

    job_id = (
        safe_text(jd.get("jobId"))
        or safe_text(jd.get("id"))
        or extract_job_id_from_url(api_url)
        or extract_job_id_from_url(job_url)
    )

    desc_html = jd.get("description") or jd.get("jobDescription") or jd.get("jd") or ""
    desc_text = strip_html(desc_html)

    if job_id:
        raw_file = str(RAW_JSON_DIR / f"{job_id}.json")
    else:
        h = hashlib.md5(job_url.encode("utf-8")).hexdigest()[:16]
        raw_file = str(RAW_JSON_DIR / f"{h}.json")

    RAW_JSON_DIR.mkdir(parents=True, exist_ok=True)
    with open(raw_file, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)

    row = {
        "Scraped_At": now(),
        "Job_URL": job_url,
        "Final_URL": final_url,
        "Job_ID": job_id,
        "API_URL": api_url,
        "Title": safe_text(jd.get("title") or jd.get("jobTitle")),
        "Company": get_company(jd),
        "Experience": safe_text(jd.get("experienceText") or jd.get("experience")),
        "Salary": get_salary(jd),
        "Location": get_location(jd),
        "Posted": safe_text(jd.get("createdDate") or jd.get("postedDate") or jd.get("footerPlaceholderLabel")),
        "Openings": safe_text(jd.get("vacancy") or jd.get("openings") or jd.get("numOpenings")),
        "Applicants": safe_text(jd.get("applyCount") or jd.get("applicants") or jd.get("applications")),
        "Role": safe_text(jd.get("jobRole") or jd.get("role") or jd.get("roleCategory")),
        "Industry_Type": safe_text(jd.get("industry") or jd.get("industryType")),
        "Department": safe_text(jd.get("functionalArea") or jd.get("department")),
        "Employment_Type": safe_text(jd.get("employmentType") or jd.get("jobType")),
        "Education": get_education(jd),
        "Key_Skills": get_skills(jd),
        "Description": desc_text,
        "Description_HTML": safe_text(desc_html),
        "Description_Text": desc_text,
        "Raw_JSON_File": raw_file,
        "Status": "captured",
        "Error": "",
    }

    return row


def detect_captcha_or_block(page):
    try:
        url = (page.url or "").lower()
    except Exception:
        url = ""

    try:
        title = (page.title() or "").lower()
    except Exception:
        title = ""

    try:
        body = (page.content() or "").lower()
        body = body[:20000]
    except Exception:
        body = ""

    combined = " ".join([url, title, body])

    block_terms = [
        "captcha",
        "recaptcha",
        "g-recaptcha",
        "i am not a robot",
        "i'm not a robot",
        "verify you are human",
        "are you a human",
        "unusual traffic",
        "access denied",
        "temporarily blocked",
        "robot check",
        "security check",
    ]

    return any(t in combined for t in block_terms)


def find_brave_executable():
    candidates = [
        r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        r"C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    return None


def launch_context(pw):
    BROWSER_PROFILE_DIR.mkdir(parents=True, exist_ok=True)

    kwargs = {}
    # Use Playwright bundled Chromium, not Brave.
    context = pw.chromium.launch_persistent_context(
        user_data_dir=str(BROWSER_PROFILE_DIR),
        headless=False,
        viewport={"width": 1366, "height": 768},
        **kwargs,
    )

    context.set_default_timeout(NAV_TIMEOUT_MS)

    def route_handler(route):
        req = route.request
        rt = req.resource_type
        url = req.url.lower()

        blocked_types = {"image", "media", "font"}
        blocked_domains = [
            "doubleclick",
            "googletagmanager",
            "google-analytics",
            "facebook",
            "hotjar",
            "clarity",
        ]

        if rt in blocked_types or any(d in url for d in blocked_domains):
            try:
                route.abort()
            except Exception:
                pass
        else:
            try:
                route.continue_()
            except Exception:
                pass

    context.route("**/*", route_handler)
    page = context.new_page()
    return context, page


def close_context(context):
    try:
        context.close()
    except Exception:
        pass


def capture_job_api(page, job_url):
    captured = {
        "obj": None,
        "api_url": "",
        "error": "",
    }

    def on_response(response):
        try:
            u = response.url
            if "/jobapi/v4/job/" not in u:
                return

            try:
                obj = response.json()
            except Exception:
                txt = response.text()
                obj = json.loads(txt)

            captured["obj"] = obj
            captured["api_url"] = u

        except Exception as e:
            captured["error"] = str(e)

    page.on("response", on_response)

    try:
        page.goto(job_url, wait_until="commit", timeout=NAV_TIMEOUT_MS)

        deadline = time.time() + API_CAPTURE_WAIT_MAX_SEC
        while time.time() < deadline:
            if captured["obj"] is not None:
                break
            page.wait_for_timeout(150)

        if captured["obj"] is not None:
            try:
                page.evaluate("window.stop()")
            except Exception:
                pass

            return {
                "status": "captured",
                "obj": captured["obj"],
                "api_url": captured["api_url"],
                "final_url": page.url,
                "error": "",
            }

        if detect_captcha_or_block(page):
            return {
                "status": "captcha",
                "obj": None,
                "api_url": "",
                "final_url": page.url,
                "error": "captcha_or_block_detected",
            }

        return {
            "status": "no_response",
            "obj": None,
            "api_url": "",
            "final_url": page.url,
            "error": captured["error"] or "no_jobapi_v4_response_captured",
        }

    except PlaywrightTimeoutError as e:
        if detect_captcha_or_block(page):
            return {
                "status": "captcha",
                "obj": None,
                "api_url": "",
                "final_url": page.url,
                "error": "captcha_or_block_detected_after_timeout",
            }

        return {
            "status": "timeout",
            "obj": None,
            "api_url": "",
            "final_url": page.url,
            "error": str(e),
        }

    except Exception as e:
        try:
            if detect_captcha_or_block(page):
                return {
                    "status": "captcha",
                    "obj": None,
                    "api_url": "",
                    "final_url": page.url,
                    "error": "captcha_or_block_detected_after_exception",
                }
        except Exception:
            pass

        return {
            "status": "error",
            "obj": None,
            "api_url": "",
            "final_url": "",
            "error": str(e),
        }

    finally:
        try:
            page.remove_listener("response", on_response)
        except Exception:
            pass


def main():
    DATA_DIR.mkdir(exist_ok=True)
    LOG_DIR.mkdir(exist_ok=True)
    RAW_JSON_DIR.mkdir(parents=True, exist_ok=True)

    if not INPUT_PATH.exists():
        raise FileNotFoundError(INPUT_PATH)

    df = pd.read_csv(INPUT_PATH)
    url_col = find_url_column(df)
    df["_Job_URL_To_Scrape"] = df[url_col].fillna("").astype(str).str.strip()
    df = df[df["_Job_URL_To_Scrape"].ne("")].copy()

    done = load_done_urls()
    pending = df[~df["_Job_URL_To_Scrape"].isin(done)].copy()

    print("Input rows:", len(df))
    print("Already done/skipped:", len(done))
    print("Pending rows:", len(pending))
    print("This run max jobs:", MAX_JOBS_PER_RUN)
    print("Input:", INPUT_PATH)
    print("Output:", OUTPUT_PATH)
    print()

    if pending.empty:
        print("Nothing pending.")
        return

    pending = pending.head(MAX_JOBS_PER_RUN).copy()

    captured_count = 0
    skipped_count = 0
    processed_count = 0
    browser_job_count = 0
    consecutive_captcha_skips = 0

    with sync_playwright() as pw:
        context, page = launch_context(pw)

        try:
            for idx, row in pending.iterrows():
                job_url = row["_Job_URL_To_Scrape"]
                job_id = extract_job_id_from_url(job_url)

                processed_count += 1
                browser_job_count += 1

                print("=" * 80)
                print(f"[{processed_count}/{len(pending)}] {job_url}")
                print("Started:", now())

                if browser_job_count > RESTART_BROWSER_EVERY:
                    print(f"Routine browser restart after {RESTART_BROWSER_EVERY} jobs...")
                    close_context(context)
                    time.sleep(10)
                    context, page = launch_context(pw)
                    browser_job_count = 1

                for attempt in range(CAPTCHA_RETRY_LIMIT + 1):
                    attempt_no = attempt + 1

                    result = capture_job_api(page, job_url)
                    status = result["status"]

                    if status == "captured":
                        parsed = parse_job_payload(
                            result["obj"],
                            job_url=job_url,
                            final_url=result["final_url"],
                            api_url=result["api_url"],
                        )

                        append_csv(OUTPUT_PATH, parsed, OUTPUT_COLUMNS)
                        log_completed(job_url, parsed.get("Job_ID") or job_id, "captured")

                        captured_count += 1
                        consecutive_captcha_skips = 0

                        print(
                            f"CAPTURED | Title: {parsed.get('Title')} | "
                            f"Company: {parsed.get('Company')} | "
                            f"Applicants: {parsed.get('Applicants')}"
                        )
                        break

                    if status == "captcha":
                        print(f"CAPTCHA/block detected on attempt {attempt_no}.")

                        if attempt < CAPTCHA_RETRY_LIMIT:
                            print(f"Cooling down {CAPTCHA_COOLDOWN_SEC} sec, restarting browser, retrying same job once...")
                            close_context(context)
                            time.sleep(CAPTCHA_COOLDOWN_SEC)
                            context, page = launch_context(pw)
                            browser_job_count = 0
                            continue

                        print("CAPTCHA still present after retry. Skipping this job and restarting browser.")
                        log_skipped(
                            job_url,
                            job_id,
                            reason="captcha_after_one_retry",
                            attempt_count=attempt_no,
                            error=result["error"],
                        )

                        skipped_count += 1
                        consecutive_captcha_skips += 1

                        close_context(context)
                        time.sleep(CAPTCHA_COOLDOWN_SEC)
                        context, page = launch_context(pw)
                        browser_job_count = 0
                        break

                    print(f"SKIPPED | Status: {status} | Error: {result['error']}")
                    log_skipped(
                        job_url,
                        job_id,
                        reason=status,
                        attempt_count=attempt_no,
                        error=result["error"],
                    )
                    skipped_count += 1
                    consecutive_captcha_skips = 0
                    break

                if consecutive_captcha_skips >= MAX_CONSECUTIVE_CAPTCHA_SKIPS:
                    print()
                    print(f"{MAX_CONSECUTIVE_CAPTCHA_SKIPS} consecutive CAPTCHA skips detected.")
                    print("Stopping safely to avoid skipping a large number of valid jobs during a site-wide block.")
                    break

                if processed_count % COOLDOWN_EVERY == 0:
                    print(f"Cooldown after {processed_count} jobs: {COOLDOWN_SEC} sec")
                    time.sleep(COOLDOWN_SEC)

                time.sleep(PAGE_DELAY_SEC)

        finally:
            close_context(context)

    print()
    print("Run finished:", now())
    print("Captured this run:", captured_count)
    print("Skipped this run:", skipped_count)
    print("Processed this run:", processed_count)


if __name__ == "__main__":
    main()
