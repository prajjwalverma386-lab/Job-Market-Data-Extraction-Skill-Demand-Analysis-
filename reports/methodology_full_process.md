# Moat Analysis Complete Process Explanation

MOAT ANALYSIS COMPLETE PROCESS EXPLANATION
Created: 2026-07-02T12:11:14

Project goal
============

The goal of this workflow was to find the most practical add-on skills / moats for improving interview-call conversion for the user's current profile.

The project was not meant to answer a generic question like:
"Which skill is popular?"

It was designed to answer a stricter question:

"Which skill or skill bundle has enough target-job evidence, low enough domain/education/experience lock, manageable competition, broad company demand, and realistic learning ROI for this specific user profile?"

User profile assumptions used
=============================

The workflow used these profile assumptions:

1. User has B.Tech background.
2. User already has Power BI, Excel, Power Query, DAX, SQL/PostgreSQL, dashboarding/reporting, and analytics foundation.
3. User understands Python and has built scraping/API projects with AI help, but Python was treated as adjacent rather than fully mastered.
4. User wants early interview-call conversion, not a long domain-switch path.
5. User prefers low domain-lock roles.
6. User wants future-adaptive skill moats, but future safety was kept separate from data scoring because it cannot be proven directly from the scraped data.
7. Strict PG or specific credential requirements were treated as negative for the user's current profile.
8. Generic B.Tech eligibility was not treated as an education lock, because the user already has B.Tech.
9. Specific branch/degree locks such as CS/IT/CSE/ECE/Data Science/AI were treated as locks unless softened by equivalent/related-field wording.
10. Finance/FP&A was allowed only when the job was analytics/reporting-oriented, not heavy accounting-only.
11. Heavy accounting jobs remained domain/education-screening risks even when "Any Graduate" was mentioned.

Important protocol decisions
============================

The workflow followed a stage-gated protocol:

Stage 1  - Raw data audit
Stage 2  - Target-job classifier audit
Stage 3  - Moat evidence dictionary
Stage 4R - Complete moat matching audit
Stage 5  - Competition and company breadth audit
Stage 6R - Complete raw-level domain, education, and experience lock audit
Stage 7  - Required-along skills and bundle/multi-skill lock audit
Stage 8  - Final evidence synthesis and scoring design
Final    - Final data-derived ranked decision output

Important guardrails:

1. No ranking before the final stage.
2. No recommendations before all audit layers were complete.
3. Source keyword was treated as weak evidence only.
4. Raw evidence and filtered evidence were preserved separately.
5. Old/superseded stages were not used in the final output.
6. Stage 6R superseded the earlier Stage 6 because the first Stage 6 hit runtime and had to be redone at complete raw level.
7. Runtime failure rule was added to Protocol V3:
   If runtime is hit, retry through multiple structured bridged substeps instead of silently narrowing the evidence base.
8. Future safety was not included in the final score. It remains a separate human/inspection layer.

Files used in the final decision
================================

The final ranked decision output used only these authoritative stage outputs:

1. Stage 4R:
   - Complete moat matching audit
   - Final clean target row/moat evidence

2. Stage 5:
   - Competition and company breadth audit
   - Applicant/opening metrics
   - Unique company and company concentration metrics

3. Stage 6R:
   - Complete raw-level domain/education/experience lock audit
   - Per-moat lock aggregation

4. Stage 7:
   - Required-along skills audit
   - Bundle / multi-skill lock audit

5. Stage 8:
   - Unified evidence table
   - Scoring formula
   - Cap/gate rules
   - Draft simulation and validation

Old V5 files, old Stage 4, and old Stage 6 were not used in the final ranking.

Stage 1: Raw data audit
=======================

Purpose:
To understand whether the raw job dataset was usable and what fields were available.

Core checks:
1. Total raw rows.
2. Column inventory.
3. Full JD availability.
4. Applicant/opening field availability.
5. Duplicate candidates.
6. Conflicts between card-level and JD-level classification.
7. Education phrase availability.
8. Distribution of source keywords, matched keywords, labels, industry, department, and roles.

Key idea:
Before analyzing moats, the raw data had to be audited. This prevented blindly trusting fields that might be missing, duplicated, or inconsistent.

Stage 2: Target-job classifier audit
====================================

Purpose:
To separate target roles from non-target roles.

Target roles included:
- Data Analyst
- Business Analyst
- BI Analyst
- MIS Analyst
- Power BI Developer
- SQL Analyst
- Reporting Analyst
- Analyst-adjacent automation roles
- FP&A / finance roles only if analytics/reporting-oriented
- Product/marketing/operations analytics roles if data/metrics were central

Excluded or downgraded:
- Pure software roles
- Pure sales/BPO/voice roles
- Heavy accounting roles
- Pure finance roles without analytics/reporting
- Senior data science/ML engineering unless junior/applied analytics
- MIS Executive without reporting/SQL/Power BI/Excel automation evidence

