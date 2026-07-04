"""Noise scoring rules for Naukri analytics-market scraping.

Design principles:
- Focus on detecting noise, not positive title scoring.
- Do not mark analytics-adjacent terms such as API, SQL, Python, cloud, automation,
  data engineer, ETL, testing, or dashboard as negative by themselves.
- Keep domain/education lock separate from pure noise where possible.
"""

import re
from html import unescape
from typing import Dict, List, Tuple


def normalize_text(value: object) -> str:
    if value is None:
        return ""
    text = unescape(str(value)).lower()
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"[^a-z0-9+#./& -]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def phrase_hits(text: str, phrases: List[str]) -> List[str]:
    hits = []
    padded = f" {text} "
    for phrase in phrases:
        p = phrase.lower().strip()
        # Use loose word-ish boundaries while allowing symbols in .net, c++, node.js.
        pattern = r"(?<![a-z0-9])" + re.escape(p) + r"(?![a-z0-9])"
        if re.search(pattern, padded):
            hits.append(phrase)
    return hits


NOISE_RULES: Dict[str, Dict[str, object]] = {
    "software_development": {
        "title_weight": 45,
        "skill_weight": 25,
        "jd_weight": 15,
        "title": [
            "software engineer", "software developer", "backend developer", "back end developer",
            "frontend developer", "front end developer", "full stack developer", "fullstack developer",
            "java developer", "python developer", "node js developer", "node.js developer",
            "react developer", "angular developer", "php developer", "web developer",
            "mobile app developer", "android developer", "ios developer", "dot net developer",
            ".net developer", "mern stack developer", "mean stack developer", "application developer",
            "developer intern", "software development engineer", "sde", "programmer analyst"
        ],
        "skills": [
            "spring boot", "django", "flask", "fastapi", "node.js", "node js", "express.js",
            "react.js", "reactjs", "angular", "vue.js", "html", "css", "javascript",
            "typescript", "microservices", "kubernetes", "docker", "ci/cd", "oop",
            "object oriented programming", "sdlc", "unit testing", "git", "github", "bitbucket",
            "restful services", "java", "j2ee", "hibernate", "servlets", "jsp", "c#", ".net core"
        ],
        "jd": [
            "develop web applications", "software development lifecycle", "write clean code",
            "object oriented design", "microservice architecture", "backend services", "frontend components",
            "unit test cases", "code review", "deploy applications"
        ],
    },
    "qa_testing": {
        "title_weight": 40,
        "skill_weight": 25,
        "jd_weight": 15,
        "title": [
            "qa engineer", "test engineer", "automation tester", "manual tester", "software tester",
            "selenium tester", "test analyst", "quality assurance engineer", "sdet", "qa analyst"
        ],
        "skills": [
            "selenium", "cypress", "playwright testing", "testng", "junit", "cucumber",
            "postman testing", "defect tracking", "bug tracking", "jira testing", "test cases",
            "test scripts", "regression testing", "functional testing", "performance testing",
            "load testing", "api testing", "mobile testing", "automation testing", "manual testing"
        ],
        "jd": [
            "prepare test cases", "execute test cases", "log defects", "defect lifecycle",
            "test plan", "test strategy", "regression suite", "functional test cases"
        ],
    },
    "it_support_admin": {
        "title_weight": 45,
        "skill_weight": 25,
        "jd_weight": 15,
        "title": [
            "technical support", "desktop support", "it support", "helpdesk", "help desk",
            "service desk", "system administrator", "network administrator", "network engineer",
            "linux administrator", "windows administrator", "cloud support engineer",
            "application support engineer", "production support", "l1 support", "l2 support",
            "l3 support", "support engineer", "support analyst", "noc engineer"
        ],
        "skills": [
            "ticketing", "incident management", "troubleshooting", "hardware", "networking",
            "dns", "dhcp", "active directory", "server maintenance", "itil", "service now",
            "servicenow ticket", "vpn", "firewall", "router", "switches", "lan", "wan",
            "desktop troubleshooting"
        ],
        "jd": [
            "resolve tickets", "handle tickets", "troubleshoot user issues", "desktop issues",
            "hardware issues", "network issues", "incident tickets", "service desk tickets"
        ],
    },
    "sales_bd": {
        "title_weight": 50,
        "skill_weight": 25,
        "jd_weight": 15,
        "title": [
            "sales executive", "business development executive", "bde", "sales manager",
            "inside sales", "field sales", "sales officer", "relationship manager", "account manager",
            "client acquisition", "lead generation executive", "tele sales", "telesales", "telecaller",
            "pre sales executive", "real estate sales", "insurance sales"
        ],
        "skills": [
            "cold calling", "field visit", "sales target", "lead generation", "client acquisition",
            "negotiation", "revenue target", "dealer management", "channel sales", "b2b sales",
            "b2c sales", "customer acquisition"
        ],
        "jd": [
            "achieve sales targets", "generate leads", "cold calls", "field visits",
            "new client acquisition", "meet revenue targets", "sales closure"
        ],
    },
    "customer_support_bpo": {
        "title_weight": 50,
        "skill_weight": 25,
        "jd_weight": 15,
        "title": [
            "customer support", "customer care", "customer service", "voice process",
            "non voice process", "chat support", "email support", "process associate",
            "process executive", "international voice", "domestic voice", "call center",
            "bpo executive", "csr", "client support executive", "customer success executive"
        ],
        "skills": [
            "inbound calls", "outbound calls", "voice process", "chat process", "email process",
            "customer queries", "rotational shifts", "night shift", "call handling", "crm calling",
            "escalation handling"
        ],
        "jd": [
            "handle customer calls", "resolve customer queries", "voice support", "chat support",
            "email support", "rotational shift", "night shifts", "call handling"
        ],
    },
    "hr_recruitment": {
        "title_weight": 45,
        "skill_weight": 25,
        "jd_weight": 15,
        "title": [
            "hr recruiter", "it recruiter", "technical recruiter", "talent acquisition",
            "recruitment executive", "sourcing specialist", "hr executive", "human resources executive",
            "payroll executive", "hr generalist"
        ],
        "skills": [
            "screening resumes", "sourcing candidates", "job portals", "candidate calling",
            "interview scheduling", "joining formalities", "payroll processing", "attendance management",
            "employee engagement", "statutory compliance"
        ],
        "jd": [
            "source candidates", "screen resumes", "schedule interviews", "coordinate interviews",
            "candidate follow up", "joining formalities", "payroll activities"
        ],
    },
    "teaching_training": {
        "title_weight": 50,
        "skill_weight": 25,
        "jd_weight": 15,
        "title": [
            "trainer", "faculty", "teacher", "instructor", "mentor", "tutor",
            "academic counselor", "course counselor", "edtech counselor", "placement coordinator"
        ],
        "skills": [
            "teach students", "conduct classes", "training sessions", "curriculum", "lesson plan",
            "student counseling", "course selling", "admission counseling", "demo classes", "placement assistance"
        ],
        "jd": [
            "conduct training", "teach", "students", "classroom", "demo class", "course counselling",
            "admission target", "placement assistance"
        ],
    },
    "digital_marketing_execution": {
        "title_weight": 35,
        "skill_weight": 20,
        "jd_weight": 10,
        "title": [
            "seo executive", "social media executive", "digital marketing executive", "content marketer",
            "performance marketing executive", "ppc executive", "google ads specialist", "meta ads specialist",
            "email marketing executive"
        ],
        "skills": [
            "seo", "sem", "google ads", "facebook ads", "meta ads", "instagram marketing",
            "content writing", "copywriting", "keyword ranking", "backlinks", "on page seo",
            "off page seo", "campaign execution", "ad creatives"
        ],
        "jd": [
            "manage social media", "seo ranking", "run ads", "ad creatives", "content calendar",
            "write content", "backlink", "on page optimization", "off page optimization"
        ],
    },
    "accounting_operations": {
        "title_weight": 40,
        "skill_weight": 25,
        "jd_weight": 15,
        "title": [
            "accountant", "accounts executive", "accounts payable", "accounts receivable",
            "billing executive", "tax analyst", "gst executive", "audit assistant", "ca article",
            "finance executive", "tally operator", "bookkeeper"
        ],
        "skills": [
            "tally", "gst filing", "tds", "invoice processing", "bank reconciliation",
            "ledger", "journal entries", "accounts payable", "accounts receivable", "balance sheet",
            "taxation", "statutory audit", "internal audit"
        ],
        "jd": [
            "gst return", "tds return", "invoice booking", "ledger posting", "journal entry",
            "bank reconciliation", "accounts payable", "accounts receivable"
        ],
    },
    "engineering_manufacturing": {
        "title_weight": 40,
        "skill_weight": 25,
        "jd_weight": 15,
        "title": [
            "mechanical engineer", "electrical engineer", "civil engineer", "production engineer",
            "maintenance engineer", "quality engineer", "site engineer", "plant engineer",
            "manufacturing engineer", "industrial engineer"
        ],
        "skills": [
            "autocad", "solidworks", "catia", "plc", "scada", "cnc", "maintenance",
            "production planning", "quality inspection", "site supervision", "boq", "hvac",
            "electrical maintenance", "mechanical maintenance"
        ],
        "jd": [
            "site supervision", "plant maintenance", "machine maintenance", "production line",
            "quality inspection", "mechanical drawings", "electrical panels"
        ],
    },
    "design_content_admin": {
        "title_weight": 40,
        "skill_weight": 20,
        "jd_weight": 10,
        "title": [
            "graphic designer", "ui ux designer", "content writer", "copywriter", "data entry operator",
            "office assistant", "admin executive", "back office executive", "documentation executive",
            "computer operator"
        ],
        "skills": [
            "photoshop", "illustrator", "figma", "canva", "content writing", "typing speed",
            "data entry", "back office", "filing", "documentation", "office administration", "clerical"
        ],
        "jd": [
            "typing speed", "data entry work", "filing documents", "office administration",
            "clerical work", "content writing", "design creatives"
        ],
    },
    "security_soc": {
        "title_weight": 40,
        "skill_weight": 25,
        "jd_weight": 15,
        "title": [
            "security analyst", "soc analyst", "cyber security analyst", "information security analyst",
            "vapt analyst", "penetration tester", "security engineer"
        ],
        "skills": [
            "siem", "splunk security", "qradar", "vulnerability assessment", "penetration testing",
            "incident response", "threat hunting", "soc monitoring", "iso 27001", "network security"
        ],
        "jd": [
            "security incident", "soc monitoring", "threat hunting", "vulnerability assessment",
            "penetration testing", "security alerts"
        ],
    },
}

