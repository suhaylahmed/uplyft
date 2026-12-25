"""
JD Term Classifier - Filters job description terms for ATS relevance

This module provides deterministic classification and filtering of extracted JD terms
to separate real skills (hard skills, tools, technologies) from perks, culture,
benefits, and generic fluff that shouldn't appear in "Missing Skills" lists.

Key features:
- Blocklist-based filtering for perks/culture/benefits
- Allowlist-based recognition of hard skills and tools
- Responsibility detection via action verb patterns
- Normalization and deduplication
- Preserves existing data contracts

Last updated: 2026-03
"""

from __future__ import annotations
from typing import Dict, List, Set, Tuple, Any
import re
from dataclasses import dataclass, field


# ─── Perks & Culture Blocklist ───────────────────────────────────────────────
# Terms that should NEVER be treated as skills (case-insensitive)

_PERKS_AND_CULTURE_TERMS: Set[str] = {
    # Equipment & perks
    "macbook", "mac book", "macbook pro", "macbook air",
    "laptop", "computer equipment", "hardware provided",
    "equipment", "devices", "phone", "mobile phone",
    "headphones", "monitor", "dual monitor", "standing desk",
    
    # Food & amenities
    "snacks", "free snacks", "catering", "lunch", "free lunch",
    "coffee", "free coffee", "foosball", "ping pong", "game room",
    "gaming station", "arcade", "happy hour", "aperitif",
    "office bar", "beer", "wine", "drinks",
    
    # Benefits & welfare
    "benefits", "welfare", "health insurance", "dental insurance",
    "vision insurance", "life insurance", "401k", "retirement",
    "pension", "stock options", "equity", "bonus", "bonuses",
    "paid time off", "pto", "vacation", "sick leave", "parental leave",
    "maternity leave", "paternity leave", "holiday", "holidays",
    "flexible hours", "flexible working", "work life balance",
    "work-life balance", "wellness", "gym membership", "fitness",
    "mental health", "therapy", "counseling",
    
    # Remote work (generic, not specific tools)
    "remote work", "remote working", "work from home", "wfh",
    "hybrid work", "hybrid working", "remote friendly",
    "distributed team", "virtual office", "home office",
    
    # Training & development (generic)
    "training", "continuous training", "ongoing training",
    "professional development", "career development",
    "learning opportunities", "learning and development",
    "mentoring", "mentorship", "coaching", "guidance",
    "conferences", "conference budget", "training budget",
    "certification reimbursement", "course reimbursement",
    "education allowance", "tuition reimbursement",
    "updates on latest trends", "staying current",
    "keeping up to date", "skill development",
    
    # Culture & values
    "culture", "company culture", "team culture",
    "dynamic environment", "dynamic work environment",
    "fast paced", "fast-paced", "high energy",
    "fun", "fun environment", "great culture",
    "social impact", "social impact initiatives",
    "giving back", "volunteer", "volunteering",
    "charity", "charitable", "nonprofit work",
    "diversity", "inclusion", "diversity and inclusion",
    "dei", "belonging", "equal opportunity",
    "team building", "team bonding", "retreat",
    "company retreat", "team outing", "social events",
    "collaborative culture", "inclusive culture",
    "supportive environment", "friendly team",
    "great atmosphere", "positive culture",
    
    # Generic fluff
    "technological brainstorming", "innovation lab",
    "creative thinking", "blue sky thinking",
    "startup vibe", "startup culture", "entrepreneurial spirit",
    "flat hierarchy", "no bureaucracy", "open door policy",
    "transparent culture", "feedback culture",
}


# ─── Responsibility Action Verbs ─────────────────────────────────────────────
# If a term starts with these, it's likely a responsibility not a skill

_RESPONSIBILITY_VERBS: Set[str] = {
    "participation", "participate", "participating",
    "implementation", "implement", "implementing",
    "optimization", "optimize", "optimizing",
    "working alongside", "work alongside", "collaborate with",
    "you will be involved", "you will be responsible",
    "you will work", "you will help", "you will support",
    "you will develop", "you will create", "you will manage",
    "responsible for", "in charge of", "tasked with",
    "driving", "drive", "leading", "lead",
    "managing", "manage", "overseeing", "oversee",
    "coordinating", "coordinate", "facilitating", "facilitate",
    "supporting", "support", "assisting", "assist",
    "contributing", "contribute", "aiding", "aid",
    "ensuring", "ensure", "guaranteeing", "guarantee",
    "maintaining", "maintain", "upkeeping", "keep up",
    "delivering", "deliver", "producing", "produce",
    "reporting to", "report to", "answering to", "answer to",
}


