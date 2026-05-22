"""
Curated resource catalog for gap analysis.

Maps common skills, tools, certifications, and learning resources to verified,
reputable URLs and metadata.  The LLM uses this as a look-up layer; any skill
NOT found here falls back to LLM-generated suggestions with guardrails.

Last updated: 2026-02.
"""

from __future__ import annotations
from typing import Dict, List, Optional
from dataclasses import dataclass, field


# ─── Data classes ────────────────────────────────────────────────────────────

@dataclass
class CatalogResource:
    name: str
    url: str
    resource_type: str          # "official_docs" | "course" | "tutorial" | "hands_on_lab"
    provider: str               # e.g. "Google", "Coursera"
    updated_year: int = 2025    # last-known credible update year
    cost: str = "free"          # "free" | "paid" | "freemium"
    why: str = ""               # short sentence on why it matters


@dataclass
class CatalogCertification:
    name: str
    provider: str
    url: str
    updated_year: int = 2025
    time_to_complete: str = ""
    cost: str = "paid"
    why: str = ""


@dataclass
class CatalogSkillEntry:
    skill: str
    tier: str = "core"          # "core" | "role_specific" | "bonus"
    domain: str = ""            # e.g. "ML", "Web", "Cloud"
    resources: List[CatalogResource] = field(default_factory=list)
    certifications: List[CatalogCertification] = field(default_factory=list)
    project_ideas: List[str] = field(default_factory=list)


# ─── Credible domains whitelist ──────────────────────────────────────────────

CREDIBLE_DOMAINS = {
    # Official documentation
    "python.org", "docs.python.org",
    "pytorch.org", "tensorflow.org", "keras.io",
    "scikit-learn.org", "numpy.org", "pandas.pydata.org",
    "spark.apache.org", "kafka.apache.org", "airflow.apache.org",
    "react.dev", "nextjs.org", "vuejs.org", "angular.io", "svelte.dev",
    "nodejs.org", "docs.docker.com", "kubernetes.io",
    "go.dev", "rust-lang.org", "typescriptlang.org",
    "developer.mozilla.org",
    # Cloud providers
    "cloud.google.com", "aws.amazon.com", "docs.aws.amazon.com",
    "learn.microsoft.com", "azure.microsoft.com",
    # Course platforms
    "coursera.org", "edx.org", "udacity.com", "pluralsight.com",
    "udemy.com", "linkedin.com", "deeplearning.ai",
    "kaggle.com", "leetcode.com", "hackerrank.com",
    # Credible tech orgs
    "huggingface.co", "openai.com", "docs.anthropic.com",
    "langchain.com", "docs.llamaindex.ai",
    "github.com", "stackoverflow.com",
    "mlflow.org", "wandb.ai", "dvc.org",
    # Standards & certifications
    "credly.com", "credential.net",
    "comptia.org", "pmi.org", "scrum.org",
    "hashicorp.com",
}


# ─── Curated catalog ────────────────────────────────────────────────────────

SKILLS_CATALOG: Dict[str, CatalogSkillEntry] = {}


def _add(skill: str, *, tier: str = "core", domain: str = "",
         resources: list | None = None, certs: list | None = None,
         projects: list | None = None):
    """Helper to register a skill entry."""
    SKILLS_CATALOG[skill.lower()] = CatalogSkillEntry(
        skill=skill,
        tier=tier,
        domain=domain,
        resources=resources or [],
        certifications=certs or [],
        project_ideas=projects or [],
    )


# ────────────────────────────────────────────────────────────────────────────
# Python / General Programming
# ────────────────────────────────────────────────────────────────────────────
_add("Python", domain="Programming", resources=[
    CatalogResource("Python Official Docs", "https://docs.python.org/3/", "official_docs", "Python.org", 2026),
    CatalogResource("Real Python Tutorials", "https://realpython.com/", "tutorial", "Real Python", 2026),
    CatalogResource("Python for Everybody (Coursera)", "https://www.coursera.org/specializations/python", "course", "Coursera", 2025, "freemium"),
], projects=["CLI tool with argparse", "REST API with FastAPI", "Data pipeline with pandas"])