Important boundary rules:
1. Product Analyst was included only when analytics/metrics/data were central.
2. Quality Analyst was included only when reporting/process metrics/data analysis were present.
3. Data Scientist was excluded by default unless junior/applied analytics and low-experience.
4. MIS Executive was included only with SQL/Power BI/Excel automation/reporting evidence.
5. Finance + Any Graduate + heavy accounting was still treated as locked.

Output:
Rows were classified as:
- TARGET
- MANUAL_REVIEW
- NON_TARGET

This stage made sure later moat analysis focused on jobs relevant to the user's profile.

Stage 3: Moat evidence dictionary
=================================

Purpose:
To define the actual skills/tools/processes/moats to audit.

Important rule:
Generic capabilities were not allowed as final moats.

Excluded generic moats:
- Data Cleaning
- Data Validation
- Data Processing
- Generic Reporting
- Generic BI
- Generic Dashboarding
- Generic Analytics
- Generic Data Visualization

Candidate moats included tools/processes such as:
- Python Analytics Automation
- Python + API / Web Scraping
- GenAI / LLM Analytics Automation
- Tableau
- VBA / Excel Macros
- Power Automate / Power Platform
- SQL Server / T-SQL
- SSIS
- Oracle SQL / PL-SQL
- Snowflake
- Databricks / PySpark
- Azure Data Factory
- AWS Analytics Stack
- dbt
- Salesforce / CRM Analytics
- ServiceNow Reporting
- Jira / Agile Product Analytics
- GA4 / Google Analytics
- SPSS
- SAS
- Stata
- Forecasting / Time-Series Analytics
- SAP Analytics / SAP BI

Purpose of dictionary:
The dictionary defined aliases, inclusion/exclusion patterns, required-along seeds, ambiguity rules, and review-only candidates.

Stage 4R: Complete moat matching audit
======================================

Purpose:
To identify which raw jobs actually showed evidence of each moat.

Why Stage 4R was needed:
An earlier Stage 4 hit runtime and used a safer scan cap. The user requested a complete redo. Stage 4R superseded old Stage 4.

Evidence fields scanned:
1. Source keyword
2. Matched keyword
3. Structured skills
4. Title / role / department
5. Complete full JD text

Important precision rules:
1. Source keyword was weak evidence only.
2. Structured skills, title/role, and full JD were stronger evidence.
3. Raw evidence was preserved before filtering.
4. Noise/exclusion audit was applied separately.
5. New candidate keywords were captured as review-only and did not alter active counts.

Final Stage 4R primary flag:
Target_Strong_Clean_Match_Final = True

This became the core filter for later stages.

Stage 5: Competition and company breadth audit
==============================================

Purpose:
To measure how competitive each moat's clean target jobs were and whether demand came from many companies or only a few repeated postings.

Metrics calculated:
1. Target clean job count
2. Unique companies
3. Applicants/opening median
4. Applicants/opening Q25/Q75/Q90/P95
5. Total applicants / total openings ratio
6. Company breadth ratio
7. Top company share
8. Top 5 company share
9. Competition label
10. Company breadth label
11. Evidence confidence

Why this mattered:
A moat with many jobs but extreme applicant pressure may not improve interview calls.
A moat with jobs from only one company may be inflated demand.
A moat with broad company demand is more robust.

Competition labels:
- Low applicant pressure
- Moderate applicant pressure
- High applicant pressure
- Unknown applicant pressure

Company breadth labels:
- Broad company demand
- Moderate company breadth
- Sparse company evidence
- No clean target evidence

Stage 6R: Complete raw-level domain, education, and experience lock audit
=========================================================================

Purpose:
To measure whether moats were blocked by domain, degree, education, credential, or experience requirements.

Why Stage 6R was needed:
Earlier Stage 6 hit runtime while scanning all raw rows. The user requested a complete raw-level redo. Stage 6R superseded earlier Stage 6.

Stage 6R audited all 11,153 raw rows.

Domain logic:
Functional domain and employer industry were separated.

Functional domain examples:
- General Analytics / BI
- IT / Product / Software
- Sales / Marketing / CRM
- Finance / FP&A / Audit / BFSI
- Operations / Supply Chain / Procurement
- Research / Statistics / Survey
- Healthcare / Pharma / Life Sciences
- ERP / Accounting Systems

Employer industry context examples:
- IT Services / Consulting employer
- BFSI / Financial Services employer
- Software Product / Internet employer
- Healthcare / Pharma employer
- Retail / Ecommerce employer

Important:
Employer industry was not treated as functional domain.