# ─── Soft Skill Indicators ───────────────────────────────────────────────────
# Terms that indicate soft skills (only include if strong phrasing in JD)

_SOFT_SKILL_TERMS: Set[str] = {
    "communication", "communications",
    "teamwork", "team player", "working in teams",
    "leadership", "leading teams",
    "problem solving", "problem-solving",
    "critical thinking", "analytical thinking",
    "creativity", "creative thinking",
    "adaptability", "adaptable", "flexible", "flexibility",
    "time management", "organization", "organizational",
    "attention to detail", "detail oriented",
    "collaboration", "collaborative",
    "interpersonal skills", "interpersonal",
    "emotional intelligence", "eq",
    "stakeholder management", "stakeholder engagement",
    "client management", "customer facing",
    "presentation skills", "public speaking",
    "negotiation", "negotiating",
    "conflict resolution", "conflict management",
}


# ─── Strong Soft Skill Requirement Phrases ───────────────────────────────────
# Only treat as soft skill if JD contains these strong phrases

_STRONG_SOFT_SKILL_PHRASES: Set[str] = {
    "must have strong",
    "must have excellent",
    "must have exceptional",
    "required: strong",
    "required: excellent",
    "strong communication required",
    "excellent communication required",
    "communication skills required",
    "stakeholder management required",
    "leadership skills required",
    "required skill",
    "essential skill",
    "mandatory skill",
}


# ─── Hard Skills & Tools Allowlist ───────────────────────────────────────────
# These are imported from existing sources but consolidated here for clarity

_HARD_SKILLS_AND_TOOLS: Set[str] = {
    # Programming languages
    "python", "javascript", "java", "c++", "c#", "go", "golang", "rust", "ruby",
    "php", "swift", "kotlin", "typescript", "scala", "perl", "r",
    "matlab", "lua", "haskell", "elixir", "dart", "objective-c", "vba",
    "shell", "bash", "powershell",
    
    # Frameworks & libraries
    "react", "angular", "vue", "vue.js", "next.js", "nuxt.js", "svelte",
    "node.js", "nodejs", "express", "express.js", "django", "flask", "fastapi",
    "spring", "spring boot", "rails", "ruby on rails", "laravel", "symfony",
    ".net", "asp.net", "blazor", "flutter", "react native",
    "tensorflow", "pytorch", "keras", "scikit-learn", "scikitlearn", "sklearn",
    "pandas", "numpy", "scipy", "matplotlib", "seaborn", "plotly",
    "opencv", "langchain", "llamaindex", "hugging face", "huggingface",
    "xgboost", "lightgbm", "catboost",
    
    # Cloud & Infrastructure
    "aws", "amazon web services", "azure", "microsoft azure", "gcp", "google cloud",
    "docker", "kubernetes", "k8s", "terraform", "ansible", "puppet", "chef",
    "vagrant", "jenkins", "github actions", "gitlab ci", "circleci", "travis ci",
    "nginx", "apache", "caddy", "istio", "envoy", "helm",
    
    # Databases
    "sql", "mysql", "postgresql", "postgres", "mongodb", "mongo", "redis",
    "elasticsearch", "cassandra", "dynamodb", "neo4j", "sqlite", "oracle",
    "mariadb", "couchdb", "firestore", "supabase", "snowflake", "bigquery",
    "cockroachdb", "tidb", "vitess", "nosql", "graphql",
    
    # Data & ML
    "machine learning", "ml", "deep learning", "dl", "nlp",
    "natural language processing", "computer vision", "cv",
    "data science", "data engineering", "data analytics", "data analysis",
    "etl", "elt", "data pipeline", "feature engineering",
    "a/b testing", "ab testing", "statistical analysis", "statistics",
    "predictive modeling", "predictive models", "predictive analytics",
    "data modeling", "data modelling", "data mining",
    "big data", "distributed computing", "parallel computing",
    
    # Data visualization & BI
    "tableau", "power bi", "powerbi", "looker", "qlik", "qlikview",
    "data visualization", "data visualisation", "interactive dashboards",
    "dashboards", "reporting", "kpi", "kpis", "metrics",
    
    # Tools & Practices
    "git", "github", "gitlab", "bitbucket", "jira", "confluence",
    "trello", "asana", "notion", "slack", "figma", "sketch",
    "ci/cd", "cicd", "devops", "sre", "agile", "scrum", "kanban",
    "rest api", "restful api", "graphql", "grpc", "websocket", "websockets",
    "microservices", "serverless", "event-driven", "event driven",
    "linux", "unix", "shell scripting", "bash scripting",
    
    # AI/ML Tools & Frameworks
    "jupyter", "jupyter notebook", "google colab", "colab",
    "mlflow", "kubeflow", "airflow", "prefect", "dagster",
    "spark", "apache spark", "hadoop", "kafka", "databricks",
    "vector database", "vector db", "pinecone", "weaviate", "chroma", "chromadb",
    "openai", "gpt", "llm", "llms", "large language models",
    "fine tuning", "fine-tuning", "rag", "retrieval augmented generation",
    "prompt engineering", "model deployment", "model serving",
    
    # Testing
    "testing", "unit testing", "integration testing", "e2e testing",
    "selenium", "cypress", "jest", "pytest", "mocha", "junit",
    "test driven development", "tdd", "behavior driven development", "bdd",
    
    # Security
    "oauth", "oauth2", "jwt", "ssl", "tls", "encryption",
    "penetration testing", "security testing", "vulnerability assessment",
    "soc2", "gdpr", "hipaa", "compliance", "iam", "identity management",
    
    # Other technical
    "blockchain", "web3", "solidity", "smart contracts",
    "iot", "embedded systems", "rtos", "firmware",
    "unity", "unreal engine", "opengl", "vulkan", "game development",
    "regex", "cron", "systemd", "containers", "containerization",
    "virtualization", "hypervisor", "vmware", "virtualbox",
    "dns", "cdn", "load balancer", "load balancing",
    "saml", "ldap", "sso", "single sign on",
    
    # Build tools
    "webpack", "vite", "rollup", "babel", "esbuild",
    "maven", "gradle", "npm", "yarn", "pnpm",
    "cmake", "make", "cargo",
    
    # Mobile
    "ios", "android", "xcode", "swiftui", "jetpack compose",
    "react native", "flutter", "cordova", "ionic",
    
    # API & Architecture
    "openapi", "swagger", "postman", "soap", "wsdl",
    "event sourcing", "cqrs", "domain driven design", "ddd",
    "api design", "api development", "api gateway",
    
    # Data formats / protocols
    "json", "xml", "yaml", "csv", "protobuf", "parquet", "avro",
    "http", "https", "tcp", "udp", "ssh", "smtp", "grpc",
    
    # Monitoring / observability
    "elk stack", "elk", "splunk", "new relic", "datadog",
    "grafana", "prometheus", "jaeger", "opentelemetry",
    "logging", "monitoring", "observability", "tracing",
}