_add("Java", domain="Programming", resources=[
    CatalogResource("Oracle Java SE Docs", "https://docs.oracle.com/en/java/", "official_docs", "Oracle", 2026),
    CatalogResource("Java Programming MOOC", "https://java-programming.mooc.fi/", "course", "University of Helsinki", 2025, "free"),
], projects=["Spring Boot REST API", "Concurrent task scheduler"])

_add("JavaScript", domain="Programming", resources=[
    CatalogResource("MDN JavaScript Guide", "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide", "official_docs", "Mozilla", 2026),
    CatalogResource("JavaScript.info", "https://javascript.info/", "tutorial", "javascript.info", 2026),
], projects=["Full-stack app with Node.js + React", "Browser extension"])

_add("TypeScript", domain="Programming", resources=[
    CatalogResource("TypeScript Handbook", "https://www.typescriptlang.org/docs/", "official_docs", "Microsoft", 2026),
], projects=["Type-safe REST API with Express", "React app with strict typing"])

_add("Go", domain="Programming", resources=[
    CatalogResource("Go Official Tour", "https://go.dev/tour/", "official_docs", "Google", 2026),
], projects=["CLI tool in Go", "Concurrent web scraper"])

_add("Rust", domain="Programming", resources=[
    CatalogResource("The Rust Book", "https://doc.rust-lang.org/book/", "official_docs", "Rust Foundation", 2026),
], projects=["Command-line utility in Rust", "WebAssembly module"])

# ────────────────────────────────────────────────────────────────────────────
# Machine Learning & AI
# ────────────────────────────────────────────────────────────────────────────
_add("Machine Learning", tier="core", domain="ML", resources=[
    CatalogResource("scikit-learn User Guide", "https://scikit-learn.org/stable/user_guide.html", "official_docs", "scikit-learn", 2026),
    CatalogResource("Machine Learning Specialization (Coursera)", "https://www.coursera.org/specializations/machine-learning-introduction", "course", "DeepLearning.AI / Stanford", 2025, "paid"),
    CatalogResource("Kaggle Learn – Intro to ML", "https://www.kaggle.com/learn/intro-to-machine-learning", "hands_on_lab", "Kaggle", 2025, "free"),
], certs=[
    CatalogCertification("AWS Machine Learning – Specialty", "AWS", "https://aws.amazon.com/certification/certified-machine-learning-specialty/", 2025, "3-6 months", "paid", "Industry-recognized ML credential"),
], projects=["End-to-end classification pipeline on Kaggle dataset", "Time-series forecasting dashboard"])

_add("Deep Learning", tier="core", domain="ML", resources=[
    CatalogResource("PyTorch Tutorials", "https://pytorch.org/tutorials/", "official_docs", "PyTorch", 2026),
    CatalogResource("TensorFlow Developer Certificate prep", "https://www.tensorflow.org/certificate", "course", "Google/TensorFlow", 2025),
    CatalogResource("Deep Learning Specialization (Coursera)", "https://www.coursera.org/specializations/deep-learning", "course", "DeepLearning.AI", 2025, "paid"),
], certs=[
    CatalogCertification("TensorFlow Developer Certificate", "Google", "https://www.tensorflow.org/certificate", 2025, "2-4 months", "paid", "Validates TF proficiency"),
], projects=["Image classifier with PyTorch", "Sequence model for text generation"])

_add("Natural Language Processing", tier="role_specific", domain="ML", resources=[
    CatalogResource("Hugging Face NLP Course", "https://huggingface.co/learn/nlp-course", "course", "Hugging Face", 2025, "free"),
    CatalogResource("spaCy 101", "https://spacy.io/usage/spacy-101", "official_docs", "Explosion AI", 2025),
], projects=["Sentiment analysis API", "Named entity recognition pipeline"])

