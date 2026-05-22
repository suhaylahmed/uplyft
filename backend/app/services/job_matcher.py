"""
Job matching service using OpenAI AI and real job search APIs
Analyzes resume and finds real job listings from the web

Scoring methodology (v2 — honest & defensible):
- ATS Match: extracts keywords directly from job description text,
  weights technical keywords at 1.0 and soft/generic keywords at 0.3,
  applies confidence penalty when keyword pool is small.
- Skills Match: uses max(job_skills, resume_skills) as denominator
  to avoid inflated percentages from a small resume-side denominator.
- Interview Probability: calibrated weighted average with a realistic
  ceiling (×0.80), so only near-perfect matches approach 80%.

Keyword extraction (v3 — clean ATS keywords):
- Whitelist-first strategy: recognised skills/tools always pass.
- RAKE-lite bigram/trigram extraction for domain phrases.
- Aggressive blocklist to kill junk tokens: abbreviations (e.g., i.e.),
  generic verbs/adjectives, formatting artefacts, single characters.
- Tokens must either be in the known-good whitelist OR survive all
  quality filters (minimum length, not a blocked word, noun-like).
"""

import json
import re
import logging
from collections import Counter
from typing import Dict, List, Any, Set, Tuple

from app.services.openai_client import OpenAIClient
from app.services.prompt_builder import PromptBuilder

logger = logging.getLogger(__name__)

# ── Abbreviations / formatting junk ──────────────────────────────────────
# These MUST be stripped before any other processing.
_JUNK_ABBREVIATIONS: Set[str] = {
    "e.g", "e.g.", "eg", "i.e", "i.e.", "ie", "etc", "etc.", "vs", "vs.",
    "incl", "approx", "dept", "assoc", "jr", "sr", "mr", "ms", "mrs",
    "dr", "no", "tel", "fax", "ext", "ref", "re", "cc", "bcc",
}

# ── Blocked words ────────────────────────────────────────────────────────
# Comprehensive list of words that should NEVER appear as ATS keywords.
# Organised by category for maintainability.
_BLOCKED_WORDS: Set[str] = {
    # ── Pronouns, determiners, prepositions, conjunctions ──
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "up", "about", "into", "through", "during",
    "before", "after", "above", "below", "between", "out", "off", "over",
    "under", "again", "further", "then", "once", "here", "there", "when",
    "where", "why", "how", "all", "both", "each", "few", "more", "most",
    "other", "some", "such", "no", "nor", "not", "only", "own", "same",
    "so", "than", "too", "very", "can", "will", "just", "should", "now",
    "also", "if", "it", "its", "is", "are", "was", "were", "be", "been",
    "being", "have", "has", "had", "having", "do", "does", "did", "doing",
    "would", "could", "shall", "might", "must", "may", "need", "dare",
    "we", "you", "he", "she", "they", "me", "him", "her", "us", "them",
    "my", "your", "his", "our", "their", "this", "that", "these", "those",
    "what", "which", "who", "whom", "whose", "i", "am",
    # ── Generic verbs commonly found in JDs ──
    "work", "working", "works", "worked",
    "join", "joining", "joins", "joined",
    "help", "helping", "helps", "helped",
    "make", "making", "makes", "made",
    "ensure", "ensuring", "ensures", "ensured",
    "provide", "providing", "provides", "provided",
    "support", "supporting", "supports", "supported",
    "develop", "developing", "develops", "developed",
    "build", "building", "builds", "built",
    "create", "creating", "creates", "created",
    "manage", "managing", "manages", "managed",
    "lead", "leading", "leads", "led",
    "implement", "implementing", "implements", "implemented",
    "maintain", "maintaining", "maintains", "maintained",
    "understand", "understanding", "understands", "understood",
    "seek", "seeking", "seeks", "sought",
    "look", "looking", "looks", "looked",
    "write", "writing", "writes", "written",
    "review", "reviewing", "reviews", "reviewed",
    "collaborate", "collaborating", "collaborates", "collaborated",
    "participate", "participating", "participates", "participated",
    "drive", "driving", "drives", "driven",
    "deliver", "delivering", "delivers", "delivered",
    "contribute", "contributing", "contributes", "contributed",
    "identify", "identifying", "identifies", "identified",
    "improve", "improving", "improves", "improved",
    "define", "defining", "defines", "defined",
    "troubleshoot", "troubleshooting", "troubleshoots",
    "debug", "debugging", "debugs", "debugged",
    "resolve", "resolving", "resolves", "resolved",
    "monitor", "monitoring", "monitors", "monitored",
    "evaluate", "evaluating", "evaluates", "evaluated",
    "coordinate", "coordinating", "coordinates", "coordinated",
    "communicate", "communicating", "communicates", "communicated",
    "perform", "performing", "performs", "performed",
    "conduct", "conducting", "conducts", "conducted",
    "analyze", "analysing", "analyzes", "analyzed", "analysed",
    "optimize", "optimizing", "optimizes", "optimized", "optimised",
    "integrate", "integrating", "integrates", "integrated",
    "configure", "configuring", "configures", "configured",
    "utilize", "utilizing", "utilizes", "utilized",
    "adopt", "adopting", "adopts", "adopted",
    "apply", "applying", "applies", "applied",
    "follow", "following", "follows", "followed",
    "engage", "engaging", "engages", "engaged",
    "report", "reporting", "reports", "reported",
    "track", "tracking", "tracks", "tracked",
    "plan", "planning", "plans", "planned",
    "test", "tests", "tested",  # "testing" is kept — it's an ATS-relevant skill
    "run", "running", "runs",
    "use", "using", "uses", "used",
    "set", "setting", "sets",
    "get", "getting", "gets",
    "take", "taking", "takes", "taken",
    "give", "giving", "gives", "given",
    "find", "finding", "finds", "found",
    "show", "showing", "shows", "shown",
    "try", "trying", "tries", "tried",
    "come", "coming", "comes", "came",
    "become", "becoming", "becomes", "became",
    "keep", "keeping", "keeps", "kept",
    "let", "letting", "lets",
    "begin", "beginning", "begins", "began",
    "seem", "seeming", "seems", "seemed",
    "want", "wanting", "wants", "wanted",
    "demonstrate", "demonstrating", "demonstrates", "demonstrated",
    "stay", "staying", "stays", "stayed",
    # ── Generic adjectives / filler ──
    "strong", "excellent", "good", "great", "well", "new", "nice",
    "dynamic", "motivated", "ideal", "robust", "clean", "testable",
    "constructive", "innovative", "passionate", "talented", "skilled",
    "experienced", "qualified", "responsible", "proactive", "creative",
    "critical", "essential", "preferred", "desired", "highly",
    "deep", "broad", "solid", "proven", "effective", "efficient",
    "reliable", "scalable", "modern", "various", "relevant",
    "comprehensive", "advanced", "basic", "intermediate",
    "fast", "quick", "rapid", "complex",
    "minimum", "maximum", "current", "previous", "prior",
    "specific", "general", "global", "local", "internal", "external",
    "primary", "secondary", "additional", "optional", "flexible",
    "available", "possible", "suitable", "appropriate", "certain",
    "complete", "fully", "partially", "regularly", "daily",
    "related", "similar", "equal", "equivalent",
    # ── Job posting structural / HR words ──
    "job", "role", "position", "company", "team", "teams",
    "ability", "able", "experience", "experiences",
    "required", "requirements", "requirement",
    "qualification", "qualifications", "qualification",
    "including", "includes", "include", "included",
    "opportunity", "opportunities",
    "candidate", "candidates", "applicant", "applicants",
    "application", "applications",
    "environment", "environments",
    "platform", "platforms",
    "business", "businesses",
    "process", "processes",
    "system", "systems",
    "service", "services",
    "product", "products",
    "solution", "solutions",
    "level", "levels",
    "high", "low", "best", "key", "full", "time", "times",
    "plus", "like", "across", "within", "part", "parts",
    "based", "year", "years", "month", "months", "day", "days",
    "hour", "hours", "week", "weeks",
    "bachelor", "bachelors", "master", "masters", "degree", "degrees",
    "certification", "certifications", "certificate", "certificates",
    "equivalent", "discipline", "disciplines",
    "field", "fields", "area", "areas", "domain", "domains",
    "knowledge", "understanding", "familiarity", "proficiency",
    "expertise", "competency", "competencies",
    "skill", "skills",
    "software", "hardware",
    "engineer", "engineers", "engineering",
    "developer", "developers", "development",
    "architect", "architects", "architecture",
    "analyst", "analysts", "analysis",
    "manager", "managers", "management",
    "specialist", "specialists",
    "coordinator", "coordinators",
    "consultant", "consultants",
    "administrator", "administrators",
    "associate", "associates", "assistant", "assistants",
    "director", "directors", "executive", "executives",
    "officer", "officers", "head", "heads",
    "senior", "junior", "intern", "interns",
    "member", "members", "leader", "leaders",
    "stakeholder", "stakeholders",
    "client", "clients", "customer", "customers",
    "user", "users", "end", "ends",
    "project", "projects", "program", "programs",
    "task", "tasks", "feature", "features",
    "issue", "issues", "problem", "problems", "bug", "bugs",
    "feedback", "review", "reviews",
    "practice", "practices", "standard", "standards",
    "guideline", "guidelines", "policy", "policies",
    "goal", "goals", "objective", "objectives",
    "result", "results", "outcome", "outcomes",
    "impact", "impacts", "value", "values",
    "growth", "growing", "success", "successful",
    "innovation", "innovative",
    "quality", "performance", "productivity",
    "detail", "details", "attention",
    "computer", "computers", "science", "sciences",
    "information", "technology", "technologies",
    "technical", "non", "cross", "functional", "multi",
    "data", "date", "dates",
    "org", "org.", "organization", "organizations",
    "department", "departments",
    "industry", "industries",
    "market", "markets",
    "strategy", "strategies", "strategic",
    "operations", "operational",
    "financial", "finance",
    "marketing", "sales",
    "hiring", "hire", "hires", "hired",
    "salary", "compensation", "benefits", "benefit",
    "remote", "onsite", "hybrid", "office",
    "culture", "diversity", "inclusion", "inclusive",
    "respect", "integrity", "accountability",
    "learning", "training", "mentor", "mentoring", "coaching",
    "collaboration", "collaborative",
    "communication", "communications",
    "interpersonal", "analytical",
    "teamwork", "leadership",
    "problem", "solving",
    "decision", "making",
    "thinking",
    "pipeline", "pipelines",
    "version", "control",
    "code", "codes", "coding",
    "website", "websites", "web",
    "mobile", "desktop", "cloud",
    "production", "staging", "deployment",
    "documentation", "document", "documents",
    "meeting", "meetings",
    "presentation", "presentations",
    "research", "researcher", "researchers",
    "design", "designing", "designs", "designed",
    "architecture", "architectural",
    "pattern", "patterns",
    "methodology", "methodologies",
    "framework", "frameworks",
    "tool", "tools", "tooling",
    "structure", "structures", "structural",
    "concept", "concepts", "conceptual",
    "model", "models", "modeling", "modelling",
    "interface", "interfaces",
    "component", "components",
    "module", "modules",
    "library", "libraries",
    "package", "packages",
    "resource", "resources",
    "file", "files",
    "database", "databases",
    "server", "servers",
    "network", "networks", "networking",
    "security", "securing", "secure",
    "protocol", "protocols",
    "api", "apis",
    "endpoint", "endpoints",
    "request", "requests",
    "response", "responses",
    "query", "queries",
    "function", "functions", "functional",
    "class", "classes",
    "object", "objects",
    "method", "methods",
    "variable", "variables",
    "parameter", "parameters",
    "configuration", "configurations", "config", "configs",
    "setup", "install", "installation",
    "release", "releases", "releasing",
    "update", "updates", "updating", "updated",
    "upgrade", "upgrades", "upgrading",
    "migration", "migrations", "migrating",
    "lifecycle",
    "stack", "stacks",
    "solution", "solutions",
    "implementation", "implementations",
    "specification", "specifications", "spec", "specs",
    "requirement", "requirements",
    "ongoing", "existing", "upcoming",
    "end", "front", "back", "full",
    "real", "open", "source",
    "third", "party",
    "hands",
    "rest",  # Too generic without "api" — "rest api" is in the whitelist
    "able",
    "etc",
}