# ─── Responsibility Skill Mappings ───────────────────────────────────────────
# When responsibilities contain these phrases, extract the skill

_RESPONSIBILITY_SKILL_MAPPINGS: Dict[str, str] = {
    "predictive models": "predictive modeling",
    "predictive model": "predictive modeling",
    "machine learning models": "machine learning",
    "ml models": "machine learning",
    "deep learning models": "deep learning",
    "statistical models": "statistical analysis",
    "interactive dashboards": "data visualization",
    "data visualizations": "data visualization",
    "data pipeline": "data pipelines",
    "data pipelines": "data pipelines",
    "etl pipeline": "etl",
    "etl process": "etl",
    "data warehouse": "data warehousing",
    "cloud infrastructure": "cloud computing",
    "api development": "api design",
    "rest apis": "rest api",
    "microservices architecture": "microservices",
}


# ─── Helper Functions ────────────────────────────────────────────────────────

def _normalize_term(term: str) -> str:
    """Normalize a term for matching: lowercase, strip punctuation, clean whitespace."""
    if not term:
        return ""
    
    # Convert to lowercase
    term = term.lower().strip()
    
    # Remove e.g., i.e., etc.
    term = re.sub(r'\b(e\.g\.|i\.e\.|etc\.?)\b', '', term)
    
    # Remove extra punctuation but keep internal hyphens
    term = re.sub(r'[^\w\s\-]', ' ', term)
    
    # Normalize whitespace
    term = ' '.join(term.split())
    
    return term