Education lock logic:
Education was componentized into:
1. No-lock phrase
2. Direct credential lock
3. Specific degree / branch lock
4. Strict PG lock
5. Domain-screening risk
6. Unsoftened degree phrase risk
7. Softener phrases

Education rules:
1. "Any Graduate" alone = no education lock.
2. "Any Graduate" plus heavy accounting/domain-screening does not erase lock.
3. CA/CFA/CMA/CPA/MBBS/B.Pharm/M.Pharm and similar credentials created high credential lock.
4. MBA/PGDM/Master's requirements created PG lock.
5. Branch-specific B.Tech/CS/IT/CSE/ECE/Data Science/AI created degree/branch lock unless softened.
6. Soft phrases like "or equivalent", "preferred", "related field", and "relevant experience" reduced strictness.

Experience logic:
Experience was parsed from structured experience text:
- 0-1 years = entry-friendly
- 1-2 years = junior-friendly
- 2-3 years = manageable
- 3-5 years = medium lock
- 5+ years = high lock

Stage 6R output:
Per-moat domain, education, and experience lock scores and labels.

Stage 7: Required-along skills and bundle / multi-skill lock audit
==================================================================

Purpose:
To find whether a moat works standalone or requires many extra skills.

Core question:
Can the user get ROI from this moat alone, or does the market usually require a larger bundle?

Important rule:
The primary moat itself was not counted as a required-along skill.

Examples:
- Tableau was not counted as required-along for Tableau.
- SSIS and SQL Server were not counted as required-along for SQL Server ETL + SSIS.
- PySpark / Databricks were not counted as required-along for Databricks + PySpark.

Required-along evidence scanned from:
1. Structured skills
2. Matched keywords
3. Title / role / department
4. Full JD text
5. Source keyword, marked weak

Profile relation map:
1. Existing profile:
   - SQL
   - Power BI
   - DAX
   - Power Query
   - Advanced Excel
   - Dashboarding/reporting
   - Data modeling
   - Data cleaning/preparation

2. Adjacent profile:
   - Python
   - Pandas / NumPy
   - API integration
   - Web scraping
   - AI prompting / LLM workflow

3. New tool/platform:
   - Tableau
   - Looker
   - Qlik
   - SQL Server
   - Snowflake
   - Salesforce
   - GA4
   - SPSS, SAS, Stata, etc.

4. Engineering/cloud stack:
   - Databricks
   - PySpark
   - Azure Data Factory
   - AWS stack
   - dbt
   - Airflow
   - Informatica

5. Domain/process lock:
   - SAP / ERP
   - Accounting operations
   - Jira / Agile
   - CRM process tools
   - Finance / FP&A concepts

Multi-skill lock score used:
1. Weighted new skill load
2. Bundle dependency risk
3. Engineering/cloud stack dependency
4. Profile distance
5. Evidence sparsity uncertainty

Standalone evidence levels:
- High standalone evidence
- Medium standalone evidence
- Low-medium standalone evidence
- Low standalone evidence / bundle-dependent
- No clean target evidence

Stage 8: Final evidence synthesis and scoring design
====================================================

Purpose:
To design and validate the final scoring formula before ranking.

Inputs:
- Stage 4R matching evidence
- Stage 5 competition/company evidence
- Stage 6R lock evidence
- Stage 7 bundle/multi-skill evidence
- Protocol V3

Stage 8 created:
1. Unified evidence table
2. Scoring formula weights
3. Component transformations
4. Cap/gate rules
5. Draft simulation
6. Validation checks

Scoring formula components
==========================

The final score used these weights:

1. Target demand evidence - 20%
   Measures how many clean target jobs exist for the moat.

2. Company breadth - 15%
   Measures unique companies and concentration risk.

3. Competition advantage - 15%
   Rewards lower applicant pressure.

4. Domain lock freedom - 7%
   Rewards lower functional/domain lock.

5. Education lock freedom - 6%
   Rewards fewer credential/degree restrictions.

6. Experience lock freedom - 6%
   Rewards entry/junior-friendly experience requirements.

7. Bundle / multi-skill lock freedom - 11%
   Rewards moats that do not require many extra new tools.

8. Standalone / profile-fit evidence - 15%
   Rewards moats that fit the user's existing or adjacent skill profile.

9. Evidence confidence - 5%
   Rewards high-confidence evidence and penalizes sparse/uncertain evidence.

Cap and gate rules
==================

Caps were used so a moat could not rank too high when major evidence problems existed.

Important caps:

1. No clean target evidence:
   Score capped at 0.

2. Fewer than 10 clean target jobs:
   Score capped at 50.

3. 10-24 clean target jobs:
   Score capped at 75.

4. Very high bundle lock:
   Score capped at 65.

5. High bundle lock:
   Score capped at 75.

6. High education lock:
   Score capped at 70.

7. Low evidence confidence:
   Score capped at 70.

