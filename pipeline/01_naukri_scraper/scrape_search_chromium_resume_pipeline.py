"""
Pipeline Chromium-assisted Naukri search scraper - v10 production resume update.

Purpose:
- Fast ethical browser-capture scraping without replaying protected API requests directly.
- One worker loads pages in Playwright Chromium and captures Naukri's natural /jobapi/v3/search response. v8 uses conservative resource blocking to avoid client-side application errors.
- A background writer worker parses/cleans/extracts rows and appends to CSV.

This is designed as a test version for high-volume adaptive scraping:
- Max 80 pages per keyword.
- Below 80 pages, scrape only the real available pages based on noOfJobs.
- Append-only raw output for speed.
- Dedupe + scoring are separate post-processing steps.

Outputs:
- data/search_results_raw_pages.csv
- logs/completed_pages.csv
- logs/keyword_page_plan.csv

After scraping:
    python dedupe_search_results.py
    python score_search_results.py
"""

import csv
import json
import math
import queue
import re
import threading
import time
from datetime import datetime
from html import unescape
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple
from urllib.parse import urlencode, urljoin, urlparse, urlunparse

import pandas as pd
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

from scrape_search_api import (
    DATA_DIR,
    KEYWORD_RUNS_PATH,
    KEYWORDS_PATH,
    LOGS_DIR,
    FILTERS_PATH,
    load_json,
    slugify_keyword,
)

NAUKRI_BASE = "https://www.naukri.com"
RAW_OUTPUT_PATH = DATA_DIR / "search_results_raw_pages.csv"
COMPLETED_PAGES_PATH = LOGS_DIR / "completed_pages.csv"
PAGE_PLAN_PATH = LOGS_DIR / "keyword_page_plan.csv"
PIPELINE_RUNS_PATH = LOGS_DIR / "pipeline_runs.csv"

DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

HTML_TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")

RAW_FIELDNAMES = [
    "Normalized_Job_URL", "Raw_Job_URL", "Job_ID", "Title", "Company",
    "Company_ID", "Group_ID", "Experience", "Min_Experience", "Max_Experience",
    "Salary", "Min_Salary", "Max_Salary", "Salary_Hidden", "Location",
    "Skills", "Short_JD", "Posted_Text", "Created_Date_Raw", "Role_Category_GID",
    "Mode", "Vacancy", "Consultant", "Hiring_For", "Hide_Client_Name",
    "Client_Title", "Client_Group_ID", "Walkin_Job", "Company_Apply_Job",
    "Questionnaire_Present", "Apply_Redirect_URL", "Company_Apply_URL",
    "Company_Rating", "Company_Reviews", "Matched_Keywords", "Matched_Categories",
    "Search_Appearances", "Search_Pages_Found", "First_Search_Keyword",
    "First_Found_At", "Last_Found_At",
    "Source_Keyword", "Source_Category", "Source_Type", "Source_Priority",
    "Source_Page", "Source_Position", "Source_No_Of_Jobs",
]

COMPLETED_FIELDNAMES = [
    "Completed_At", "Keyword", "Page_No", "No_Of_Jobs", "Jobs_On_Page", "Target_Pages", "URL"
]

PLAN_FIELDNAMES = [
    "Planned_At", "Keyword", "No_Of_Jobs", "Available_Pages", "Target_Pages", "Reason"
]

KEYWORD_LOG_FIELDNAMES = [
    "Run_At", "Keyword", "Category", "Priority", "Status", "No_Of_Jobs", "Target_Pages",
    "Queued_Pages", "Skipped_Pages", "Seconds"
]

PIPELINE_FIELDNAMES = [
    "Run_At", "Event", "Pages_Written", "Rows_Written", "Queue_Max_Size", "Seconds"
]

SENTINEL = object()


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def format_elapsed(seconds: float) -> str:
    seconds = max(0, int(seconds))
    h, rem = divmod(seconds, 3600)
    m, sec = divmod(rem, 60)
    if h:
        return f"{h}h {m:02d}m {sec:02d}s"
    if m:
        return f"{m}m {sec:02d}s"
    return f"{sec}s"