DOMAIN_LOCK_RULES: Dict[str, List[str]] = {
    "clinical_pharma": [
        "clinical data management", "clinical research", "pharmacovigilance", "medical coding",
        "pharmacy", "pharma", "drug safety", "regulatory affairs", "clinical trials", "cdm",
        "gcp", "ich", "meddra", "argus safety", "oracle clinical"
    ],
    "legal_compliance": [
        "legal analyst", "compliance executive", "company secretary", "cs trainee",
        "contract analyst", "contract drafting", "litigation", "kyc", "aml", "regulatory compliance",
        "company law", "roc filing", "sanctions screening"
    ],
    "finance_accounting_domain": [
        "ca mandatory", "chartered accountant", "icwa", "cma", "statutory audit", "tax audit",
        "ifrs", "ind as", "gst", "tds", "tally"
    ],
}

EDUCATION_LOCK_RULES: Dict[str, List[str]] = {
    "pharma_medical_degree": ["m.pharm", "b.pharm", "pharm.d", "mbbs", "bds", "nursing"],
    "life_science_mandatory": [
        "life sciences mandatory", "biotechnology mandatory", "microbiology mandatory",
        "zoology mandatory", "botany mandatory"
    ],
    "strict_cs_it_degree": [
        "b.tech cs", "b.tech cse", "b.e cs", "b.e cse", "computer science mandatory",
        "it degree mandatory", "degree in computer science required"
    ],
    "strict_pg": [
        "masters degree mandatory", "post graduate mandatory", "mba mandatory", "m.tech mandatory",
        "mca mandatory", "msc statistics mandatory", "phd mandatory"
    ],
}