_add("LLMs", tier="core", domain="ML", resources=[
    CatalogResource("OpenAI API Docs", "https://platform.openai.com/docs", "official_docs", "OpenAI", 2026),
    CatalogResource("Anthropic API Docs", "https://docs.anthropic.com/", "official_docs", "Anthropic", 2026),
    CatalogResource("LangChain Docs", "https://python.langchain.com/docs/", "official_docs", "LangChain", 2026),
    CatalogResource("LlamaIndex Docs", "https://docs.llamaindex.ai/", "official_docs", "LlamaIndex", 2026),
], projects=["RAG chatbot over private docs", "AI agent with tool use", "Multi-model routing system"])

_add("RAG", tier="role_specific", domain="ML", resources=[
    CatalogResource("LlamaIndex RAG Guide", "https://docs.llamaindex.ai/en/stable/", "official_docs", "LlamaIndex", 2026),
    CatalogResource("LangChain RAG Tutorial", "https://python.langchain.com/docs/tutorials/rag/", "tutorial", "LangChain", 2026),
], projects=["RAG system with vector DB + reranking", "Multi-document QA pipeline"])

_add("Computer Vision", tier="role_specific", domain="ML", resources=[
    CatalogResource("PyTorch Vision Tutorials", "https://pytorch.org/tutorials/beginner/transfer_learning_tutorial.html", "tutorial", "PyTorch", 2025),
    CatalogResource("OpenCV Documentation", "https://docs.opencv.org/", "official_docs", "OpenCV", 2025),
], projects=["Object detection model with YOLO", "Image segmentation pipeline"])

_add("MLOps", tier="role_specific", domain="ML", resources=[
    CatalogResource("MLflow Documentation", "https://mlflow.org/docs/latest/index.html", "official_docs", "MLflow", 2025),
    CatalogResource("Weights & Biases Docs", "https://docs.wandb.ai/", "official_docs", "W&B", 2025),
    CatalogResource("DVC Documentation", "https://dvc.org/doc", "official_docs", "DVC", 2025),
], certs=[
    CatalogCertification("Google Cloud Professional ML Engineer", "Google", "https://cloud.google.com/learn/certification/machine-learning-engineer", 2025, "3-6 months", "paid", "Top-tier MLOps + ML credential"),
], projects=["CI/CD pipeline for ML model", "Model registry with MLflow"])

# ────────────────────────────────────────────────────────────────────────────
# Data Engineering & Analytics
# ────────────────────────────────────────────────────────────────────────────
_add("SQL", domain="Data", resources=[
    CatalogResource("PostgreSQL Official Docs", "https://www.postgresql.org/docs/", "official_docs", "PostgreSQL", 2026),
    CatalogResource("SQLBolt Interactive Tutorial", "https://sqlbolt.com/", "tutorial", "SQLBolt", 2025, "free"),
], projects=["Analytical dashboard with complex queries", "Database schema design for e-commerce"])

_add("Apache Spark", tier="role_specific", domain="Data", resources=[
    CatalogResource("Spark Documentation", "https://spark.apache.org/docs/latest/", "official_docs", "Apache", 2025),
    CatalogResource("Databricks Academy", "https://www.databricks.com/learn", "course", "Databricks", 2025, "freemium"),
], certs=[
    CatalogCertification("Databricks Certified Data Engineer Associate", "Databricks", "https://www.databricks.com/learn/certification/data-engineer-associate", 2025, "2-3 months", "paid", "Validates Spark + lakehouse skills"),
], projects=["ETL pipeline for large dataset", "Real-time streaming with Spark Structured Streaming"])

_add("Apache Kafka", tier="role_specific", domain="Data", resources=[
    CatalogResource("Kafka Documentation", "https://kafka.apache.org/documentation/", "official_docs", "Apache", 2025),
], projects=["Event-driven microservice", "Real-time data pipeline"])

