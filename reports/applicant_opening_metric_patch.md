# Applicant / Opening Metric Patch — Fresh Under 15 Days Only

Created: 2026-07-02T19:25:36

## User-requested correction

1. Remove applicant and opening counts for jobs with age 15 days or above.
2. Keep only jobs with parsed age under 15 days.
3. Count only rows where applicant count is known.
4. If opening count is blank/missing/zero, treat openings as 1.
5. Do not change final rank, final score, tier, locks, company breadth, or non-applicant metrics.

## What changed

In the patched final CSV:

- `Applications_Per_Opening_Median` was updated.
- `Applications_Per_Opening_Total_Ratio` was updated.
- `Competition_Label` was updated to a fresh-under-15 competition label.
- Original values were preserved in:
  - `Original_Applications_Per_Opening_Median`
  - `Original_Applications_Per_Opening_Total_Ratio`
  - `Original_Competition_Label`

## What did not change

- Final rank
- Final data-derived score
- Final tier
- Domain/education/experience locks
- Bundle/multi-skill lock
- Company breadth
- Audit flags unrelated to applicants/openings

## Patch summary

| Metric | Value |
|---|---:|
| Stage4R final clean row/moat records | 1,624 |
| Known applicant row/moat records | 1,602 |
| Fresh <15 day applicant row/moat records included | 468 |
| 15+ day applicant row/moat records excluded | 1,131 |
| Missing-age applicant row/moat records excluded | 3 |

## Fresh competition label thresholds

| Threshold | Value |
|---|---:|
| Fresh APO p20 | 122.98 |
| Fresh APO p40 | 342.0 |
| Fresh APO p60 | 732.27 |
| Fresh APO p80 | 2146.2 |

## Top 10 preview

| Rank | Moat | Original median APO | Patched median APO | Fresh metric jobs | Excluded 15+ applicant share |
|---:|---|---:|---:|---:|---:|
| 1 | Jira / Agile Product Analytics | 380.5 | 343.0 | 57 | 0.739 |
| 2 | Power Automate / Power Platform | 451 | 284.5 | 22 | 0.8063 |
| 3 | SAP Analytics / SAP BI | 245.5 | 250.0 | 17 | 0.7743 |
| 4 | Forecasting / Time-Series Analytics | 446.5 | 433.58 | 26 | 0.7335 |
| 5 | Salesforce Reporting / CRM Analytics | 345 | 915.0 | 12 | 0.7971 |
| 6 | VBA / Excel Macros | 861.5 | 705.0 | 23 | 0.8336 |
| 7 | Tableau | 986.79 | 456.64 | 78 | 0.8203 |
| 8 | Oracle SQL / PL-SQL | 369 | 357.0 | 13 | 0.8136 |
| 9 | Python Analytics Automation | 1097 | 653.4 | 81 | 0.8294 |
| 10 | Google Analytics / GA4 | 474 | 214.67 | 11 | 0.7202 |

## Important caveat

This is a metric patch only, not a re-ranking.

The final rank and score are still from the earlier final model. The patched applicant/opening metrics should be used when manually judging competition pressure.