# ── Soft / generic keywords ─────────────────────────────────────────────
# These are ATS-relevant but get reduced weight (0.3).
_SOFT_KEYWORDS: Set[str] = {
    "problem solving", "critical thinking",
    "project management", "time management",
    "stakeholder management",
    "attention to detail", "quality assurance",
    "negotiation",
}

# ── Known short acronyms (< 3 chars) that ARE valid ATS terms ────────────
_KNOWN_SHORT_ACRONYMS: Set[str] = {
    "ai", "ml", "dl", "ci", "cd", "qa", "pm", "ui", "ux", "db",
    "os", "ip", "vm", "go", "r", "c", "c#", "c++",
}

# ── Technical / domain terms (whitelist) ─────────────────────────────────
# Known technical terms that should ALWAYS be recognised as ATS keywords.
_KNOWN_TECHNICAL_TERMS: Set[str] = {
    # Programming languages
    "python", "javascript", "java", "c++", "c#", "go", "rust", "ruby",
    "php", "swift", "kotlin", "typescript", "scala", "perl", "r",
    "matlab", "lua", "haskell", "elixir", "dart", "objective-c",
    # Frameworks & libraries
    "react", "angular", "vue", "vue.js", "next.js", "nuxt.js", "svelte",
    "node.js", "express", "express.js", "django", "flask", "fastapi",
    "spring", "spring boot", "rails", "ruby on rails", "laravel",
    ".net", "asp.net", "blazor", "flutter", "react native",
    "tensorflow", "pytorch", "keras", "scikit-learn", "pandas", "numpy",
    "opencv", "langchain", "hugging face",
    # Cloud & Infrastructure
    "aws", "azure", "gcp", "google cloud", "docker", "kubernetes",
    "terraform", "ansible", "puppet", "chef", "vagrant",
    "jenkins", "github actions", "circleci", "gitlab ci",
    "nginx", "apache", "caddy",
    # Databases
    "sql", "mysql", "postgresql", "mongodb", "redis", "elasticsearch",
    "cassandra", "dynamodb", "neo4j", "sqlite", "oracle", "mariadb",
    "couchdb", "firestore", "supabase", "snowflake", "bigquery",
    # Tools & Practices
    "git", "github", "gitlab", "bitbucket", "jira", "confluence",
    "trello", "asana", "notion", "slack", "figma", "sketch",
    "ci/cd", "devops", "sre", "agile", "scrum", "kanban",
    "rest api", "graphql", "grpc", "websocket",
    "microservices", "serverless", "event-driven",
    "linux", "bash", "shell scripting", "powershell",
    # Data & ML
    "machine learning", "deep learning", "nlp",
    "natural language processing", "computer vision",
    "data science", "data engineering", "data analytics",
    "etl", "data pipeline", "feature engineering",
    "a/b testing", "statistical analysis",
    # Design
    "photoshop", "illustrator", "indesign", "figma", "sketch",
    "adobe xd", "after effects", "premiere pro", "lightroom",
    "canva", "invision", "branding", "typography", "color theory",
    "wireframing", "prototyping", "ui design", "ux design",
    "visual design", "graphic design", "motion graphics",
    "animation", "logo design", "web design", "mobile design",
    # Security
    "oauth", "jwt", "ssl", "tls", "encryption", "penetration testing",
    "soc2", "gdpr", "hipaa", "iam",
    # Other
    "blockchain", "web3", "solidity", "smart contracts",
    "iot", "embedded systems", "rtos",
    "unity", "unreal engine", "opengl", "vulkan",
    # Testing
    "testing", "unit testing", "integration testing",
    "selenium", "cypress", "jest", "pytest", "mocha",
    # Methodologies / specific practices
    "infrastructure as code", "continuous integration",
    "continuous deployment", "continuous delivery",
    "test driven development", "tdd", "bdd",
    "pair programming", "code review",
    # Data formats / protocols
    "json", "xml", "yaml", "csv", "protobuf",
    "http", "https", "tcp", "udp", "ssh", "smtp",
    # Specific platforms / services
    "heroku", "vercel", "netlify", "digitalocean",
    "cloudflare", "datadog", "grafana", "prometheus",
    "kafka", "rabbitmq", "celery",
    "airflow", "spark", "hadoop", "databricks",
    "tableau", "power bi", "looker",
    "salesforce", "hubspot", "zendesk",
    "stripe", "twilio", "sendgrid",
    "auth0", "okta", "firebase",
    # Specific certifications often listed as ATS keywords
    "aws certified", "azure certified", "pmp", "csm",
    "cissp", "ceh", "comptia",
    # Containerisation / orchestration
    "helm", "istio", "envoy",
    # Monitoring / observability
    "elk stack", "splunk", "new relic",
    # Version control
    "svn", "mercurial",
    # Build tools
    "webpack", "vite", "rollup", "babel", "esbuild",
    "maven", "gradle", "npm", "yarn", "pnpm",
    "cmake", "make", "cargo",
    # Mobile
    "ios", "android", "xcode", "swiftui", "jetpack compose",
    # NoSQL / NewSQL specifically
    "nosql", "cockroachdb", "tidb", "vitess",
    # Frontend specific
    "html", "css", "sass", "less", "tailwindcss", "bootstrap",
    "redux", "vuex", "pinia", "zustand", "mobx",
    "storybook", "chromatic",
    # API / Architecture
    "openapi", "swagger", "postman",
    "soap", "wsdl",
    "event sourcing", "cqrs",
    # Prompt engineering / LLM
    "prompt engineering", "rag", "fine tuning",
    "openai", "gpt", "llm", "langchain",
    # Misc technical
    "regex", "cron", "systemd", "containers",
    "virtualization", "hypervisor",
    "dns", "cdn", "load balancer",
    "oauth2", "saml", "ldap", "sso",
}