def _is_perk_or_culture(term: str) -> bool:
    """Check if term is a perk/culture/benefit item."""
    normalized = _normalize_term(term)
    
    # Direct match in blocklist
    if normalized in _PERKS_AND_CULTURE_TERMS:
        return True
    
    # Check for substring matches (e.g., "macbook proficiency" -> "macbook")
    for blocked in _PERKS_AND_CULTURE_TERMS:
        if blocked in normalized or normalized in blocked:
            # Ensure it's not a coincidence (e.g., "training" in "retraining")
            if len(blocked) >= 6:
                words_normalized = set(normalized.split())
                words_blocked = set(blocked.split())
                if words_normalized & words_blocked:
                    return True
    
    # Check for specific patterns
    perk_patterns = [
        r'\bmacbook\b',
        r'\b(continuous|ongoing)\s+(training|learning|development)\b',
        r'\b(social impact|team building|remote work)\b',
        r'\b(work[- ]?life|work[- ]?life[- ]?balance)\b',
        r'\b(foosball|gaming station|snacks|aperitif)\b',
    ]
    
    for pattern in perk_patterns:
        if re.search(pattern, normalized):
            return True
    
    return False


def _is_responsibility(term: str) -> bool:
    """Check if term is a responsibility phrase rather than a skill."""
    normalized = _normalize_term(term)
    
    # Check if starts with responsibility verb
    for verb in _RESPONSIBILITY_VERBS:
        if normalized.startswith(verb):
            return True
    
    # Check for action patterns
    action_patterns = [
        r'^you\s+(will|are|should)',
        r'^responsible\s+for',
        r'^in\s+charge\s+of',
        r'^working\s+(alongside|with|on)',
        r'^tasked\s+with',
    ]
    
    for pattern in action_patterns:
        if re.search(pattern, normalized):
            return True
    
    return False


def _extract_skill_from_responsibility(term: str) -> str:
    """Try to extract a hard skill from a responsibility phrase."""
    normalized = _normalize_term(term)
    
    # Check responsibility mappings
    for pattern, skill in _RESPONSIBILITY_SKILL_MAPPINGS.items():
        if pattern in normalized:
            return skill
    
    # Look for hard skill/tool mentions within the responsibility
    words = normalized.split()
    for i, word in enumerate(words):
        # Check single word skills
        if word in _HARD_SKILLS_AND_TOOLS:
            return word
        # Check bigrams
        if i < len(words) - 1:
            bigram = f"{word} {words[i+1]}"
            if bigram in _HARD_SKILLS_AND_TOOLS:
                return bigram
    
    return ""


def _is_hard_skill_or_tool(term: str) -> bool:
    """Check if term is a known hard skill or tool."""
    normalized = _normalize_term(term)
    
    # Direct match
    if normalized in _HARD_SKILLS_AND_TOOLS:
        return True
    
    # Check without common suffixes
    cleaned = re.sub(r'\s+(programming|language|framework|library|tool|software|platform)$', '', normalized)
    if cleaned in _HARD_SKILLS_AND_TOOLS:
        return True
    
    # Check for programming language + "programming" pattern
    if normalized.endswith(' programming'):
        lang = normalized.replace(' programming', '')
        if lang in _HARD_SKILLS_AND_TOOLS:
            return True
    
    return False


def _is_soft_skill(term: str, jd_text: str = "") -> bool:
    """Check if term is a soft skill. Only returns True if JD has strong phrasing."""
    normalized = _normalize_term(term)
    
    # Check if it's a known soft skill term
    is_soft_term = False
    for soft_term in _SOFT_SKILL_TERMS:
        if soft_term in normalized or normalized in soft_term:
            is_soft_term = True
            break
    
    if not is_soft_term:
        return False
    
    # If no JD text provided, be conservative and don't classify as soft skill
    if not jd_text:
        return False
    
    jd_lower = jd_text.lower()
    
    # Check for strong requirement phrasing
    for strong_phrase in _STRONG_SOFT_SKILL_PHRASES:
        # Check if the phrase is near the soft skill term
        if strong_phrase in jd_lower:
            # Find position of phrase and term
            phrase_pos = jd_lower.find(strong_phrase)
            term_pos = jd_lower.find(normalized[:20])  # Check first 20 chars
            
            # If term appears near strong phrase, it's a required soft skill
            if term_pos != -1 and abs(phrase_pos - term_pos) < 200:
                return True
    
    return False


def _categorize_hard_skill(term: str) -> str:
    """Categorize a hard skill as 'skill' or 'tool'."""
    normalized = _normalize_term(term)
    
    # Tools are typically software/platforms
    tool_indicators = [
        'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform',
        'jenkins', 'github', 'gitlab', 'jira', 'confluence',
        'tableau', 'power bi', 'looker', 'figma', 'sketch',
        'airflow', 'spark', 'kafka', 'elasticsearch',
        'mongodb', 'postgresql', 'mysql', 'redis',
        'nginx', 'apache', 'prometheus', 'grafana',
    ]
    
    for indicator in tool_indicators:
        if indicator in normalized:
            return 'tool'
    
    return 'hard_skill'