# Useful exception/context terms that reduce false positives for noisy broad keywords.
ANALYTICS_CONTEXT_TERMS = [
    "analytics", "data analysis", "reporting", "dashboard", "power bi", "tableau", "sql",
    "excel", "mis", "business intelligence", "data extraction", "data cleaning", "data validation",
    "data quality", "data processing", "data visualization", "kpi", "metrics", "insights",
    "etl", "data warehouse", "market research", "survey data", "automation", "reconciliation"
]


def level_from_score(score: int) -> str:
    if score >= 80:
        return "reject_candidate"
    if score >= 60:
        return "high"
    if score >= 40:
        return "medium"
    if score >= 20:
        return "mild"
    return "low"


def _score_group(group_name: str, group: Dict[str, object], title: str, skills: str, jd: str) -> Tuple[int, Dict[str, List[str]]]:
    title_hits = phrase_hits(title, group.get("title", []))
    skill_hits = phrase_hits(skills, group.get("skills", []))
    jd_hits = phrase_hits(jd, group.get("jd", []))

    score = 0
    if title_hits:
        score += int(group.get("title_weight", 0))
    if skill_hits:
        score += int(group.get("skill_weight", 0))
    if jd_hits:
        score += int(group.get("jd_weight", 0))

    # Compound signal: same category appearing in multiple places is stronger.
    signal_locations = sum(bool(x) for x in [title_hits, skill_hits, jd_hits])
    if signal_locations >= 2:
        score += 10
    if len(title_hits) + len(skill_hits) + len(jd_hits) >= 4:
        score += 5

    return score, {"title": title_hits, "skills": skill_hits, "jd": jd_hits}