_add("Apache Airflow", tier="role_specific", domain="Data", resources=[
    CatalogResource("Airflow Documentation", "https://airflow.apache.org/docs/", "official_docs", "Apache", 2025),
], projects=["Automated data pipeline with DAGs", "Orchestrated ML training pipeline"])

_add("pandas", domain="Data", resources=[
    CatalogResource("pandas Documentation", "https://pandas.pydata.org/docs/", "official_docs", "pandas", 2026),
], projects=["Data cleaning and EDA notebook", "Automated reporting pipeline"])

_add("Data Visualization", tier="bonus", domain="Data", resources=[
    CatalogResource("Plotly Python Docs", "https://plotly.com/python/", "official_docs", "Plotly", 2025),
    CatalogResource("Tableau Public Training", "https://www.tableau.com/learn/training", "course", "Tableau/Salesforce", 2025, "free"),
], projects=["Interactive dashboard with Plotly Dash", "Tableau dashboard for public dataset"])

# ────────────────────────────────────────────────────────────────────────────
# Web Development
# ────────────────────────────────────────────────────────────────────────────
_add("React", domain="Web", resources=[
    CatalogResource("React Official Docs", "https://react.dev/learn", "official_docs", "Meta", 2026),
    CatalogResource("Full Stack Open", "https://fullstackopen.com/en/", "course", "University of Helsinki", 2025, "free"),
], projects=["Portfolio site with React + Vite", "Real-time dashboard with WebSockets"])

_add("Next.js", tier="role_specific", domain="Web", resources=[
    CatalogResource("Next.js Documentation", "https://nextjs.org/docs", "official_docs", "Vercel", 2026),
], projects=["Full-stack SaaS with Next.js App Router", "Blog with ISR"])

_add("Node.js", domain="Web", resources=[
    CatalogResource("Node.js Official Docs", "https://nodejs.org/en/docs/", "official_docs", "OpenJS Foundation", 2026),
], projects=["REST API with Express", "Real-time chat with Socket.io"])

_add("FastAPI", tier="role_specific", domain="Web", resources=[
    CatalogResource("FastAPI Official Docs", "https://fastapi.tiangolo.com/", "official_docs", "Tiangolo", 2026),
], projects=["Production API with auth + rate limiting", "ML model serving API"])

_add("Django", tier="role_specific", domain="Web", resources=[
    CatalogResource("Django Documentation", "https://docs.djangoproject.com/", "official_docs", "Django Project", 2026),
], projects=["Full-stack web app with Django REST Framework", "Admin dashboard"])

_add("GraphQL", tier="bonus", domain="Web", resources=[
    CatalogResource("GraphQL Official Learn", "https://graphql.org/learn/", "official_docs", "GraphQL Foundation", 2025),
], projects=["GraphQL API for existing REST backend"])

# ────────────────────────────────────────────────────────────────────────────
# Cloud & Infrastructure
# ────────────────────────────────────────────────────────────────────────────
_add("AWS", domain="Cloud", resources=[
    CatalogResource("AWS Documentation", "https://docs.aws.amazon.com/", "official_docs", "AWS", 2026),
    CatalogResource("AWS Skill Builder", "https://explore.skillbuilder.aws/", "course", "AWS", 2026, "freemium"),
], certs=[
    CatalogCertification("AWS Solutions Architect – Associate", "AWS", "https://aws.amazon.com/certification/certified-solutions-architect-associate/", 2025, "2-4 months", "paid", "Most popular cloud cert"),
    CatalogCertification("AWS Developer – Associate", "AWS", "https://aws.amazon.com/certification/certified-developer-associate/", 2025, "2-3 months", "paid", "Validates hands-on AWS dev skills"),
], projects=["Serverless app with Lambda + API Gateway", "Infrastructure as Code with CDK"])