# ─── Main Classification Function ────────────────────────────────────────────

@dataclass
class ClassifiedJDTerms:
    """Result of JD term classification."""
    hard_skills: List[str] = field(default_factory=list)
    tools: List[str] = field(default_factory=list)
    soft_skills: List[str] = field(default_factory=list)
    responsibilities: List[str] = field(default_factory=list)
    perks_and_culture: List[str] = field(default_factory=list)
    filtered_out: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, List[str]]:
        return {
            "hard_skills": self.hard_skills,
            "tools": self.tools,
            "soft_skills": self.soft_skills,
            "responsibilities": self.responsibilities,
            "perks_and_culture": self.perks_and_culture,
            "filtered_out": self.filtered_out,
        }


def classify_and_filter_jd_terms(
    jd_text: str,
    extracted_terms: List[str],
    include_soft_skills: bool = False,
) -> ClassifiedJDTerms:
    """
    Classify and filter JD-extracted terms for ATS relevance.
    
    Args:
        jd_text: The full job description text (for context)
        extracted_terms: List of terms extracted from JD (keywords/phrases)
        include_soft_skills: Whether to include soft skills in output
        
    Returns:
        ClassifiedJDTerms with categorized and filtered terms
    """
    result = ClassifiedJDTerms()
    seen_terms: Set[str] = set()
    
    for term in extracted_terms:
        if not term or not isinstance(term, str):
            continue
            
        normalized = _normalize_term(term)
        if not normalized or len(normalized) < 2:
            result.filtered_out.append(term)
            continue
        
        # Skip duplicates (case-insensitive)
        if normalized in seen_terms:
            continue
        seen_terms.add(normalized)
        
        # Rule A: Always exclude perks and culture
        if _is_perk_or_culture(term):
            result.perks_and_culture.append(term)
            continue
        
        # Rule B: Check if it's a responsibility phrase
        if _is_responsibility(term):
            # Try to extract hard skill from it
            extracted_skill = _extract_skill_from_responsibility(term)
            if extracted_skill and _is_hard_skill_or_tool(extracted_skill):
                # Convert to skill instead of keeping as responsibility
                skill_normalized = _normalize_term(extracted_skill)
                if skill_normalized not in seen_terms:
                    seen_terms.add(skill_normalized)
                    category = _categorize_hard_skill(extracted_skill)
                    if category == 'tool':
                        result.tools.append(extracted_skill)
                    else:
                        result.hard_skills.append(extracted_skill)
                continue
            else:
                # Keep as responsibility
                result.responsibilities.append(term)
                continue
        
        # Rule C: Check for hard skills and tools
        if _is_hard_skill_or_tool(term):
            category = _categorize_hard_skill(term)
            if category == 'tool':
                result.tools.append(term)
            else:
                result.hard_skills.append(term)
            continue
        
        # Rule D: Check for soft skills (only if strong phrasing)
        if include_soft_skills and _is_soft_skill(term, jd_text):
            result.soft_skills.append(term)
            continue
        
        # Everything else is filtered out
        result.filtered_out.append(term)
    
    return result


def job_skill_vocabulary() -> frozenset[str]:
    """Known skills and tools that can be found directly in a job posting."""
    return frozenset(_HARD_SKILLS_AND_TOOLS)


def get_ats_relevant_terms(
    jd_text: str,
    extracted_terms: List[str],
) -> List[str]:
    """
    Get only ATS-relevant terms (hard skills + tools) for matching.
    
    This is a convenience function for the scoring pipeline.
    
    Args:
        jd_text: The full job description text
        extracted_terms: List of terms extracted from JD
        
    Returns:
        List of ATS-relevant skill/tool terms
    """
    classified = classify_and_filter_jd_terms(jd_text, extracted_terms)
    return classified.hard_skills + classified.tools


# ─── Legacy Compatibility ────────────────────────────────────────────────────

def classifyAndFilterJDTerms(
    jdText: str,
    extractedTerms: List[str],
) -> Dict[str, List[str]]:
    """
    Legacy camelCase wrapper for classify_and_filter_jd_terms.
    
    Maintains compatibility with original API specification.
    """
    result = classify_and_filter_jd_terms(jdText, extractedTerms)
    return result.to_dict()
