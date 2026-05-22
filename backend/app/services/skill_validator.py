"""
Skill Validator Service

Validates missing skills against actual resume text to eliminate false positives.
Provides skill variation matching and keyword categorization for the UI.
"""

import re
from typing import List, Dict, Set


# Canonical skill → known aliases/variations (all lowercase)
SKILL_ALIASES: Dict[str, List[str]] = {
    "javascript": ["js", "ecmascript", "es6", "es2015", "es2020", "es2021"],
    "typescript": ["ts"],
    "node.js": ["nodejs", "node"],
    "react": ["reactjs", "react.js"],
    "react native": ["react-native"],
    "next.js": ["nextjs", "next"],
    "vue.js": ["vuejs", "vue"],
    "angular": ["angularjs"],
    "python": ["python3", "py"],
    "postgresql": ["postgres", "psql", "pg"],
    "mongodb": ["mongo"],
    "kubernetes": ["k8s"],
    "docker": ["containerization", "containers"],
    "continuous integration": ["ci", "ci/cd", "cicd"],
    "continuous deployment": ["cd", "ci/cd", "cicd"],
    "amazon web services": ["aws"],
    "google cloud platform": ["gcp", "google cloud"],
    "microsoft azure": ["azure"],
    "machine learning": ["ml"],
    "artificial intelligence": ["ai"],
    "natural language processing": ["nlp"],
    "graphql": ["graph ql"],
    "rest api": ["restful", "rest apis", "restful apis", "restful api"],
    "sql": ["structured query language"],
    "nosql": ["no-sql"],
    "html": ["html5"],
    "css": ["css3"],
    "sass": ["scss"],
    "terraform": ["tf", "hcl"],
    "elasticsearch": ["elastic", "es"],
    "redis": ["redis cache"],
    "rabbitmq": ["rabbit mq"],
    "apache kafka": ["kafka"],
    "jenkins": ["jenkins ci"],
    "github actions": ["gh actions"],
    "gitlab ci": ["gitlab-ci"],
    "express.js": ["express", "expressjs"],
    "flask": ["flask framework"],
    "django": ["django framework"],
    "fastapi": ["fast api"],
    "spring boot": ["springboot", "spring"],
    "ruby on rails": ["rails", "ror"],
    ".net": ["dotnet", "dot net"],
    "c#": ["csharp", "c sharp"],
    "c++": ["cpp"],
    "go": ["golang"],
    "rust": ["rustlang"],
    "swift": ["swiftui"],
    "objective-c": ["objc", "obj-c"],
    "test-driven development": ["tdd"],
    "behavior-driven development": ["bdd"],
    "object-oriented programming": ["oop"],
    "functional programming": ["fp"],
    "microservices": ["micro-services", "micro services"],
    "serverless": ["lambda", "cloud functions"],
    "infrastructure as code": ["iac"],
    "site reliability engineering": ["sre"],
    "agile": ["agile methodology", "scrum", "kanban"],
    "devops": ["dev ops"],
}

# Technology categories for UI grouping
CATEGORY_PATTERNS: Dict[str, Set[str]] = {
    "technical_skills": {
        "python", "javascript", "typescript", "java", "c#", "c++", "go", "rust",
        "ruby", "php", "swift", "kotlin", "scala", "r", "matlab", "sql", "html",
        "css", "sass", "graphql", "bash", "shell", "powershell", "perl",
    },
    "frameworks_libraries": {
        "react", "angular", "vue", "next.js", "nuxt", "svelte", "django", "flask",
        "fastapi", "express", "spring", "spring boot", ".net", "rails", "laravel",
        "tensorflow", "pytorch", "pandas", "numpy", "scikit-learn", "keras",
        "tailwind", "bootstrap", "material ui", "chakra ui",
    },
    "tools_platforms": {
        "docker", "kubernetes", "aws", "azure", "gcp", "terraform", "ansible",
        "jenkins", "github actions", "gitlab ci", "circleci", "datadog", "grafana",
        "prometheus", "elasticsearch", "kibana", "new relic", "vercel", "netlify",
        "heroku", "firebase", "supabase", "redis", "kafka", "rabbitmq", "nginx",
        "linux", "git", "jira", "confluence", "figma",
    },
    "databases": {
        "postgresql", "mysql", "mongodb", "redis", "dynamodb", "cassandra",
        "sqlite", "oracle", "sql server", "neo4j", "couchdb", "firestore",
        "supabase", "prisma", "sequelize", "typeorm",
    },
    "methodologies": {
        "agile", "scrum", "kanban", "ci/cd", "devops", "tdd", "bdd",
        "microservices", "serverless", "rest api", "event-driven",
        "domain-driven design", "clean architecture", "solid",
        "infrastructure as code", "site reliability engineering",
        "test-driven development", "behavior-driven development",
    },
}


def generate_skill_variations(skill: str) -> List[str]:
    """
    Generate common variations of a skill name for matching.

    Returns lowercase variations including aliases, dot/hyphen/space variants.
    """
    skill_lower = skill.lower().strip()
    variations: Set[str] = {skill_lower}

    # Check alias map — match as canonical or as an alias
    for canonical, aliases in SKILL_ALIASES.items():
        if skill_lower == canonical or skill_lower in aliases:
            variations.add(canonical)
            variations.update(aliases)

    # Generate punctuation variants
    variations.add(skill_lower.replace(".", ""))
    variations.add(skill_lower.replace("-", " "))
    variations.add(skill_lower.replace(" ", "-"))
    variations.add(skill_lower.replace(" ", ""))

    return list(variations)


def validate_missing_skills(missing_skills: List[str], resume_text: str) -> List[str]:
    """
    Remove skills from missing list that are actually present in resume.

    Uses exact matching, variation matching, and word-boundary-aware search
    to eliminate false positives.
    """
    if not missing_skills:
        return []

    resume_lower = resume_text.lower()
    validated = []

    for skill in missing_skills:
        skill_lower = skill.lower().strip()
        if not skill_lower:
            continue

        found = False
        variations = generate_skill_variations(skill_lower)

        for variant in variations:
            # Use word boundary regex to avoid partial matches
            # e.g., "React" shouldn't match "reactive"
            pattern = r'\b' + re.escape(variant) + r'\b'
            if re.search(pattern, resume_lower):
                found = True
                break

        if not found:
            validated.append(skill)

    return validated


def categorize_keywords(keywords: List[str]) -> Dict[str, List[str]]:
    """
    Group keywords into UI-friendly categories.

    Categories: technical_skills, frameworks_libraries, tools_platforms,
    databases, methodologies, other
    """
    categories: Dict[str, List[str]] = {
        "technical_skills": [],
        "frameworks_libraries": [],
        "tools_platforms": [],
        "databases": [],
        "methodologies": [],
        "other": [],
    }

    for keyword in keywords:
        kw_lower = keyword.lower().strip()
        placed = False

        for category, known_skills in CATEGORY_PATTERNS.items():
            # Check if keyword matches any known skill in this category
            if kw_lower in known_skills:
                categories[category].append(keyword)
                placed = True
                break
            # Also check variations
            variations = generate_skill_variations(kw_lower)
            if any(v in known_skills for v in variations):
                categories[category].append(keyword)
                placed = True
                break

        if not placed:
            categories["other"].append(keyword)

    # Remove empty categories
    return {k: v for k, v in categories.items() if v}