def safe_rate(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def safe_int(value: Any, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default
        return int(float(str(value).replace(",", "").strip()))
    except Exception:
        return default


def ceil_div(a: int, b: int) -> int:
    return math.ceil(a / b) if b else 0


def clean_html_fast(text: Any, max_chars: int = 1200) -> str:
    if not text:
        return ""
    s = str(text)
    if max_chars and len(s) > max_chars * 4:
        s = s[: max_chars * 4]
    s = s.replace("<br>", " ").replace("<br/>", " ").replace("<br />", " ")
    s = HTML_TAG_RE.sub(" ", s)
    cleaned = SPACE_RE.sub(" ", unescape(s)).strip()
    if max_chars and len(cleaned) > max_chars:
        return cleaned[:max_chars].rstrip()
    return cleaned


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
    path = parsed.path.rstrip("/")
    return urlunparse((parsed.scheme or "https", parsed.netloc.lower(), path, "", "", ""))


def parse_job_raw(job: Dict[str, Any], keyword_row: Dict[str, Any], page_no: int, position: int, no_of_jobs: Any, keep_short_jd: bool) -> Dict[str, Any]:
    keyword = str(keyword_row.get("keyword", "")).strip()
    category = str(keyword_row.get("category", "")).strip()
    raw_jd_url = job.get("jdURL", "") or ""
    normalized_url = normalize_job_url(raw_jd_url)
    raw_full_url = urljoin(NAUKRI_BASE, raw_jd_url) if raw_jd_url else ""

    salary_detail = job.get("salaryDetail") or {}
    ambition = job.get("ambitionBoxData") or {}
    short_jd = clean_html_fast(job.get("jobDescription", "")) if keep_short_jd else ""
    ts = now_iso()

    return {
        "Normalized_Job_URL": normalized_url,
        "Raw_Job_URL": raw_full_url,
        "Job_ID": job.get("jobId", ""),
        "Title": job.get("title", "") or "",
        "Company": job.get("companyName", ""),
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
        "Skills": job.get("tagsAndSkills", "") or "",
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
        "First_Found_At": ts,
        "Last_Found_At": ts,
        "Source_Keyword": keyword,
        "Source_Category": category,
        "Source_Type": keyword_row.get("type", ""),
        "Source_Priority": keyword_row.get("priority", ""),
        "Source_Page": page_no,
        "Source_Position": position,
        "Source_No_Of_Jobs": no_of_jobs,
    }


def append_csv_rows(path: Path, fieldnames: List[str], rows: Iterable[Dict[str, Any]]) -> int:
    rows = list(rows)
    if not rows:
        return 0
    exists = path.exists() and path.stat().st_size > 0
    with path.open("a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        if not exists:
            writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def append_csv_record(path: Path, fieldnames: List[str], record: Dict[str, Any]) -> None:
    append_csv_rows(path, fieldnames, [record])


def load_keywords(max_keywords_per_run: int = 0) -> List[Dict[str, Any]]:
    df = pd.read_csv(KEYWORDS_PATH).fillna("")
    df = df[df["enabled"].astype(str).str.lower().isin(["yes", "true", "1"])]
    records = df.to_dict("records")
    return records[:max_keywords_per_run] if max_keywords_per_run > 0 else records


def chromium_user_data_dir_from_filters(filters: Dict[str, Any]) -> str:
    """Use a separate Chromium profile while sharing the same production data/logs.

    This lets the script resume from logs/completed_pages.csv and append to
    data/search_results_raw_pages.csv, but avoids reusing the Brave browser
    profile that may currently be challenged.
    """
    return str(filters.get("chromium_user_data_dir", "browser_profile_chromium")).strip() or "browser_profile_chromium"


def build_search_page_url(keyword: str, page_no: int, filters: Dict[str, Any]) -> str:
    slug = slugify_keyword(keyword)
    page_suffix = "" if page_no == 1 else f"-{page_no}"
    base = f"https://www.naukri.com/{slug}-jobs{page_suffix}"
    query_items: List[tuple] = [("k", keyword.lower()), ("nignbevent_src", "jobsearchDeskGNB")]
    if filters.get("experience"):
        query_items.append(("experience", str(filters["experience"])))
    for ctc in filters.get("ctcFilter", []):
        query_items.append(("ctcFilter", str(ctc)))
    if filters.get("jobAge"):
        query_items.append(("jobAge", str(filters["jobAge"])))
    return base + "?" + urlencode(query_items, doseq=True)


def is_search_api_response(response: Any) -> bool:
    return "/jobapi/v3/search" in response.url and response.request.method.upper() == "GET"


def setup_turbo_routing(context: Any, filters: Optional[Dict[str, Any]] = None) -> None:
    """Conservative resource blocking for speed.

    v7 was too aggressive and could break Naukri's React app, causing the
    browser to show "Application error" before the search API fired.

    This v8 test blocks only heavy resource types that should not be required
    for the API call: images, fonts, and media. It deliberately does NOT block
    scripts, stylesheets, XHR, fetch, documents, or analytics-looking URLs,
    because some front-end bundles have names/paths that look like tracking but
    are still needed by the page.
    """
    filters = filters or {}
    mode = str(filters.get("resource_block_mode", "safe_only_images_fonts_media"))
    if mode == "off":
        return

    if mode == "safe_only_images_fonts_media":
        blocked_types = {"image", "font", "media"}
    elif mode == "images_only":
        blocked_types = {"image"}
    else:
        blocked_types = {"image", "font", "media"}

    def route_handler(route: Any) -> None:
        request = route.request
        if "naukri.com/jobapi" in request.url.lower():
            route.continue_()
            return
        if request.resource_type in blocked_types:
            route.abort()
            return
        route.continue_()

    context.route("**/*", route_handler)


def capture_page_text(page: Any, keyword: str, page_no: int, filters: Dict[str, Any]) -> Tuple[str, int, str]:
    """Return (response_text, status, url). JSON parsing happens in the writer thread."""
    url = build_search_page_url(keyword, page_no, filters)
    timeout_ms = int(filters.get("browser_capture_timeout_ms", 30000))
    wait_until = str(filters.get("browser_page_load_wait_until", "commit"))
    print(f"  open p{page_no}: {url}")

    try:
        with page.expect_response(lambda r: is_search_api_response(r), timeout=timeout_ms) as response_info:
            page.goto(url, wait_until=wait_until, timeout=timeout_ms)
        response = response_info.value
    except PlaywrightTimeoutError:
        raise TimeoutError(f"no /jobapi/v3/search response captured for {keyword} page {page_no}")

    status = response.status

    # IMPORTANT: read the response body BEFORE calling window.stop().
    # In fast pipeline mode, stopping page loading too early can make Chromium
    # discard the response body and Playwright raises:
    #   Network.getResponseBody: No data found for resource with given identifier
    try:
        try:
            response.finished(timeout=5000)
        except Exception:
            pass
        text = response.text()
    except Exception as exc:
        raise RuntimeError(f"response text read failed status={status}: {exc}")

    if bool(filters.get("window_stop_after_capture", True)):
        try:
            page.evaluate("window.stop()")
        except Exception:
            pass

    if status != 200:
        low = text.lower()
        print(f"  API status {status}: {text[:250]}")
        if status == 406 or "recaptcha" in low:
            raise RuntimeError("recaptcha_required")
    if "recaptcha" in text.lower():
        raise RuntimeError("recaptcha_required")
    return text, status, url


def calculate_target_pages(no_of_jobs: Any, filters: Dict[str, Any]) -> Tuple[int, int, str]:
    per_page = safe_int(filters.get("noOfResults", 20), 20) or 20
    max_pages = safe_int(filters.get("max_pages_per_keyword", 80), 80) or 80
    jobs_total = safe_int(no_of_jobs, 0)
    if jobs_total <= 0:
        return max_pages, 0, "no_total_reported_using_max"
    available_pages = max(1, ceil_div(jobs_total, per_page))
    target_pages = max(1, min(max_pages, available_pages))
    reason = "available_pages_below_max" if available_pages < max_pages else "capped_at_max_pages"
    return target_pages, available_pages, reason


def load_completed_pages() -> Set[Tuple[str, int]]:
    completed: Set[Tuple[str, int]] = set()
    if not COMPLETED_PAGES_PATH.exists() or COMPLETED_PAGES_PATH.stat().st_size == 0:
        return completed
    try:
        df = pd.read_csv(COMPLETED_PAGES_PATH).fillna("")
        for _, row in df.iterrows():
            kw = str(row.get("Keyword", "")).strip().lower()
            pg = safe_int(row.get("Page_No"), 0)
            if kw and pg:
                completed.add((kw, pg))
    except Exception:
        pass
    return completed


def load_page_plans() -> Dict[str, Dict[str, Any]]:
    plans: Dict[str, Dict[str, Any]] = {}
    if not PAGE_PLAN_PATH.exists() or PAGE_PLAN_PATH.stat().st_size == 0:
        return plans
    try:
        df = pd.read_csv(PAGE_PLAN_PATH).fillna("")
        for _, row in df.iterrows():
            kw = str(row.get("Keyword", "")).strip().lower()
            if kw:
                plans[kw] = row.to_dict()
    except Exception:
        pass
    return plans


class PipelineWriter(threading.Thread):
    def __init__(self, work_queue: "queue.Queue[Any]", filters: Dict[str, Any]):
        super().__init__(daemon=True)
        self.work_queue = work_queue
        self.filters = filters
        self.keep_short_jd = bool(filters.get("keep_short_jd_from_search", True))
        self.flush_pages = max(1, int(filters.get("pipeline_writer_flush_pages", 25)))
        self.raw_buffer: List[Dict[str, Any]] = []
        self.completed_buffer: List[Dict[str, Any]] = []
        self.pages_written = 0
        self.rows_written = 0
        self.errors: List[str] = []
        self.started = time.time()

    def flush(self) -> None:
        if self.raw_buffer:
            self.rows_written += append_csv_rows(RAW_OUTPUT_PATH, RAW_FIELDNAMES, self.raw_buffer)
            self.raw_buffer.clear()
        if self.completed_buffer:
            append_csv_rows(COMPLETED_PAGES_PATH, COMPLETED_FIELDNAMES, self.completed_buffer)
            self.completed_buffer.clear()

    def run(self) -> None:
        try:
            while True:
                item = self.work_queue.get()
                if item is SENTINEL:
                    self.work_queue.task_done()
                    break
                try:
                    self.process_item(item)
                except Exception as exc:
                    err = f"writer_error keyword={item.get('keyword')} page={item.get('page_no')}: {exc}"
                    print("  " + err)
                    self.errors.append(err)
                finally:
                    self.work_queue.task_done()
            self.flush()
        finally:
            append_csv_record(PIPELINE_RUNS_PATH, PIPELINE_FIELDNAMES, {
                "Run_At": now_iso(),
                "Event": "writer_finished",
                "Pages_Written": self.pages_written,
                "Rows_Written": self.rows_written,
                "Queue_Max_Size": self.filters.get("pipeline_queue_maxsize", 100),
                "Seconds": round(time.time() - self.started, 2),
            })

    def process_item(self, item: Dict[str, Any]) -> None:
        data = json.loads(item["response_text"])
        keyword = item["keyword"]
        kw_row = item["keyword_row"]
        page_no = item["page_no"]
        target_pages = item["target_pages"]
        no_of_jobs = item["no_of_jobs"]
        url = item["url"]

        jobs = data.get("jobDetails") or []
        page_rows = [
            parse_job_raw(job, kw_row, page_no, pos, no_of_jobs, keep_short_jd=self.keep_short_jd)
            for pos, job in enumerate(jobs, start=1)
        ]
        self.raw_buffer.extend(page_rows)
        self.completed_buffer.append({
            "Completed_At": now_iso(), "Keyword": keyword, "Page_No": page_no,
            "No_Of_Jobs": no_of_jobs, "Jobs_On_Page": len(jobs),
            "Target_Pages": target_pages, "URL": url,
        })
        self.pages_written += 1

        if self.pages_written % self.flush_pages == 0:
            self.flush()


def main() -> None:
    filters = load_json(FILTERS_PATH)
    max_keywords_per_run = int(filters.get("max_keywords_per_run", 0) or 0)
    page_delay = float(filters.get("browser_search_delay_seconds", 0.1))
    keyword_delay = float(filters.get("browser_keyword_delay_seconds", 0.2))
    headless = bool(filters.get("browser_headless", False))
    user_data_dir = chromium_user_data_dir_from_filters(filters)
    block_resources = bool(filters.get("block_browser_resources", True))
    max_queue = max(5, int(filters.get("pipeline_queue_maxsize", 100)))

    keywords = load_keywords(max_keywords_per_run=max_keywords_per_run)
    completed_pages = load_completed_pages()
    page_plans = load_page_plans()
    print(f"Loaded {len(keywords)} enabled keywords.")
    print(f"Existing completed pages: {len(completed_pages)}")
    print("Browser: Playwright bundled Chromium")
    print(f"Chromium profile: {Path(user_data_dir).resolve()}")
    print(f"Pipeline mode: loader=Chromium, extractor/writer=background thread")
    print(f"Max pages per keyword: {filters.get('max_pages_per_keyword', 80)} adaptive below max")
    print(f"Speed: page_delay={page_delay}s keyword_delay={keyword_delay}s queue_max={max_queue} block_resources={block_resources}")
    print(f"Raw output: {RAW_OUTPUT_PATH}")
    run_started = time.time()
    pages_captured_total = 0
    rows_captured_total = 0
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    work_q: "queue.Queue[Any]" = queue.Queue(maxsize=max_queue)
    writer = PipelineWriter(work_q, filters)
    writer.start()

    try:
        with sync_playwright() as p:
            launch_kwargs: Dict[str, Any] = {
                "headless": headless,
                "viewport": {"width": 720, "height": 520},
                "locale": "en-US",
                "args": [
                    "--disable-notifications",
                    "--disable-background-networking",
                    "--disable-background-timer-throttling",
                    "--disable-renderer-backgrounding",
                    "--disable-features=Translate,MediaRouter,AutofillServerCommunication",
                    "--disable-dev-shm-usage",
                    "--no-first-run",
                    "--no-default-browser-check",
                ],
            }
            # No executable_path: use Playwright's bundled Chromium.
            # Install once with: python -m playwright install chromium
            context = p.chromium.launch_persistent_context(
                user_data_dir=str(Path(user_data_dir).resolve()),
                **launch_kwargs,
            )
            if block_resources:
                setup_turbo_routing(context, filters)
            page = context.new_page()

            try:
                for idx, kw_row in enumerate(keywords, start=1):
                    keyword = str(kw_row.get("keyword", "")).strip()
                    if not keyword:
                        continue
                    keyword_key = keyword.lower()
                    started = time.time()
                    queued_pages = 0
                    skipped_pages = 0
                    status = "ok"
                    no_of_jobs: Any = ""
                    target_pages: Optional[int] = None

                    plan = page_plans.get(keyword_key)
                    if plan:
                        target_pages = safe_int(plan.get("Target_Pages"), 0)
                        no_of_jobs = plan.get("No_Of_Jobs", "")

                    print(f"\n[{idx}/{len(keywords)}] Keyword: {keyword}")

                    page_no = 1
                    while True:
                        if target_pages is not None and page_no > target_pages:
                            break
                        if (keyword_key, page_no) in completed_pages:
                            skipped_pages += 1
                            page_no += 1
                            continue

                        try:
                            text, status_code, url = capture_page_text(page, keyword, page_no, filters)
                        except RuntimeError as exc:
                            if str(exc) == "recaptcha_required":
                                status = "recaptcha_required"
                                print("\nCaptured API says recaptcha_required. Stopping without deleting progress.")
                                append_csv_record(KEYWORD_RUNS_PATH, KEYWORD_LOG_FIELDNAMES, {
                                    "Run_At": now_iso(), "Keyword": keyword, "Category": kw_row.get("category", ""),
                                    "Priority": kw_row.get("priority", ""), "Status": status, "No_Of_Jobs": no_of_jobs,
                                    "Target_Pages": target_pages or "", "Queued_Pages": queued_pages,
                                    "Skipped_Pages": skipped_pages, "Seconds": round(time.time() - started, 2),
                                })
                                return
                            raise
                        except TimeoutError as exc:
                            status = "timeout_no_api_capture"
                            print(f"  timeout: {exc}")
                            break

                        # Parse only enough in loader to determine target pages and display job count.
                        try:
                            data_light = json.loads(text)
                        except Exception as exc:
                            status = "json_parse_failed_in_loader"
                            print(f"  loader JSON parse failed: {exc}")
                            break

                        if page_no == 1 and target_pages is None:
                            no_of_jobs = data_light.get("noOfJobs", "")
                            target_pages, available_pages, reason = calculate_target_pages(no_of_jobs, filters)
                            page_plans[keyword_key] = {
                                "Keyword": keyword, "No_Of_Jobs": no_of_jobs,
                                "Available_Pages": available_pages, "Target_Pages": target_pages, "Reason": reason,
                            }
                            append_csv_record(PAGE_PLAN_PATH, PLAN_FIELDNAMES, {
                                "Planned_At": now_iso(), "Keyword": keyword, "No_Of_Jobs": no_of_jobs,
                                "Available_Pages": available_pages, "Target_Pages": target_pages, "Reason": reason,
                            })
                            print(f"  plan: noOfJobs={no_of_jobs} available_pages={available_pages} target_pages={target_pages} ({reason})")
                        elif target_pages is None:
                            target_pages = safe_int(filters.get("max_pages_per_keyword", 80), 80)

                        jobs_on_page = len(data_light.get("jobDetails") or [])
                        pages_captured_total += 1
                        rows_captured_total += jobs_on_page
                        elapsed = time.time() - run_started
                        avg_sec_page = safe_rate(elapsed, pages_captured_total)
                        current_remaining = max(0, (target_pages or page_no) - page_no)
                        current_eta = current_remaining * avg_sec_page
                        print(
                            f"  captured page {page_no}/{target_pages}: {jobs_on_page} jobs | "
                            f"queue={work_q.qsize()} | avg={avg_sec_page:.2f}s/page | "
                            f"elapsed={format_elapsed(elapsed)} | current ETA={format_elapsed(current_eta)}"
                        )

                        # Hand off full response text to writer thread; then immediately continue loading next page.
                        work_q.put({
                            "keyword": keyword,
                            "keyword_row": kw_row,
                            "page_no": page_no,
                            "target_pages": target_pages,
                            "no_of_jobs": no_of_jobs,
                            "url": url,
                            "response_text": text,
                        })
                        completed_pages.add((keyword_key, page_no))
                        queued_pages += 1

                        if page_delay > 0 and page_no < (target_pages or 1):
                            time.sleep(page_delay)
                        page_no += 1

                    keyword_seconds = time.time() - started
                    if queued_pages or skipped_pages:
                        print(
                            f"  keyword done: queued={queued_pages} skipped={skipped_pages} "
                            f"time={format_elapsed(keyword_seconds)} avg={safe_rate(keyword_seconds, max(1, queued_pages)):.2f}s/queued-page"
                        )

                    append_csv_record(KEYWORD_RUNS_PATH, KEYWORD_LOG_FIELDNAMES, {
                        "Run_At": now_iso(), "Keyword": keyword, "Category": kw_row.get("category", ""),
                        "Priority": kw_row.get("priority", ""), "Status": status, "No_Of_Jobs": no_of_jobs,
                        "Target_Pages": target_pages or "", "Queued_Pages": queued_pages,
                        "Skipped_Pages": skipped_pages, "Seconds": round(time.time() - started, 2),
                    })

                    if keyword_delay > 0 and idx < len(keywords):
                        time.sleep(keyword_delay)

            finally:
                context.close()

    finally:
        work_q.put(SENTINEL)
        work_q.join()
        writer.join(timeout=60)

    total_elapsed = time.time() - run_started
    print("\nPipeline scrape done.")
    print(f"Finished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Elapsed time: {format_elapsed(total_elapsed)}")
    print(f"Pages captured: {pages_captured_total:,}")
    print(f"Rows captured: {rows_captured_total:,}")
    print(f"Pages written: {writer.pages_written:,}")
    print(f"Rows written: {writer.rows_written:,}")
    print(f"Average speed: {safe_rate(total_elapsed, max(1, pages_captured_total)):.2f} sec/page")
    print(f"Average rows/page: {safe_rate(rows_captured_total, max(1, pages_captured_total)):.2f}")
    if writer.errors:
        print(f"Writer errors: {len(writer.errors)}. Check console output.")
    print(f"Raw rows are in: {RAW_OUTPUT_PATH}")
    print("Unique job count is intentionally calculated after scraping by dedupe_search_results.py to keep runtime memory low.")
    print("Next: python dedupe_search_results.py")


if __name__ == "__main__":
    main()