_add("Google Cloud", domain="Cloud", resources=[
    CatalogResource("Google Cloud Documentation", "https://cloud.google.com/docs", "official_docs", "Google", 2026),
    CatalogResource("Google Cloud Skills Boost", "https://www.cloudskillsboost.google/", "hands_on_lab", "Google", 2026, "freemium"),
], certs=[
    CatalogCertification("Google Cloud Professional Data Engineer", "Google", "https://cloud.google.com/learn/certification/data-engineer", 2025, "3-6 months", "paid", "Strong data + cloud credential"),
    CatalogCertification("Google Cloud Associate Cloud Engineer", "Google", "https://cloud.google.com/learn/certification/cloud-engineer", 2025, "2-4 months", "paid", "Entry-level cloud cert"),
])

_add("Azure", domain="Cloud", resources=[
    CatalogResource("Microsoft Learn – Azure", "https://learn.microsoft.com/en-us/azure/", "official_docs", "Microsoft", 2026),
], certs=[
    CatalogCertification("Azure Data Scientist Associate (DP-100)", "Microsoft", "https://learn.microsoft.com/en-us/credentials/certifications/azure-data-scientist/", 2025, "2-4 months", "paid", "ML on Azure credential"),
    CatalogCertification("Azure Fundamentals (AZ-900)", "Microsoft", "https://learn.microsoft.com/en-us/credentials/certifications/azure-fundamentals/", 2025, "1-2 months", "paid", "Entry-level Azure cert"),
])

_add("Docker", domain="DevOps", resources=[
    CatalogResource("Docker Official Docs", "https://docs.docker.com/", "official_docs", "Docker", 2026),
], projects=["Multi-container app with Docker Compose", "CI/CD Docker pipeline"])

_add("Kubernetes", tier="role_specific", domain="DevOps", resources=[
    CatalogResource("Kubernetes Documentation", "https://kubernetes.io/docs/", "official_docs", "CNCF", 2026),
], certs=[
    CatalogCertification("Certified Kubernetes Administrator (CKA)", "CNCF", "https://www.cncf.io/certification/cka/", 2025, "2-4 months", "paid", "Industry gold-standard for K8s"),
], projects=["Deploy microservices on K8s cluster", "Helm chart for custom app"])

_add("Terraform", tier="role_specific", domain="DevOps", resources=[
    CatalogResource("Terraform Documentation", "https://developer.hashicorp.com/terraform/docs", "official_docs", "HashiCorp", 2026),
], certs=[
    CatalogCertification("HashiCorp Terraform Associate", "HashiCorp", "https://www.hashicorp.com/certification/terraform-associate", 2025, "1-3 months", "paid", "IaC certification"),
], projects=["Multi-cloud infra with Terraform modules"])

_add("CI/CD", tier="bonus", domain="DevOps", resources=[
    CatalogResource("GitHub Actions Docs", "https://docs.github.com/en/actions", "official_docs", "GitHub", 2026),
    CatalogResource("GitLab CI/CD Docs", "https://docs.gitlab.com/ee/ci/", "official_docs", "GitLab", 2026),
], projects=["Automated test + deploy pipeline", "Multi-stage CI with caching"])

_add("Git", domain="DevOps", resources=[
    CatalogResource("Pro Git Book", "https://git-scm.com/book/en/v2", "official_docs", "Git", 2025),
], projects=["Open-source contribution", "Monorepo management"])

# ────────────────────────────────────────────────────────────────────────────
# Data Science & Statistics
# ────────────────────────────────────────────────────────────────────────────
_add("Statistics", domain="Data Science", resources=[
    CatalogResource("Khan Academy – Statistics", "https://www.khanacademy.org/math/statistics-probability", "course", "Khan Academy", 2025, "free"),
    CatalogResource("Statistical Learning (Stanford Online)", "https://www.edx.org/learn/statistics/stanford-university-statistical-learning", "course", "edX / Stanford", 2025, "freemium"),
])