def score_noise(title: object, skills: object = "", jd: object = "") -> Dict[str, object]:
    title_n = normalize_text(title)
    skills_n = normalize_text(skills)
    jd_n = normalize_text(jd)
    combined = f"{title_n} {skills_n} {jd_n}"

    total = 0
    flags: List[str] = []
    title_flags: List[str] = []
    skill_flags: List[str] = []
    jd_flags: List[str] = []

    for group_name, group in NOISE_RULES.items():
        group_score, hits = _score_group(group_name, group, title_n, skills_n, jd_n)
        if group_score:
            total += group_score
            flags.append(group_name)
            title_flags.extend([f"{group_name}:{h}" for h in hits["title"]])
            skill_flags.extend([f"{group_name}:{h}" for h in hits["skills"]])
            jd_flags.extend([f"{group_name}:{h}" for h in hits["jd"]])

    # Broad-keyword false-positive reduction: if noisy terms appear but analytics context is strong,
    # slightly reduce noise unless the title itself is strongly noisy.
    analytics_hits = phrase_hits(combined, ANALYTICS_CONTEXT_TERMS)
    has_strong_noisy_title = bool(title_flags)
    if analytics_hits and total > 0 and not has_strong_noisy_title:
        total = max(0, total - min(15, 5 + len(analytics_hits)))

    total = min(100, total)
    return {
        "Noise_Score": total,
        "Noise_Level": level_from_score(total),
        "Noise_Flags": " | ".join(sorted(set(flags))),
        "Negative_Title_Flags": " | ".join(title_flags),
        "Negative_Skill_Flags": " | ".join(skill_flags),
        "Negative_JD_Flags": " | ".join(jd_flags),
    }


def score_domain_locks(title: object, skills: object = "", jd: object = "") -> Dict[str, object]:
    combined = normalize_text(f"{title} {skills} {jd}")
    domain_flags: List[str] = []
    education_flags: List[str] = []

    for group, phrases in DOMAIN_LOCK_RULES.items():
        hits = phrase_hits(combined, phrases)
        domain_flags.extend([f"{group}:{h}" for h in hits])

    for group, phrases in EDUCATION_LOCK_RULES.items():
        hits = phrase_hits(combined, phrases)
        education_flags.extend([f"{group}:{h}" for h in hits])

    domain_score = min(100, 25 * len(set(x.split(":", 1)[0] for x in domain_flags)) + min(25, len(domain_flags) * 5))
    education_score = min(100, 30 * len(set(x.split(":", 1)[0] for x in education_flags)) + min(20, len(education_flags) * 5))

    return {
        "Domain_Lock_Score": domain_score,
        "Domain_Lock_Flags": " | ".join(domain_flags),
        "Education_Lock_Score": education_score,
        "Education_Lock_Flags": " | ".join(education_flags),
    }