class JobMatcher:
    """Service for matching candidates to real jobs using OpenAI AI and job APIs"""

    # Default cities mapping for countries
    DEFAULT_CITIES = {
        "US": "New York, NY, United States",
        "Canada": "Toronto, ON, Canada",
        "UK": "London, UK",
        "Australia": "Sydney, NSW, Australia",
        "Germany": "Berlin, Germany",
        "France": "Paris, France",
        "Netherlands": "Amsterdam, Netherlands",
        "Switzerland": "Zurich, Switzerland",
        "Sweden": "Stockholm, Sweden",
        "Spain": "Madrid, Spain",
        "Italy": "Milan, Italy",
        "Poland": "Warsaw, Poland",
        "India": "Bengaluru, Karnataka, India",
        "Singapore": "Singapore",
        "Japan": "Tokyo, Japan",
        "UAE": "Dubai, UAE",
        "Mexico": "Mexico City, Mexico",
        "Brazil": "São Paulo, Brazil",
        "Argentina": "Buenos Aires, Argentina",
        "New Zealand": "Auckland, New Zealand",
        "Ireland": "Dublin, Ireland",
        "Belgium": "Brussels, Belgium",
        "Austria": "Vienna, Austria",
        "Denmark": "Copenhagen, Denmark",
        "Norway": "Oslo, Norway",
        "Portugal": "Lisbon, Portugal",
        "Greece": "Athens, Greece",
        "Hungary": "Budapest, Hungary",
        "Czech Republic": "Prague, Czech Republic",
        "Romania": "Bucharest, Romania",
    }

    # Minimum number of meaningful ATS keywords for a confident score.
    # Below this threshold a confidence penalty is applied.
    MIN_ATS_KEYWORDS = 8

    # Weight assigned to soft/generic keywords vs technical ones.
    SOFT_KEYWORD_WEIGHT = 0.3
    TECHNICAL_KEYWORD_WEIGHT = 1.0

    # ── Canonical title mapping ──────────────────────────────────────────
    # Standard, widely-used job titles that appear frequently on job boards.
    # Used as a validation set for the LLM-proposed canonical title.
    CANONICAL_TITLES: Set[str] = {
        # Engineering
        "software engineer", "backend engineer", "frontend engineer",
        "full stack developer", "full stack engineer",
        "web developer", "mobile developer", "ios developer",
        "android developer", "embedded engineer", "systems engineer",
        "platform engineer", "site reliability engineer", "sre",
        "devops engineer", "cloud engineer", "infrastructure engineer",
        "security engineer", "qa engineer", "test engineer",
        "solutions architect", "systems administrator",
        "database administrator", "network engineer",
        # Data / ML / AI
        "data scientist", "data analyst", "data engineer",
        "business intelligence analyst", "analytics engineer",
        "machine learning engineer", "ml engineer", "ai engineer",
        "nlp engineer", "computer vision engineer",
        "research scientist", "applied scientist",
        # Design
        "product designer", "ux designer", "ui designer",
        "ux researcher", "graphic designer", "visual designer",
        "motion designer", "brand designer", "interaction designer",
        "web designer",
        # Product / Management
        "product manager", "technical program manager",
        "project manager", "engineering manager", "scrum master",
        "business analyst", "technical writer", "technical lead",
        # Other
        "consultant", "solutions consultant",
        "support engineer", "customer success manager",
    }

    # Specialization relevance boost settings
    SPEC_BOOST_TITLE_HIT = 4    # Points per specialization found in job title
    SPEC_BOOST_DESC_HIT = 2     # Points per specialization found in job description
    SPEC_BOOST_CAP = 15         # Maximum total boost points

    @staticmethod
    def canonicalize_title(
        exact_title: str,
        llm_canonical: str = "",
        llm_specializations: List[str] = None,
    ) -> Tuple[str, List[str]]:
        """
        Validate / derive a canonical job title from the LLM output.

        Safety rules:
        1. If the LLM-proposed canonical title is in CANONICAL_TITLES, use it.
        2. Otherwise, attempt to fuzzy-match against CANONICAL_TITLES.
        3. Extract specializations from parenthetical/dash suffixes in the exact title
           if the LLM didn't do it.
        4. If all else fails, use the exact title stripped of seniority prefixes.

        Args:
            exact_title: The specific title from the resume.
            llm_canonical: The canonical title proposed by the LLM.
            llm_specializations: Specializations proposed by the LLM.

        Returns:
            Tuple of (canonical_title, specializations)
        """
        if llm_specializations is None:
            llm_specializations = []

        exact_lower = exact_title.lower().strip()
        canonical_lower = llm_canonical.lower().strip() if llm_canonical else ""

        # ── Pre-step: Extract specializations from exact title suffixes ──
        # Always do this regardless of which step resolves the canonical title.
        exact_base = exact_lower
        for sep in [" – ", " - ", " — ", "(", "[", ":"]:
            idx = exact_base.find(sep)
            if idx > 0:
                suffix = exact_base[idx:].strip(" –-—()[]:")
                if suffix and suffix not in [s.lower() for s in llm_specializations]:
                    llm_specializations.append(suffix.strip())
                exact_base = exact_base[:idx].strip()

        # ── Step 1: Try the LLM-proposed canonical directly ──────────
        if canonical_lower in JobMatcher.CANONICAL_TITLES:
            return llm_canonical.strip(), llm_specializations

        # ── Step 2: Fuzzy match against canonical titles ─────────────
        # Strip seniority prefixes from the exact title to build a base
        seniority_prefixes = [
            "senior ", "sr. ", "sr ", "lead ", "principal ", "staff ",
            "junior ", "jr. ", "jr ", "associate ", "chief ", "head of ",
            "vp of ", "director of ", "manager of ",
        ]
        base = exact_lower
        for prefix in seniority_prefixes:
            if base.startswith(prefix):
                base = base[len(prefix):]
                break

        # Strip specialization suffixes (after –, -, (, [, :)
        for sep in [" – ", " - ", " — ", "(", "[", ":"]:
            idx = base.find(sep)
            if idx > 0:
                suffix = base[idx:].strip(" –-—()[]:")
                # Add suffix words as specializations if not already present
                if suffix and suffix not in [s.lower() for s in llm_specializations]:
                    llm_specializations.append(suffix.strip())
                base = base[:idx].strip()

        # Check if the cleaned base is in canonical titles
        if base in JobMatcher.CANONICAL_TITLES:
            # Title-case the canonical title
            canonical = base.title()
            return canonical, llm_specializations

        # ── Step 3: Check if the LLM canonical is close (stripped) ───
        canonical_base = canonical_lower
        for prefix in seniority_prefixes:
            if canonical_base.startswith(prefix):
                canonical_base = canonical_base[len(prefix):]
                break

        if canonical_base in JobMatcher.CANONICAL_TITLES:
            return canonical_base.title(), llm_specializations

        # ── Step 4: Substring matching against canonical titles ──────
        best_match = None
        best_len = 0
        for ct in JobMatcher.CANONICAL_TITLES:
            if ct in base or base in ct:
                if len(ct) > best_len:
                    best_match = ct
                    best_len = len(ct)

        if best_match:
            return best_match.title(), llm_specializations

        # ── Step 5: Fallback — use the cleaned base title ────────────
        if base:
            return base.title(), llm_specializations
        return exact_title.strip(), llm_specializations

    @staticmethod
    def _calculate_specialization_boost(
        specializations: List[str],
        job_title: str,
        job_description: str,
    ) -> int:
        """
        Calculate a relevance boost for a job based on specialization hits.

        Scoring:
        - +SPEC_BOOST_TITLE_HIT for each specialization term found in job title
        - +SPEC_BOOST_DESC_HIT for each specialization term found in job description
        - Capped at SPEC_BOOST_CAP

        Returns:
            Integer boost value (0 to SPEC_BOOST_CAP)
        """
        if not specializations:
            return 0

        title_lower = job_title.lower() if job_title else ""
        desc_lower = job_description.lower() if job_description else ""

        boost = 0
        for spec in specializations:
            spec_lower = spec.lower().strip()
            if not spec_lower:
                continue
            if spec_lower in title_lower:
                boost += JobMatcher.SPEC_BOOST_TITLE_HIT
            elif spec_lower in desc_lower:
                boost += JobMatcher.SPEC_BOOST_DESC_HIT

        return min(boost, JobMatcher.SPEC_BOOST_CAP)

    def __init__(self):
        self.llm_client = OpenAIClient()
        self.prompt_builder = PromptBuilder()
        self.job_search_api = None

    # ── Resume Analysis ──────────────────────────────────────────────────

    async def analyze_resume(self, resume_text: str) -> Dict[str, Any]:
        """
        Analyze resume to extract job title, skill level, and key information

        Args:
            resume_text: The parsed resume text

        Returns:
            Dictionary with job_title, skill_level, key_skills, etc.
        """
        try:
            print("\n" + "=" * 70)
            print("ANALYZING RESUME WITH GROQ")
            print("=" * 70)
            print(f"Resume text length: {len(resume_text)} characters")

            # Print first 500 chars of resume for debugging
            print(f"\nResume preview (first 500 chars):")
            print(resume_text[:500])
            print("\n" + "-" * 70)

            # Build prompt for resume analysis
            prompt = self.prompt_builder.build_resume_analysis_prompt(resume_text)

            # Call Groq API
            response = await self.llm_client.generate(prompt)

            print(f"\nGroq Response Keys: {list(response.keys())}")
            print(f"Full Groq Response: {json.dumps(response, indent=2)}")

            # Validate response structure
            required_fields = [
                "job_title",
                "skill_level",
                "key_skills",
                "search_keywords",
            ]
            for field in required_fields:
                if field not in response:
                    print(
                        f"WARNING: Missing field '{field}' in response, using default"
                    )
                    response[field] = self._get_default_value(field)

            # ── Canonicalize title ───────────────────────────────────
            exact_title = response.get("job_title", "Software Developer")
            llm_canonical = response.get("target_title_canonical", "")
            llm_specializations = response.get("specializations", [])
            llm_synonyms = response.get("synonyms", [])

            canonical, specializations = self.canonicalize_title(
                exact_title, llm_canonical, llm_specializations
            )

            # Ensure the new fields are in the response
            response["target_title_canonical"] = canonical
            response["specializations"] = specializations
            response["synonyms"] = llm_synonyms if llm_synonyms else response.get("alternative_titles", [])

            print(f"\nExtracted Profile:")
            print(f"  Job Title (exact): {response.get('job_title')}")
            print(f"  Canonical Title:   {response.get('target_title_canonical')}")
            print(f"  Specializations:   {response.get('specializations')}")
            print(f"  Synonyms:          {response.get('synonyms')}")
            print(f"  Skill Level:       {response.get('skill_level')}")
            print(f"  Key Skills:        {response.get('key_skills', [])}")

            return response

        except Exception as e:
            print(f"Error analyzing resume with Groq: {str(e)}")
            import traceback

            traceback.print_exc()
            # Return default analysis if Gemini fails - try to infer from resume text
            resume_lower = resume_text.lower()

            # Check for design-related keywords
            design_keywords = [
                "graphic designer",
                "ux designer",
                "ui designer",
                "visual designer",
                "art director",
                "creative designer",
                "brand designer",
                "motion designer",
            ]
            is_designer = any(keyword in resume_lower for keyword in design_keywords)

            # Check for design tools
            design_tools = [
                "photoshop",
                "illustrator",
                "figma",
                "sketch",
                "adobe",
                "indesign",
                "after effects",
                "premiere",
                "typography",
                "branding",
            ]
            has_design_tools = any(tool in resume_lower for tool in design_tools)

            if is_designer or has_design_tools:
                print("Fallback: Detected design profile from resume text")
                return {
                    "job_title": "Graphic Designer",
                    "target_title_canonical": "Graphic Designer",
                    "specializations": [],
                    "synonyms": ["Visual Designer", "Brand Designer", "Creative Designer"],
                    "alternative_titles": [
                        "Visual Designer",
                        "Brand Designer",
                        "Creative Designer",
                    ],
                    "skill_level": "Mid-level",
                    "years_experience": None,
                    "industry": "Design",
                    "key_skills": [
                        "Adobe Creative Suite",
                        "Branding",
                        "Typography",
                        "Visual Design",
                    ],
                    "search_keywords": "Graphic Designer, Visual Designer, Brand Designer",
                }

            # Default fallback for technical roles
            return {
                "job_title": "Software Developer",
                "target_title_canonical": "Software Engineer",
                "specializations": [],
                "synonyms": ["Software Engineer", "Web Developer"],
                "alternative_titles": ["Software Engineer", "Web Developer"],
                "skill_level": "Mid-level",
                "years_experience": None,
                "industry": "Technology",
                "key_skills": ["JavaScript", "Python", "React"],
                "search_keywords": "Software Developer, JavaScript, Python",
            }

    # ── Text Utilities ───────────────────────────────────────────────────

    @staticmethod
    def _word_present(keyword: str, text_lower: str) -> bool:
        """
        Check if *keyword* appears in *text_lower* as a whole word /
        recognisable token, NOT as an accidental substring.

        'ai' must NOT match 'maintain'; 'go' must NOT match 'good'.
        Multi-word phrases use simple `in`.
        """
        kw = keyword.lower().strip()
        if not kw:
            return False

        # Multi-word phrases (e.g. "machine learning") — simple `in` is safe
        if " " in kw:
            return kw in text_lower

        # Single words — require word boundary on both sides.
        # re.escape handles special chars like c++, c#.
        pattern = r"(?<![a-zA-Z0-9_])" + re.escape(kw) + r"(?![a-zA-Z0-9_])"
        return bool(re.search(pattern, text_lower))

    # ══════════════════════════════════════════════════════════════════════
    # ── ATS Keyword Extraction (v3 — whitelist-first + RAKE-lite) ────────
    # ══════════════════════════════════════════════════════════════════════

    @staticmethod
    def _is_blocked_token(token: str) -> bool:
        """Return True if *token* is junk that must never be an ATS keyword."""
        t = token.lower().strip(" .")
        if not t:
            return True
        # Junk abbreviations
        if t in _JUNK_ABBREVIATIONS:
            return True
        # Blocked words
        if t in _BLOCKED_WORDS:
            return True
        # Pure punctuation or single characters (unless known short acronym)
        if len(t) <= 1 and t not in _KNOWN_SHORT_ACRONYMS:
            return True
        # 2-char tokens only pass if they are a known short acronym
        if len(t) == 2 and t not in _KNOWN_SHORT_ACRONYMS:
            return True
        # Pure numbers
        if t.isdigit():
            return True
        # Tokens that are all punctuation
        if all(ch in ".,;:!?-–—/\\()[]{}\"'`~@#$%^&*+=<>|" for ch in t):
            return True
        return False

    @classmethod
    def _extract_whitelisted_terms(cls, text_lower: str) -> Set[str]:
        """
        Phase 1: extract every known technical term / phrase from the text
        using word-boundary matching.

        Returns the set of matched terms (lowercase).
        """
        found: Set[str] = set()

        # Multi-word phrases first (they are more specific)
        for term in _KNOWN_TECHNICAL_TERMS:
            if " " in term:
                if term in text_lower:
                    found.add(term)
            else:
                # Single-word known terms — use word-boundary matching
                if cls._word_present(term, text_lower):
                    found.add(term)

        # Also check soft keywords (they still get added, just at lower weight)
        for term in _SOFT_KEYWORDS:
            if " " in term:
                if term in text_lower:
                    found.add(term)
            else:
                if cls._word_present(term, text_lower):
                    found.add(term)

        return found

    @staticmethod
    def _extract_ngram_candidates(text: str) -> List[str]:
        """
        Phase 2: RAKE-lite n-gram extraction.

        Splits text on sentence/clause boundaries, then extracts bigrams
        and trigrams that are NOT composed entirely of blocked words.
        Only keeps n-grams where at least one component is a potential
        domain term (>= 3 chars, not blocked).

        Returns candidate phrases (lowercase, deduplicated).
        """
        text_lower = text.lower()

        # Split on sentence / clause boundaries
        # Delimiters: . , ; : ! ? ( ) [ ] { } - – — / | \n \t
        clauses = re.split(r'[.,:;!?()\[\]{}\-–—/|\n\t]+', text_lower)

        candidates: Set[str] = set()

        for clause in clauses:
            # Tokenise the clause into words
            words = re.findall(r"[a-zA-Z][a-zA-Z0-9]*(?:[+#.][a-zA-Z0-9+#]*)*", clause)
            # Strip trailing dots from each word
            words = [w.strip(".") for w in words if w.strip(".")]

            if len(words) < 2:
                continue

            # Extract bigrams — BOTH words must be non-blocked
            for i in range(len(words) - 1):
                w1, w2 = words[i], words[i + 1]
                w1_good = w1 not in _BLOCKED_WORDS and len(w1) >= 3
                w2_good = w2 not in _BLOCKED_WORDS and len(w2) >= 3
                if w1_good and w2_good:
                    if w1 in _JUNK_ABBREVIATIONS or w2 in _JUNK_ABBREVIATIONS:
                        continue
                    candidates.add(f"{w1} {w2}")

            # Extract trigrams — at least 2 of 3 words must be non-blocked
            for i in range(len(words) - 2):
                w1, w2, w3 = words[i], words[i + 1], words[i + 2]
                good_count = sum(1 for w in (w1, w2, w3)
                                 if w not in _BLOCKED_WORDS and len(w) >= 3)
                if good_count >= 2:
                    if any(w in _JUNK_ABBREVIATIONS for w in (w1, w2, w3)):
                        continue
                    candidates.add(f"{w1} {w2} {w3}")

        return list(candidates)

    @staticmethod
    def _strip_edge_blocked_words(phrase: str) -> str:
        """
        Remove blocked / stopwords from the leading and trailing edges
        of an n-gram phrase.

        Examples:
            'and django'           → 'django'
            'sql and nosql'        → 'sql and nosql'  (both edges clean)
            'with react node.js'   → 'react node.js'
            'terraform and'        → 'terraform'
            'with'                 → ''  (entirely stripped)
        """
        words = phrase.split()
        # Strip from left
        while words and words[0] in _BLOCKED_WORDS:
            words.pop(0)
        # Strip from right
        while words and words[-1] in _BLOCKED_WORDS:
            words.pop()
        return " ".join(words)

    @classmethod
    def _score_ngram(cls, ngram: str, text_lower: str, word_freq: Counter) -> float:
        """
        Score an n-gram candidate using RAKE-like heuristics.

        Higher score = more likely to be a genuine ATS keyword phrase.

        Scoring factors:
        - Component word frequency (words that appear often in the JD are more relevant)
        - Presence in known technical terms (huge boost)
        - Length bonus (2-3 word phrases are more specific than singletons)
        - Penalty if any component word is only 2 chars
        """
        words = ngram.split()
        if not words:
            return 0.0

        # Direct whitelist hit → maximum score
        if ngram in _KNOWN_TECHNICAL_TERMS:
            return 100.0
        if ngram in _SOFT_KEYWORDS:
            return 50.0

        score = 0.0

        # Frequency score: sum of word frequencies
        for w in words:
            score += word_freq.get(w, 0) * 0.5

        # Length bonus
        if len(words) == 2:
            score += 2.0
        elif len(words) == 3:
            score += 3.0

        # Boost if any word is a known technical term
        for w in words:
            if w in _KNOWN_TECHNICAL_TERMS:
                score += 5.0

        # Penalty for very short component words
        for w in words:
            if len(w) <= 2:
                score -= 1.0

        # Penalty if ALL words are blocked
        if all(w in _BLOCKED_WORDS for w in words):
            score = -1.0

        return score

    @classmethod
    def _extract_ats_keywords_v3(
        cls, job_description: str, job_title: str, *, debug: bool = False
    ) -> List[str]:
        """
        Extract clean ATS keywords from job description text.

        Strategy (whitelist-first + RAKE-lite):
        1. Extract all known technical terms / soft skills from text (whitelist).
        2. Generate bigram/trigram candidates via RAKE-lite n-gram extraction.
        3. Score n-gram candidates; keep top ones above a threshold.
        4. Combine, deduplicate, and return only clean keywords.

        Args:
            job_description: The full job description text.
            job_title: The job title (also scanned for keywords).
            debug: If True, log detailed extraction info.

        Returns:
            Deduplicated list of clean ATS keyword strings.
        """
        if not job_description:
            return []

        combined_text = f"{job_title}\n{job_description}"
        text_lower = combined_text.lower()

        # Phase 1: Whitelist extraction (guaranteed clean)
        whitelisted = cls._extract_whitelisted_terms(text_lower)

        if debug:
            logger.info(f"[ATS-DEBUG] Phase 1 whitelisted ({len(whitelisted)}): "
                        f"{sorted(whitelisted)[:20]}")

        # Phase 2: N-gram candidate extraction
        ngram_candidates = cls._extract_ngram_candidates(combined_text)

        # Build word frequency counter for scoring
        all_words = re.findall(r"[a-zA-Z]{3,}", text_lower)
        word_freq = Counter(w for w in all_words if w not in _BLOCKED_WORDS)

        # Score and filter n-gram candidates
        scored_ngrams: List[Tuple[str, float]] = []
        for ngram in ngram_candidates:
            # Strip blocked words from edges first
            stripped = cls._strip_edge_blocked_words(ngram)
            if not stripped or len(stripped.split()) < 2:
                # Single-word remainder — skip (already handled by whitelist)
                continue
            ngram = stripped

            # Reject connector artefacts: trigrams where the middle word(s)
            # are all blocked (e.g. "sql and nosql", "terraform and infrastructure")
            words = ngram.split()
            if len(words) >= 3:
                interior = words[1:-1]
                if all(w in _BLOCKED_WORDS for w in interior):
                    continue

            # Skip if already covered by whitelist
            if ngram in whitelisted:
                continue
            # Skip if it's entirely blocked words
            if all(w in _BLOCKED_WORDS for w in words):
                continue
            score = cls._score_ngram(ngram, text_lower, word_freq)
            if score > 3.0:  # Minimum quality threshold
                scored_ngrams.append((ngram, score))

        # Sort by score descending, take top candidates
        scored_ngrams.sort(key=lambda x: x[1], reverse=True)
        top_ngrams = [ng for ng, sc in scored_ngrams[:15]]  # Cap at 15 n-gram additions

        if debug:
            logger.info(f"[ATS-DEBUG] Phase 2 n-gram candidates ({len(scored_ngrams)}): "
                        f"{[(ng, f'{sc:.1f}') for ng, sc in scored_ngrams[:15]]}")

        # Phase 3: Combine and final cleanup
        all_keywords: Set[str] = set()
        all_keywords.update(whitelisted)
        all_keywords.update(top_ngrams)

        # Final deduplication: if a multi-word phrase is present,
        # remove its individual words (e.g., remove "machine" if
        # "machine learning" is present).
        multi_word = {kw for kw in all_keywords if " " in kw}
        component_words = set()
        for phrase in multi_word:
            for word in phrase.split():
                component_words.add(word)

        # Remove singleton words that are components of a kept phrase
        # UNLESS they are also standalone known technical terms
        cleaned: Set[str] = set()
        for kw in all_keywords:
            if " " not in kw and kw in component_words:
                # It's a component of a multi-word phrase
                if kw in _KNOWN_TECHNICAL_TERMS:
                    # Keep it — it's independently a technical term
                    cleaned.add(kw)
                # else: drop it — the phrase is more informative
            else:
                cleaned.add(kw)

        # Final validation pass
        result = []
        for kw in cleaned:
            if cls._is_blocked_token(kw):
                continue
            result.append(kw)

        if debug:
            logger.info(f"[ATS-DEBUG] Final keywords ({len(result)}): {sorted(result)}")

        return result

    def _extract_ats_keywords(self, job_description: str, job_title: str) -> List[str]:
        """
        Public API: Extract ATS keywords from job description.
        Delegates to the v3 extractor.
        """
        return self._extract_ats_keywords_v3(job_description, job_title)

    @classmethod
    def _classify_keyword(cls, keyword: str) -> float:
        """
        Return the weight for a keyword:
        - Known technical term → TECHNICAL_KEYWORD_WEIGHT (1.0)
        - Known soft/generic term → SOFT_KEYWORD_WEIGHT (0.3)
        - Unknown but multi-word → likely domain-specific → 0.8
        - Unknown single word → moderate weight → 0.5
        """
        kw = keyword.lower().strip()

        # Check if it's a known technical term
        if kw in _KNOWN_TECHNICAL_TERMS:
            return cls.TECHNICAL_KEYWORD_WEIGHT

        # Check if it's a soft/generic keyword
        if kw in _SOFT_KEYWORDS:
            return cls.SOFT_KEYWORD_WEIGHT

        # Unknown multi-word phrases are likely domain-specific
        if " " in kw:
            return 0.8

        # Unknown single words get moderate weight
        return 0.5

    # ── ATS Match Calculation ────────────────────────────────────────────

    def _calculate_ats_match(
        self, job_keywords: List[str], resume_text: str
    ) -> Tuple[int, List[str]]:
        """
        Calculate ATS keyword match percentage between job and resume.

        Methodology:
        - Each keyword has a weight based on type (technical vs soft).
        - Score = sum(weight of matched keywords) / sum(weight of all keywords) * 100
        - Confidence penalty applied when too few meaningful keywords.
        - Never returns 100% unless genuinely all keywords match AND the pool
          is large enough (>= MIN_ATS_KEYWORDS meaningful terms).

        Returns:
            Tuple of (match_percentage, matched_keywords_list)
        """
        if not job_keywords:
            return 0, []

        resume_lower = resume_text.lower()
        unique_keywords = list({kw.lower().strip() for kw in job_keywords if kw.strip()})

        if not unique_keywords:
            return 0, []

        matched_keywords = []
        matched_weight = 0.0
        total_weight = 0.0

        for keyword in unique_keywords:
            weight = self._classify_keyword(keyword)
            total_weight += weight

            if self._word_present(keyword, resume_lower):
                matched_keywords.append(keyword)
                matched_weight += weight

        if total_weight == 0:
            return 0, []

        raw_pct = (matched_weight / total_weight) * 100

        # Count "meaningful" (non-soft) keywords for confidence assessment
        meaningful_count = sum(
            1 for kw in unique_keywords
            if self._classify_keyword(kw) >= 0.5
        )

        # Confidence penalty: when the meaningful keyword pool is smaller
        # than MIN_ATS_KEYWORDS, scale down proportionally.
        if meaningful_count < self.MIN_ATS_KEYWORDS:
            confidence = meaningful_count / self.MIN_ATS_KEYWORDS
            raw_pct = raw_pct * confidence

        # Hard cap and floor
        match_percentage = max(0, min(int(raw_pct), 100))

        # Final guard: never 100% unless meaningful keywords >= threshold
        if match_percentage >= 100 and meaningful_count < self.MIN_ATS_KEYWORDS:
            match_percentage = 95

        return match_percentage, matched_keywords

    # ── Skills Extraction from Text ──────────────────────────────────────

    def _extract_skills_from_text(self, text: str) -> List[str]:
        """
        Extract skills from text by checking for known technical and design terms.

        Uses word-boundary matching to avoid false positives.

        Returns:
            Deduplicated list of skills found (title-cased).
        """
        text_lower = text.lower()
        found_skills: Set[str] = set()

        for term in _KNOWN_TECHNICAL_TERMS:
            if self._word_present(term, text_lower):
                # Title-case properly
                if " " in term:
                    found_skills.add(" ".join(w.title() for w in term.split()))
                else:
                    found_skills.add(term.title())

        return list(found_skills)

    # ── Skills Match Calculation ─────────────────────────────────────────

    def _calculate_skills_match(
        self,
        resume_skills: List[str],
        job_description: str,
        resume_text: str,
    ) -> Tuple[int, List[str], int, int]:
        """
        Calculate skills match percentage honestly.

        Methodology:
        - Extract skills from job description.
        - Match resume skills against job description (forward).
        - Match job skills against resume text (reverse).
        - Combine unique matches.
        - Denominator = max(job_skills_count, resume_skills_count)
          to prevent inflation from small denominators.

        Returns:
            Tuple of (percentage, matched_skills_list, total_job_skills, total_matched)
        """
        job_description_lower = job_description.lower() if job_description else ""
        resume_lower = resume_text.lower() if resume_text else ""

        # Forward match: resume skills → job description
        forward_matches: Set[str] = set()
        for skill in resume_skills:
            if self._word_present(skill, job_description_lower):
                forward_matches.add(skill.lower())

        # Extract skills from job description
        job_skills = self._extract_skills_from_text(job_description)

        # Reverse match: job skills → resume text
        reverse_matches: Set[str] = set()
        for skill in job_skills:
            if self._word_present(skill, resume_lower):
                reverse_matches.add(skill.lower())

        # Combine unique matches (case-insensitive dedup)
        all_matched_lower = forward_matches | reverse_matches
        # Build display list with proper casing
        all_matched_display = []
        seen = set()
        for skill in resume_skills:
            if skill.lower() in all_matched_lower and skill.lower() not in seen:
                all_matched_display.append(skill)
                seen.add(skill.lower())
        for skill in job_skills:
            if skill.lower() in all_matched_lower and skill.lower() not in seen:
                all_matched_display.append(skill)
                seen.add(skill.lower())

        total_matched = len(all_matched_lower)
        total_resume = len(resume_skills)
        total_job = len(job_skills)

        # Use the LARGER pool as denominator to prevent inflation.
        denominator = max(total_job, total_resume, 1)

        raw_pct = (total_matched / denominator) * 100
        percentage = max(0, min(int(raw_pct), 100))

        # Guard: if both pools are tiny (<3), cap at 80% max
        if total_resume < 3 and total_job < 3 and percentage > 80:
            percentage = 80

        return percentage, all_matched_display, total_job, total_matched

    # ── Interview Probability ────────────────────────────────────────────

    @staticmethod
    def _calculate_interview_probability(
        ats_match_percentage: int,
        skills_match_percentage: int,
        skill_match_count: int,
        total_skills: int,
    ) -> int:
        """
        Calculate interview probability from ATS + skills metrics.

        Calibrated formula:
        - 45% weight on ATS match (primary hiring-system signal)
        - 40% weight on skills match percentage
        - 15% bonus pool for absolute skill count (each skill = 2 points, capped)

        Ceiling multiplier: × 0.80

        Returns:
            Interview probability percentage (0-100)
        """
        ats = min(max(ats_match_percentage, 0), 100)
        skills_pct = min(max(skills_match_percentage, 0), 100)

        # Absolute-count bonus: each matched skill adds 2 points, max 15
        count_bonus = min(skill_match_count * 2, 15)

        # Weighted composite
        raw = (ats * 0.45) + (skills_pct * 0.40) + count_bonus

        # Ceiling multiplier — keeps scores realistic.
        probability = raw * 0.80

        # Extra penalty for very poor matches
        if ats < 30 and skills_pct < 30:
            probability *= 0.75

        # Ensure 0 inputs → 0 output
        if ats == 0 and skills_pct == 0 and skill_match_count == 0:
            return 0

        return max(0, min(int(probability), 100))

    # ── Job Search Orchestration ─────────────────────────────────────────

    async def find_matching_jobs(
        self,
        profile: Dict[str, Any],
        resume_text: str = "",
        country: str = "US",
        city: str = "",
        employment_types: str = "",
        remote_only: bool = False,
        search_mode: str = "broad",
    ) -> Dict[str, Any]:
        """
        Find real job listings based on candidate profile using Active Jobs DB API
        with multi-attempt retry logic for better results.

        Args:
            search_mode: 'broad' (default) uses canonical title + synonyms,
                         'exact' uses the original job_title.
        """
        exact_title = profile.get("job_title", "Software Developer")
        canonical_title = profile.get("target_title_canonical", exact_title)
        specializations = profile.get("specializations", [])
        synonyms = profile.get("synonyms", [])
        key_skills = profile.get("key_skills", [])
        skill_level = profile.get("skill_level", "Mid-level")

        # Choose search query based on mode
        if search_mode == "exact":
            search_title = exact_title
        else:
            search_title = canonical_title

        # Resolve location
        if city:
            city_name = city.split(",")[0].strip()
            resolved_city = f"{city_name}, {country}"
        else:
            resolved_city = self.DEFAULT_CITIES.get(
                country, "New York, NY, United States"
            )
        resolved_location = resolved_city

        print(f"\n" + "=" * 70)
        print("SEARCHING REAL JOBS WITH JSEARCH API")
        print("=" * 70)
        print(f"Search Mode:    {search_mode}")
        print(f"Exact Title:    {exact_title}")
        print(f"Canonical Title:{canonical_title}")
        print(f"Search Query:   {search_title}")
        print(f"Specializations:{specializations}")
        print(f"Synonyms:       {synonyms}")
        print(f"Skill Level:    {skill_level}")
        print(f"Country:        {country}")
        print(f"City input:     '{city}'")
        print(f"Resolved Loc:   {resolved_location}")
        print(f"Employment:     {employment_types or 'ALL'}")
        print(f"Remote Only:    {remote_only}")

        # Multi-attempt job retrieval strategy
        jobs = await self._multi_attempt_job_search(
            job_title=search_title,
            country=country,
            city=resolved_city,
            key_skills=key_skills,
            resume_text=resume_text,
            employment_types=employment_types,
            remote_only=remote_only,
            specializations=specializations,
            synonyms=synonyms if search_mode == "broad" else [],
        )

        mode_label = "broad (canonical)" if search_mode != "exact" else "exact"
        return {
            "jobs": jobs,
            "search_summary": f"Found {len(jobs)} real job listings matching your profile as a {search_title} in {resolved_location} ({mode_label} search).",
            "recommended_search_terms": profile.get("alternative_titles", []),
            "location_used": resolved_location,
        }

    async def _multi_attempt_job_search(
        self,
        job_title: str,
        country: str,
        city: str,
        key_skills: List[str],
        resume_text: str,
        employment_types: str = "",
        remote_only: bool = False,
        specializations: List[str] = None,
        synonyms: List[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Multi-attempt job retrieval with progressive fallback.

        Now includes synonym-based fallback and specialization-based relevance boost.
        """
        if specializations is None:
            specializations = []
        if synonyms is None:
            synonyms = []

        print(f"\n--- Starting Multi-Attempt Job Search ---")
        print(f"  Employment filter: {employment_types or 'ALL'}")
        print(f"  Remote only: {remote_only}")
        print(f"  Specializations: {specializations}")
        print(f"  Synonyms: {synonyms}")

        city_name = city.split(",")[0].strip() if city else ""

        # Build search strategies — includes synonym fallbacks for broad search
        search_strategies = [
            {
                "attempt": 1,
                "query": job_title,
                "location": city,
                "description": f"{job_title} in {city}",
            },
            {
                "attempt": 2,
                "query": f"{job_title} in {city_name}" if city_name else job_title,
                "location": city,
                "description": f"{job_title} in {city_name} (city in query + location)",
            },
            {
                "attempt": 3,
                "query": f"{job_title} {city_name}" if city_name else f"{job_title} in {country}",
                "location": "",
                "description": f"{job_title} {city_name} (city in query, no location filter)",
            },
            {
                "attempt": 4,
                "query": job_title,
                "location": country,
                "description": f"{job_title} in {country} (country-level fallback)",
            },
        ]

        # Add synonym-based fallback strategies
        for i, synonym in enumerate(synonyms[:2]):
            if synonym.lower() != job_title.lower():
                search_strategies.append({
                    "attempt": 5 + i,
                    "query": synonym,
                    "location": city if city else country,
                    "description": f"Synonym '{synonym}' in {city or country}",
                })

        # ── Aggregate results across ALL strategies (dedup by job_id) ─
        MAX_RESULTS = 100  # Return a large set so users see both relevant and exploratory jobs
        CANDIDATE_POOL = 150  # Gather a wider pool, then rank & trim
        all_jobs: Dict[str, Dict[str, Any]] = {}  # keyed by job_id
        total_api_hits = 0
        if self.job_search_api is None:
            from app.services.job_search_api import JobSearchAPI

            self.job_search_api = JobSearchAPI()

        for strategy in search_strategies:
            # ── Early stop: enough candidates collected ───────────
            if len(all_jobs) >= CANDIDATE_POOL:
                print(f"\n  ✓ Early stop: {len(all_jobs)} candidates in pool, skipping remaining strategies.")
                break

            attempt = strategy["attempt"]
            query = strategy["query"]
            location = strategy["location"]
            description = strategy["description"]

            print(f"\nAttempt {attempt}: {description}")
            print(f"  Query: '{query}'")
            print(f"  Location: '{location}'")

            try:
                search_kwargs = dict(
                    query=query,
                    country=country,
                    location=location if location else None,
                    num_pages=4,
                )
                if employment_types:
                    search_kwargs["employment_types"] = employment_types
                if remote_only:
                    search_kwargs["query"] = f"{search_kwargs['query']} remote"

                search_results = await self.job_search_api.search_jobs(
                    **search_kwargs
                )

                if isinstance(search_results, str):
                    search_results = json.loads(search_results)

                api_jobs = (
                    search_results.get("data", [])
                    if isinstance(search_results, dict)
                    else []
                )

                if api_jobs and len(api_jobs) > 0:
                    print(f"  ✓ Found {len(api_jobs)} jobs from API")
                    total_api_hits += len(api_jobs)

                    for idx, job_data in enumerate(api_jobs):
                        try:
                            if not isinstance(job_data, dict):
                                continue

                            job_id = job_data.get("job_id", "")
                            if not job_id or job_id in all_jobs:
                                continue  # skip duplicates

                            job_description = job_data.get("job_description", "") or ""
                            job_title_actual = job_data.get("job_title", "") or ""

                            # ── Skills Match ─────────────────────────
                            (
                                skills_match_percentage,
                                all_matching_skills,
                                total_job_skills,
                                total_skills_matched,
                            ) = self._calculate_skills_match(
                                resume_skills=key_skills,
                                job_description=job_description,
                                resume_text=resume_text,
                            )

                            total_skills_in_resume = len(key_skills)

                            # ── ATS Match (v3) ───────────────────────
                            ats_keywords = self._extract_ats_keywords(
                                job_description, job_title
                            )

                            ats_match_percentage = 0
                            ats_matched_keywords = []
                            if resume_text:
                                ats_match_percentage, ats_matched_keywords = (
                                    self._calculate_ats_match(ats_keywords, resume_text)
                                )

                            # ── Interview Probability ────────────────
                            interview_probability = (
                                self._calculate_interview_probability(
                                    ats_match_percentage,
                                    skills_match_percentage,
                                    total_skills_matched,
                                    total_skills_in_resume,
                                )
                            )

                            # ── Specialization Relevance Boost ───────
                            relevance_boost = self._calculate_specialization_boost(
                                specializations,
                                job_title_actual,
                                job_description,
                            )

                            # ── Debug logging (compact for large sets) ──
                            if idx < 5 or idx % 10 == 0:
                                print(f"    Job {idx}: {job_title_actual} | "
                                      f"ATS={ats_match_percentage}% Skills={skills_match_percentage}% "
                                      f"Interview={interview_probability}% Boost=+{relevance_boost}")

                            transformed_job = (
                                self.job_search_api.transform_to_job_listing(
                                    job_data,
                                    matching_skills=all_matching_skills,
                                    ats_keywords=ats_keywords,
                                    ats_matched_keywords=ats_matched_keywords,
                                    ats_match_percentage=ats_match_percentage,
                                    interview_probability=interview_probability,
                                    skills_match_percentage=skills_match_percentage,
                                    total_resume_skills=total_skills_in_resume,
                                    total_matched_skills=total_skills_matched,
                                )
                            )
                            # Add relevance boost to the transformed job
                            transformed_job["relevanceBoost"] = relevance_boost
                            all_jobs[job_id] = transformed_job
                        except Exception as e:
                            print(f"  Error transforming job {idx}: {str(e)}")
                            continue

                    print(f"  Running total: {len(all_jobs)} unique jobs")
                else:
                    print(f"  ✗ No jobs found, trying next strategy...")

            except Exception as e:
                print(f"  ✗ Error: {str(e)}")
                print(f"  Trying next strategy...")
                continue

        # ── Final rank + trim to top N ────────────────────────────────
        jobs = list(all_jobs.values())

        if jobs:
            # Rank by composite: ATS match + skills match + interview
            # probability + specialization boost.  Each metric is 0-100
            # except relevanceBoost (0-15), so we normalise the boost
            # to the same 0-100 scale (×6.67) for fair weighting.
            jobs.sort(
                key=lambda x: (
                    x.get("atsKeywordMatchPercentage", 0)
                    + x.get("skillsMatchPercentage", 0)
                    + x.get("interviewProbability", 0)
                    + x.get("relevanceBoost", 0) * 6.67
                ),
                reverse=True,
            )

            # Keep only the top MAX_RESULTS
            jobs = jobs[:MAX_RESULTS]

            print(f"\n--- Search complete: returning top {len(jobs)} of "
                  f"{len(all_jobs)} candidates "
                  f"(from {total_api_hits} API hits) ---")
            for i, j in enumerate(jobs[:5]):
                print(f"  #{i+1} {j.get('title','?')} — "
                      f"ATS={j.get('atsKeywordMatchPercentage',0)}% "
                      f"Skills={j.get('skillsMatchPercentage',0)}% "
                      f"Interview={j.get('interviewProbability',0)}%")
        else:
            print("\n--- All search strategies exhausted, no jobs found ---")

        return jobs

    def _get_default_value(self, field: str):
        """Get default value for a field"""
        defaults = {
            "job_title": "Software Developer",
            "alternative_titles": [],
            "skill_level": "Mid-level",
            "years_experience": None,
            "industry": "Technology",
            "key_skills": [],
            "search_keywords": "Software Developer",
        }
        return defaults.get(field)