Why caps mattered:
Without caps, a moat could get an artificially high score because of one strong component, even if it had sparse evidence or high lock.

Final ranking method
====================

Final rank used:

1. Final capped data-derived score descending
2. Target clean jobs descending
3. Unique companies descending
4. Lower multi-skill lock score
5. Lower median applicant pressure
6. Moat name ascending

Future safety was not included in the final score.

Final output interpretation
===========================

Final output is a data-derived decision table.

It is not:
- a guaranteed job outcome
- a future-safety proof
- a learning plan by itself
- a generic market popularity ranking

It is:
- a structured estimate of interview-call ROI based on the user's current profile and the scraped job evidence.

Final Top 10 data-derived result
================================

1. Jira / Agile Product Analytics
   Final score: 84.81
   Tier: Tier A - strongest data-backed target

2. Power Automate / Power Platform
   Final score: 77.03
   Tier: Tier B - strong target with manageable caveats

3. SAP Analytics / SAP BI
   Final score: 76.26
   Tier: Tier B - strong target with manageable caveats

4. Forecasting / Time-Series Analytics
   Final score: 75.02
   Tier: Tier B - strong target with manageable caveats

5. Salesforce Reporting / CRM Analytics
   Final score: 72.41
   Tier: Tier B - strong target with manageable caveats

6. VBA / Excel Macros
   Final score: 71.79
   Tier: Tier B - strong target with manageable caveats

7. Tableau
   Final score: 71.48
   Tier: Tier B - strong target with manageable caveats

8. Oracle SQL / PL-SQL
   Final score: 68.69
   Tier: Tier C - conditional target / verify caveats

9. Python Analytics Automation
   Final score: 64.67
   Tier: Tier C - conditional target / verify caveats

10. Google Analytics / GA4
    Final score: 62.90
    Tier: Tier C - conditional target / verify caveats

Important caution about final result
====================================

The top-ranked result does not automatically mean "learn only this one skill."

It means:
Based on the dataset and scoring formula, it had the strongest combination of:
- clean target evidence
- company breadth
- lower competition pressure
- manageable lock risk
- profile fit
- score confidence

Before making a learning decision, the user should inspect:
1. Top required-along co-skills
2. Bundle/multi-skill lock
3. Audit flags
4. Job titles and actual JD samples
5. Whether the moat fits the user's interest and practical portfolio-building ability
6. Future-safety layer separately

Detailed short summary of the process
=====================================

The process started by auditing the raw job dataset instead of trusting it directly. Then a target-job classifier separated relevant analytics/reporting/business-data roles from non-target jobs. After that, a moat dictionary defined real tools and add-on skills while excluding generic capabilities like "data cleaning" or "dashboarding" as final moats.

Moat matching was redone as Stage 4R to ensure complete full-JD scanning with no truncation. Only clean target matches were carried forward. Stage 5 measured competition pressure and company breadth so demand would not be confused with conversion opportunity. Stage 6R performed a complete raw-level domain, education, and experience lock audit across all raw rows, then aggregated lock risk per moat. Stage 7 measured required-along co-skills and bundle lock, making sure the moat itself was not counted as its own required-along skill. Stage 8 built and validated the final scoring formula before any ranking was created.

The final decision output used a capped score. The score rewarded clean target demand, broad company demand, lower competition, lower locks, lower bundle dependency, profile fit, and evidence confidence. Caps prevented sparse, high-lock, or low-confidence moats from ranking too high.

Key decision-making methods
===========================

1. Stage-gated analysis
   No ranking was created until all audit layers were complete.

2. Evidence separation
   Source keyword, structured skills, title/role, matched keywords, and full JD evidence were kept separate.

3. Clean target filter
   Only Stage 4R final clean target evidence became the core base for moat-level scoring.

4. Competition adjustment
   Applicant/opening pressure was used to avoid selecting skills with high demand but poor conversion odds.

5. Company breadth adjustment
   Unique companies and concentration prevented repeated postings from inflating demand.

6. Lock scoring
   Domain, education, and experience locks were audited separately.

7. Bundle lock scoring
   The workflow penalized moats that require too many new skills or cloud/engineering stacks.

8. Profile adjustment
   Existing skills reduced lock; adjacent skills had partial lock; new tools/platforms had higher lock.

9. Cap/gate rules
   Sparse evidence, no clean evidence, high bundle lock, high education lock, and low confidence capped the score.

10. Future safety separation
    Future safety was intentionally excluded from the numeric score because the scraped dataset cannot prove it.

Final conclusion
================

The final file is the most complete data-derived decision output produced in this workflow.

It should be used as:
- a priority map
- an audit-backed decision support tool
- a way to choose which moats deserve deeper manual inspection

It should not be used blindly without reading audit flags and checking the actual JD examples for the top moats.