_add("A/B Testing", tier="role_specific", domain="Data Science", resources=[
    CatalogResource("Google Optimize Guide (GA4)", "https://support.google.com/analytics/answer/9212670", "official_docs", "Google", 2025),
], projects=["A/B testing framework for web features"])

# ────────────────────────────────────────────────────────────────────────────
# Security & Other
# ────────────────────────────────────────────────────────────────────────────
_add("Cybersecurity", domain="Security", resources=[
    CatalogResource("OWASP Top 10", "https://owasp.org/www-project-top-ten/", "official_docs", "OWASP", 2025),
], certs=[
    CatalogCertification("CompTIA Security+", "CompTIA", "https://www.comptia.org/certifications/security", 2025, "2-4 months", "paid", "Baseline security certification"),
])

_add("System Design", tier="bonus", domain="Engineering", resources=[
    CatalogResource("System Design Primer (GitHub)", "https://github.com/donnemartin/system-design-primer", "tutorial", "GitHub Community", 2025, "free"),
], projects=["Design a URL shortener", "Design a distributed cache"])


# ─── Lookup helpers ──────────────────────────────────────────────────────────

def lookup_skill(skill_name: str) -> Optional[CatalogSkillEntry]:
    """Find a skill entry in the catalog (case-insensitive, fuzzy-alias match)."""
    key = skill_name.lower().strip()
    if key in SKILLS_CATALOG:
        return SKILLS_CATALOG[key]
    # Try common aliases
    ALIASES: Dict[str, str] = {
        "nlp": "natural language processing",
        "ml": "machine learning",
        "dl": "deep learning",
        "cv": "computer vision",
        "k8s": "kubernetes",
        "tf": "deep learning",
        "gcp": "google cloud",
        "amazon web services": "aws",
        "microsoft azure": "azure",
        "js": "javascript",
        "ts": "typescript",
        "postgres": "sql",
        "postgresql": "sql",
        "mysql": "sql",
        "mongo": "sql",
        "mongodb": "sql",
        "pyspark": "apache spark",
        "retrieval augmented generation": "rag",
        "large language models": "llms",
        "llm": "llms",
        "genai": "llms",
        "generative ai": "llms",
        "prompt engineering": "llms",
        "langchain": "llms",
        "llamaindex": "rag",
        "transformers": "deep learning",
        "hugging face": "natural language processing",
        "huggingface": "natural language processing",
        "scikit-learn": "machine learning",
        "sklearn": "machine learning",
        "numpy": "python",
        "scipy": "python",
        "flask": "fastapi",
        "express": "node.js",
        "vue": "react",
        "angular": "react",
        "svelte": "react",
        "devops": "ci/cd",
        "jenkins": "ci/cd",
        "iac": "terraform",
        "cloudformation": "terraform",
        "information retrieval": "rag",
    }
    aliased = ALIASES.get(key)
    if aliased and aliased in SKILLS_CATALOG:
        return SKILLS_CATALOG[aliased]
    return None


def lookup_skills_batch(skill_names: List[str]) -> Dict[str, Optional[CatalogSkillEntry]]:
    """Look up multiple skills at once."""
    return {s: lookup_skill(s) for s in skill_names}


def is_credible_url(url: str) -> bool:
    """Check if a URL domain is in the credible whitelist."""
    if not url:
        return False
    try:
        from urllib.parse import urlparse
        domain = urlparse(url).netloc.lower().lstrip("www.")
        # Check exact match or suffix match (e.g. sub.domain.com → domain.com)
        for credible in CREDIBLE_DOMAINS:
            if domain == credible or domain.endswith("." + credible):
                return True
        return False
    except Exception:
        return False


def get_all_certifications() -> List[CatalogCertification]:
    """Return all certifications across all skills."""
    seen = set()
    certs = []
    for entry in SKILLS_CATALOG.values():
        for c in entry.certifications:
            if c.name not in seen:
                seen.add(c.name)
                certs.append(c)
    return certs
