# Deep Confidence Test — Final Data-Derived Moat Analysis

Created: 2026-07-02T13:05:37

## Overall confidence

| Metric | Value |
|---|---|
| Overall confidence grade | HIGH |
| Overall confidence score /100 | 88 |
| Critical failures | 0 |
| Cap/tier failures | 0 |
| Review sensitivity/dominance items | 0 |
| Max final-vs-Stage8 score difference | 0.0 |
| Rank reproducibility errors | 0 |
| Formula recomputation errors | 0 |
| Cap consistency errors | 0 |
| Tier consistency errors | 0 |
| Future safety included in score? | No |

## Interpretation

Final table is mechanically reproducible and formula-consistent.

This confidence grade is about the **mechanical and methodological trustworthiness** of the final data-derived ranking. It does not mean the job market will behave exactly like the scraped dataset, and it does not include future-safety judgment.

## Tests performed

1. Input lineage and file integrity
2. Schema and key integrity
3. Final score reproducibility against Stage 8 capped simulation
4. Rank reproducibility using locked tie-breakers
5. Cap/gate consistency
6. Final tier consistency
7. Formula recomputation from component scores and weights
8. Component dominance check
9. Rank stability under weight sensitivity scenarios
10. Top-10 risk flag review

## Failed checks

No failed critical/high checks found.

## Sensitivity scenario summary

| Scenario | Top10_Overlap_With_Final | Mean_Absolute_Rank_Drift | Max_Absolute_Rank_Drift | Stability_Status |
| --- | --- | --- | --- | --- |
| Base | 10 | 0.0 | 0 | PASS |
| Target Demand Evidence +25% renormalized | 10 | 0.36 | 2 | PASS |
| Company Breadth +25% renormalized | 10 | 0.14 | 1 | PASS |
| Competition Advantage +25% renormalized | 10 | 0.5 | 2 | PASS |
| Bundle / Multi-Skill Lock Freedom +25% renormalized | 10 | 0.07 | 1 | PASS |
| Standalone / Profile Fit Evidence +25% renormalized | 10 | 0.0 | 0 | PASS |
| Education Lock Freedom +25% renormalized | 10 | 0.07 | 1 | PASS |
| Profile/bundle strict stress | 10 | 0.36 | 2 | PASS |

## Most rank-sensitive moats

All moats were stable within the defined threshold.

## Top 10 risk flag review

| Final_Rank | Addon_or_Bundle | Final_Score | Final_Tier | Final_Confidence_Group | Confidence_Judgement |
| --- | --- | --- | --- | --- | --- |
| 1 | Jira / Agile Product Analytics | 84.81 | Tier A — strongest data-backed target | High confidence | Strong |
| 2 | Power Automate / Power Platform | 77.03 | Tier B — strong target with manageable caveats | High confidence | Strong |
| 3 | SAP Analytics / SAP BI | 76.26 | Tier B — strong target with manageable caveats | High confidence | Strong |
| 4 | Forecasting / Time-Series Analytics | 75.02 | Tier B — strong target with manageable caveats | High confidence | Strong |
| 5 | Salesforce Reporting / CRM Analytics | 72.41 | Tier B — strong target with manageable caveats | Medium confidence | Strong |
| 6 | VBA / Excel Macros | 71.79 | Tier B — strong target with manageable caveats | High confidence | Strong |
| 7 | Tableau | 71.48 | Tier B — strong target with manageable caveats | High confidence | Strong |
| 8 | Oracle SQL / PL-SQL | 68.69 | Tier C — conditional target / verify caveats | Medium confidence | Needs manual caveat review |
| 9 | Python Analytics Automation | 64.67 | Tier C — conditional target / verify caveats | High confidence | Needs manual caveat review |
| 10 | Google Analytics / GA4 | 62.9 | Tier C — conditional target / verify caveats | Medium confidence | Needs manual caveat review |

## What this means

The final ranking should be trusted most for:
- separating stronger vs weaker data-derived moats,
- identifying which moats have enough clean target evidence,
- exposing competition/company breadth,
- exposing domain/education/experience/bundle locks,
- preserving flags for manual review.

The final ranking should not be trusted as:
- a guarantee of interview calls,
- a future-proofing score,
- a replacement for JD-sample inspection,
- a learning plan without manual prioritization.

## Recommended use

Use Tier A and Tier B as the serious shortlist. For each top moat, inspect:
1. required-along co-skills,
2. audit flags,
3. actual JD examples,
4. whether you can produce portfolio proof quickly,
5. future-safety separately.
