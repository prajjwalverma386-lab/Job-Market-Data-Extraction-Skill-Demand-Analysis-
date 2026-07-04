"""
Post-process search_results.csv with noise/domain-lock scoring.
Use this after the fast Brave scrape when score_noise_during_scrape=false.
"""

from pathlib import Path
import pandas as pd

from noise_rules import score_domain_locks, score_noise

BASE_DIR = Path(__file__).resolve().parent
INPUT_PATH = BASE_DIR / "data" / "search_results.csv"
OUTPUT_PATH = BASE_DIR / "data" / "search_results_scored.csv"


def main() -> None:
    if not INPUT_PATH.exists() or INPUT_PATH.stat().st_size == 0:
        raise SystemExit("data/search_results.csv is missing or empty.")

    df = pd.read_csv(INPUT_PATH).fillna("")
    noise_rows = []
    lock_rows = []
    for _, row in df.iterrows():
        title = row.get("Title", "")
        skills = row.get("Skills", "")
        jd = row.get("Short_JD", "")
        noise_rows.append(score_noise(title=title, skills=skills, jd=jd))
        lock_rows.append(score_domain_locks(title=title, skills=skills, jd=jd))

    noise_df = pd.DataFrame(noise_rows)
    lock_df = pd.DataFrame(lock_rows)

    # Drop old score columns if present so the scored values replace blanks.
    drop_cols = [c for c in list(noise_df.columns) + list(lock_df.columns) if c in df.columns]
    if drop_cols:
        df = df.drop(columns=drop_cols)

    out = pd.concat([df, noise_df, lock_df], axis=1)
    out.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")
    print(f"Scored {len(out)} rows -> {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
