"""
Deterministic ATS and Skills Scorer
Pure algorithmic scoring without any LLM/API calls.
"""

import re
from typing import Dict, List, Any, Tuple, Optional, Set
from collections import Counter
from dataclasses import dataclass, field


# Common section headers (variants for robust detection)
SECTION_HEADERS = {
    "experience": [
        "experience",
        "employment",
        "work experience",
        "professional experience",
        "work history",
        "employment history",
        "professional background",
        "career history",
        "work exp",
        "exp",
    ],
    "education": [
        "education",
        "academic",
        "qualifications",
        "academic background",
        "educational background",
        "education & qualifications",
        "academic history",
    ],
    "skills": [
        "skills",
        "technical skills",
        "core competencies",
        "competencies",
        "key skills",
        "skillset",
        "technologies",
        "technical competencies",
        "proficiencies",
        "tech skills",
        "technical proficiency",
    ],
    "summary": [
        "summary",
        "profile",
        "objective",
        "professional summary",
        "career summary",
        "executive summary",
        "about",
        "professional profile",
        "career objective",
    ],
    "projects": [
        "projects",
        "personal projects",
        "project experience",
        "key projects",
        "notable projects",
        "project work",
        "portfolio",
    ],
    "certifications": [
        "certifications",
        "certificates",
        "licenses",
        "certifications & licenses",
        "professional certifications",
        "certification",
    ],
    "contact": ["contact", "contact info", "contact information"],
}

# Tech/skills patterns for extraction
TECH_PATTERNS = [
    r"\b(Python|Java|JavaScript|TypeScript|C\+\+|C#|Go|Rust|Scala|Kotlin|Swift|Perl|Ruby|PHP)\b",
    r"\b(React|Vue|Angular|Node\.js|Express|Django|Flask|Spring|Laravel|Rails|ASP\.NET)\b",
    r"\b(AWS|Azure|GCP|Docker|Kubernetes|OpenShift|Heroku)\b",
    r"\b(SQL|MySQL|PostgreSQL|MongoDB|Redis|Elasticsearch|Cassandra|Oracle)\b",
    r"\b(Git|Jira|Confluence|Jenkins|CircleCI|Travis|GitHub|GitLab)\b",
    r"\b(REST|GraphQL|gRPC|WebSocket|OAuth|SAML)\b",
    r"\b(Agile|Scrum|Kanban|JIRA|TDD|BDD|CI/CD|DevOps|MLOps)\b",
    r"\b(Machine Learning|Deep Learning|NLP|Computer Vision|AI|MLOps)\b",
    r"\b(Tableau|Power BI|Excel|SQL|NoSQL|Hadoop|Spark)\b",
]

# Action verbs for resume strength
STRONG_VERBS = [
    "achieved",
    "built",
    "created",
    "designed",
    "developed",
    "directed",
    "established",
    "executed",
    "implemented",
    "improved",
    "increased",
    "led",
    "managed",
    "optimized",
    "orchestrated",
    "pioneered",
    "reduced",
    "resolved",
    "spearheaded",
    "streamlined",
    "transformed",
    "delivered",
    "launched",
    "generated",
    "grew",
    "saved",
    "automated",
]

WEAK_VERBS = [
    "assisted",
    "helped",
    "involved",
    "participated",
    "responsible for",
    "worked on",
    "task",
    "duties",
    "functions",
    "role",
    "job",
]

# Stopwords to filter
STOPWORDS = {
    "a",
    "an",
    "the",
    "and",
    "or",
    "but",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "being",
    "have",
    "has",
    "had",
    "do",
    "does",
    "did",
    "will",
    "would",
    "could",
    "should",
    "may",
    "might",
    "must",
    "shall",
    "can",
    "need",
    "dare",
    "ought",
    "used",
    "to",
    "of",
    "in",
    "for",
    "on",
    "with",
    "at",
    "by",
    "from",
    "as",
    "into",
    "through",
    "during",
    "before",
    "after",
    "above",
    "below",
    "between",
    "under",
    "again",
    "further",
    "then",
    "once",
    "here",
    "there",
    "when",
    "where",
    "why",
    "how",
    "all",
    "each",
    "few",
    "more",
    "most",
    "other",
    "some",
    "such",
    "no",
    "nor",
    "not",
    "only",
    "own",
    "same",
    "so",
    "than",
    "too",
    "very",
    "just",
    "also",
    "now",
    "about",
    "who",
    "what",
    "which",
    "this",
    "that",
    "these",
    "those",
    "am",
    "your",
    "you",
    "i",
    "my",
}

# =============================================================================
# INDUSTRY KEYWORD BUCKETS
# =============================================================================
# These drive the "Missing Keywords" shown on the resume rating page.
# Each bucket has three tiers:
#   critical  → must-have keywords, shown as "High" priority
#   high      → strongly recommended, shown as "Medium" priority
#   emerging  → growing demand, shown as "Emerging" priority
#
# UPDATE CADENCE: Review and update every 4-6 weeks to reflect current
# job market demand. No logic changes needed — just edit the keyword lists.
#
# TO ADD A NEW BUCKET:
#   1. Add the bucket dict below
#   2. Add bucket detection signals in rating_service.py → _infer_industry_bucket()
# =============================================================================
INDUSTRY_KEYWORDS = {
    "software_engineer": {
        "critical": [
            "python", "java", "javascript", "typescript",
            "c++", "go", "rust", "react",
            "node.js", "sql", "git", "docker",
            "kubernetes", "aws", "rest api", "microservices",
            "ci/cd", "agile", "system design", "data structures",
        ],
        "high": [
            "graphql", "redis", "postgresql", "mongodb",
            "terraform", "jenkins", "linux", "object-oriented programming",
            "test-driven development", "unit testing", "code review", "design patterns",
            "spring boot", "django", "flask", "vue.js",
            "angular", "kafka", "elasticsearch", "scrum",
        ],
        "emerging": [
            "generative ai", "llm", "langchain", "rust",
            "webassembly", "copilot", "platform engineering", "observability",
            "opentelemetry", "ai-assisted development",
        ],
    },
    "backend_developer": {
        "critical": [
            "python", "java", "node.js", "go",
            "c#", "sql", "rest api", "postgresql",
            "mongodb", "redis", "docker", "kubernetes",
            "microservices", "git", "aws", "linux",
            "api design", "database design", "authentication", "ci/cd",
        ],
        "high": [
            "graphql", "grpc", "rabbitmq", "kafka",
            "nginx", "spring boot", "django", "express.js",
            "fastapi", "elasticsearch", "terraform", "serverless",
            "oauth 2.0", "jwt", "caching strategies", "load balancing",
            "message queues", "orm", "database optimization", "horizontal scaling",
        ],
        "emerging": [
            "rust", "event-driven architecture", "service mesh", "opentelemetry",
            "platform engineering", "ai integration", "vector databases", "edge computing",
            "webassembly", "zero-trust architecture",
        ],
    },
    "frontend_developer": {
        "critical": [
            "javascript", "typescript", "react", "html",
            "css", "responsive design", "git", "rest api",
            "webpack", "npm", "vue.js", "angular",
            "next.js", "tailwind css", "sass", "state management",
            "redux", "accessibility", "cross-browser compatibility", "component-based architecture",
        ],
        "high": [
            "graphql", "jest", "cypress", "storybook",
            "figma", "performance optimization", "seo", "progressive web apps",
            "web components", "css-in-js", "design systems", "server-side rendering",
            "static site generation", "vite", "react native", "web accessibility",
            "a/b testing", "animation", "svelte", "micro-frontends",
        ],
        "emerging": [
            "webassembly", "edge rendering", "ai-powered ui", "view transitions api",
            "signals", "qwik", "astro", "htmx",
            "server components", "design tokens",
        ],
    },
    "full_stack_developer": {
        "critical": [
            "javascript", "typescript", "react", "node.js",
            "python", "sql", "rest api", "html",
            "css", "git", "docker", "postgresql",
            "mongodb", "aws", "next.js", "express.js",
            "authentication", "responsive design", "agile", "ci/cd",
        ],
        "high": [
            "graphql", "redis", "kubernetes", "terraform",
            "django", "vue.js", "angular", "tailwind css",
            "prisma", "orm", "jest", "cypress",
            "serverless", "firebase", "oauth 2.0", "websockets",
            "microservices", "caching", "nginx", "database design",
        ],
        "emerging": [
            "generative ai", "ai integration", "edge functions", "t3 stack",
            "turborepo", "server components", "ai-assisted development", "platform engineering",
            "webassembly", "real-time collaboration",
        ],
    },
    "software_architect": {
        "critical": [
            "system design", "microservices", "cloud architecture", "aws",
            "azure", "design patterns", "scalability", "api design",
            "distributed systems", "docker", "kubernetes", "security architecture",
            "event-driven architecture", "high availability", "technical leadership", "database architecture",
            "rest api", "ci/cd", "infrastructure as code", "performance optimization",
        ],
        "high": [
            "domain-driven design", "cqrs", "service mesh", "terraform",
            "kafka", "grpc", "fault tolerance", "disaster recovery",
            "data modeling", "compliance", "cost optimization", "serverless",
            "api gateway", "stakeholder management", "solution architecture", "enterprise integration",
            "oauth 2.0", "load balancing", "monitoring", "technical documentation",
        ],
        "emerging": [
            "ai architecture", "vector databases", "platform engineering", "zero-trust security",
            "agentic ai", "rag architecture", "opentelemetry", "ebpf",
            "green computing", "sustainability architecture",
        ],
    },
    "engineering_manager": {
        "critical": [
            "team leadership", "agile", "scrum", "project management",
            "people management", "technical strategy", "hiring", "performance management",
            "cross-functional collaboration", "software development lifecycle", "sprint planning", "stakeholder management",
            "mentoring", "roadmap planning", "resource allocation", "risk management",
            "code review", "architecture decisions", "incident management", "okrs",
        ],
        "high": [
            "kanban", "jira", "talent development", "budget management",
            "vendor management", "change management", "technical debt", "process improvement",
            "remote team management", "conflict resolution", "diversity and inclusion", "retention strategies",
            "career development", "release management", "sla management", "on-call rotation",
            "technical writing", "executive communication", "data-driven decisions", "capacity planning",
        ],
        "emerging": [
            "ai integration strategy", "platform engineering", "developer experience", "engineering productivity",
            "devex metrics", "generative ai adoption", "team topologies", "inner source",
            "sustainable pace", "distributed team leadership",
        ],
    },
    "devops_engineer": {
        "critical": [
            "docker", "kubernetes", "terraform", "aws",
            "ci/cd", "linux", "python", "bash",
            "jenkins", "ansible", "git", "infrastructure as code",
            "monitoring", "prometheus", "grafana", "cloud architecture",
            "nginx", "helm", "automation", "azure",
        ],
        "high": [
            "argocd", "github actions", "gitlab ci", "cloudformation",
            "puppet", "chef", "elk stack", "datadog",
            "pagerduty", "service mesh", "istio", "security scanning",
            "load balancing", "dns management", "ssl/tls", "container orchestration",
            "configuration management", "disaster recovery", "gcp", "cost optimization",
        ],
        "emerging": [
            "platform engineering", "gitops", "opentelemetry", "ebpf",
            "crossplane", "backstage", "internal developer platform", "ai-ops",
            "policy as code", "green ops",
        ],
    },
    "devsecops": {
        "critical": [
            "sast", "dast", "ci/cd security", "docker",
            "kubernetes", "terraform", "aws security", "vulnerability management",
            "security automation", "python", "bash", "linux",
            "iam", "compliance", "incident response", "threat modeling",
            "penetration testing", "owasp", "git", "infrastructure as code",
        ],
        "high": [
            "sonarqube", "snyk", "aqua security", "trivy",
            "hashicorp vault", "secrets management", "container security", "sca",
            "rbac", "siem", "splunk", "nist",
            "soc 2", "iso 27001", "hipaa", "gdpr",
            "zero trust", "network security", "encryption", "secure coding",
        ],
        "emerging": [
            "supply chain security", "sbom", "sigstore", "cosign",
            "policy as code", "opa", "ai-powered security", "cloud-native security",
            "runtime security", "shift-left security",
        ],
    },
    "cybersecurity_analyst": {
        "critical": [
            "siem", "incident response", "threat detection", "vulnerability assessment",
            "firewall management", "network security", "penetration testing", "security monitoring",
            "malware analysis", "risk assessment", "compliance", "iam",
            "encryption", "ids/ips", "security operations center", "python",
            "linux", "security frameworks", "nist", "iso 27001",
        ],
        "high": [
            "splunk", "crowdstrike", "sentinel", "wireshark",
            "metasploit", "burp suite", "osint", "digital forensics",
            "endpoint detection", "cloud security", "aws security", "azure security",
            "pci dss", "hipaa", "gdpr", "phishing analysis",
            "security awareness training", "log analysis", "threat intelligence", "security auditing",
        ],
        "emerging": [
            "ai-powered threat detection", "soar", "xdr", "zero trust architecture",
            "cloud-native security", "devsecops", "ot security", "quantum-safe cryptography",
            "attack surface management", "threat hunting",
        ],
    },
    "qa_engineer": {
        "critical": [
            "test automation", "selenium", "pytest", "jest",
            "manual testing", "test planning", "bug tracking", "jira",
            "api testing", "regression testing", "ci/cd", "agile",
            "test cases", "quality assurance", "postman", "performance testing",
            "sql", "git", "black-box testing", "white-box testing",
        ],
        "high": [
            "cypress", "playwright", "appium", "jmeter",
            "load testing", "test-driven development", "behavior-driven development", "cucumber",
            "rest assured", "security testing", "accessibility testing", "mobile testing",
            "cross-browser testing", "test management", "defect lifecycle", "smoke testing",
            "integration testing", "end-to-end testing", "testng", "continuous testing",
        ],
        "emerging": [
            "ai-powered testing", "visual regression testing", "chaos engineering", "contract testing",
            "shift-left testing", "test observability", "codeless automation", "generative ai for testing",
            "k6", "artillery",
        ],
    },
    "ai_engineer": {
        "critical": [
            "python", "pytorch", "tensorflow", "deep learning",
            "natural language processing", "computer vision", "llm", "transformer architecture",
            "machine learning", "neural networks", "hugging face", "fine-tuning",
            "prompt engineering", "rag", "langchain", "openai api",
            "aws", "docker", "git", "data preprocessing",
        ],
        "high": [
            "mlops", "model deployment", "onnx", "triton inference server",
            "cuda", "gpu computing", "a/b testing", "evaluation metrics",
            "embeddings", "vector databases", "pinecone", "weaviate",
            "distributed training", "model optimization", "reinforcement learning", "gans",
            "diffusion models", "fastapi", "kubernetes", "experiment tracking",
        ],
        "emerging": [
            "agentic ai", "multi-modal models", "mixture of experts", "ai safety",
            "responsible ai", "rlhf", "synthetic data generation", "ai governance",
            "edge ai", "neuromorphic computing",
        ],
    },
    "machine_learning_engineer": {
        "critical": [
            "python", "scikit-learn", "pytorch", "tensorflow",
            "machine learning", "deep learning", "feature engineering", "model training",
            "model evaluation", "data pipelines", "sql", "pandas",
            "numpy", "aws", "docker", "git",
            "statistics", "supervised learning", "unsupervised learning", "nlp",
        ],
        "high": [
            "xgboost", "random forest", "neural networks", "mlflow",
            "kubeflow", "airflow", "spark", "data preprocessing",
            "cross-validation", "hyperparameter tuning", "a/b testing", "recommendation systems",
            "time series", "computer vision", "model serving", "kubernetes",
            "gcp", "azure ml", "sagemaker", "experiment tracking",
        ],
        "emerging": [
            "llm fine-tuning", "rag", "vector databases", "foundation models",
            "federated learning", "mlops automation", "responsible ai", "model monitoring",
            "edge ml", "synthetic data",
        ],
    },
    "mlops_engineer": {
        "critical": [
            "mlflow", "kubeflow", "docker", "kubernetes",
            "ci/cd", "model deployment", "python", "aws",
            "terraform", "airflow", "model serving", "monitoring",
            "prometheus", "grafana", "data pipelines", "git",
            "linux", "infrastructure as code", "sagemaker", "model versioning",
        ],
        "high": [
            "tensorflow serving", "torchserve", "triton inference server", "seldon core",
            "github actions", "gitlab ci", "jenkins", "gcp",
            "azure ml", "distributed training", "feature store", "data versioning",
            "dvc", "experiment tracking", "helm", "argocd",
            "model monitoring", "data drift detection", "cost optimization", "api deployment",
        ],
        "emerging": [
            "llmops", "foundation model serving", "vector database ops", "ai gateway",
            "model mesh", "gpu orchestration", "responsible ai pipelines", "platform engineering for ml",
            "real-time inference optimization", "automated retraining",
        ],
    },
    "data_scientist": {
        "critical": [
            "python", "machine learning", "statistics", "sql",
            "pandas", "numpy", "scikit-learn", "data visualization",
            "jupyter", "deep learning", "feature engineering", "hypothesis testing",
            "regression", "classification", "a/b testing", "r",
            "data analysis", "predictive modeling", "tensorflow", "pytorch",
        ],
        "high": [
            "nlp", "computer vision", "xgboost", "random forest",
            "time series analysis", "clustering", "dimensionality reduction", "spark",
            "tableau", "power bi", "aws", "gcp",
            "bayesian methods", "causal inference", "recommendation systems", "data wrangling",
            "etl", "git", "docker", "experiment design",
        ],
        "emerging": [
            "llm applications", "generative ai", "rag", "causal ml",
            "automated ml", "responsible ai", "synthetic data", "mlops",
            "foundation models", "ai product analytics",
        ],
    },
    "data_analyst": {
        "critical": [
            "sql", "python", "excel", "data visualization",
            "tableau", "power bi", "data analysis", "statistics",
            "reporting", "dashboard development", "data cleaning", "pandas",
            "business intelligence", "google analytics", "a/b testing", "etl",
            "data modeling", "kpi tracking", "trend analysis", "stakeholder communication",
        ],
        "high": [
            "r", "looker", "google data studio", "dax",
            "pivot tables", "vlookup", "statistical analysis", "regression analysis",
            "data warehousing", "snowflake", "bigquery", "redshift",
            "jupyter", "matplotlib", "seaborn", "data quality",
            "requirements gathering", "presentation skills", "jira", "agile",
        ],
        "emerging": [
            "dbt", "generative ai for analytics", "natural language querying", "augmented analytics",
            "data governance", "real-time analytics", "embedded analytics", "data storytelling",
            "self-service analytics", "reverse etl",
        ],
    },
    "data_engineer": {
        "critical": [
            "python", "sql", "spark", "airflow",
            "aws", "etl", "data pipelines", "kafka",
            "snowflake", "docker", "data modeling", "data warehousing",
            "postgresql", "redshift", "bigquery", "databricks",
            "git", "linux", "terraform", "data lake",
        ],
        "high": [
            "dbt", "presto", "hive", "flink",
            "kinesis", "delta lake", "iceberg", "data quality",
            "great expectations", "data governance", "schema design", "parquet",
            "avro", "kubernetes", "ci/cd", "gcp",
            "azure data factory", "data catalog", "rest api", "orchestration",
        ],
        "emerging": [
            "data mesh", "lakehouse architecture", "real-time streaming", "vector databases",
            "ai data pipelines", "data contracts", "open table formats", "data observability",
            "declarative data pipelines", "feature engineering platforms",
        ],
    },
    "bi_analyst": {
        "critical": [
            "power bi", "tableau", "sql", "data visualization",
            "dashboard development", "reporting", "excel", "data modeling",
            "kpi development", "business intelligence", "data analysis", "etl",
            "data warehousing", "stakeholder management", "requirements gathering", "dax",
            "snowflake", "trend analysis", "data quality", "presentation skills",
        ],
        "high": [
            "looker", "qlik", "ssrs", "ssis",
            "ssas", "python", "r", "bigquery",
            "redshift", "azure synapse", "dimensional modeling", "star schema",
            "data cleansing", "performance metrics", "forecasting", "statistical analysis",
            "data integration", "agile", "data governance", "business acumen",
        ],
        "emerging": [
            "augmented analytics", "natural language querying", "ai-powered insights", "embedded analytics",
            "self-service bi", "real-time dashboards", "dbt", "semantic models",
            "data storytelling", "reverse etl",
        ],
    },
    "android_developer": {
        "critical": [
            "kotlin", "java", "android sdk", "jetpack compose",
            "android studio", "material design", "rest api", "mvvm",
            "room database", "coroutines", "git", "gradle",
            "firebase", "google play store", "xml layouts", "unit testing",
            "dependency injection", "hilt", "retrofit", "lifecycle components",
        ],
        "high": [
            "dagger", "rxjava", "navigation component", "work manager",
            "data binding", "clean architecture", "multi-module", "ci/cd",
            "espresso", "mockito", "proguard", "performance optimization",
            "accessibility", "push notifications", "analytics", "crashlytics",
            "in-app purchases", "offline storage", "bluetooth", "camera api",
        ],
        "emerging": [
            "kotlin multiplatform", "compose multiplatform", "ai on-device", "ml kit",
            "foldable devices", "wear os", "edge computing", "app clips",
            "dynamic features", "baseline profiles",
        ],
    },
    "ios_developer": {
        "critical": [
            "swift", "swiftui", "uikit", "xcode",
            "cocoapods", "core data", "rest api", "mvvm",
            "combine", "auto layout", "git", "app store",
            "storyboard", "unit testing", "xctest", "push notifications",
            "urlsession", "grand central dispatch", "protocol-oriented programming", "swift package manager",
        ],
        "high": [
            "objective-c", "core animation", "core graphics", "arkit",
            "core ml", "cloudkit", "ci/cd", "fastlane",
            "instruments", "accessibility", "in-app purchases", "widgetkit",
            "app clips", "core location", "avfoundation", "realm",
            "clean architecture", "coordinator pattern", "rxswift", "snapshot testing",
        ],
        "emerging": [
            "visionos", "swift concurrency", "swiftdata", "observation framework",
            "ai on-device", "spatial computing", "app intents", "tipkit",
            "swift macros", "interactive widgets",
        ],
    },
    "game_developer": {
        "critical": [
            "unity", "unreal engine", "c#", "c++",
            "gameplay programming", "game physics", "3d mathematics", "shader programming",
            "game design", "version control", "git", "optimization",
            "profiling", "scripting", "ai programming", "animation systems",
            "collision detection", "game loops", "level design", "asset management",
        ],
        "high": [
            "blueprints", "hlsl", "glsl", "vulkan",
            "opengl", "directx", "multiplayer", "networking",
            "photon", "perforce", "agile", "ui/ux",
            "audio integration", "procedural generation", "pathfinding", "state machines",
            "memory management", "multithreading", "cross-platform", "build pipeline",
        ],
        "emerging": [
            "ar/vr development", "ray tracing", "nanite", "lumen",
            "ue5", "metaverse", "cloud gaming", "ai npc behavior",
            "procedural content generation", "live service games",
        ],
    },
    "server_side_game_developer": {
        "critical": [
            "c++", "c#", "go", "python",
            "game server architecture", "multiplayer networking", "distributed systems", "database design",
            "concurrency", "tcp/udp", "matchmaking", "load balancing",
            "docker", "kubernetes", "redis", "sql",
            "nosql", "api design", "real-time systems", "scalability",
        ],
        "high": [
            "grpc", "protobuf", "rabbitmq", "kafka",
            "aws gamelift", "playfab", "nakama", "photon server",
            "cloud architecture", "monitoring", "logging", "anti-cheat",
            "session management", "leaderboards", "inventory systems", "microservices",
            "ci/cd", "linux", "performance tuning", "caching",
        ],
        "emerging": [
            "edge computing", "serverless game backends", "ai-driven matchmaking", "cloud-native gaming",
            "cross-platform play", "webrtc", "websocket optimization", "live ops infrastructure",
            "player analytics", "blockchain gaming backend",
        ],
    },
    "blockchain_developer": {
        "critical": [
            "solidity", "ethereum", "smart contracts", "web3.js",
            "ethers.js", "hardhat", "truffle", "evm",
            "defi", "token standards", "erc-20", "erc-721",
            "cryptography", "distributed ledger", "consensus mechanisms", "javascript",
            "typescript", "git", "node.js", "rest api",
        ],
        "high": [
            "rust", "solana", "polkadot", "cosmos",
            "hyperledger", "ipfs", "the graph", "chainlink",
            "openzeppelin", "foundry", "security auditing", "gas optimization",
            "layer 2", "rollups", "decentralized identity", "nft",
            "dao", "metamask", "wallet integration", "subgraph",
        ],
        "emerging": [
            "zero-knowledge proofs", "zk-rollups", "account abstraction", "cross-chain bridges",
            "depin", "real-world assets", "modular blockchain", "ai and blockchain",
            "intent-based architecture", "mev protection",
        ],
    },
    "creative_designer": {
        "critical": [
            "figma", "adobe photoshop", "adobe illustrator", "adobe indesign",
            "typography", "color theory", "brand identity", "visual design",
            "ui design", "ux design", "wireframing", "prototyping",
            "design systems", "responsive design", "adobe creative suite", "canva",
            "logo design", "layout design", "composition", "user research",
        ],
        "high": [
            "after effects", "motion graphics", "adobe xd", "sketch",
            "invision", "zeplin", "framer", "procreate",
            "3d design", "blender", "social media design", "packaging design",
            "brand guidelines", "design thinking", "accessibility", "usability testing",
            "storyboarding", "illustration", "icon design", "infographic design",
        ],
        "emerging": [
            "ai-generated art", "midjourney", "stable diffusion", "generative design",
            "spline 3d", "lottie animations", "design ops", "variable fonts",
            "spatial design", "ar/vr design",
        ],
    },
    "graphic_designer": {
        "critical": [
            "adobe photoshop", "adobe illustrator", "adobe indesign", "typography",
            "color theory", "layout design", "brand identity", "visual communication",
            "print design", "digital design", "logo design", "composition",
            "creative direction", "design principles", "vector graphics", "image editing",
            "packaging design", "marketing collateral", "presentation design", "adobe creative suite",
        ],
        "high": [
            "figma", "canva", "after effects", "motion graphics",
            "social media design", "web design", "ui design", "brand guidelines",
            "photography", "illustration", "infographic design", "editorial design",
            "prepress", "color management", "storyboarding", "sketch",
            "procreate", "blender", "3d design", "responsive design",
        ],
        "emerging": [
            "ai-generated art", "midjourney", "stable diffusion", "generative design",
            "ar/vr design", "motion design", "variable fonts", "design systems",
            "nft art", "sustainable design",
        ],
    },
    "product_manager": {
        "critical": [
            "product strategy", "roadmap planning", "user stories", "agile",
            "scrum", "stakeholder management", "prioritization", "product analytics",
            "a/b testing", "market research", "competitive analysis", "requirements gathering",
            "product lifecycle", "okrs", "kpis", "go-to-market strategy",
            "data-driven decisions", "user research", "mvp", "sprint planning",
        ],
        "high": [
            "jira", "confluence", "product-led growth", "pricing strategy",
            "customer journey mapping", "sql", "amplitude", "mixpanel",
            "figma", "wireframing", "kanban", "release management",
            "feature flagging", "customer feedback", "retention analysis", "cohort analysis",
            "revenue optimization", "platform strategy", "api strategy", "technical product management",
        ],
        "emerging": [
            "ai product management", "generative ai integration", "product-led ai", "plg",
            "product ops", "growth loops", "ai analytics", "ethical ai products",
            "sustainability metrics", "digital twins",
        ],
    },
    "project_manager": {
        "critical": [
            "project planning", "agile", "scrum", "waterfall",
            "risk management", "budget management", "stakeholder management", "resource allocation",
            "timeline management", "jira", "ms project", "pmp",
            "scope management", "project lifecycle", "team leadership", "communication",
            "status reporting", "deliverable tracking", "change management", "cross-functional teams",
        ],
        "high": [
            "kanban", "prince2", "lean", "six sigma",
            "confluence", "asana", "monday.com", "smartsheet",
            "earned value management", "gantt charts", "wbs", "vendor management",
            "procurement", "sla management", "quality management", "issue tracking",
            "conflict resolution", "executive reporting", "program management", "pmo",
        ],
        "emerging": [
            "ai project management", "predictive analytics", "hybrid methodology", "okrs",
            "product-oriented delivery", "sustainable project management", "remote team management", "no-code tools",
            "automation", "data-driven pm",
        ],
    },
    "technical_writer": {
        "critical": [
            "technical documentation", "api documentation", "user guides", "markdown",
            "content management", "information architecture", "style guides", "release notes",
            "knowledge base", "technical writing", "docs-as-code", "git",
            "jira", "confluence", "editing", "proofreading",
            "audience analysis", "tutorials", "how-to guides", "documentation strategy",
        ],
        "high": [
            "swagger", "openapi", "dita", "xml",
            "readme", "docusaurus", "mkdocs", "sphinx",
            "html", "css", "screenshots", "diagrams",
            "lucidchart", "mermaid", "accessibility", "localization",
            "content strategy", "seo", "video tutorials", "developer documentation",
        ],
        "emerging": [
            "ai-assisted writing", "generative ai for docs", "interactive documentation", "api-first documentation",
            "docs-as-product", "developer experience writing", "chatbot documentation", "documentation analytics",
            "continuous documentation", "ai content review",
        ],
    },
    "developer_relations": {
        "critical": [
            "developer advocacy", "community management", "technical content", "public speaking",
            "technical writing", "api documentation", "sdk", "developer experience",
            "open source", "event management", "hackathons", "workshops",
            "social media", "developer onboarding", "feedback loops", "product feedback",
            "javascript", "python", "git", "community engagement",
        ],
        "high": [
            "conference speaking", "blog writing", "video content", "youtube",
            "twitch", "discord management", "slack community", "github",
            "sample applications", "tutorials", "developer programs", "partner relations",
            "metrics", "analytics", "growth hacking", "cross-functional collaboration",
            "stakeholder management", "technical demos", "webinars", "ambassador programs",
        ],
        "emerging": [
            "ai developer tools", "generative ai advocacy", "developer experience metrics", "community-led growth",
            "ai-powered community", "devrel ops", "measurement frameworks", "developer journey analytics",
            "ecosystem partnerships", "localization",
        ],
    },
    "marketing_manager": {
        "critical": [
            "digital marketing", "seo", "sem", "google analytics",
            "social media marketing", "content marketing", "email marketing", "marketing automation",
            "hubspot", "brand management", "campaign management", "market research",
            "ppc", "conversion optimization", "marketing strategy", "kpis",
            "roi analysis", "crm", "a/b testing", "lead generation",
        ],
        "high": [
            "google ads", "facebook ads", "linkedin marketing", "mailchimp",
            "salesforce", "marketo", "wordpress", "copywriting",
            "public relations", "influencer marketing", "video marketing", "marketing analytics",
            "customer segmentation", "brand positioning", "event marketing", "partnerships",
            "affiliate marketing", "landing pages", "funnel optimization", "ux writing",
        ],
        "emerging": [
            "ai-powered marketing", "generative ai content", "marketing mix modeling", "first-party data strategy",
            "privacy-first marketing", "conversational marketing", "account-based marketing", "predictive analytics",
            "voice search optimization", "sustainability marketing",
        ],
    },
    "sales_manager": {
        "critical": [
            "sales strategy", "crm", "salesforce", "pipeline management",
            "revenue growth", "b2b sales", "b2c sales", "account management",
            "lead generation", "negotiation", "closing deals", "sales forecasting",
            "team leadership", "quota management", "customer relationship management", "territory management",
            "sales analytics", "cold calling", "prospecting", "kpi tracking",
        ],
        "high": [
            "hubspot", "linkedin sales navigator", "outreach", "solution selling",
            "consultative selling", "contract negotiation", "proposal writing", "cross-selling",
            "upselling", "channel sales", "partner management", "sales enablement",
            "training and coaching", "presentation skills", "objection handling", "customer success",
            "market analysis", "competitive intelligence", "revenue operations", "sales automation",
        ],
        "emerging": [
            "ai sales tools", "conversational ai", "predictive lead scoring", "revenue intelligence",
            "sales engagement platforms", "product-led sales", "social selling", "intent data",
            "ai-powered forecasting", "digital sales rooms",
        ],
    },
    "consultant": {
        "critical": [
            "management consulting", "strategy", "business analysis", "stakeholder management",
            "project management", "data analysis", "powerpoint", "excel",
            "financial modeling", "market research", "competitive analysis", "problem solving",
            "process improvement", "change management", "client relationship management", "requirements gathering",
            "risk assessment", "presentation skills", "cross-functional collaboration", "roi analysis",
        ],
        "high": [
            "lean", "six sigma", "agile", "erp",
            "sap", "salesforce", "tableau", "sql",
            "business process reengineering", "organizational design", "vendor management", "due diligence",
            "benchmarking", "kpi development", "governance", "digital transformation",
            "cost optimization", "workshop facilitation", "executive communication", "thought leadership",
        ],
        "emerging": [
            "ai consulting", "generative ai strategy", "data-driven consulting", "esg consulting",
            "sustainability strategy", "automation consulting", "digital twin consulting", "innovation management",
            "platform strategy", "ai governance advisory",
        ],
    },
    "accountant": {
        "critical": [
            "gaap", "financial reporting", "general ledger", "accounts payable",
            "accounts receivable", "month-end close", "journal entries", "reconciliation",
            "tax preparation", "budgeting", "quickbooks", "excel",
            "financial analysis", "audit", "internal controls", "compliance",
            "sox", "variance analysis", "cash flow management", "financial statements",
        ],
        "high": [
            "sap", "oracle", "netsuite", "xero",
            "sage", "cpa", "cost accounting", "payroll",
            "fixed assets", "depreciation", "tax planning", "corporate tax",
            "ifrs", "erp", "power bi", "data analysis",
            "forecasting", "accounts reconciliation", "intercompany accounting", "regulatory compliance",
        ],
        "emerging": [
            "automation", "robotic process automation", "ai in accounting", "cloud accounting",
            "blockchain accounting", "data analytics", "esg reporting", "continuous auditing",
            "predictive accounting", "real-time reporting",
        ],
    },
    "financial_analyst": {
        "critical": [
            "financial modeling", "excel", "financial analysis", "valuation",
            "dcf", "budgeting", "forecasting", "variance analysis",
            "financial reporting", "sql", "data analysis", "presentation skills",
            "powerpoint", "revenue analysis", "cost analysis", "roi analysis",
            "financial statements", "balance sheet", "income statement", "cash flow analysis",
        ],
        "high": [
            "python", "r", "tableau", "power bi",
            "bloomberg terminal", "capital iq", "sap", "oracle",
            "erp", "scenario analysis", "sensitivity analysis", "m&a analysis",
            "due diligence", "equity research", "credit analysis", "risk management",
            "financial planning", "kpi tracking", "pivot tables", "macros",
        ],
        "emerging": [
            "ai financial analysis", "machine learning in finance", "predictive analytics", "alternative data",
            "esg analysis", "cryptocurrency analysis", "real-time analytics", "natural language processing",
            "automated reporting", "fintech tools",
        ],
    },
    "hr_manager": {
        "critical": [
            "talent acquisition", "recruitment", "employee relations", "performance management",
            "onboarding", "hris", "compliance", "labor law",
            "compensation and benefits", "training and development", "organizational development", "succession planning",
            "workforce planning", "employee engagement", "diversity and inclusion", "conflict resolution",
            "hr analytics", "policy development", "workday", "ats",
        ],
        "high": [
            "bamboohr", "adp", "payroll management", "benefits administration",
            "talent management", "learning management system", "employee retention", "change management",
            "culture development", "exit interviews", "job descriptions", "employer branding",
            "linkedin recruiter", "background checks", "fmla", "ada",
            "eeoc", "employee handbook", "remote workforce", "hr metrics",
        ],
        "emerging": [
            "ai recruitment", "people analytics", "employee experience platforms", "dei analytics",
            "skills-based hiring", "internal mobility", "ai-powered hr", "workforce automation",
            "mental health programs", "hybrid work policy",
        ],
    },
    "operations_manager": {
        "critical": [
            "operations management", "process improvement", "supply chain management", "logistics",
            "inventory management", "lean", "six sigma", "project management",
            "budget management", "vendor management", "quality assurance", "kpi tracking",
            "team leadership", "resource allocation", "safety compliance", "sop development",
            "workflow optimization", "data analysis", "erp", "cost reduction",
        ],
        "high": [
            "sap", "oracle", "procurement", "demand planning",
            "warehouse management", "transportation management", "iso 9001", "continuous improvement",
            "kaizen", "5s", "root cause analysis", "risk management",
            "contract management", "capacity planning", "forecasting", "cross-functional leadership",
            "change management", "p&l management", "stakeholder management", "operational excellence",
        ],
        "emerging": [
            "ai operations", "predictive maintenance", "digital twin", "iot integration",
            "robotic process automation", "sustainable operations", "supply chain resilience", "automation",
            "real-time analytics", "smart manufacturing",
        ],
    },
    "registered_nurse": {
        "critical": [
            "patient care", "clinical assessment", "medication administration", "vital signs monitoring",
            "iv therapy", "wound care", "patient education", "care planning",
            "ehr", "epic", "hipaa", "bls",
            "acls", "infection control", "patient safety", "nursing process",
            "documentation", "interdisciplinary collaboration", "triage", "clinical decision making",
        ],
        "high": [
            "telemetry", "ventilator management", "catheter care", "blood transfusion",
            "lab interpretation", "discharge planning", "patient advocacy", "pain management",
            "chronic disease management", "surgical nursing", "pediatric nursing", "geriatric care",
            "mental health nursing", "cultural competency", "cerner", "meditech",
            "quality improvement", "evidence-based practice", "charge nurse", "preceptor",
        ],
        "emerging": [
            "telehealth nursing", "ai-assisted diagnostics", "remote patient monitoring", "precision medicine",
            "genomics in nursing", "digital health tools", "nurse informatics", "population health",
            "social determinants of health", "virtual care",
        ],
    },
    "physician": {
        "critical": [
            "clinical diagnosis", "patient care", "treatment planning", "medical documentation",
            "ehr", "epic", "evidence-based medicine", "clinical research",
            "patient counseling", "physical examination", "medical history assessment", "prescription management",
            "hipaa", "board certification", "quality improvement", "interdisciplinary care",
            "chronic disease management", "acute care", "differential diagnosis", "medical decision making",
        ],
        "high": [
            "cerner", "telemedicine", "diagnostic imaging", "laboratory interpretation",
            "procedural skills", "patient safety", "clinical protocols", "continuing medical education",
            "peer review", "mortality and morbidity", "surgical procedures", "emergency medicine",
            "critical care", "patient communication", "risk management", "cultural competency",
            "care coordination", "credentialing", "medical research", "clinical trials",
        ],
        "emerging": [
            "ai-assisted diagnosis", "precision medicine", "digital therapeutics", "remote patient monitoring",
            "genomic medicine", "wearable health tech", "value-based care", "population health management",
            "point-of-care ultrasound", "health equity",
        ],
    },
    "pharmacist": {
        "critical": [
            "medication therapy management", "medication reconciliation", "pharmacokinetics", "patient counseling",
            "drug interactions", "prescription verification", "clinical pharmacy", "formulary management",
            "ehr", "epic", "medication safety", "adverse drug reactions",
            "therapeutic drug monitoring", "compounding", "immunizations", "hipaa",
            "regulatory compliance", "pharmaceutical care", "patient education", "quality improvement",
        ],
        "high": [
            "antimicrobial stewardship", "clinical protocols", "cerner", "medication dispensing",
            "controlled substances", "inventory management", "drug utilization review", "pharmacovigilance",
            "clinical documentation", "interdisciplinary rounds", "pain management", "oncology pharmacy",
            "infectious disease", "critical care pharmacy", "geriatric pharmacy", "pediatric dosing",
            "sterile technique", "usp 797", "bcps certification", "clinical trials",
        ],
        "emerging": [
            "specialty pharmacy", "biosimilars", "precision medicine", "pharmacogenomics",
            "ai drug discovery", "digital therapeutics", "telepharmacy", "automated dispensing",
            "medication adherence technology", "real-world evidence",
        ],
    },
    "physical_therapist": {
        "critical": [
            "manual therapy", "patient assessment", "therapeutic exercise", "rehabilitation",
            "treatment planning", "gait analysis", "range of motion", "pain management",
            "orthopedic rehabilitation", "neuromuscular re-education", "patient education", "ehr",
            "documentation", "functional screening", "balance training", "modalities",
            "clinical reasoning", "evidence-based practice", "discharge planning", "outcome measurement",
        ],
        "high": [
            "sports rehabilitation", "post-surgical care", "geriatric physical therapy", "pediatric physical therapy",
            "neurological rehabilitation", "vestibular rehabilitation", "dry needling", "kinesiology taping",
            "ultrasound therapy", "electrical stimulation", "aquatic therapy", "ergonomic assessment",
            "home exercise programs", "fall prevention", "interdisciplinary collaboration", "biomechanics",
            "strength and conditioning", "postural assessment", "patient communication", "bls",
        ],
        "emerging": [
            "telehealth physical therapy", "wearable technology", "ai-assisted rehabilitation", "virtual reality therapy",
            "remote monitoring", "digital health platforms", "precision rehabilitation", "exoskeleton therapy",
            "movement analysis technology", "population health",
        ],
    },
    "medical_assistant": {
        "critical": [
            "patient intake", "vital signs", "phlebotomy", "ehr",
            "epic", "medical terminology", "clinical procedures", "medication administration",
            "patient scheduling", "insurance verification", "medical records", "hipaa",
            "injection administration", "specimen collection", "wound care", "patient communication",
            "cpr", "bls", "front desk operations", "referral management",
        ],
        "high": [
            "ecg/ekg", "autoclave sterilization", "prescription refills", "prior authorization",
            "medical billing", "medical coding", "icd-10", "cpt codes",
            "lab processing", "point-of-care testing", "patient education", "electronic prescribing",
            "inventory management", "infection control", "triage assistance", "cerner",
            "athenahealth", "nextgen", "telephone triage", "quality assurance",
        ],
        "emerging": [
            "telehealth assistance", "remote patient monitoring", "digital health tools", "ai-assisted documentation",
            "patient portal management", "virtual check-in", "health informatics", "population health",
            "chronic care management", "value-based care support",
        ],
    },
    "teacher_educator": {
        "critical": [
            "curriculum development", "lesson planning", "classroom management", "differentiated instruction",
            "student assessment", "educational technology", "student engagement", "learning management systems",
            "behavior management", "special education", "individualized education plans", "grading",
            "parent communication", "professional development", "standards-based instruction", "formative assessment",
            "summative assessment", "collaborative teaching", "cultural responsiveness", "student-centered learning",
        ],
        "high": [
            "google classroom", "canvas", "blackboard", "project-based learning",
            "stem education", "literacy instruction", "reading intervention", "data-driven instruction",
            "instructional design", "classroom technology", "smartboard", "zoom",
            "microsoft teams", "rubric development", "student portfolios", "peer assessment",
            "action research", "mentoring", "curriculum alignment", "state standards",
        ],
        "emerging": [
            "social-emotional learning", "ai in education", "personalized learning", "gamification",
            "adaptive learning technology", "virtual classroom", "inclusive education", "trauma-informed teaching",
            "digital literacy", "competency-based education",
        ],
    },
    "lawyer": {
        "critical": [
            "legal research", "litigation", "legal writing", "contract drafting",
            "case management", "client counseling", "legal analysis", "discovery",
            "depositions", "trial preparation", "negotiation", "regulatory compliance",
            "westlaw", "lexisnexis", "brief writing", "motions",
            "pleadings", "oral advocacy", "bar admission", "legal ethics",
        ],
        "high": [
            "mediation", "arbitration", "corporate law", "intellectual property",
            "employment law", "real estate law", "criminal law", "family law",
            "tax law", "immigration law", "e-discovery", "document review",
            "due diligence", "contract negotiation", "legal compliance", "risk assessment",
            "case law research", "court filings", "client relationship management", "pro bono",
        ],
        "emerging": [
            "legal technology", "ai legal research", "contract automation", "legal analytics",
            "virtual hearings", "blockchain legal", "data privacy law", "cybersecurity law",
            "legal project management", "alternative dispute resolution",
        ],
    },
    "mechanical_engineer": {
        "critical": [
            "solidworks", "autocad", "gd&t", "dfm", "fea",
            "matlab", "catia", "3d modeling", "thermodynamics", "fluid dynamics",
            "manufacturing processes", "tolerance analysis", "prototyping", "materials science", "technical drawings",
            "iso standards", "quality control", "root cause analysis", "product development", "cad",
        ],
        "high": [
            "ansys", "abaqus", "cnc machining", "injection molding", "sheet metal design",
            "welding design", "lean manufacturing", "six sigma", "fmea", "iso 9001",
            "project management", "vendor management", "bom management", "r&d", "testing",
            "simulation", "design reviews", "cross-functional teams", "cost reduction", "3d printing",
        ],
        "emerging": [
            "generative design", "additive manufacturing", "digital twin", "industry 4.0",
            "cobots", "smart manufacturing", "ai-driven simulation", "sustainable engineering",
            "topology optimization", "ar-assisted assembly",
        ],
    },
    "electrical_engineer": {
        "critical": [
            "circuit design", "pcb design", "altium designer", "cadence", "vhdl",
            "verilog", "embedded systems", "power electronics", "analog design", "digital design",
            "signal processing", "microcontrollers", "fpga", "schematic capture", "oscilloscope",
            "electromagnetic compatibility", "soldering", "debugging", "testing", "documentation",
        ],
        "high": [
            "arm processors", "iot hardware", "power supply design", "sensor integration", "motor control",
            "communication protocols", "i2c", "spi", "uart", "can bus",
            "rf design", "antenna design", "battery management", "safety standards", "iec standards",
            "labview", "spice simulation", "hardware debugging", "firmware", "c/c++ for embedded",
        ],
        "emerging": [
            "ai chip design", "edge computing hardware", "risc-v", "silicon photonics",
            "quantum computing hardware", "wide bandgap semiconductors", "gan", "sic",
            "neuromorphic engineering", "energy harvesting",
        ],
    },
    "civil_engineer": {
        "critical": [
            "autocad", "revit", "structural analysis", "concrete design", "steel design",
            "geotechnical engineering", "project management", "site inspection", "construction management", "building codes",
            "surveying", "cost estimation", "drainage design", "transportation engineering", "environmental compliance",
            "soil mechanics", "foundation design", "load calculations", "blueprints", "safety regulations",
        ],
        "high": [
            "sap2000", "etabs", "staad pro", "bim", "primavera",
            "ms project", "quantity surveying", "earthwork calculations", "water resources", "highway design",
            "earthquake engineering", "wind analysis", "contract management", "procurement", "quality assurance",
            "lean construction", "value engineering", "risk assessment", "stakeholder management", "permitting",
        ],
        "emerging": [
            "digital twin for infrastructure", "3d printing in construction", "ai structural analysis", "green building",
            "leed certification", "sustainable construction", "drone surveying", "lidar scanning",
            "modular construction", "smart infrastructure",
        ],
    },
    "chemical_engineer": {
        "critical": [
            "process design", "chemical process simulation", "aspen plus", "hysys", "mass transfer",
            "heat transfer", "thermodynamics", "reaction engineering", "process safety", "p&id",
            "material balance", "energy balance", "distillation", "process control", "piping design",
            "hazop", "regulatory compliance", "scale-up", "quality assurance", "documentation",
        ],
        "high": [
            "matlab", "process optimization", "catalysis", "polymer engineering", "corrosion engineering",
            "six sigma", "lean manufacturing", "environmental compliance", "waste management", "gmp",
            "batch processing", "continuous processing", "pfd", "instrumentation", "dcs",
            "plant commissioning", "troubleshooting", "root cause analysis", "iso 14001", "safety management",
        ],
        "emerging": [
            "green chemistry", "sustainable processes", "carbon capture", "hydrogen production",
            "biofuels", "process intensification", "ai process optimization", "digital twin",
            "circular economy", "electrochemistry",
        ],
    },
    "aerospace_engineer": {
        "critical": [
            "aerodynamics", "structural analysis", "catia", "ansys", "matlab",
            "cfd", "fea", "flight mechanics", "propulsion", "aircraft design",
            "systems engineering", "avionics", "composite materials", "fatigue analysis", "vibration analysis",
            "do-178c", "as9100", "requirements management", "configuration management", "technical documentation",
        ],
        "high": [
            "nastran", "patran", "wind tunnel testing", "flight testing", "satellite systems",
            "orbital mechanics", "thermal analysis", "control systems", "radar systems", "gps systems",
            "reliability engineering", "risk assessment", "project management", "mil-std", "itar compliance",
            "simulink", "model-based systems engineering", "v&v", "qualification testing", "certification",
        ],
        "emerging": [
            "urban air mobility", "electric propulsion", "autonomous flight", "hypersonic systems",
            "space commercialization", "ai-driven design", "digital twin", "additive manufacturing in aerospace",
            "sustainable aviation fuel", "reusable launch systems",
        ],
    },
    "industrial_engineer": {
        "critical": [
            "lean manufacturing", "six sigma", "process improvement", "time study", "work measurement",
            "operations research", "supply chain optimization", "quality management", "iso 9001", "kaizen",
            "facility layout", "production planning", "inventory management", "erp", "sap",
            "statistical process control", "5s", "value stream mapping", "root cause analysis", "cost analysis",
        ],
        "high": [
            "arena simulation", "flexsim", "minitab", "project management", "capacity planning",
            "demand forecasting", "warehouse optimization", "logistics", "material handling", "automation",
            "kanban", "tpm", "oee", "dmaic", "dfss",
            "vendor management", "procurement", "contract management", "safety engineering", "ergonomics",
        ],
        "emerging": [
            "industry 4.0", "smart factory", "iot in manufacturing", "digital twin",
            "ai quality control", "predictive maintenance", "collaborative robots", "agv/amr",
            "sustainable manufacturing", "circular economy",
        ],
    },
    "environmental_engineer": {
        "critical": [
            "environmental impact assessment", "water treatment", "wastewater treatment", "air quality management", "waste management",
            "environmental compliance", "epa regulations", "environmental monitoring", "soil remediation", "groundwater modeling",
            "environmental permitting", "autocad", "gis", "sampling", "data analysis",
            "sustainability", "nepa", "rcra", "cercla", "stormwater management",
        ],
        "high": [
            "modflow", "aermod", "phase i esa", "phase ii esa", "environmental auditing",
            "contamination assessment", "lifecycle assessment", "carbon footprint analysis", "renewable energy", "green infrastructure",
            "erosion control", "wetland delineation", "environmental reporting", "hazardous materials", "asbestos management",
            "noise assessment", "regulatory negotiation", "public communication", "project management", "stakeholder engagement",
        ],
        "emerging": [
            "climate change adaptation", "carbon capture", "pfas remediation", "environmental dna",
            "ai environmental monitoring", "satellite remote sensing", "green building certification", "circular economy",
            "net zero strategy", "environmental justice",
        ],
    },
    "robotics_engineer": {
        "critical": [
            "ros", "python", "c++", "robot kinematics", "control systems",
            "sensor integration", "computer vision", "path planning", "embedded systems", "actuators",
            "motor control", "lidar", "slam", "gazebo", "simulation",
            "mechatronics", "pcb design", "linux", "real-time systems", "safety standards",
        ],
        "high": [
            "tensorflow", "pytorch", "reinforcement learning", "motion planning", "manipulation",
            "industrial robotics", "collaborative robots", "plc programming", "ur robots", "fanuc",
            "abb robots", "kuka", "opencv", "point cloud processing", "3d perception",
            "hardware prototyping", "cad", "solidworks", "rapid prototyping", "system integration",
        ],
        "emerging": [
            "autonomous navigation", "swarm robotics", "soft robotics", "humanoid robots",
            "ai-driven manipulation", "sim-to-real transfer", "digital twin robotics", "cloud robotics",
            "surgical robotics", "agricultural robotics",
        ],
    },
    "biomedical_engineer": {
        "critical": [
            "medical device design", "fda regulations", "iso 13485", "biocompatibility", "design controls",
            "risk management", "iso 14971", "v&v", "clinical trials", "gmp",
            "solidworks", "matlab", "labview", "signal processing", "biomechanics",
            "quality management", "technical documentation", "regulatory submissions", "510k", "pma",
        ],
        "high": [
            "biomaterials", "tissue engineering", "medical imaging", "prosthetics", "implant design",
            "sterilization validation", "iec 62304", "iec 60601", "usability engineering", "human factors",
            "dhr", "dmr", "capa", "design history file", "clinical data analysis",
            "bioinformatics", "r", "python", "statistical analysis", "project management",
        ],
        "emerging": [
            "ai medical devices", "3d bioprinting", "wearable biosensors", "point-of-care diagnostics",
            "digital therapeutics", "telemedicine devices", "nanomedical devices", "personalized implants",
            "brain-computer interfaces", "organ-on-a-chip",
        ],
    },
    "customer_success_manager": {
        "critical": [
            "customer success strategy", "account management", "customer retention", "churn reduction", "onboarding",
            "crm", "salesforce", "gainsight", "customer health scores", "qbr",
            "stakeholder management", "renewal management", "upselling", "cross-selling", "customer journey mapping",
            "communication", "relationship building", "kpi tracking", "data analysis", "problem solving",
        ],
        "high": [
            "hubspot", "zendesk", "intercom", "product adoption", "nps",
            "csat", "customer feedback", "training delivery", "documentation", "sla management",
            "cross-functional collaboration", "escalation management", "advocacy programs", "case studies", "roi analysis",
            "project management", "presentation skills", "executive communication", "team leadership", "process improvement",
        ],
        "emerging": [
            "ai customer insights", "predictive churn analytics", "automated health scoring", "digital customer success",
            "product-led growth", "community-led success", "ai-powered onboarding", "customer data platforms",
            "generative ai for cs", "outcome-based selling",
        ],
    },
    "supply_chain_manager": {
        "critical": [
            "supply chain management", "procurement", "logistics", "inventory management", "demand planning",
            "warehouse management", "erp", "sap", "vendor management", "cost reduction",
            "sourcing", "contract negotiation", "supply chain analytics", "forecasting", "s&op",
            "quality management", "lean", "six sigma", "kpi tracking", "risk management",
        ],
        "high": [
            "oracle scm", "blue yonder", "transportation management", "3pl management", "global trade compliance",
            "customs", "incoterms", "rfp/rfq management", "supplier development", "category management",
            "wms", "tms", "safety stock", "abc analysis", "kanban",
            "project management", "cross-functional leadership", "stakeholder management", "budgeting", "sustainability",
        ],
        "emerging": [
            "ai demand forecasting", "supply chain digital twin", "blockchain traceability", "autonomous logistics",
            "predictive supply chain", "circular supply chain", "nearshoring optimization", "real-time visibility platforms",
            "sustainable procurement", "supply chain resilience ai",
        ],
    },
    "healthcare_administrator": {
        "critical": [
            "healthcare management", "hospital operations", "regulatory compliance", "hipaa", "cms regulations",
            "budget management", "staff management", "quality improvement", "patient safety", "accreditation",
            "ehr administration", "epic", "revenue cycle management", "strategic planning", "policy development",
            "healthcare analytics", "risk management", "stakeholder communication", "patient experience", "leadership",
        ],
        "high": [
            "lean healthcare", "six sigma healthcare", "joint commission", "cms star ratings", "value-based care",
            "population health management", "credentialing", "medical staff relations", "supply chain healthcare", "contract management",
            "grant management", "community health", "emergency preparedness", "telehealth administration", "hr management",
            "change management", "project management", "data-driven decisions", "performance metrics", "benchmarking",
        ],
        "emerging": [
            "ai healthcare operations", "predictive analytics healthcare", "digital health transformation", "virtual care management",
            "health equity initiatives", "social determinants of health", "precision medicine administration", "remote monitoring management",
            "ai-driven scheduling", "healthcare interoperability",
        ],
    },
    "public_health_specialist": {
        "critical": [
            "epidemiology", "biostatistics", "public health policy", "disease surveillance", "health education",
            "program evaluation", "community health assessment", "health promotion", "environmental health", "data analysis",
            "sas", "spss", "r", "grant writing", "stakeholder engagement",
            "regulatory compliance", "outbreak investigation", "health disparities", "population health", "research methodology",
        ],
        "high": [
            "gis for public health", "redcap", "irb", "clinical trials", "survey design",
            "qualitative research", "health communication", "social marketing", "policy analysis", "budget management",
            "emergency preparedness", "infectious disease", "chronic disease prevention", "maternal child health", "behavioral health",
            "coalition building", "advocacy", "report writing", "presentation skills", "cross-cultural competency",
        ],
        "emerging": [
            "ai epidemiology", "digital contact tracing", "social determinants analytics", "precision public health",
            "genomic surveillance", "climate and health", "health equity analytics", "real-world evidence",
            "wastewater surveillance", "one health approach",
        ],
    },
    "dentist": {
        "critical": [
            "restorative dentistry", "endodontics", "periodontics", "oral surgery", "prosthodontics",
            "dental radiography", "patient assessment", "treatment planning", "local anesthesia", "infection control",
            "dental materials", "dental anatomy", "oral pathology", "preventive dentistry", "patient education",
            "dental ehr", "eaglesoft", "dentrix", "hipaa", "clinical documentation",
        ],
        "high": [
            "implantology", "orthodontics", "cosmetic dentistry", "pediatric dentistry", "oral medicine",
            "cad/cam dentistry", "cerec", "digital impressions", "cone beam ct", "laser dentistry",
            "sedation dentistry", "tmj treatment", "occlusion analysis", "practice management", "patient communication",
            "continuing education", "evidence-based dentistry", "peer review", "ethics", "team leadership",
        ],
        "emerging": [
            "ai dental diagnostics", "3d printed dental devices", "teledentistry", "digital workflow dentistry",
            "guided implant surgery", "ai treatment planning", "virtual reality in dental education", "bioactive materials",
            "regenerative dentistry", "minimally invasive dentistry",
        ],
    },
    "curriculum_designer": {
        "critical": [
            "instructional design", "curriculum development", "learning objectives", "backward design", "assessment design",
            "learning management systems", "addie model", "bloom's taxonomy", "universal design for learning", "differentiated instruction",
            "content development", "standards alignment", "scope and sequence", "rubric development", "educational technology",
            "stakeholder collaboration", "needs analysis", "pilot testing", "documentation", "accessibility",
        ],
        "high": [
            "articulate storyline", "canvas", "google classroom", "moodle", "blackboard",
            "multimedia design", "video production", "scorm", "xapi", "microlearning",
            "competency-based education", "project-based learning", "gamification", "assessment analytics", "quality assurance",
            "professional development", "train-the-trainer", "research-based practices", "data-driven improvement", "cross-cultural design",
        ],
        "emerging": [
            "ai-powered curriculum", "adaptive learning design", "generative ai in education", "personalized learning paths",
            "learning analytics", "xr in education", "microcredentials", "competency mapping",
            "ai assessment tools", "learning experience design",
        ],
    },
    "edtech_specialist": {
        "critical": [
            "educational technology", "lms administration", "google classroom", "canvas", "microsoft teams education",
            "digital literacy", "teacher training", "technology integration", "student data privacy", "ferpa",
            "helpdesk support", "device management", "network management", "instructional technology", "troubleshooting",
            "project management", "stakeholder communication", "documentation", "accessibility", "data analysis",
        ],
        "high": [
            "chromebook management", "mdm", "google workspace admin", "microsoft 365 admin", "zoom",
            "smartboard", "video conferencing", "content creation tools", "assessment platforms", "adaptive learning platforms",
            "cybersecurity awareness", "infrastructure planning", "budgeting", "vendor management", "rfp process",
            "professional development design", "change management", "integration apis", "sso", "reporting tools",
        ],
        "emerging": [
            "ai in education", "generative ai for teaching", "ar/vr learning", "learning analytics platforms",
            "chatbot tutors", "ai-powered assessment", "personalized learning engines", "coding education tools",
            "esports in education", "digital wellness",
        ],
    },
    "academic_administrator": {
        "critical": [
            "academic program management", "accreditation", "student affairs", "enrollment management", "budget management",
            "strategic planning", "faculty relations", "curriculum oversight", "institutional effectiveness", "compliance",
            "ferpa", "student retention", "assessment coordination", "policy development", "stakeholder communication",
            "data analysis", "higher education administration", "committee leadership", "diversity initiatives", "title ix",
        ],
        "high": [
            "banner", "peoplesoft", "workday", "student information systems", "grant administration",
            "institutional research", "program review", "faculty development", "tenure and promotion", "scheduling",
            "advising coordination", "alumni relations", "community partnerships", "event management", "crisis management",
            "hr management", "marketing coordination", "report writing", "presentation skills", "conflict resolution",
        ],
        "emerging": [
            "ai enrollment prediction", "digital transformation in higher ed", "online program management", "micro-credentials",
            "competency-based education", "student success analytics", "virtual campus", "blockchain credentials",
            "deia analytics", "hybrid learning management",
        ],
    },
    "administrative_professional": {
        "critical": [
            "microsoft office", "calendar management", "scheduling", "email management", "data entry",
            "filing systems", "document management", "office coordination", "phone management", "travel arrangements",
            "meeting coordination", "minute taking", "expense reporting", "correspondence", "customer service",
            "multitasking", "attention to detail", "communication", "time management", "organization",
        ],
        "high": [
            "google workspace", "crm", "project coordination", "event planning", "office management",
            "bookkeeping", "quickbooks", "inventory management", "vendor coordination", "report generation",
            "presentation preparation", "onboarding support", "hr support", "procurement", "facilities coordination",
            "sharepoint", "slack", "teams", "database management", "process documentation",
        ],
        "emerging": [
            "ai scheduling tools", "virtual assistant technology", "no-code automation", "digital workflow management",
            "ai document processing", "chatbot management", "digital asset management", "cloud collaboration tools",
            "process automation", "ai-powered communication tools",
        ],
    },
    "investment_banker": {
        "critical": [
            "financial modeling", "valuation", "dcf", "comparable company analysis", "precedent transactions",
            "lbo modeling", "m&a", "pitchbook", "excel", "powerpoint",
            "due diligence", "deal execution", "capital markets", "debt financing", "equity financing",
            "financial statements", "accounting", "gaap", "client management", "presentation skills",
        ],
        "high": [
            "bloomberg terminal", "capital iq", "factset", "thomson reuters", "restructuring",
            "ipo process", "bond issuance", "private placement", "syndicated loans", "credit analysis",
            "industry research", "market analysis", "regulatory compliance", "sec filings", "prospectus",
            "negotiation", "risk assessment", "portfolio analysis", "stakeholder management", "team leadership",
        ],
        "emerging": [
            "ai deal sourcing", "machine learning in finance", "esg investing", "sustainable finance",
            "spac analysis", "cryptocurrency investment banking", "fintech advisory", "digital assets",
            "ai-powered valuation", "alternative data",
        ],
    },
    "creative_director": {
        "critical": [
            "creative strategy", "brand development", "campaign management", "art direction", "design leadership",
            "creative briefs", "visual storytelling", "team management", "client presentations", "budget management",
            "brand guidelines", "multi-channel campaigns", "copywriting oversight", "photography direction", "video production",
            "figma", "adobe creative suite", "typography", "color theory", "composition",
        ],
        "high": [
            "motion graphics", "social media strategy", "content strategy", "influencer campaigns", "event design",
            "packaging design", "print production", "digital marketing design", "user experience", "brand positioning",
            "pitch decks", "storyboarding", "vendor management", "talent development", "cross-functional collaboration",
            "market research", "trend analysis", "competitive analysis", "presentation design", "stakeholder management",
        ],
        "emerging": [
            "ai creative tools", "generative ai content", "ar/vr brand experiences", "spatial design",
            "ai video generation", "virtual production", "3d brand assets", "personalized creative at scale",
            "synthetic media", "interactive storytelling",
        ],
    },
    "software": {
        "critical": [
            "python", "javascript", "java", "sql",
            "git", "docker", "kubernetes", "aws",
            "rest api", "ci/cd", "agile", "microservices",
            "react", "node.js", "typescript", "linux",
            "testing", "system design", "data structures", "algorithms",
        ],
        "high": [
            "graphql", "redis", "postgresql", "mongodb",
            "terraform", "gcp", "azure", "kafka",
            "elasticsearch", "spring boot", "django", "vue.js",
            "angular", "serverless", "oauth 2.0", "design patterns",
            "scrum", "performance optimization", "security", "devops",
        ],
        "emerging": [
            "generative ai", "llm", "langchain", "rust",
            "webassembly", "platform engineering", "ai-assisted development", "observability",
            "green computing", "edge computing",
        ],
    },
    "data": {
        "critical": [
            "python", "sql", "machine learning", "statistics",
            "data analysis", "pandas", "data visualization", "tableau",
            "power bi", "excel", "etl", "data modeling",
            "spark", "aws", "deep learning", "tensorflow",
            "scikit-learn", "jupyter", "data pipelines", "feature engineering",
        ],
        "high": [
            "pytorch", "r", "snowflake", "bigquery",
            "airflow", "kafka", "dbt", "databricks",
            "mlflow", "nlp", "computer vision", "a/b testing",
            "docker", "kubernetes", "data warehousing", "gcp",
            "azure", "git", "data quality", "data governance",
        ],
        "emerging": [
            "llm", "generative ai", "rag", "vector databases",
            "data mesh", "mlops", "responsible ai", "synthetic data",
            "real-time analytics", "lakehouse",
        ],
    },
    "product": {
        "critical": [
            "product strategy", "roadmap planning", "agile", "user stories",
            "stakeholder management", "prioritization", "product analytics", "market research",
            "competitive analysis", "a/b testing", "okrs", "kpis",
            "go-to-market strategy", "mvp", "user research", "data-driven decisions",
            "sprint planning", "requirements gathering", "product lifecycle", "scrum",
        ],
        "high": [
            "jira", "confluence", "sql", "amplitude",
            "mixpanel", "figma", "wireframing", "kanban",
            "customer journey mapping", "feature flagging", "pricing strategy", "retention analysis",
            "cohort analysis", "release management", "customer feedback", "platform strategy",
            "technical product management", "revenue optimization", "product-led growth", "api strategy",
        ],
        "emerging": [
            "ai product management", "generative ai integration", "product ops", "plg",
            "growth loops", "ai analytics", "ethical ai", "sustainability metrics",
            "digital twins", "product-led ai",
        ],
    },
    "design": {
        "critical": [
            "figma", "user research", "wireframing", "prototyping",
            "usability testing", "interaction design", "visual design", "design systems",
            "responsive design", "accessibility", "sketch", "adobe xd",
            "typography", "color theory", "user flows", "information architecture",
            "design thinking", "user personas", "journey mapping", "heuristic evaluation",
        ],
        "high": [
            "a/b testing", "design tokens", "component libraries", "motion design",
            "framer", "invision", "miro", "hotjar",
            "analytics", "material design", "ios hig", "handoff",
            "zeplin", "competitive analysis", "cross-functional collaboration", "card sorting",
            "tree testing", "micro-interactions", "stakeholder presentations", "data-driven design",
        ],
        "emerging": [
            "ai-powered design", "generative ui", "spatial design", "voice ui",
            "design ops", "ethical design", "inclusive design", "conversational ux",
            "design engineering", "visionos design",
        ],
    },
    "graphic_design": {
        "critical": [
            "adobe photoshop", "adobe illustrator", "adobe indesign", "typography",
            "color theory", "layout design", "brand identity", "visual communication",
            "print design", "digital design", "logo design", "composition",
            "design principles", "vector graphics", "image editing", "packaging design",
            "marketing collateral", "creative direction", "presentation design", "adobe creative suite",
        ],
        "high": [
            "figma", "canva", "after effects", "motion graphics",
            "social media design", "web design", "ui design", "brand guidelines",
            "illustration", "photography", "infographic design", "editorial design",
            "prepress", "color management", "storyboarding", "procreate",
            "blender", "3d design", "responsive design", "sketch",
        ],
        "emerging": [
            "ai-generated art", "midjourney", "stable diffusion", "generative design",
            "ar/vr design", "variable fonts", "design systems", "motion design",
            "sustainable design", "nft art",
        ],
    },
    "marketing": {
        "critical": [
            "digital marketing", "seo", "sem", "google analytics",
            "social media marketing", "content marketing", "email marketing", "marketing automation",
            "hubspot", "brand management", "campaign management", "ppc",
            "conversion optimization", "marketing strategy", "kpis", "roi analysis",
            "crm", "a/b testing", "lead generation", "market research",
        ],
        "high": [
            "google ads", "facebook ads", "linkedin marketing", "mailchimp",
            "salesforce", "wordpress", "copywriting", "public relations",
            "influencer marketing", "video marketing", "marketing analytics", "customer segmentation",
            "brand positioning", "event marketing", "affiliate marketing", "landing pages",
            "funnel optimization", "ux writing", "partnerships", "marketo",
        ],
        "emerging": [
            "ai-powered marketing", "generative ai content", "first-party data strategy", "privacy-first marketing",
            "conversational marketing", "account-based marketing", "predictive analytics", "voice search optimization",
            "marketing mix modeling", "sustainability marketing",
        ],
    },
    "healthcare": {
        "critical": [
            "patient care", "clinical assessment", "ehr", "hipaa",
            "medication administration", "vital signs", "documentation", "infection control",
            "patient safety", "interdisciplinary collaboration", "bls", "acls",
            "care planning", "patient education", "clinical decision making", "triage",
            "evidence-based practice", "quality improvement", "medical terminology", "patient communication",
        ],
        "high": [
            "epic", "cerner", "telemedicine", "wound care",
            "iv therapy", "chronic disease management", "discharge planning", "pain management",
            "lab interpretation", "patient advocacy", "cultural competency", "emergency response",
            "diagnostic procedures", "rehabilitation", "mental health", "geriatric care",
            "pediatric care", "surgical procedures", "clinical research", "continuing education",
        ],
        "emerging": [
            "telehealth", "ai-assisted diagnostics", "remote patient monitoring", "precision medicine",
            "digital therapeutics", "genomic medicine", "wearable health technology", "virtual care",
            "population health", "value-based care",
        ],
    },
    "finance": {
        "critical": [
            "financial analysis", "financial modeling", "excel", "budgeting",
            "forecasting", "gaap", "financial reporting", "sql",
            "data analysis", "valuation", "dcf", "variance analysis",
            "financial statements", "risk management", "compliance", "audit",
            "accounting", "powerpoint", "presentation skills", "cash flow analysis",
        ],
        "high": [
            "python", "tableau", "power bi", "bloomberg terminal",
            "sap", "oracle", "erp", "m&a",
            "due diligence", "equity research", "credit analysis", "derivatives",
            "portfolio management", "tax planning", "sox compliance", "internal controls",
            "pivot tables", "scenario analysis", "sensitivity analysis", "financial planning",
        ],
        "emerging": [
            "ai financial analysis", "machine learning in finance", "predictive analytics", "cryptocurrency",
            "blockchain", "esg analysis", "alternative data", "fintech",
            "automated reporting", "real-time analytics",
        ],
    },
    "legal": {
        "critical": [
            "legal research", "litigation", "legal writing", "contract drafting",
            "case management", "client counseling", "regulatory compliance", "westlaw",
            "lexisnexis", "discovery", "depositions", "trial preparation",
            "negotiation", "legal analysis", "brief writing", "motions",
            "bar admission", "oral advocacy", "legal ethics", "pleadings",
        ],
        "high": [
            "mediation", "arbitration", "corporate law", "intellectual property",
            "employment law", "real estate law", "e-discovery", "document review",
            "due diligence", "contract negotiation", "risk assessment", "case law research",
            "court filings", "client relationship management", "legal compliance", "pro bono",
            "immigration law", "tax law", "criminal law", "family law",
        ],
        "emerging": [
            "legal technology", "ai legal research", "contract automation", "legal analytics",
            "virtual hearings", "data privacy law", "cybersecurity law", "blockchain legal",
            "legal project management", "alternative dispute resolution",
        ],
    },
    "sales": {
        "critical": [
            "sales strategy", "crm", "salesforce", "pipeline management",
            "revenue growth", "b2b sales", "lead generation", "negotiation",
            "closing deals", "sales forecasting", "account management", "customer relationship management",
            "territory management", "prospecting", "cold calling", "quota management",
            "kpi tracking", "team leadership", "sales analytics", "b2c sales",
        ],
        "high": [
            "hubspot", "linkedin sales navigator", "solution selling", "consultative selling",
            "contract negotiation", "cross-selling", "upselling", "channel sales",
            "sales enablement", "presentation skills", "objection handling", "customer success",
            "market analysis", "revenue operations", "partner management", "proposal writing",
            "outreach", "competitive intelligence", "training and coaching", "sales automation",
        ],
        "emerging": [
            "ai sales tools", "conversational ai", "predictive lead scoring", "revenue intelligence",
            "product-led sales", "social selling", "intent data", "ai-powered forecasting",
            "digital sales rooms", "sales engagement platforms",
        ],
    },
    "hr": {
        "critical": [
            "talent acquisition", "recruitment", "employee relations", "performance management",
            "onboarding", "hris", "compliance", "labor law",
            "compensation and benefits", "training and development", "organizational development", "workforce planning",
            "employee engagement", "diversity and inclusion", "hr analytics", "policy development",
            "workday", "ats", "succession planning", "conflict resolution",
        ],
        "high": [
            "bamboohr", "adp", "payroll management", "benefits administration",
            "talent management", "learning management system", "employee retention", "change management",
            "culture development", "employer branding", "linkedin recruiter", "background checks",
            "fmla", "ada", "eeoc", "employee handbook",
            "remote workforce", "hr metrics", "exit interviews", "job descriptions",
        ],
        "emerging": [
            "ai recruitment", "people analytics", "employee experience platforms", "dei analytics",
            "skills-based hiring", "internal mobility", "ai-powered hr", "workforce automation",
            "mental health programs", "hybrid work policy",
        ],
    },
    "education": {
        "critical": [
            "curriculum development", "lesson planning", "classroom management", "student assessment",
            "differentiated instruction", "educational technology", "student engagement", "learning management systems",
            "behavior management", "special education", "formative assessment", "summative assessment",
            "professional development", "parent communication", "standards-based instruction", "collaborative teaching",
            "cultural responsiveness", "student-centered learning", "grading", "individualized education plans",
        ],
        "high": [
            "google classroom", "canvas", "project-based learning", "stem education",
            "literacy instruction", "data-driven instruction", "instructional design", "rubric development",
            "action research", "mentoring", "peer assessment", "classroom technology",
            "reading intervention", "student portfolios", "curriculum alignment", "state standards",
            "smartboard", "zoom", "microsoft teams", "blackboard",
        ],
        "emerging": [
            "social-emotional learning", "ai in education", "personalized learning", "gamification",
            "adaptive learning technology", "virtual classroom", "inclusive education", "trauma-informed teaching",
            "digital literacy", "competency-based education",
        ],
    },
    "operations": {
        "critical": [
            "operations management", "process improvement", "supply chain management", "logistics",
            "inventory management", "lean", "six sigma", "project management",
            "budget management", "vendor management", "quality assurance", "kpi tracking",
            "team leadership", "safety compliance", "workflow optimization", "data analysis",
            "erp", "cost reduction", "resource allocation", "sop development",
        ],
        "high": [
            "sap", "oracle", "procurement", "demand planning",
            "warehouse management", "iso 9001", "continuous improvement", "kaizen",
            "root cause analysis", "risk management", "contract management", "capacity planning",
            "forecasting", "cross-functional leadership", "change management", "p&l management",
            "stakeholder management", "operational excellence", "transportation management", "5s",
        ],
        "emerging": [
            "ai operations", "predictive maintenance", "digital twin", "iot integration",
            "robotic process automation", "sustainable operations", "supply chain resilience", "automation",
            "real-time analytics", "smart manufacturing",
        ],
    },
    "engineering": {
        "critical": [
            "autocad", "solidworks", "matlab", "project management",
            "technical documentation", "problem solving", "quality control", "safety standards",
            "data analysis", "process optimization", "simulation", "prototyping",
            "testing", "manufacturing processes", "compliance", "root cause analysis",
            "specifications", "technical drawings", "cross-functional teams", "continuous improvement",
        ],
        "high": [
            "six sigma", "lean manufacturing", "iso standards", "finite element analysis",
            "cad/cam", "plc programming", "scada", "gd&t",
            "supply chain management", "vendor management", "failure mode analysis", "design for manufacturing",
            "product development", "r&d", "3d printing", "materials science",
            "thermodynamics", "fluid dynamics", "electrical systems", "mechanical design",
        ],
        "emerging": [
            "digital twin", "iot", "industry 4.0", "additive manufacturing",
            "ai simulation", "sustainable engineering", "robotics", "autonomous systems",
            "smart manufacturing", "green engineering",
        ],
    },
    "default": {
        "critical": [
            "excel", "data analysis", "sql", "project management",
            "microsoft office", "reporting", "process improvement", "communication",
            "problem solving", "teamwork", "time management", "organization",
            "attention to detail", "critical thinking", "leadership",
            "presentation skills", "stakeholder management", "documentation",
            "collaboration", "research"
        ],
        "high": [
            "power bi", "tableau", "jira", "crm", "erp",
            "google workspace", "budgeting", "strategic planning",
            "conflict resolution", "negotiation", "customer service",
            "data visualization", "agile", "compliance",
            "risk management", "vendor management", "training",
            "quality assurance", "scheduling", "workflow management"
        ],
        "emerging": [
            "ai tools", "automation", "generative ai",
            "digital transformation", "remote collaboration",
            "data-driven decisions", "sustainability",
            "no-code tools", "ai-assisted workflows",
            "continuous learning"
        ],
    },
}


# =============================================================================
# ROLE × INDUSTRY ATS KEYWORD OVERLAY
# Each entry ADDS industry-specific keywords on top of the base INDUSTRY_KEYWORDS
# for a given role. Merge: base keywords + overlay keywords (deduplicated).
# =============================================================================
ROLE_INDUSTRY_KEYWORDS = {
    "software_engineer": {
        "technology":     {"critical": ["distributed systems", "platform engineering", "opentelemetry", "grpc", "kafka"], "high": ["sre", "chaos engineering", "feature flags", "monorepo", "turbo"], "emerging": ["ai-assisted coding", "copilot", "cursor", "llm integration", "wasm"]},
        "finance":        {"critical": ["low latency systems", "fix protocol", "real-time data", "compliance apis", "encryption"], "high": ["trading systems", "risk engines", "financial data feeds", "audit logging", "sox compliance"], "emerging": ["ai fraud detection", "blockchain", "algorithmic trading", "real-time risk"]},
        "healthcare":     {"critical": ["hl7", "fhir", "hipaa compliance", "ehr integration", "healthcare apis"], "high": ["epic apis", "cerner apis", "phi data handling", "clinical data systems", "dicom"], "emerging": ["ai diagnostics integration", "remote patient monitoring apis", "digital therapeutics"]},
        "education":      {"critical": ["lms integration", "scorm", "xapi", "student data privacy", "ferpa"], "high": ["canvas api", "google classroom api", "gamification", "adaptive learning systems"], "emerging": ["ai tutoring systems", "generative ai in education", "personalized learning engines"]},
        "e-commerce":     {"critical": ["payment gateway integration", "stripe", "shopify apis", "inventory systems", "pci dss"], "high": ["recommendation engines", "search optimization", "cart systems", "order management"], "emerging": ["ai personalization", "conversational commerce", "real-time inventory ai"]},
        "consulting":     {"critical": ["client delivery", "agile delivery", "solution architecture", "stakeholder apis"], "high": ["enterprise integration", "digital transformation", "erp integration", "legacy modernization"], "emerging": ["ai consulting tools", "generative ai solutions", "automation frameworks"]},
        "manufacturing":  {"critical": ["iot systems", "scada integration", "plc connectivity", "industrial protocols", "mes"], "high": ["opc-ua", "mqtt", "real-time monitoring", "edge computing", "factory automation"], "emerging": ["digital twin", "industry 4.0", "ai quality control", "smart manufacturing"]},
        "media":          {"critical": ["streaming apis", "cdn integration", "content delivery", "video processing", "drm"], "high": ["ffmpeg", "adaptive bitrate", "real-time collaboration", "content management systems"], "emerging": ["ai content generation", "generative video", "real-time transcription"]},
        "energy":         {"critical": ["scada", "iot integration", "smart grid", "energy management systems", "modbus"], "high": ["predictive maintenance systems", "grid monitoring", "compliance reporting"], "emerging": ["digital twin", "ai energy optimization", "renewable integration systems"]},
        "automotive":     {"critical": ["can bus", "embedded systems", "autosar", "functional safety", "iso 26262"], "high": ["adas systems", "v2x communication", "real-time os", "automotive apis"], "emerging": ["autonomous driving systems", "ai sensor fusion", "over-the-air updates"]},
    },
    "data_scientist": {
        "technology":     {"critical": ["mlops", "pytorch", "transformers", "llm fine-tuning", "vector databases"], "high": ["weights & biases", "mlflow", "hugging face", "rag", "langchain"], "emerging": ["multimodal models", "ai agents", "synthetic data generation", "foundation models"]},
        "finance":        {"critical": ["risk modeling", "quantitative analysis", "time series forecasting", "credit scoring", "fraud detection"], "high": ["factor models", "portfolio optimization", "monte carlo simulation", "bloomberg data", "alternative data"], "emerging": ["ai trading strategies", "real-time risk ai", "causal inference in finance"]},
        "healthcare":     {"critical": ["clinical data analysis", "survival analysis", "biostatistics", "ehr data", "hipaa"], "high": ["drug efficacy modeling", "clinical trial analysis", "medical imaging ai", "icd coding"], "emerging": ["genomics analysis", "federated learning", "digital biomarkers", "precision medicine ai"]},
        "education":      {"critical": ["learning analytics", "student performance modeling", "edm", "a/b testing", "ferpa"], "high": ["dropout prediction", "recommendation systems for courses", "engagement analysis"], "emerging": ["personalized learning ai", "nlp for education", "generative ai curriculum"]},
        "e-commerce":     {"critical": ["recommendation systems", "customer segmentation", "churn prediction", "price optimization", "basket analysis"], "high": ["ltv modeling", "demand forecasting", "attribution modeling", "conversion funnel analysis"], "emerging": ["llm-powered search", "real-time personalization", "generative ai for products"]},
        "consulting":     {"critical": ["client analytics", "statistical modeling", "data storytelling", "powerpoint", "executive reporting"], "high": ["market mix modeling", "scenario analysis", "survey data analysis", "roi modeling"], "emerging": ["ai strategy consulting", "generative ai analytics", "automated insights"]},
        "manufacturing":  {"critical": ["predictive maintenance", "quality control ml", "defect detection", "sensor data analysis", "process optimization"], "high": ["time series anomaly detection", "supply chain forecasting", "computer vision for defects"], "emerging": ["digital twin analytics", "industrial ai", "edge ml", "generative process design"]},
        "media":          {"critical": ["recommendation systems", "content analytics", "audience segmentation", "nlp", "sentiment analysis"], "high": ["a/b testing content", "engagement prediction", "social media analytics", "trend forecasting"], "emerging": ["generative ai content scoring", "llm content analysis", "real-time audience ai"]},
        "energy":         {"critical": ["energy forecasting", "demand prediction", "anomaly detection", "sensor data", "grid analytics"], "high": ["renewable energy modeling", "predictive asset maintenance", "carbon footprint analysis"], "emerging": ["ai grid optimization", "smart meter analytics", "climate ml models"]},
        "automotive":     {"critical": ["sensor fusion", "lidar point cloud analysis", "vehicle telemetry", "adas data analysis", "safety modeling"], "high": ["driver behavior analysis", "fleet analytics", "crash prediction modeling"], "emerging": ["autonomous driving ml", "generative simulation data", "real-time vehicle ai"]},
    },
    "product_manager": {
        "technology":     {"critical": ["technical product management", "api strategy", "platform product", "developer experience", "sdlc"], "high": ["feature flags", "data-driven roadmap", "growth metrics", "devtools product"], "emerging": ["ai product strategy", "llm product integration", "platform ai features"]},
        "finance":        {"critical": ["fintech product", "regulatory compliance", "payments product", "risk product", "kyc/aml"], "high": ["open banking", "pci dss", "financial product lifecycle", "customer acquisition fintech"], "emerging": ["embedded finance", "ai fintech features", "bnpl product", "crypto product"]},
        "healthcare":     {"critical": ["hipaa product", "clinical workflow", "ehr integration", "health product compliance", "fda clearance"], "high": ["patient engagement product", "telehealth product", "clinical decision support", "interoperability"], "emerging": ["digital therapeutics product", "ai diagnostics product", "remote monitoring product"]},
        "education":      {"critical": ["edtech product", "lms product", "curriculum product", "ferpa", "student engagement"], "high": ["b2b edtech", "institutional sales product", "learning outcome metrics"], "emerging": ["ai tutoring product", "adaptive learning product", "generative ai ed features"]},
        "e-commerce":     {"critical": ["marketplace product", "checkout optimization", "catalog management", "seller product", "buyer experience"], "high": ["search product", "recommendation product", "payments product", "returns product"], "emerging": ["ai search product", "conversational commerce product", "visual search"]},
        "consulting":     {"critical": ["client product delivery", "business requirements", "stakeholder alignment", "product strategy", "executive communication"], "high": ["digital transformation product", "enterprise product", "change management product"], "emerging": ["ai consulting product", "automation product strategy", "generative ai features"]},
        "manufacturing":  {"critical": ["industrial product", "b2b product", "supply chain product", "iot product", "manufacturing software"], "high": ["erp product", "mes product", "procurement product", "quality management product"], "emerging": ["industry 4.0 product", "digital twin product", "ai manufacturing tools"]},
        "media":          {"critical": ["content product", "monetization product", "audience product", "streaming product", "subscription product"], "high": ["content recommendation product", "ad product", "creator tools product", "engagement product"], "emerging": ["ai content product", "generative media product", "creator ai tools"]},
        "energy":         {"critical": ["energy management product", "smart grid product", "b2b energy software", "utility product", "compliance product"], "high": ["energy analytics product", "demand response product", "carbon product"], "emerging": ["clean energy product", "ai energy features", "grid intelligence product"]},
        "automotive":     {"critical": ["connected car product", "adas product", "mobility product", "automotive software", "telematics"], "high": ["ev product", "fleet management product", "in-vehicle experience", "v2x product"], "emerging": ["autonomous vehicle product", "software-defined vehicle", "mobility ai product"]},
    },
    "creative_designer": {
        "technology":     {"critical": ["product design", "design systems", "figma", "developer handoff", "saas ui"], "high": ["component libraries", "design tokens", "dark mode design", "accessibility wcag"], "emerging": ["ai design tools", "generative ui", "design engineering", "framer"]},
        "finance":        {"critical": ["fintech ux", "data visualization design", "dashboard design", "trust design", "regulatory ui"], "high": ["trading interface design", "complex data ui", "financial product design"], "emerging": ["ai fintech design", "personalized financial ux", "embedded finance ui"]},
        "healthcare":     {"critical": ["healthcare ux", "patient-centered design", "clinical ui", "accessibility", "health dashboard design"], "high": ["ehr interface design", "telehealth ux", "medical device ui", "hipaa-compliant design"], "emerging": ["digital therapeutics design", "ai health ui", "remote monitoring interface"]},
        "education":      {"critical": ["edtech design", "e-learning ui", "student ux", "lms design", "gamification design"], "high": ["course design", "interactive content design", "teacher dashboard", "accessibility in ed"], "emerging": ["ai learning interface", "adaptive ux", "generative content design"]},
        "e-commerce":     {"critical": ["conversion design", "product page design", "checkout ux", "mobile commerce", "catalog design"], "high": ["landing page design", "email design", "brand identity", "social commerce design"], "emerging": ["ar try-on design", "ai personalization ui", "visual search design"]},
        "consulting":     {"critical": ["presentation design", "powerpoint", "data visualization", "pitch deck design", "executive reports"], "high": ["brand identity", "infographic design", "client deliverable design", "workshop materials"], "emerging": ["ai-powered presentations", "generative report design", "interactive consulting decks"]},
        "manufacturing":  {"critical": ["industrial ui", "hmi design", "b2b product design", "technical illustration", "cad visualization"], "high": ["operator interface design", "safety-first ux", "documentation design"], "emerging": ["ar/vr industrial design", "digital twin visualization", "3d product design"]},
        "media":          {"critical": ["editorial design", "social media design", "content design", "motion graphics", "brand campaigns"], "high": ["video thumbnail design", "ad creative design", "content templates", "animation"], "emerging": ["ai creative tools", "generative art", "short-form video design", "ai video"]},
        "energy":         {"critical": ["data visualization", "dashboard design", "b2b ux", "report design", "technical communication"], "high": ["sustainability design", "infographic design", "brand identity for energy"], "emerging": ["smart grid visualization", "ar energy tools", "generative sustainability content"]},
        "automotive":     {"critical": ["hmi design", "in-vehicle ui", "automotive brand design", "digital cockpit ux", "3d visualization"], "high": ["ev dashboard design", "connected car ui", "automotive marketing design"], "emerging": ["ar hud design", "autonomous vehicle interface", "spatial automotive ux"]},
    },
    "devops_engineer": {
        "technology":     {"critical": ["platform engineering", "kubernetes", "terraform", "github actions", "observability"], "high": ["backstage", "internal developer platform", "slo/sla", "chaos engineering", "gitops"], "emerging": ["ebpf", "opentelemetry", "ai-ops", "platform as product"]},
        "finance":        {"critical": ["sox compliant pipelines", "audit trails", "high-availability infra", "disaster recovery", "pci dss infra"], "high": ["financial grade kubernetes", "zero-downtime deployment", "regulatory automation"], "emerging": ["ai infrastructure compliance", "real-time audit ai", "fintech cloud"]},
        "healthcare":     {"critical": ["hipaa compliant infra", "phi data pipelines", "healthcare cloud", "ehr devops", "audit logging"], "high": ["fhir compliant deployment", "healthcare kubernetes", "clinical data security", "disaster recovery"], "emerging": ["ai health infra", "remote monitoring pipelines", "digital therapeutics devops"]},
        "education":      {"critical": ["cloud infrastructure", "lms devops", "student data security", "ferpa compliant infra"], "high": ["edtech scaling", "video streaming infra", "exam platform ops"], "emerging": ["ai education infra", "adaptive platform ops", "generative ai pipelines"]},
        "e-commerce":     {"critical": ["high-traffic infrastructure", "cdn", "auto-scaling", "pci dss", "zero-downtime deployment"], "high": ["black friday scaling", "payment infra", "cart service reliability", "cdn optimization"], "emerging": ["ai traffic prediction", "real-time personalization infra", "edge commerce"]},
        "consulting":     {"critical": ["client cloud delivery", "multi-cloud", "infrastructure consulting", "migration projects"], "high": ["cloud cost optimization", "legacy modernization", "enterprise kubernetes"], "emerging": ["ai infrastructure advisory", "finops", "cloud maturity assessment"]},
        "manufacturing":  {"critical": ["industrial iot infra", "edge computing", "on-premise + cloud hybrid", "scada integration", "ot security"], "high": ["mes integration", "factory network ops", "industrial kubernetes"], "emerging": ["digital twin infra", "smart factory ops", "industry 4.0 cloud"]},
        "media":          {"critical": ["video streaming infra", "cdn management", "live broadcast ops", "high-availability media"], "high": ["transcoding pipelines", "drm infrastructure", "content delivery optimization"], "emerging": ["ai media processing", "real-time streaming ai", "generative media infra"]},
        "energy":         {"critical": ["smart grid infra", "iot pipeline management", "scada devops", "operational technology"], "high": ["energy data pipelines", "compliance infra", "grid monitoring ops"], "emerging": ["ai grid infrastructure", "renewable energy cloud", "smart meter ops"]},
        "automotive":     {"critical": ["ota update infrastructure", "automotive cloud", "connected vehicle devops", "can bus integration"], "high": ["vehicle telemetry pipelines", "automotive edge", "compliance infra"], "emerging": ["autonomous vehicle infra", "v2x infrastructure", "software-defined vehicle ops"]},
    },
    "marketing_manager": {
        "technology":     {"critical": ["developer marketing", "content marketing", "seo", "product-led growth", "hubspot"], "high": ["community marketing", "technical content", "developer advocacy", "growth hacking"], "emerging": ["ai content", "generative ai marketing", "llm seo", "ai analytics"]},
        "finance":        {"critical": ["financial services marketing", "regulatory compliant content", "b2b fintech marketing", "trust marketing"], "high": ["investment marketing", "wealth management marketing", "compliance review content"], "emerging": ["fintech brand marketing", "embedded finance marketing", "ai compliance content"]},
        "healthcare":     {"critical": ["hipaa compliant marketing", "patient marketing", "healthcare content", "medical marketing", "healthcare seo"], "high": ["pharma marketing compliance", "hcp marketing", "patient education content"], "emerging": ["digital health marketing", "ai healthcare content", "telehealth marketing"]},
        "education":      {"critical": ["edtech marketing", "student acquisition", "b2b institution marketing", "enrollment marketing"], "high": ["content marketing for education", "lms marketing", "teacher community marketing"], "emerging": ["ai education marketing", "personalized student outreach", "generative content for ed"]},
        "e-commerce":     {"critical": ["performance marketing", "google ads", "meta ads", "email marketing", "cro"], "high": ["influencer marketing", "social commerce", "affiliate marketing", "retention marketing"], "emerging": ["ai ad creative", "generative product content", "conversational commerce marketing"]},
        "consulting":     {"critical": ["b2b marketing", "thought leadership", "account-based marketing", "event marketing", "linkedin marketing"], "high": ["demand generation", "executive content", "webinar marketing", "analyst relations"], "emerging": ["ai b2b content", "generative thought leadership", "intent data marketing"]},
        "manufacturing":  {"critical": ["b2b manufacturing marketing", "trade show marketing", "product marketing", "industrial content"], "high": ["distributor marketing", "technical content", "specification sheets", "linkedin b2b"], "emerging": ["digital manufacturing marketing", "ar product demos", "ai industrial content"]},
        "media":          {"critical": ["audience growth", "social media marketing", "content strategy", "brand partnerships", "digital media buying"], "high": ["influencer marketing", "viral content", "creator marketing", "platform marketing"], "emerging": ["ai content creation", "generative social", "short-form video strategy", "ai audience targeting"]},
        "energy":         {"critical": ["b2b energy marketing", "sustainability marketing", "esg content", "utility marketing"], "high": ["clean energy brand", "corporate sustainability reporting", "government relations content"], "emerging": ["green marketing", "renewable energy content", "ai energy campaigns"]},
        "automotive":     {"critical": ["automotive marketing", "vehicle launch campaigns", "dealer marketing", "brand marketing"], "high": ["ev marketing", "connected car marketing", "test drive campaigns", "automotive digital"], "emerging": ["ev adoption marketing", "autonomous vehicle marketing", "ai automotive content"]},
    },
    "business_analyst": {
        "technology":     {"critical": ["agile ba", "user stories", "product backlog", "api requirements", "technical documentation"], "high": ["jira", "confluence", "sql", "data analysis", "stakeholder workshops"], "emerging": ["ai requirements", "generative ai tools for ba", "llm workflow analysis"]},
        "finance":        {"critical": ["financial analysis", "regulatory requirements", "sox", "basel iii", "financial modeling"], "high": ["risk analysis", "compliance documentation", "process mapping for finance", "gap analysis"], "emerging": ["ai financial analysis", "automated compliance reporting", "predictive financial modeling"]},
        "healthcare":     {"critical": ["clinical workflow analysis", "ehr requirements", "hipaa", "fhir requirements", "clinical data analysis"], "high": ["hl7 requirements", "healthcare process mapping", "clinical stakeholder management"], "emerging": ["ai clinical workflow", "digital health requirements", "telehealth ba"]},
        "education":      {"critical": ["edtech requirements", "lms analysis", "ferpa", "student data analysis", "curriculum analysis"], "high": ["learning analytics requirements", "teacher workflow analysis", "institutional reporting"], "emerging": ["ai education analysis", "personalized learning requirements", "adaptive system ba"]},
        "e-commerce":     {"critical": ["e-commerce requirements", "payment workflow", "catalog requirements", "order management analysis"], "high": ["conversion analysis", "checkout workflow", "seller requirements", "buyer analysis"], "emerging": ["ai commerce requirements", "personalization analysis", "conversational commerce ba"]},
        "consulting":     {"critical": ["business process analysis", "gap analysis", "as-is/to-be mapping", "client requirements", "change management"], "high": ["erp requirements", "digital transformation analysis", "stakeholder interviews"], "emerging": ["ai process automation", "rpa requirements", "generative analysis tools"]},
        "manufacturing":  {"critical": ["manufacturing process analysis", "erp requirements", "supply chain analysis", "lean analysis", "quality requirements"], "high": ["mes requirements", "inventory analysis", "production planning requirements"], "emerging": ["digital twin requirements", "industry 4.0 analysis", "iot requirements"]},
        "media":          {"critical": ["content platform analysis", "audience requirements", "monetization analysis", "rights management"], "high": ["content workflow analysis", "distribution requirements", "advertising requirements"], "emerging": ["ai content requirements", "streaming platform analysis", "creator economy ba"]},
        "energy":         {"critical": ["utility requirements", "grid analysis", "regulatory compliance", "energy data requirements", "smart meter analysis"], "high": ["demand response requirements", "carbon reporting requirements", "grid optimization analysis"], "emerging": ["smart grid requirements", "renewable energy analysis", "ai energy requirements"]},
        "automotive":     {"critical": ["automotive software requirements", "adas requirements", "connected vehicle analysis", "telematics requirements"], "high": ["dealer management analysis", "fleet requirements", "ev charging requirements"], "emerging": ["autonomous vehicle requirements", "software-defined vehicle ba", "mobility analysis"]},
    },
    "mechanical_engineer": {
        "technology":     {"critical": ["hardware product development", "mechanical design for electronics", "thermal management", "prototyping", "dfm"], "high": ["robotics", "mechatronics", "cad", "tolerance analysis", "consumer electronics"], "emerging": ["additive manufacturing", "digital twin", "ar assembly tools"]},
        "finance":        {"critical": ["facilities management", "hvac systems", "building infrastructure", "cost engineering", "maintenance planning"], "high": ["asset management", "equipment lifecycle", "energy efficiency", "vendor management"], "emerging": ["smart building systems", "predictive maintenance", "iot facility management"]},
        "healthcare":     {"critical": ["medical device design", "iso 13485", "fda 21 cfr", "biocompatibility", "cleanroom manufacturing"], "high": ["surgical instrument design", "sterilization processes", "design controls", "clinical testing"], "emerging": ["ai-assisted medical design", "3d bioprinting", "wearable medical devices"]},
        "education":      {"critical": ["lab equipment design", "stem tools", "educational hardware", "prototyping for education"], "high": ["workshop tooling", "safety compliance", "educational product design"], "emerging": ["3d printing for education", "robotics kits", "maker space tools"]},
        "e-commerce":     {"critical": ["product packaging design", "fulfillment equipment", "warehouse automation", "material handling"], "high": ["conveyor systems", "packaging engineering", "returns processing equipment"], "emerging": ["robotic fulfillment", "automated packaging", "iot warehouse equipment"]},
        "consulting":     {"critical": ["mechanical consulting", "failure analysis", "root cause analysis", "technical due diligence", "asset assessment"], "high": ["process optimization", "equipment specification", "vendor evaluation"], "emerging": ["digital twin consulting", "ai mechanical analysis", "sustainability engineering"]},
        "manufacturing":  {"critical": ["solidworks", "autocad", "gd&t", "dfm", "tooling design", "cnc", "lean manufacturing"], "high": ["fmea", "six sigma", "iso 9001", "injection molding", "sheet metal", "welding design"], "emerging": ["generative design", "additive manufacturing", "cobots", "smart tooling"]},
        "media":          {"critical": ["broadcast equipment", "studio hardware", "camera systems", "structural design for events"], "high": ["rigging systems", "stage engineering", "av equipment installation"], "emerging": ["ar/vr hardware integration", "led volume systems", "robotic camera systems"]},
        "energy":         {"critical": ["turbine design", "piping systems", "pressure vessels", "heat exchangers", "asme codes", "api standards"], "high": ["renewable energy hardware", "solar mounting design", "wind turbine components", "fatigue analysis"], "emerging": ["hydrogen systems", "energy storage hardware", "offshore wind design"]},
        "automotive":     {"critical": ["vehicle dynamics", "powertrain design", "crash analysis", "fatigue testing", "catia", "nastran"], "high": ["ev powertrain", "thermal management ev", "lightweight design", "nvh analysis"], "emerging": ["autonomous vehicle hardware", "lidar integration", "battery pack design", "fuel cell systems"]},
    },
    "accountant": {
        "technology":    {"critical": ["revenue recognition", "saas accounting", "gaap", "equity compensation", "stock-based comp"], "high": ["deferred revenue", "multi-entity consolidation", "audit readiness", "erp systems"], "emerging": ["ai accounting tools", "automated reconciliation", "crypto accounting"]},
        "finance":       {"critical": ["gaap compliance", "sec reporting", "financial close", "sox compliance", "general ledger"], "high": ["fund accounting", "regulatory filings", "intercompany transactions", "audit support"], "emerging": ["real-time financial reporting", "esg accounting", "blockchain audit trails"]},
        "healthcare":    {"critical": ["healthcare revenue cycle", "medical billing", "accounts receivable", "cost accounting", "hipaa compliance"], "high": ["reimbursement analysis", "medicare/medicaid billing", "patient account reconciliation", "healthcare erp"], "emerging": ["value-based care accounting", "telehealth revenue recognition", "ai-driven claims processing"]},
        "education":     {"critical": ["fund accounting", "grant management", "budget forecasting", "accounts payable", "financial reporting"], "high": ["tuition revenue recognition", "endowment accounting", "federal compliance reporting", "restricted funds"], "emerging": ["edtech financial modeling", "automated grant tracking", "predictive budget analytics"]},
        "e-commerce":    {"critical": ["sales tax compliance", "multi-currency accounting", "revenue recognition", "inventory costing", "payment reconciliation"], "high": ["marketplace accounting", "refund management", "cost of goods sold", "platform fee tracking"], "emerging": ["automated tax filing", "real-time revenue dashboards", "cross-border tax automation"]},
        "consulting":    {"critical": ["project-based accounting", "time and expense tracking", "client billing", "wip accounting", "revenue forecasting"], "high": ["utilization tracking", "engagement profitability", "accounts receivable management", "multi-entity reporting"], "emerging": ["ai-powered expense categorization", "predictive cash flow", "automated billing workflows"]},
        "manufacturing": {"critical": ["cost accounting", "standard costing", "inventory valuation", "variance analysis", "accounts payable"], "high": ["bill of materials costing", "overhead allocation", "capital expenditure tracking", "fixed asset management"], "emerging": ["iot-driven cost tracking", "automated inventory reconciliation", "sustainability cost reporting"]},
        "media":         {"critical": ["royalty accounting", "content licensing revenue", "gaap compliance", "accounts receivable", "advertiser billing"], "high": ["multi-platform revenue tracking", "deferred revenue", "production cost accounting", "talent payment processing"], "emerging": ["streaming revenue analytics", "nft royalty accounting", "ai content cost allocation"]},
        "energy":        {"critical": ["joint venture accounting", "production sharing agreements", "regulatory compliance reporting", "asset retirement obligations", "gaap/ifrs"], "high": ["cost depletion", "capital project accounting", "hedge accounting", "tax credit tracking"], "emerging": ["carbon credit accounting", "renewable energy tax incentives", "esg financial disclosures"]},
        "automotive":    {"critical": ["cost accounting", "inventory valuation", "warranty reserve accounting", "fixed asset management", "manufacturing overhead"], "high": ["intercompany eliminations", "dealer incentive accounting", "capital expenditure analysis", "lease accounting"], "emerging": ["ev subsidy tracking", "battery asset depreciation", "sustainability reporting metrics"]}
    },
    "ai_engineer": {
        "technology":    {"critical": ["large language models", "rag architecture", "prompt engineering", "vector databases", "langchain"], "high": ["fine-tuning", "ai agents", "embedding models", "transformer architecture", "openai api"], "emerging": ["multi-modal ai", "ai agent orchestration", "model distillation", "on-device ai"]},
        "finance":       {"critical": ["large language models", "rag architecture", "prompt engineering", "ai risk models", "vector databases"], "high": ["fraud detection ai", "financial nlp", "regulatory ai compliance", "document ai", "sentiment analysis"], "emerging": ["ai trading agents", "synthetic data generation", "explainable ai for finance", "quantum ml"]},
        "healthcare":    {"critical": ["large language models", "rag architecture", "medical nlp", "hipaa-compliant ai", "vector databases"], "high": ["clinical decision support", "biomedical ai", "fhir ai integration", "ai diagnostic tools", "prompt engineering"], "emerging": ["multi-modal medical ai", "federated learning", "ai drug discovery", "precision medicine ai"]},
        "education":     {"critical": ["large language models", "rag architecture", "prompt engineering", "ai tutoring systems", "vector databases"], "high": ["adaptive learning ai", "content generation", "assessment ai", "langchain", "embedding models"], "emerging": ["ai curriculum design", "personalized learning agents", "ai plagiarism detection", "educational chatbots"]},
        "e-commerce":    {"critical": ["large language models", "recommendation systems", "prompt engineering", "vector databases", "search ai"], "high": ["product discovery ai", "conversational commerce", "ai personalization", "embedding models", "rag architecture"], "emerging": ["visual search ai", "ai pricing optimization", "generative product descriptions", "autonomous shopping agents"]},
        "consulting":    {"critical": ["large language models", "rag architecture", "prompt engineering", "ai strategy", "vector databases"], "high": ["ai use case identification", "langchain", "enterprise ai integration", "ai governance", "fine-tuning"], "emerging": ["ai transformation consulting", "responsible ai frameworks", "ai agent deployment", "synthetic data strategies"]},
        "manufacturing": {"critical": ["large language models", "computer vision", "predictive ai", "vector databases", "prompt engineering"], "high": ["anomaly detection ai", "quality inspection ai", "rag for technical docs", "industrial nlp", "ai maintenance"], "emerging": ["generative design ai", "digital twin ai", "ai supply chain optimization", "robotic ai integration"]},
        "media":         {"critical": ["large language models", "generative ai", "prompt engineering", "content ai", "vector databases"], "high": ["text-to-image generation", "ai content moderation", "recommendation ai", "rag architecture", "embedding models"], "emerging": ["ai video generation", "synthetic media", "ai music generation", "interactive ai storytelling"]},
        "energy":        {"critical": ["large language models", "predictive ai", "rag architecture", "vector databases", "prompt engineering"], "high": ["energy forecasting ai", "anomaly detection ai", "ai grid optimization", "geospatial ai", "nlp for regulations"], "emerging": ["carbon optimization ai", "digital twin ai", "ai climate modeling", "autonomous grid management"]},
        "automotive":    {"critical": ["large language models", "computer vision", "ai perception systems", "prompt engineering", "vector databases"], "high": ["autonomous driving ai", "sensor fusion", "rag for vehicle diagnostics", "ai safety validation", "edge ai"], "emerging": ["multi-modal vehicle ai", "ai traffic prediction", "v2x ai communication", "generative design for vehicles"]}
    },
    "android_developer": {
        "technology":    {"critical": ["kotlin", "jetpack compose", "android sdk", "material design 3", "mvvm architecture"], "high": ["coroutines", "hilt dependency injection", "room database", "retrofit"], "emerging": ["kotlin multiplatform", "compose for wear os", "gemini on-device ai"]},
        "finance":       {"critical": ["kotlin", "android security", "biometric authentication", "encryption", "jetpack compose"], "high": ["plaid integration", "pci dss compliance", "real-time market data", "secure storage"], "emerging": ["on-device ai fraud detection", "blockchain wallet integration", "fido2 passkeys"]},
        "healthcare":    {"critical": ["kotlin", "hipaa-compliant development", "hl7 fhir integration", "jetpack compose", "bluetooth low energy"], "high": ["health connect api", "wearable data sync", "offline-first architecture", "telehealth sdk"], "emerging": ["on-device health ai", "remote patient monitoring apps", "medical iot integration"]},
        "education":     {"critical": ["kotlin", "jetpack compose", "offline-first design", "accessibility features", "push notifications"], "high": ["video player integration", "lti integration", "content caching", "adaptive ui layouts"], "emerging": ["ai tutoring integration", "ar learning features", "gamification frameworks"]},
        "e-commerce":    {"critical": ["kotlin", "jetpack compose", "payment sdk integration", "push notifications", "deep linking"], "high": ["google pay integration", "product catalog ui", "image loading optimization", "analytics integration"], "emerging": ["ar product preview", "ai-powered search", "live shopping features"]},
        "consulting":    {"critical": ["kotlin", "jetpack compose", "clean architecture", "unit testing", "ci/cd pipelines"], "high": ["modular architecture", "multi-client codebase management", "code documentation", "api integration"], "emerging": ["kotlin multiplatform for clients", "compose design systems", "ai code review tools"]},
        "manufacturing": {"critical": ["kotlin", "barcode/qr scanning", "bluetooth connectivity", "offline-first design", "android enterprise"], "high": ["mdm integration", "industrial iot integration", "rugged device optimization", "real-time data sync"], "emerging": ["ar maintenance guides", "on-device ml inspection", "digital twin mobile interfaces"]},
        "media":         {"critical": ["kotlin", "exoplayer", "jetpack compose", "media3 api", "drm implementation"], "high": ["adaptive streaming", "picture-in-picture", "chromecast integration", "offline content download"], "emerging": ["ai content recommendations", "spatial audio integration", "interactive media features"]},
        "energy":        {"critical": ["kotlin", "gis/mapping integration", "offline-first architecture", "bluetooth connectivity", "field data collection"], "high": ["real-time sensor data", "safety checklist apps", "push notifications", "location services"], "emerging": ["iot device management apps", "drone control integration", "ar field inspection"]},
        "automotive":    {"critical": ["kotlin", "android automotive os", "jetpack compose", "bluetooth/ble integration", "location services"], "high": ["obd-ii integration", "real-time telematics", "navigation sdk", "voice assistant integration"], "emerging": ["aaos app development", "ev charging station apps", "vehicle-to-everything integration"]}
    },
    "backend_developer": {
        "technology":    {"critical": ["python", "node.js", "rest apis", "microservices", "postgresql"], "high": ["graphql", "go", "kubernetes", "redis", "event-driven architecture"], "emerging": ["grpc", "rust backend", "serverless edge functions", "ai-augmented development"]},
        "finance":       {"critical": ["java", "python", "rest apis", "postgresql", "microservices"], "high": ["kafka", "low-latency systems", "event sourcing", "oracle database", "api gateway"], "emerging": ["blockchain integration", "real-time fraud detection apis", "quantum-safe cryptography", "ai trading backends"]},
        "healthcare":    {"critical": ["python", "rest apis", "hl7 fhir", "hipaa compliance", "postgresql"], "high": ["java", "microservices", "api security", "message queues", "data encryption"], "emerging": ["ai diagnostic apis", "federated learning backends", "smart-on-fhir", "interoperability apis"]},
        "education":     {"critical": ["python", "node.js", "rest apis", "postgresql", "authentication"], "high": ["lti integration", "graphql", "websockets", "redis caching", "multi-tenancy"], "emerging": ["ai tutoring backends", "adaptive learning engines", "xapi integration", "real-time collaboration backends"]},
        "e-commerce":    {"critical": ["node.js", "python", "rest apis", "postgresql", "redis"], "high": ["microservices", "elasticsearch", "payment gateway integration", "message queues", "api rate limiting"], "emerging": ["ai recommendation engines", "composable commerce", "edge api functions", "real-time inventory apis"]},
        "consulting":    {"critical": ["python", "java", "rest apis", "microservices", "cloud-native development"], "high": ["api design", "system integration", "database optimization", "ci/cd pipelines", "multi-cloud deployment"], "emerging": ["ai-powered code generation", "platform engineering", "internal developer platforms", "service mesh"]},
        "manufacturing": {"critical": ["python", "java", "rest apis", "postgresql", "mqtt"], "high": ["iot backend", "message queues", "time-series databases", "edge computing", "plc integration"], "emerging": ["digital twin backends", "predictive maintenance apis", "industrial ai integration", "opc-ua servers"]},
        "media":         {"critical": ["node.js", "python", "rest apis", "cdn integration", "postgresql"], "high": ["video transcoding", "content delivery apis", "elasticsearch", "redis", "websockets"], "emerging": ["ai content moderation apis", "real-time streaming backends", "generative media apis", "serverless media processing"]},
        "energy":        {"critical": ["python", "java", "rest apis", "time-series databases", "postgresql"], "high": ["scada integration", "mqtt", "message queues", "geospatial data processing", "real-time data ingestion"], "emerging": ["smart grid apis", "carbon tracking backends", "digital twin backends", "ai energy optimization"]},
        "automotive":    {"critical": ["python", "c++", "rest apis", "microservices", "mqtt"], "high": ["iot backend", "can bus integration", "ota update servers", "time-series databases", "edge computing"], "emerging": ["v2x communication backends", "autonomous vehicle apis", "ai fleet management", "sdo-based apis"]}
    },
    "bi_analyst": {
        "technology":    {"critical": ["power bi dashboard development", "tableau visualization", "sql data analysis", "data modeling and warehousing", "kpi reporting automation"], "high": ["looker analytics", "dbt data transformation", "snowflake data platform", "etl pipeline design", "self-service analytics"], "emerging": ["ai-augmented analytics", "natural language querying", "embedded analytics platform"]},
        "finance":       {"critical": ["financial reporting dashboards", "revenue analytics", "regulatory reporting automation", "risk analytics dashboard", "budget variance analysis"], "high": ["portfolio performance analytics", "compliance data monitoring", "financial forecasting models", "profitability analysis"], "emerging": ["ai financial insights", "real-time risk dashboards", "predictive financial analytics"]},
        "healthcare":    {"critical": ["clinical analytics dashboard", "patient outcome reporting", "healthcare kpi monitoring", "population health analytics", "ehr data analysis"], "high": ["readmission rate analysis", "quality measure reporting", "revenue cycle analytics", "capacity planning dashboard"], "emerging": ["ai clinical analytics", "social determinants data analysis", "predictive patient analytics"]},
        "education":     {"critical": ["student performance analytics", "enrollment reporting dashboard", "retention rate analysis", "academic program analytics", "assessment data visualization"], "high": ["graduation rate tracking", "faculty workload analytics", "financial aid reporting", "accreditation data analysis"], "emerging": ["ai student success prediction", "learning analytics dashboard", "equity gap analysis"]},
        "e-commerce":    {"critical": ["conversion rate analytics", "customer journey dashboards", "product performance reporting", "sales funnel analysis", "inventory analytics"], "high": ["customer lifetime value analysis", "cart abandonment analytics", "pricing optimization dashboard", "marketing attribution reporting"], "emerging": ["ai customer segmentation", "real-time commerce analytics", "predictive demand dashboards"]},
        "consulting":    {"critical": ["client reporting dashboards", "project profitability analytics", "utilization rate tracking", "engagement performance metrics", "pipeline analytics"], "high": ["resource allocation analysis", "benchmark analytics", "practice area performance", "client satisfaction dashboards"], "emerging": ["ai consulting analytics", "predictive staffing models", "automated insight generation"]},
        "manufacturing": {"critical": ["production efficiency dashboards", "quality metrics reporting", "supply chain analytics", "oee monitoring dashboard", "inventory optimization analytics"], "high": ["defect rate analysis", "downtime tracking dashboard", "vendor performance analytics", "cost of quality reporting"], "emerging": ["ai predictive maintenance analytics", "digital twin performance dashboards", "smart factory analytics"]},
        "media":         {"critical": ["audience analytics dashboard", "content performance reporting", "ad revenue analytics", "engagement metrics tracking", "viewership data analysis"], "high": ["subscriber churn analytics", "campaign performance dashboard", "content roi analysis", "social media analytics"], "emerging": ["ai audience insight generation", "real-time streaming analytics", "creator performance dashboards"]},
        "energy":        {"critical": ["energy production analytics", "grid performance dashboard", "asset utilization reporting", "outage analytics", "regulatory compliance reporting"], "high": ["demand forecasting dashboard", "renewable energy yield analysis", "maintenance analytics", "energy trading analytics"], "emerging": ["ai grid optimization analytics", "carbon emissions dashboard", "ev infrastructure analytics"]},
        "automotive":    {"critical": ["vehicle sales analytics dashboard", "production line analytics", "dealer performance reporting", "warranty claims analysis", "supply chain visibility dashboard"], "high": ["quality defect trend analysis", "customer satisfaction analytics", "parts inventory reporting", "fleet utilization dashboard"], "emerging": ["connected vehicle data analytics", "ev adoption analytics", "autonomous driving data dashboards"]}
    },
    "blockchain_developer": {
        "technology":    {"critical": ["solidity", "smart contracts", "web3.js", "ethereum", "evm"], "high": ["hardhat", "openzeppelin", "ipfs", "defi protocols"], "emerging": ["account abstraction", "zk-rollups", "cross-chain interoperability"]},
        "finance":       {"critical": ["solidity", "defi protocols", "smart contract auditing", "tokenomics", "stablecoin development"], "high": ["lending protocols", "amm design", "oracle integration", "regulatory compliance"], "emerging": ["real-world asset tokenization", "institutional defi", "cbdc development"]},
        "healthcare":    {"critical": ["solidity", "hipaa-compliant blockchain", "data integrity", "permissioned ledgers", "smart contracts"], "high": ["medical record verification", "supply chain provenance", "consent management", "interoperability"], "emerging": ["decentralized clinical trials", "health data marketplaces", "ai-blockchain health integration"]},
        "education":     {"critical": ["solidity", "credential verification", "nft certificates", "smart contracts", "decentralized identity"], "high": ["academic record immutability", "micro-credentialing", "token-gated content", "dao governance"], "emerging": ["learn-to-earn platforms", "ai-verified credentials", "decentralized education marketplaces"]},
        "e-commerce":    {"critical": ["solidity", "payment integration", "nft marketplace development", "smart contracts", "web3 authentication"], "high": ["loyalty token systems", "supply chain tracking", "escrow contracts", "wallet integration"], "emerging": ["decentralized commerce", "ai-powered fraud prevention", "cross-chain payment rails"]},
        "consulting":    {"critical": ["solidity", "blockchain architecture", "smart contract auditing", "technical documentation", "proof of concept"], "high": ["token economic design", "consensus mechanism selection", "security assessment", "scalability planning"], "emerging": ["enterprise blockchain strategy", "dao advisory", "regulatory compliance frameworks"]},
        "manufacturing": {"critical": ["solidity", "supply chain transparency", "provenance tracking", "smart contracts", "iot blockchain integration"], "high": ["quality assurance ledger", "digital product passport", "supplier verification", "inventory tokenization"], "emerging": ["carbon footprint tracking", "circular economy tokens", "decentralized manufacturing networks"]},
        "media":         {"critical": ["solidity", "nft development", "royalty smart contracts", "content provenance", "token gating"], "high": ["erc-721/erc-1155", "decentralized storage", "creator royalty enforcement", "licensing automation"], "emerging": ["ai content attribution", "fan engagement tokens", "decentralized streaming protocols"]},
        "energy":        {"critical": ["solidity", "energy trading platforms", "smart contracts", "peer-to-peer energy", "renewable energy certificates"], "high": ["grid balancing tokens", "carbon credit tokenization", "meter data verification", "microgrid management"], "emerging": ["decentralized energy markets", "ev charging payment protocols", "ai-optimized energy trading"]},
        "automotive":    {"critical": ["solidity", "vehicle identity ledger", "smart contracts", "supply chain provenance", "odometer verification"], "high": ["parts authentication", "warranty tracking", "vehicle history tokenization", "iot data integrity"], "emerging": ["autonomous vehicle payment channels", "ev battery passport", "mobility-as-a-service tokens"]}
    },
    "consultant": {
        "technology":    {"critical": ["digital transformation", "cloud migration strategy", "technology roadmap", "stakeholder management", "solution architecture"], "high": ["agile transformation", "vendor evaluation", "change management", "enterprise architecture"], "emerging": ["ai strategy consulting", "generative ai implementation", "platform engineering advisory"]},
        "finance":       {"critical": ["financial advisory", "regulatory strategy", "risk management consulting", "due diligence", "process optimization"], "high": ["compliance transformation", "operating model design", "post-merger integration", "cost reduction"], "emerging": ["fintech advisory", "embedded finance strategy", "esg compliance consulting"]},
        "healthcare":    {"critical": ["healthcare strategy", "clinical workflow optimization", "regulatory compliance", "ehr implementation", "payer strategy"], "high": ["population health management", "revenue cycle optimization", "care model redesign", "health it advisory"], "emerging": ["digital health strategy", "ai clinical decision support", "value-based care transformation"]},
        "education":     {"critical": ["curriculum strategy", "accreditation consulting", "enrollment management", "organizational effectiveness", "strategic planning"], "high": ["online learning strategy", "institutional assessment", "change management", "program evaluation"], "emerging": ["ai in education advisory", "micro-credentialing strategy", "edtech ecosystem design"]},
        "e-commerce":    {"critical": ["digital strategy", "customer experience optimization", "marketplace strategy", "omnichannel consulting", "growth strategy"], "high": ["conversion rate optimization", "supply chain consulting", "platform selection", "pricing strategy"], "emerging": ["social commerce strategy", "ai personalization advisory", "composable commerce consulting"]},
        "consulting":    {"critical": ["strategy consulting", "management consulting", "client delivery", "business case development", "stakeholder engagement"], "high": ["framework development", "executive presentations", "workshop facilitation", "hypothesis-driven analysis"], "emerging": ["ai-augmented consulting", "data-driven decision frameworks", "agile consulting delivery"]},
        "manufacturing": {"critical": ["operational excellence", "supply chain strategy", "lean consulting", "plant optimization", "cost reduction"], "high": ["capacity planning", "procurement strategy", "quality system design", "production efficiency"], "emerging": ["industry 4.0 advisory", "smart manufacturing strategy", "sustainability consulting"]},
        "media":         {"critical": ["content strategy", "digital media transformation", "audience growth strategy", "monetization consulting", "brand strategy"], "high": ["distribution strategy", "content licensing advisory", "advertising strategy", "partnership development"], "emerging": ["streaming platform strategy", "creator economy advisory", "ai content strategy"]},
        "energy":        {"critical": ["energy transition strategy", "regulatory advisory", "project management consulting", "asset optimization", "market entry strategy"], "high": ["grid modernization", "sustainability consulting", "risk assessment", "capital project advisory"], "emerging": ["hydrogen economy advisory", "carbon capture strategy", "renewable energy portfolio optimization"]},
        "automotive":    {"critical": ["automotive strategy", "supply chain consulting", "manufacturing excellence", "market entry strategy", "product strategy"], "high": ["dealer network optimization", "aftermarket strategy", "platform strategy", "cost benchmarking"], "emerging": ["ev transition advisory", "autonomous vehicle strategy", "mobility-as-a-service consulting"]}
    },
    "cybersecurity_analyst": {
        "technology":    {"critical": ["siem", "threat detection", "incident response", "vulnerability management", "zero trust"], "high": ["penetration testing", "network security", "endpoint detection and response", "cloud security", "security automation"], "emerging": ["ai threat detection", "devsecops", "supply chain security", "xdr"]},
        "finance":       {"critical": ["siem", "threat detection", "incident response", "regulatory compliance", "zero trust"], "high": ["pci dss", "sox compliance", "fraud detection security", "data loss prevention", "penetration testing"], "emerging": ["ai-powered threat intelligence", "open banking security", "quantum-safe cryptography", "real-time fraud prevention"]},
        "healthcare":    {"critical": ["siem", "hipaa security", "threat detection", "incident response", "vulnerability management"], "high": ["medical device security", "endpoint protection", "data encryption", "network segmentation", "penetration testing"], "emerging": ["iot medical device security", "ai threat detection for healthcare", "zero trust healthcare", "telehealth security"]},
        "education":     {"critical": ["siem", "threat detection", "incident response", "identity management", "vulnerability management"], "high": ["ferpa compliance", "endpoint protection", "phishing prevention", "network security", "cloud security"], "emerging": ["ai campus security", "student data privacy", "zero trust education", "ransomware prevention"]},
        "e-commerce":    {"critical": ["siem", "threat detection", "pci dss", "incident response", "vulnerability management"], "high": ["web application firewall", "bot detection", "fraud prevention", "api security", "penetration testing"], "emerging": ["ai fraud detection", "supply chain security", "real-time threat response", "zero trust commerce"]},
        "consulting":    {"critical": ["siem", "threat detection", "risk assessment", "incident response", "compliance frameworks"], "high": ["penetration testing", "security architecture review", "vulnerability assessment", "nist framework", "iso 27001"], "emerging": ["ai security consulting", "zero trust implementation", "cloud security posture management", "supply chain risk assessment"]},
        "manufacturing": {"critical": ["siem", "ot security", "threat detection", "incident response", "vulnerability management"], "high": ["scada security", "network segmentation", "industrial control system security", "endpoint protection", "penetration testing"], "emerging": ["iot manufacturing security", "ai threat detection for ot", "zero trust manufacturing", "supply chain cyber risk"]},
        "media":         {"critical": ["siem", "threat detection", "incident response", "content protection", "vulnerability management"], "high": ["drm security", "cloud security", "api security", "identity management", "penetration testing"], "emerging": ["ai content security", "deepfake detection", "creator data protection", "streaming platform security"]},
        "energy":        {"critical": ["siem", "ot security", "threat detection", "incident response", "nerc cip compliance"], "high": ["scada security", "network segmentation", "industrial control system security", "vulnerability management", "penetration testing"], "emerging": ["smart grid security", "ai threat detection for energy", "zero trust energy infrastructure", "renewable energy cyber defense"]},
        "automotive":    {"critical": ["siem", "threat detection", "vehicle cybersecurity", "incident response", "vulnerability management"], "high": ["can bus security", "ota security", "penetration testing", "iso 21434", "network security"], "emerging": ["v2x security", "autonomous vehicle security", "ai automotive threat detection", "connected car cyber defense"]}
    },
    "data_analyst": {
        "technology":    {"critical": ["sql", "python", "tableau", "power bi", "data visualization"], "high": ["excel", "statistical analysis", "jupyter notebooks", "a/b testing analysis", "data storytelling"], "emerging": ["ai-assisted analytics", "dbt metrics", "natural language querying", "augmented analytics"]},
        "finance":       {"critical": ["sql", "excel", "power bi", "financial modeling", "data visualization"], "high": ["tableau", "python", "regulatory reporting", "risk analysis", "bloomberg terminal"], "emerging": ["ai-powered financial analytics", "real-time fraud analytics", "esg data analysis", "embedded analytics"]},
        "healthcare":    {"critical": ["sql", "excel", "tableau", "hipaa-compliant analytics", "data visualization"], "high": ["python", "clinical data analysis", "ehr data analytics", "statistical analysis", "power bi"], "emerging": ["ai health analytics", "population health analytics", "patient outcome analysis", "real-world evidence analytics"]},
        "education":     {"critical": ["sql", "excel", "tableau", "data visualization", "statistical analysis"], "high": ["python", "student performance analytics", "enrollment analysis", "power bi", "survey data analysis"], "emerging": ["learning analytics", "ai student insights", "predictive enrollment modeling", "equity analytics"]},
        "e-commerce":    {"critical": ["sql", "google analytics", "excel", "data visualization", "cohort analysis"], "high": ["python", "customer segmentation", "conversion rate analysis", "tableau", "a/b testing analysis"], "emerging": ["ai customer analytics", "attribution modeling", "real-time commerce analytics", "predictive ltv analysis"]},
        "consulting":    {"critical": ["sql", "excel", "powerpoint", "data visualization", "tableau"], "high": ["python", "power bi", "market analysis", "competitive intelligence", "data storytelling"], "emerging": ["ai-assisted analysis", "automated reporting", "client analytics platforms", "augmented analytics"]},
        "manufacturing": {"critical": ["sql", "excel", "data visualization", "statistical process control", "power bi"], "high": ["python", "production analytics", "quality metrics analysis", "tableau", "supply chain analytics"], "emerging": ["iot data analytics", "predictive quality analytics", "digital twin analytics", "ai manufacturing insights"]},
        "media":         {"critical": ["sql", "google analytics", "data visualization", "excel", "audience analytics"], "high": ["python", "content performance analytics", "social media analytics", "tableau", "engagement metrics"], "emerging": ["ai content analytics", "streaming analytics", "creator economy analytics", "real-time audience insights"]},
        "energy":        {"critical": ["sql", "excel", "data visualization", "power bi", "statistical analysis"], "high": ["python", "energy consumption analytics", "geospatial analysis", "tableau", "regulatory reporting"], "emerging": ["carbon analytics", "smart grid analytics", "renewable energy forecasting", "sustainability analytics"]},
        "automotive":    {"critical": ["sql", "excel", "data visualization", "power bi", "statistical analysis"], "high": ["python", "vehicle telemetry analysis", "quality analytics", "tableau", "supply chain analytics"], "emerging": ["connected vehicle analytics", "ev adoption analytics", "autonomous driving data analysis", "ota analytics"]}
    },
    "data_engineer": {
        "technology":    {"critical": ["python", "sql", "apache spark", "airflow", "data warehousing"], "high": ["dbt", "kafka", "snowflake", "etl/elt pipelines", "data modeling"], "emerging": ["real-time data streaming", "data mesh", "lakehouse architecture", "ai data pipelines"]},
        "finance":       {"critical": ["python", "sql", "apache spark", "data warehousing", "etl/elt pipelines"], "high": ["kafka", "snowflake", "data governance", "regulatory data pipelines", "airflow"], "emerging": ["real-time market data pipelines", "data mesh for finance", "streaming analytics", "data fabric"]},
        "healthcare":    {"critical": ["python", "sql", "data warehousing", "hipaa-compliant data pipelines", "etl/elt pipelines"], "high": ["apache spark", "hl7 fhir data integration", "airflow", "data lake", "data quality frameworks"], "emerging": ["clinical data platforms", "real-world data pipelines", "federated data sharing", "genomic data pipelines"]},
        "education":     {"critical": ["python", "sql", "data warehousing", "etl/elt pipelines", "airflow"], "high": ["dbt", "student data integration", "data lake", "cloud data platforms", "data modeling"], "emerging": ["learning data platforms", "xapi data pipelines", "real-time student analytics", "unified data mesh"]},
        "e-commerce":    {"critical": ["python", "sql", "apache spark", "data warehousing", "real-time data pipelines"], "high": ["kafka", "snowflake", "dbt", "clickstream data processing", "airflow"], "emerging": ["streaming commerce data", "composable data stack", "feature store pipelines", "event-driven data architecture"]},
        "consulting":    {"critical": ["python", "sql", "data warehousing", "etl/elt pipelines", "cloud data platforms"], "high": ["apache spark", "airflow", "dbt", "data migration", "data governance"], "emerging": ["data mesh consulting", "modern data stack", "data platform strategy", "ai-ready data infrastructure"]},
        "manufacturing": {"critical": ["python", "sql", "data warehousing", "etl/elt pipelines", "iot data integration"], "high": ["apache spark", "time-series data processing", "airflow", "sensor data pipelines", "data lake"], "emerging": ["industrial data mesh", "digital twin data pipelines", "edge data processing", "smart factory data platforms"]},
        "media":         {"critical": ["python", "sql", "apache spark", "data warehousing", "real-time data pipelines"], "high": ["kafka", "content data pipelines", "snowflake", "airflow", "clickstream processing"], "emerging": ["streaming data platforms", "ai content data pipelines", "media data mesh", "creator data platforms"]},
        "energy":        {"critical": ["python", "sql", "data warehousing", "etl/elt pipelines", "time-series data processing"], "high": ["apache spark", "scada data integration", "airflow", "geospatial data pipelines", "data lake"], "emerging": ["smart grid data platforms", "carbon data pipelines", "renewable energy data integration", "digital twin data engineering"]},
        "automotive":    {"critical": ["python", "sql", "apache spark", "data warehousing", "etl/elt pipelines"], "high": ["kafka", "vehicle telemetry pipelines", "airflow", "time-series data processing", "data lake"], "emerging": ["autonomous vehicle data pipelines", "v2x data integration", "connected car data platforms", "ota data engineering"]}
    },
    "developer_relations": {
        "technology":    {"critical": ["developer advocacy", "api documentation", "sdk development", "developer community building", "technical evangelism"], "high": ["developer experience optimization", "open source program management", "hackathon organization", "developer onboarding", "sample code creation"], "emerging": ["ai developer tools advocacy", "developer ai assistant integration", "platform engineering advocacy"]},
        "finance":       {"critical": ["fintech api evangelism", "banking api integration", "payment sdk advocacy", "financial developer ecosystem", "open banking advocacy"], "high": ["plaid integration support", "stripe developer relations", "financial data api", "regulatory api compliance"], "emerging": ["defi developer advocacy", "embedded finance sdk", "ai fintech developer tools"]},
        "healthcare":    {"critical": ["health api advocacy", "fhir integration support", "ehr developer ecosystem", "healthcare interoperability", "hipaa-compliant sdk"], "high": ["clinical data api", "health information exchange", "medical device api", "patient data platform developer support"], "emerging": ["ai health developer tools", "digital therapeutics sdk", "genomic data api advocacy"]},
        "education":     {"critical": ["edtech api advocacy", "lms integration support", "education developer community", "learning platform sdk", "lti standard implementation"], "high": ["student data api", "educational content api", "scorm compliance support", "assessment platform integration"], "emerging": ["ai education api", "adaptive learning sdk", "xr education developer tools"]},
        "e-commerce":    {"critical": ["commerce api evangelism", "shopify app development", "payment integration advocacy", "marketplace api support", "headless commerce sdk"], "high": ["cart api documentation", "product catalog api", "order management sdk", "storefront developer tools"], "emerging": ["ai commerce api", "composable commerce advocacy", "social commerce sdk"]},
        "consulting":    {"critical": ["partner developer enablement", "integration consulting", "api strategy advisory", "developer ecosystem design", "technical partnership management"], "high": ["api governance consulting", "developer portal strategy", "platform adoption consulting", "integration architecture advisory"], "emerging": ["ai integration advisory", "api monetization strategy", "developer experience consulting"]},
        "manufacturing": {"critical": ["iot platform developer relations", "industrial api advocacy", "plc integration sdk", "scada developer support", "manufacturing execution system api"], "high": ["industrial protocol documentation", "opc-ua integration support", "edge computing sdk", "digital twin api"], "emerging": ["ai manufacturing sdk", "predictive maintenance api", "smart factory developer tools"]},
        "media":         {"critical": ["media api evangelism", "content delivery sdk", "streaming platform developer relations", "cms api documentation", "video api advocacy"], "high": ["ad tech api support", "content management sdk", "media player integration", "transcoding api documentation"], "emerging": ["ai content generation api", "immersive media sdk", "creator economy developer tools"]},
        "energy":        {"critical": ["energy data api advocacy", "smart grid sdk", "utility platform developer relations", "meter data integration", "energy management api"], "high": ["scada integration documentation", "renewable energy data api", "grid monitoring sdk", "energy trading platform api"], "emerging": ["green energy api", "ev charging sdk", "carbon tracking api advocacy"]},
        "automotive":    {"critical": ["connected vehicle api", "automotive sdk advocacy", "vehicle data platform", "adas developer support", "infotainment sdk documentation"], "high": ["obd-ii integration support", "fleet management api", "mapping and navigation sdk", "vehicle diagnostics api"], "emerging": ["autonomous driving sdk", "v2x communication api", "ev charging network api"]}
    },
    "devsecops": {
        "technology":    {"critical": ["shift-left security", "sast and dast integration", "container security scanning", "infrastructure as code security", "ci/cd pipeline security"], "high": ["secrets management", "software composition analysis", "kubernetes security", "zero trust architecture", "vulnerability management"], "emerging": ["ai-powered threat detection", "supply chain security sbom", "runtime application self-protection"]},
        "finance":       {"critical": ["pci-dss compliance automation", "financial application security", "sox compliance scanning", "secure transaction pipeline", "regulatory security controls"], "high": ["api security gateway", "fraud detection integration", "encryption key management", "penetration testing automation"], "emerging": ["ai threat intelligence", "zero trust banking infrastructure", "defi smart contract security"]},
        "healthcare":    {"critical": ["hipaa security automation", "phi data protection", "medical device security", "ehr security hardening", "healthcare compliance scanning"], "high": ["clinical system access control", "health data encryption", "audit trail automation", "vulnerability assessment healthcare"], "emerging": ["ai patient data protection", "iot medical device security", "zero trust healthcare architecture"]},
        "education":     {"critical": ["ferpa compliance automation", "student data protection", "lms security hardening", "education platform security", "identity and access management"], "high": ["single sign-on security", "cloud security posture management", "endpoint detection and response", "security awareness training"], "emerging": ["ai edtech security monitoring", "zero trust campus network", "student privacy automation"]},
        "e-commerce":    {"critical": ["pci-dss pipeline security", "payment gateway security", "web application firewall", "api security testing", "fraud prevention integration"], "high": ["bot detection and mitigation", "ddos protection", "session security management", "secure checkout pipeline"], "emerging": ["ai fraud detection pipeline", "headless commerce security", "real-time threat response"]},
        "consulting":    {"critical": ["security assessment consulting", "compliance framework implementation", "devsecops maturity assessment", "security architecture review", "risk management automation"], "high": ["incident response planning", "security governance advisory", "threat modeling consulting", "penetration testing management"], "emerging": ["ai security posture assessment", "cloud-native security consulting", "supply chain risk advisory"]},
        "manufacturing": {"critical": ["ot security integration", "scada security hardening", "industrial control system security", "network segmentation ot/it", "manufacturing compliance automation"], "high": ["plc security monitoring", "firmware security scanning", "industrial iot security", "supply chain software verification"], "emerging": ["ai anomaly detection ot", "digital twin security testing", "smart factory zero trust"]},
        "media":         {"critical": ["content delivery security", "drm pipeline security", "streaming infrastructure protection", "media asset security", "cdn security configuration"], "high": ["anti-piracy technical controls", "ad fraud prevention", "user data protection", "content integrity verification"], "emerging": ["ai deepfake detection pipeline", "immersive content security", "creator data protection"]},
        "energy":        {"critical": ["critical infrastructure security", "nerc cip compliance", "scada security monitoring", "grid cybersecurity", "operational technology security"], "high": ["energy sector threat intelligence", "remote access security", "industrial firewall management", "incident response energy sector"], "emerging": ["ai grid threat detection", "ev charging infrastructure security", "smart meter security automation"]},
        "automotive":    {"critical": ["vehicle cybersecurity", "can bus security", "ota update security", "iso 21434 compliance", "connected car security"], "high": ["ecu firmware security", "telematics security", "v2x communication security", "automotive soc monitoring"], "emerging": ["autonomous vehicle security testing", "ai automotive threat detection", "ev charging security protocols"]}
    },
    "engineering_manager": {
        "technology":    {"critical": ["technical team leadership", "agile delivery management", "sprint planning and execution", "engineering roadmap ownership", "cross-functional collaboration"], "high": ["dora metrics optimization", "technical debt management", "developer experience improvement", "platform engineering strategy", "incident management process"], "emerging": ["ai-augmented development workflows", "developer productivity engineering", "platform engineering leadership"]},
        "finance":       {"critical": ["fintech engineering leadership", "regulatory compliance engineering", "secure software development lifecycle", "financial systems reliability", "trading platform management"], "high": ["soc 2 compliance engineering", "high-frequency systems management", "payment systems engineering", "disaster recovery planning"], "emerging": ["ai financial systems leadership", "embedded finance engineering", "real-time risk platform management"]},
        "healthcare":    {"critical": ["healthcare engineering leadership", "hipaa-compliant development", "ehr integration management", "clinical software delivery", "fda software validation management"], "high": ["health data platform leadership", "interoperability standards management", "patient safety software quality", "healthcare devops"], "emerging": ["ai clinical tools engineering", "digital health platform leadership", "precision medicine engineering"]},
        "education":     {"critical": ["edtech engineering leadership", "learning platform development", "student data systems management", "accessibility engineering", "scalable assessment platform"], "high": ["lms engineering management", "content delivery optimization", "educational analytics platform", "ferpa-compliant development"], "emerging": ["ai education platform leadership", "adaptive learning engineering", "xr learning technology management"]},
        "e-commerce":    {"critical": ["e-commerce platform leadership", "checkout optimization engineering", "catalog and search engineering", "order management systems", "peak traffic scalability"], "high": ["recommendation engine management", "payment integration leadership", "marketplace engineering", "mobile commerce engineering"], "emerging": ["ai personalization engineering", "composable commerce leadership", "headless commerce architecture"]},
        "consulting":    {"critical": ["client delivery management", "technical consulting leadership", "solution architecture oversight", "engagement staffing and planning", "multi-client project management"], "high": ["practice area development", "technical presales leadership", "knowledge management systems", "consultant mentorship program"], "emerging": ["ai consulting delivery", "digital transformation leadership", "platform modernization management"]},
        "manufacturing": {"critical": ["manufacturing systems engineering leadership", "mes platform management", "ot/it integration management", "production software delivery", "industrial automation engineering"], "high": ["quality management systems engineering", "supply chain software leadership", "erp systems management", "industrial iot engineering"], "emerging": ["smart factory engineering leadership", "digital twin platform management", "ai manufacturing systems"]},
        "media":         {"critical": ["media platform engineering leadership", "streaming infrastructure management", "content management systems engineering", "ad tech platform leadership", "video delivery engineering"], "high": ["cms engineering management", "media workflow automation", "audience analytics engineering", "live streaming platform management"], "emerging": ["ai content platform leadership", "immersive media engineering", "creator tools engineering"]},
        "energy":        {"critical": ["energy systems engineering leadership", "grid software management", "scada modernization leadership", "renewable energy platform engineering", "utility software delivery"], "high": ["smart grid engineering", "energy trading platform management", "asset management systems engineering", "field operations technology"], "emerging": ["ai energy optimization leadership", "ev infrastructure engineering", "carbon management platform"]},
        "automotive":    {"critical": ["automotive software engineering leadership", "embedded systems management", "adas engineering leadership", "vehicle platform software", "functional safety management"], "high": ["infotainment platform engineering", "connected vehicle engineering", "powertrain software management", "iso 26262 compliance leadership"], "emerging": ["autonomous driving engineering leadership", "sdr vehicle architecture", "ev software platform management"]}
    },
    "financial_analyst": {
        "technology":    {"critical": ["financial modeling", "saas metrics", "arr/mrr analysis", "dcf valuation", "cohort analysis"], "high": ["ltv/cac modeling", "unit economics", "cap table management", "scenario analysis"], "emerging": ["ai-driven forecasting", "real-time financial dashboards", "predictive revenue modeling"]},
        "finance":       {"critical": ["dcf valuation", "comparable company analysis", "bloomberg terminal", "financial statement analysis", "equity research"], "high": ["leveraged buyout modeling", "merger modeling", "credit analysis", "portfolio analytics"], "emerging": ["alternative data analysis", "esg scoring models", "machine learning risk models"]},
        "healthcare":    {"critical": ["healthcare financial modeling", "reimbursement analysis", "budget variance analysis", "cost-benefit analysis", "capital planning"], "high": ["payer mix analysis", "drg profitability", "physician compensation modeling", "market access analytics"], "emerging": ["value-based care modeling", "digital health roi analysis", "predictive patient volume forecasting"]},
        "education":     {"critical": ["enrollment forecasting", "budget modeling", "tuition pricing analysis", "grant financial analysis", "endowment performance"], "high": ["capital campaign modeling", "program roi analysis", "financial sustainability planning", "demographic trend analysis"], "emerging": ["edtech market analysis", "online program financial modeling", "ai enrollment prediction"]},
        "e-commerce":    {"critical": ["revenue forecasting", "unit economics", "customer lifetime value", "gross margin analysis", "conversion rate analysis"], "high": ["seasonal demand modeling", "pricing optimization", "marketplace profitability", "customer acquisition cost"], "emerging": ["ai pricing models", "real-time margin tracking", "social commerce roi analysis"]},
        "consulting":    {"critical": ["financial due diligence", "market sizing", "business case development", "scenario modeling", "benchmarking analysis"], "high": ["synergy modeling", "working capital analysis", "sensitivity analysis", "industry benchmarking"], "emerging": ["ai-powered due diligence", "esg impact valuation", "digital transformation roi"]},
        "manufacturing": {"critical": ["capex analysis", "cost-volume-profit analysis", "production cost modeling", "inventory optimization", "budget forecasting"], "high": ["make-vs-buy analysis", "supply chain cost modeling", "variance analysis", "working capital optimization"], "emerging": ["iot cost analytics", "predictive maintenance roi", "sustainability investment modeling"]},
        "media":         {"critical": ["content roi analysis", "ad revenue forecasting", "subscriber growth modeling", "audience valuation", "financial modeling"], "high": ["programming cost analysis", "licensing deal modeling", "churn analysis", "platform monetization"], "emerging": ["streaming profitability modeling", "creator economy valuation", "ai content investment analysis"]},
        "energy":        {"critical": ["reserve valuation", "commodity price modeling", "project finance", "capital budgeting", "discounted cash flow"], "high": ["production decline analysis", "energy price forecasting", "joint venture economics", "regulatory impact modeling"], "emerging": ["renewable energy project finance", "carbon pricing models", "green bond analysis"]},
        "automotive":    {"critical": ["vehicle program profitability", "capex analysis", "cost modeling", "production volume forecasting", "warranty cost analysis"], "high": ["supplier cost benchmarking", "platform sharing economics", "market share analysis", "pricing strategy modeling"], "emerging": ["ev transition financial modeling", "battery cost forecasting", "autonomous vehicle roi analysis"]}
    },
    "frontend_developer": {
        "technology":    {"critical": ["react", "next.js", "typescript", "tailwind css", "web performance"], "high": ["server components", "remix", "astro", "design systems", "micro-frontends"], "emerging": ["ai-assisted ui", "web components v2", "view transitions api", "wasm ui"]},
        "finance":       {"critical": ["react", "typescript", "data visualization", "accessibility compliance", "responsive design"], "high": ["ag-grid", "d3.js", "real-time dashboards", "design tokens", "component libraries"], "emerging": ["web3 wallet ui", "ai-powered analytics ui", "edge rendering", "streaming ssr"]},
        "healthcare":    {"critical": ["react", "accessibility", "hipaa-compliant ui", "responsive design", "typescript"], "high": ["patient portal ui", "wcag 2.2", "telehealth interfaces", "design systems", "form validation"], "emerging": ["ai chatbot interfaces", "fhir dashboard ui", "voice-enabled ui", "wearable data displays"]},
        "education":     {"critical": ["react", "responsive design", "accessibility", "typescript", "progressive web apps"], "high": ["lms integration ui", "interactive content", "scorm player ui", "design systems", "i18n"], "emerging": ["ai tutor interfaces", "gamification ui", "adaptive learning ui", "ar/vr web experiences"]},
        "e-commerce":    {"critical": ["next.js", "react", "typescript", "core web vitals", "seo optimization"], "high": ["headless cms integration", "a/b testing", "checkout optimization", "image optimization", "shopify hydrogen"], "emerging": ["ai product recommendations ui", "visual search ui", "ar try-on", "edge commerce"]},
        "consulting":    {"critical": ["react", "typescript", "responsive design", "cross-browser compatibility", "design systems"], "high": ["storybook", "figma-to-code", "component documentation", "multi-tenant ui", "rapid prototyping"], "emerging": ["ai-generated components", "low-code frontend", "design-to-code automation", "micro-frontend orchestration"]},
        "manufacturing": {"critical": ["react", "typescript", "data visualization", "responsive design", "real-time dashboards"], "high": ["scada ui", "iot dashboards", "d3.js", "websocket integration", "offline-first pwa"], "emerging": ["digital twin visualization", "ar maintenance ui", "3d web rendering", "edge computing ui"]},
        "media":         {"critical": ["react", "next.js", "typescript", "video player integration", "content management ui"], "high": ["streaming ui", "infinite scroll", "image optimization", "cms headless integration", "social sharing"], "emerging": ["ai content curation ui", "immersive storytelling", "web codec api", "live collaboration ui"]},
        "energy":        {"critical": ["react", "typescript", "data visualization", "geospatial ui", "responsive design"], "high": ["mapbox integration", "real-time monitoring dashboards", "d3.js", "grid visualization", "sensor data ui"], "emerging": ["digital twin ui", "ai anomaly dashboards", "sustainability dashboards", "smart grid interfaces"]},
        "automotive":    {"critical": ["react", "typescript", "embedded ui", "responsive design", "hmi development"], "high": ["webgl", "3d car configurator", "ota update dashboards", "infotainment ui", "design systems"], "emerging": ["ar heads-up display ui", "vehicle digital twin", "v2x dashboard interfaces", "ai cockpit ui"]}
    },
    "full_stack_developer": {
        "technology":    {"critical": ["react", "node.js", "typescript", "postgresql", "rest apis"], "high": ["next.js", "docker", "graphql", "ci/cd pipelines", "cloud deployment"], "emerging": ["ai full-stack tooling", "edge computing", "serverless architecture", "t3 stack"]},
        "finance":       {"critical": ["react", "node.js", "typescript", "postgresql", "secure coding"], "high": ["real-time data processing", "financial dashboards", "api security", "docker", "automated testing"], "emerging": ["ai-powered fintech apps", "blockchain dapps", "open banking integration", "embedded finance"]},
        "healthcare":    {"critical": ["react", "python", "postgresql", "hipaa compliance", "rest apis"], "high": ["telehealth platforms", "hl7 fhir integration", "patient portals", "docker", "data encryption"], "emerging": ["ai health apps", "remote patient monitoring", "federated learning apps", "smart-on-fhir apps"]},
        "education":     {"critical": ["react", "node.js", "typescript", "postgresql", "responsive design"], "high": ["lms development", "real-time collaboration", "lti integration", "docker", "websockets"], "emerging": ["ai-powered learning platforms", "gamified education apps", "adaptive content delivery", "xapi analytics"]},
        "e-commerce":    {"critical": ["next.js", "node.js", "typescript", "postgresql", "rest apis"], "high": ["payment integration", "headless commerce", "elasticsearch", "redis", "a/b testing"], "emerging": ["ai personalization", "composable commerce platforms", "ar shopping experiences", "edge commerce"]},
        "consulting":    {"critical": ["react", "node.js", "typescript", "postgresql", "agile development"], "high": ["rapid prototyping", "multi-tenant saas", "docker", "ci/cd pipelines", "client-facing demos"], "emerging": ["ai-powered mvps", "low-code integration", "platform engineering", "internal developer platforms"]},
        "manufacturing": {"critical": ["react", "python", "postgresql", "rest apis", "real-time dashboards"], "high": ["iot integration", "mqtt", "docker", "data visualization", "sensor data apps"], "emerging": ["digital twin apps", "predictive maintenance dashboards", "edge full-stack", "industrial ai apps"]},
        "media":         {"critical": ["next.js", "node.js", "typescript", "postgresql", "cms development"], "high": ["video streaming platforms", "cdn integration", "headless cms", "redis", "seo optimization"], "emerging": ["ai content platforms", "real-time collaboration tools", "generative media tools", "creator economy platforms"]},
        "energy":        {"critical": ["react", "python", "postgresql", "data visualization", "rest apis"], "high": ["geospatial applications", "real-time monitoring", "docker", "time-series data", "grid dashboards"], "emerging": ["smart grid apps", "carbon footprint platforms", "sustainability dashboards", "ai energy management"]},
        "automotive":    {"critical": ["react", "python", "postgresql", "rest apis", "real-time data"], "high": ["iot dashboards", "ota management platforms", "docker", "telematics apps", "fleet management ui"], "emerging": ["connected vehicle apps", "ev charging platforms", "autonomous vehicle dashboards", "v2x monitoring"]}
    },
    "game_developer": {
        "technology":    {"critical": ["unity", "unreal engine 5", "c++", "c#", "3d graphics programming"], "high": ["game physics", "shader programming", "multiplayer networking", "version control"], "emerging": ["ai npc behavior", "procedural generation", "cloud gaming integration"]},
        "finance":       {"critical": ["unity", "gamification design", "simulation development", "ui/ux for fintech", "data visualization"], "high": ["real-time rendering", "interactive dashboards", "user engagement mechanics", "performance optimization"], "emerging": ["metaverse finance experiences", "ai trading simulations", "blockchain game assets"]},
        "healthcare":    {"critical": ["unity", "medical simulation", "vr therapy development", "3d anatomical modeling", "haptic feedback"], "high": ["surgical simulation", "patient education games", "rehabilitation gamification", "accessible game design"], "emerging": ["ai-driven health games", "vr exposure therapy", "digital therapeutics gaming"]},
        "education":     {"critical": ["unity", "educational game design", "gamification", "interactive simulations", "cross-platform development"], "high": ["adaptive learning games", "xr educational content", "accessibility design", "lms integration"], "emerging": ["ai adaptive difficulty", "metaverse classrooms", "ar learning games"]},
        "e-commerce":    {"critical": ["unity", "3d product visualization", "webgl", "interactive experiences", "performance optimization"], "high": ["ar try-on features", "virtual showrooms", "real-time rendering", "mobile optimization"], "emerging": ["metaverse shopping experiences", "ai-generated 3d models", "spatial commerce"]},
        "consulting":    {"critical": ["unity", "unreal engine", "prototype development", "technical documentation", "client presentations"], "high": ["proof of concept development", "cross-platform strategy", "performance benchmarking", "architecture design"], "emerging": ["xr consulting projects", "ai game prototyping", "digital twin visualization"]},
        "manufacturing": {"critical": ["unity", "digital twin visualization", "3d modeling", "simulation development", "industrial vr"], "high": ["training simulations", "assembly process visualization", "cad integration", "real-time rendering"], "emerging": ["ar maintenance training", "ai defect simulation", "metaverse factory planning"]},
        "media":         {"critical": ["unreal engine 5", "real-time cinematics", "virtual production", "motion capture", "narrative design"], "high": ["character animation", "level design", "sound design integration", "live service game design"], "emerging": ["ai-driven narratives", "user-generated content tools", "virtual concert platforms"]},
        "energy":        {"critical": ["unity", "simulation development", "3d visualization", "vr safety training", "industrial modeling"], "high": ["hazard simulation", "plant walkthrough vr", "data visualization", "terrain modeling"], "emerging": ["digital twin gaming engines", "ar field training", "ai-driven safety simulations"]},
        "automotive":    {"critical": ["unreal engine 5", "automotive visualization", "vr driving simulation", "3d modeling", "real-time rendering"], "high": ["hmi prototyping", "car configurator development", "physics simulation", "vr design review"], "emerging": ["autonomous driving simulation", "metaverse showrooms", "ai driving behavior modeling"]}
    },
    "hr_manager": {
        "technology":    {"critical": ["talent acquisition", "employee engagement", "hris management", "compensation benchmarking", "dei strategy"], "high": ["stock option administration", "engineering retention programs", "remote work policy", "hr analytics"], "emerging": ["ai recruiting tools", "skills-based hiring", "employee experience platforms"]},
        "finance":       {"critical": ["regulatory compliance", "compensation structuring", "performance management", "talent acquisition", "succession planning"], "high": ["series licensing requirements", "bonus administration", "labor law compliance", "workforce planning"], "emerging": ["ai-driven talent analytics", "hybrid work optimization", "pay equity analysis tools"]},
        "healthcare":    {"critical": ["clinical staffing", "credentialing", "labor relations", "employee health compliance", "retention strategies"], "high": ["nurse recruitment", "shift scheduling", "hipaa training programs", "burnout prevention"], "emerging": ["ai nurse scheduling", "telehealth workforce management", "predictive turnover analytics"]},
        "education":     {"critical": ["faculty recruitment", "tenure administration", "title ix compliance", "collective bargaining", "professional development"], "high": ["adjunct management", "benefits administration", "diversity hiring initiatives", "onboarding programs"], "emerging": ["ai applicant screening", "remote faculty engagement", "skills-based credentialing"]},
        "e-commerce":    {"critical": ["high-volume recruiting", "seasonal workforce planning", "warehouse staffing", "employee retention", "onboarding automation"], "high": ["gig workforce management", "compensation benchmarking", "employer branding", "culture building"], "emerging": ["ai talent matching", "predictive attrition models", "flexible work platforms"]},
        "consulting":    {"critical": ["campus recruiting", "performance evaluation", "utilization management", "talent development", "retention programs"], "high": ["promotion cycle management", "alumni relations", "mentorship programs", "career path design"], "emerging": ["skills taxonomy platforms", "ai performance insights", "internal talent marketplace"]},
        "manufacturing": {"critical": ["labor relations", "osha compliance", "shift management", "workforce planning", "safety training"], "high": ["union negotiations", "apprenticeship programs", "workers compensation", "attendance management"], "emerging": ["ai safety monitoring", "robotic workforce integration", "predictive labor demand"]},
        "media":         {"critical": ["creative talent acquisition", "freelancer management", "contract negotiation", "diversity hiring", "talent retention"], "high": ["production staffing", "union compliance", "intellectual property onboarding", "benefits for contractors"], "emerging": ["ai creative talent matching", "remote production workforce", "creator economy hr tools"]},
        "energy":        {"critical": ["safety compliance", "workforce planning", "field staffing", "labor relations", "regulatory training"], "high": ["rotational workforce management", "hazardous environment certification", "expatriate management", "succession planning"], "emerging": ["renewable energy reskilling", "ai workforce safety analytics", "green jobs training programs"]},
        "automotive":    {"critical": ["manufacturing workforce planning", "uaw relations", "safety training", "talent acquisition", "shift management"], "high": ["apprenticeship programs", "lean workforce development", "ergonomic assessments", "multilingual workforce support"], "emerging": ["ev reskilling programs", "ai-driven workforce analytics", "autonomous vehicle talent pipeline"]}
    },
    "ios_developer": {
        "technology":    {"critical": ["swift", "swiftui", "uikit", "combine framework", "xcode"], "high": ["core data", "swift concurrency", "spm", "unit testing with xctest"], "emerging": ["swift 6 strict concurrency", "visionos development", "swift macros"]},
        "finance":       {"critical": ["swift", "swiftui", "biometric authentication", "keychain services", "encryption"], "high": ["real-time data streaming", "plaid sdk integration", "app attest", "secure enclave"], "emerging": ["on-device ai fraud detection", "passkeys implementation", "apple pay tap to pay"]},
        "healthcare":    {"critical": ["swift", "healthkit", "hipaa-compliant development", "core bluetooth", "swiftui"], "high": ["fhir integration", "researchkit", "carekit", "background processing"], "emerging": ["on-device health ai", "visionos medical imaging", "remote patient monitoring"]},
        "education":     {"critical": ["swift", "swiftui", "avfoundation", "push notifications", "accessibility"], "high": ["pencilkit", "classkit integration", "managed app configuration", "content caching"], "emerging": ["ai tutor integration", "ar quick look education", "swift playgrounds authoring"]},
        "e-commerce":    {"critical": ["swift", "swiftui", "storekit 2", "apple pay", "push notifications"], "high": ["deep linking", "app clips", "core spotlight indexing", "analytics integration"], "emerging": ["ar quick look shopping", "ai-powered search", "live activities for orders"]},
        "consulting":    {"critical": ["swift", "swiftui", "clean architecture", "xctest", "ci/cd with xcode cloud"], "high": ["modular architecture", "swift package manager", "code review practices", "api client design"], "emerging": ["swift 6 migration consulting", "visionos prototyping", "tuist project management"]},
        "manufacturing": {"critical": ["swift", "core bluetooth", "core nfc", "avfoundation", "offline-first architecture"], "high": ["mdm compatibility", "barcode scanning", "real-time data sync", "industrial iot integration"], "emerging": ["ar manufacturing guides", "on-device ml quality inspection", "lidar scanning integration"]},
        "media":         {"critical": ["swift", "avfoundation", "swiftui", "fairplay drm", "core media"], "high": ["http live streaming", "picture-in-picture", "airplay integration", "shareplay"], "emerging": ["spatial video", "visionos media apps", "interactive streaming features"]},
        "energy":        {"critical": ["swift", "mapkit", "core location", "offline-first architecture", "core bluetooth"], "high": ["field data capture", "push notifications", "background app refresh", "charts framework"], "emerging": ["ar field inspection", "iot device management", "drone telemetry integration"]},
        "automotive":    {"critical": ["swift", "carplay development", "core bluetooth", "mapkit", "core location"], "high": ["sirikit integration", "external accessory framework", "real-time telematics", "navigation sdk"], "emerging": ["digital car key api", "ev charging integration", "visionos automotive hud"]}
    },
    "lawyer": {
        "technology":    {"critical": ["intellectual property law", "data privacy compliance", "software licensing", "gdpr/ccpa", "saas agreements"], "high": ["open source licensing", "patent prosecution", "terms of service", "employment law"], "emerging": ["ai regulation", "generative ai ip law", "algorithmic accountability"]},
        "finance":       {"critical": ["securities regulation", "compliance management", "contract law", "dodd-frank", "aml/kyc"], "high": ["corporate governance", "regulatory filings", "derivatives regulation", "fund formation"], "emerging": ["crypto regulation", "defi legal frameworks", "esg disclosure requirements"]},
        "healthcare":    {"critical": ["hipaa compliance", "healthcare regulatory law", "fda submissions", "medical malpractice", "stark law"], "high": ["clinical trial agreements", "anti-kickback compliance", "telemedicine regulation", "pharmaceutical licensing"], "emerging": ["digital health regulation", "ai diagnostic liability", "health data interoperability law"]},
        "education":     {"critical": ["title ix compliance", "ferpa", "student rights", "accreditation law", "employment law"], "high": ["intellectual property policy", "research compliance", "disability accommodation", "contract administration"], "emerging": ["ai in education policy", "online learning regulation", "data privacy in edtech"]},
        "e-commerce":    {"critical": ["consumer protection law", "terms and conditions", "data privacy compliance", "payment regulations", "advertising law"], "high": ["marketplace liability", "cross-border trade law", "product liability", "refund policy compliance"], "emerging": ["ai transparency regulations", "social commerce legal frameworks", "digital accessibility compliance"]},
        "consulting":    {"critical": ["contract negotiation", "nda management", "liability management", "client engagement agreements", "regulatory advisory"], "high": ["non-compete enforcement", "intellectual property protection", "subcontractor agreements", "conflict of interest policy"], "emerging": ["ai consulting liability", "cross-border data advisory", "esg regulatory consulting"]},
        "manufacturing": {"critical": ["product liability", "environmental compliance", "osha regulations", "supply chain contracts", "trade compliance"], "high": ["patent protection", "warranty law", "labor law", "import/export regulations"], "emerging": ["esg regulatory compliance", "supply chain due diligence laws", "carbon emission regulations"]},
        "media":         {"critical": ["content licensing", "copyright law", "defamation law", "first amendment", "talent contracts"], "high": ["distribution agreements", "music licensing", "right of publicity", "fcc compliance"], "emerging": ["ai-generated content ip", "deepfake legislation", "creator economy legal frameworks"]},
        "energy":        {"critical": ["energy regulatory law", "environmental law", "ferc compliance", "land use permits", "contract negotiation"], "high": ["power purchase agreements", "mineral rights", "pipeline easements", "nepa compliance"], "emerging": ["carbon credit regulations", "renewable energy incentive law", "hydrogen regulatory frameworks"]},
        "automotive":    {"critical": ["product liability", "regulatory compliance", "patent law", "dealer franchise law", "recall management"], "high": ["emissions regulations", "supply chain contracts", "warranty litigation", "trade compliance"], "emerging": ["autonomous vehicle liability", "ev regulatory frameworks", "connected vehicle data privacy"]}
    },
    "machine_learning_engineer": {
        "technology":    {"critical": ["pytorch", "tensorflow", "ml pipelines", "model deployment", "feature engineering"], "high": ["mlflow", "model optimization", "distributed training", "experiment tracking", "scikit-learn"], "emerging": ["foundation model fine-tuning", "neural architecture search", "federated learning", "edge ml deployment"]},
        "finance":       {"critical": ["pytorch", "model deployment", "feature engineering", "time series forecasting", "risk modeling"], "high": ["xgboost", "fraud detection models", "credit scoring ml", "backtesting frameworks", "model validation"], "emerging": ["explainable ai", "synthetic financial data", "graph neural networks for fraud", "quantum machine learning"]},
        "healthcare":    {"critical": ["pytorch", "model deployment", "medical imaging ml", "feature engineering", "hipaa-compliant ml"], "high": ["biomedical nlp models", "survival analysis", "clinical trial ml", "federated learning", "model validation"], "emerging": ["multi-modal medical ml", "ai drug discovery ml", "digital biomarkers", "precision medicine models"]},
        "education":     {"critical": ["pytorch", "model deployment", "feature engineering", "recommendation systems", "nlp models"], "high": ["student performance prediction", "adaptive learning models", "content recommendation", "scikit-learn", "experiment tracking"], "emerging": ["knowledge graph models", "learning trajectory prediction", "ai assessment models", "personalized learning ml"]},
        "e-commerce":    {"critical": ["pytorch", "recommendation systems", "model deployment", "feature engineering", "a/b testing ml"], "high": ["search ranking models", "demand forecasting", "customer segmentation", "real-time inference", "embedding models"], "emerging": ["graph neural networks", "multi-task learning", "causal inference for e-commerce", "on-device recommendation"]},
        "consulting":    {"critical": ["pytorch", "model deployment", "feature engineering", "ml pipelines", "model validation"], "high": ["mlflow", "cloud ml platforms", "model interpretability", "experiment tracking", "automated ml"], "emerging": ["responsible ai implementation", "ml platform consulting", "edge ml strategy", "foundation model customization"]},
        "manufacturing": {"critical": ["pytorch", "computer vision", "predictive maintenance ml", "anomaly detection", "feature engineering"], "high": ["time series models", "quality control ml", "sensor data ml", "model deployment at edge", "industrial cv"], "emerging": ["physics-informed ml", "digital twin ml", "generative design ml", "reinforcement learning for manufacturing"]},
        "media":         {"critical": ["pytorch", "recommendation systems", "nlp models", "model deployment", "feature engineering"], "high": ["content classification", "sentiment analysis", "user engagement models", "real-time inference", "embedding models"], "emerging": ["generative media models", "multi-modal content ml", "creator analytics ml", "deepfake detection"]},
        "energy":        {"critical": ["pytorch", "time series forecasting", "anomaly detection", "model deployment", "feature engineering"], "high": ["energy demand prediction", "sensor data ml", "geospatial ml", "optimization models", "model validation"], "emerging": ["physics-informed neural networks", "carbon emission models", "smart grid ml", "climate prediction ml"]},
        "automotive":    {"critical": ["pytorch", "computer vision", "sensor fusion ml", "model deployment", "feature engineering"], "high": ["object detection", "lidar point cloud processing", "autonomous driving ml", "real-time inference", "model optimization"], "emerging": ["self-supervised driving models", "v2x ml", "simulation-to-real transfer", "neural radiance fields"]}
    },
    "medical_assistant": {
        "technology":    {"critical": ["ehr data entry", "patient scheduling software", "electronic health records", "practice management systems", "medical billing software"], "high": ["telehealth support coordination", "health information exchange", "patient portal management", "clinical data capture"], "emerging": ["ai appointment scheduling", "automated vitals documentation", "voice-enabled ehr charting"]},
        "finance":       {"critical": ["medical billing and coding", "insurance verification", "prior authorization processing", "claims submission", "revenue cycle support"], "high": ["patient financial counseling", "copay collection", "benefits verification", "denial management support"], "emerging": ["automated eligibility verification", "ai coding assistance", "digital payment processing"]},
        "healthcare":    {"critical": ["vital signs measurement", "patient intake processing", "specimen collection", "clinical documentation", "medication reconciliation"], "high": ["point-of-care testing", "wound care assistance", "injection administration", "sterilization protocols", "referral coordination"], "emerging": ["remote patient monitoring support", "ai-assisted documentation", "digital health screening tools"]},
        "education":     {"critical": ["student health clinic support", "immunization records management", "school health screening", "health education assistance", "student medical records"], "high": ["first aid response", "medication administration tracking", "allergy management protocols", "special needs health support"], "emerging": ["digital student health portal", "telehealth school clinic", "ai health record management"]},
        "e-commerce":    {"critical": ["virtual clinic support", "online appointment coordination", "digital patient intake", "telemedicine technical support", "electronic prescription processing"], "high": ["patient onboarding digital workflow", "remote vitals collection guidance", "health product order processing", "virtual care scheduling"], "emerging": ["chatbot patient intake", "ai scheduling optimization", "digital health kit coordination"]},
        "consulting":    {"critical": ["clinical workflow documentation", "practice efficiency analysis", "patient flow optimization", "medical office operations", "quality metrics data collection"], "high": ["compliance audit support", "process improvement documentation", "patient satisfaction tracking", "resource utilization monitoring"], "emerging": ["ai workflow analysis support", "digital transformation assistance", "automated process documentation"]},
        "manufacturing": {"critical": ["occupational health clinic support", "workplace injury documentation", "drug testing administration", "osha medical recordkeeping", "physical examination assistance"], "high": ["hearing test administration", "respiratory fit testing", "workers compensation documentation", "health surveillance data entry"], "emerging": ["digital occupational health records", "automated compliance tracking", "wearable health data collection"]},
        "media":         {"critical": ["on-set medical support", "talent health screening", "production medical coordination", "first aid kit management", "health and safety documentation"], "high": ["stunt medical clearance support", "location health assessment", "cast medical records", "production health compliance"], "emerging": ["virtual production health support", "ai medical documentation", "digital health clearance forms"]},
        "energy":        {"critical": ["field clinic support", "remote site medical assistance", "emergency first response", "hazmat medical screening", "safety physical administration"], "high": ["travel immunization tracking", "heat stress monitoring", "industrial injury triage support", "medical supply inventory"], "emerging": ["remote vital signs monitoring", "drone medical supply management", "ai triage decision support"]},
        "automotive":    {"critical": ["plant medical clinic support", "pre-employment physical assistance", "workplace injury first aid", "drug screening administration", "medical recordkeeping"], "high": ["ergonomic assessment support", "vision and hearing testing", "wellness program coordination", "incident medical documentation"], "emerging": ["automated health screening", "wearable biometric data collection", "digital wellness tracking"]}
    },
    "mlops_engineer": {
        "technology":    {"critical": ["mlflow", "kubeflow", "model monitoring", "ci/cd for ml", "docker"], "high": ["feature stores", "model registry", "kubernetes", "data versioning", "ml pipeline orchestration"], "emerging": ["llmops", "gpu cluster management", "ml platform engineering", "ai gateway management"]},
        "finance":       {"critical": ["model monitoring", "ci/cd for ml", "mlflow", "model governance", "docker"], "high": ["feature stores", "model validation pipelines", "regulatory compliance automation", "data lineage", "kubernetes"], "emerging": ["llmops for finance", "real-time model retraining", "explainability pipelines", "synthetic data pipelines"]},
        "healthcare":    {"critical": ["model monitoring", "ci/cd for ml", "hipaa-compliant ml infrastructure", "mlflow", "docker"], "high": ["model validation pipelines", "data privacy automation", "feature stores", "audit trail logging", "kubernetes"], "emerging": ["federated learning ops", "clinical ai deployment", "llmops for healthcare", "medical model governance"]},
        "education":     {"critical": ["model monitoring", "ci/cd for ml", "mlflow", "docker", "ml pipeline orchestration"], "high": ["feature stores", "model registry", "cloud ml deployment", "data versioning", "experiment tracking"], "emerging": ["llmops for edtech", "adaptive model retraining", "student data privacy ops", "ai tutoring infrastructure"]},
        "e-commerce":    {"critical": ["model monitoring", "ci/cd for ml", "feature stores", "mlflow", "real-time inference infrastructure"], "high": ["a/b testing infrastructure", "model serving", "kubernetes", "data pipelines", "docker"], "emerging": ["llmops for commerce", "edge model deployment", "recommendation system ops", "real-time feature computation"]},
        "consulting":    {"critical": ["model monitoring", "ci/cd for ml", "mlflow", "cloud ml platforms", "docker"], "high": ["ml platform design", "feature stores", "kubernetes", "infrastructure as code", "model registry"], "emerging": ["llmops consulting", "ml platform strategy", "multi-cloud ml ops", "responsible ai ops"]},
        "manufacturing": {"critical": ["model monitoring", "ci/cd for ml", "edge deployment", "mlflow", "docker"], "high": ["iot ml pipelines", "model retraining automation", "sensor data pipelines", "kubernetes", "data quality monitoring"], "emerging": ["edge mlops", "industrial ai ops", "digital twin ml ops", "predictive maintenance ops"]},
        "media":         {"critical": ["model monitoring", "ci/cd for ml", "mlflow", "model serving", "docker"], "high": ["recommendation system ops", "content moderation pipelines", "feature stores", "kubernetes", "real-time inference"], "emerging": ["llmops for media", "generative ai infrastructure", "content ai pipelines", "creator ml platforms"]},
        "energy":        {"critical": ["model monitoring", "ci/cd for ml", "mlflow", "edge deployment", "docker"], "high": ["iot ml pipelines", "time series model ops", "data quality monitoring", "kubernetes", "sensor data pipelines"], "emerging": ["smart grid mlops", "carbon model ops", "digital twin ml pipelines", "energy forecasting ops"]},
        "automotive":    {"critical": ["model monitoring", "ci/cd for ml", "edge deployment", "mlflow", "docker"], "high": ["autonomous driving ml pipelines", "sensor data infrastructure", "model validation automation", "kubernetes", "simulation pipelines"], "emerging": ["v2x ml ops", "ota model updates", "safety-critical ml ops", "vehicle ai infrastructure"]}
    },
    "operations_manager": {
        "technology":    {"critical": ["process optimization", "operational efficiency", "vendor management", "sla management", "capacity planning"], "high": ["incident management", "business continuity", "cross-functional leadership", "operational metrics"], "emerging": ["ai process automation", "aiops", "predictive capacity planning"]},
        "finance":       {"critical": ["trade operations", "regulatory compliance", "process improvement", "risk management", "operational controls"], "high": ["settlement processing", "reconciliation management", "vendor oversight", "audit readiness"], "emerging": ["rpa in financial operations", "real-time transaction monitoring", "ai compliance automation"]},
        "healthcare":    {"critical": ["clinical operations", "patient flow optimization", "regulatory compliance", "quality assurance", "resource allocation"], "high": ["joint commission readiness", "supply chain management", "staff scheduling", "ehr optimization"], "emerging": ["ai patient scheduling", "telehealth operations", "predictive staffing models"]},
        "education":     {"critical": ["campus operations", "budget management", "facilities management", "enrollment operations", "compliance management"], "high": ["academic scheduling", "vendor contract management", "student services operations", "accreditation support"], "emerging": ["smart campus technology", "ai enrollment optimization", "hybrid learning operations"]},
        "e-commerce":    {"critical": ["fulfillment operations", "warehouse management", "last-mile logistics", "inventory optimization", "order management"], "high": ["returns processing", "3pl management", "demand forecasting", "shipping optimization"], "emerging": ["autonomous fulfillment", "ai inventory management", "drone delivery operations"]},
        "consulting":    {"critical": ["project delivery", "resource allocation", "client operations", "process improvement", "utilization management"], "high": ["knowledge management", "proposal operations", "quality assurance", "vendor management"], "emerging": ["ai resource optimization", "automated project tracking", "digital delivery platforms"]},
        "manufacturing": {"critical": ["lean manufacturing", "six sigma", "production planning", "quality control", "supply chain management"], "high": ["kaizen", "overall equipment effectiveness", "safety management", "just-in-time production"], "emerging": ["industry 4.0", "digital twin operations", "predictive maintenance"]},
        "media":         {"critical": ["production operations", "content delivery", "studio operations", "workflow management", "broadcast operations"], "high": ["scheduling coordination", "asset management", "vendor relations", "live event operations"], "emerging": ["cloud production workflows", "ai content scheduling", "virtual production operations"]},
        "energy":        {"critical": ["plant operations", "safety management", "regulatory compliance", "asset management", "production optimization"], "high": ["outage management", "environmental compliance", "contractor management", "reliability engineering"], "emerging": ["smart grid operations", "renewable asset management", "ai predictive maintenance"]},
        "automotive":    {"critical": ["production management", "lean manufacturing", "quality management systems", "supply chain coordination", "safety compliance"], "high": ["just-in-time delivery", "total productive maintenance", "supplier quality management", "line balancing"], "emerging": ["ev production line conversion", "digital factory", "autonomous logistics"]}
    },
    "pharmacist": {
        "technology":    {"critical": ["pharmacy information systems", "electronic prescribing", "medication management software", "clinical decision support systems", "drug database management"], "high": ["automated dispensing systems", "pharmacy benefit platform", "health data analytics", "barcode medication verification"], "emerging": ["ai drug interaction detection", "machine learning formulary optimization", "blockchain prescription tracking"]},
        "finance":       {"critical": ["pharmacy benefit management", "formulary management", "drug cost optimization", "prior authorization review", "medication therapy management"], "high": ["pharmaceutical rebate analysis", "specialty pharmacy cost containment", "drug utilization review", "clinical pharmacoeconomics"], "emerging": ["ai formulary analytics", "predictive drug spend modeling", "digital pharmacy benefits platform"]},
        "healthcare":    {"critical": ["clinical pharmacy practice", "medication therapy management", "drug interaction screening", "patient medication counseling", "antimicrobial stewardship"], "high": ["pharmacokinetic dosing", "adverse drug reaction monitoring", "immunization administration", "chronic disease medication management", "compounding pharmacy"], "emerging": ["pharmacogenomic dosing", "ai medication optimization", "precision medicine pharmacy"]},
        "education":     {"critical": ["pharmacy curriculum instruction", "clinical preceptor", "student pharmacist supervision", "pharmacy practice lab", "naplex preparation"], "high": ["interprofessional education facilitation", "pharmacy residency coordination", "clinical rotation management", "competency assessment design"], "emerging": ["virtual pharmacy simulation", "ai-adaptive pharmacy education", "digital drug reference training"]},
        "e-commerce":    {"critical": ["online pharmacy operations", "digital prescription fulfillment", "mail-order pharmacy management", "patient medication adherence", "telepharmacy services"], "high": ["pharmacy logistics optimization", "medication delivery coordination", "digital patient counseling", "automated refill management"], "emerging": ["ai medication adherence prediction", "drone pharmacy delivery", "digital therapeutics integration"]},
        "consulting":    {"critical": ["pharmaceutical consulting", "drug regulatory advisory", "formulary strategy consulting", "clinical trial pharmacology", "medication safety consulting"], "high": ["pharmacy operations optimization", "healthcare policy advisory", "pharmaceutical market access", "pharmacovigilance consulting"], "emerging": ["digital pharmacy transformation", "ai drug discovery consulting", "real-world evidence pharmacy"]},
        "manufacturing": {"critical": ["pharmaceutical manufacturing oversight", "gmp compliance", "drug product quality assurance", "batch record review", "stability testing management"], "high": ["pharmaceutical supply chain", "raw material qualification", "process validation", "regulatory submission support"], "emerging": ["continuous manufacturing pharmacy", "ai quality prediction", "digital twin pharmaceutical process"]},
        "media":         {"critical": ["pharmaceutical content review", "drug information accuracy", "health media advisory", "medication safety communication", "consumer drug education"], "high": ["clinical trial results communication", "pharmacy thought leadership", "drug recall communication", "patient safety messaging"], "emerging": ["ai pharma content moderation", "digital health literacy campaigns", "social media drug safety monitoring"]},
        "energy":        {"critical": ["industrial pharmacy services", "hazardous substance antidote management", "remote site medication supply", "occupational exposure treatment", "emergency medication protocols"], "high": ["travel medicine pharmacy", "field clinic pharmaceutical supply", "chemical exposure treatment protocols", "workplace drug testing oversight"], "emerging": ["remote telepharmacy services", "ai medication inventory forecasting", "drone medication delivery"]},
        "automotive":    {"critical": ["workplace pharmacy services", "occupational health medication management", "drug testing program oversight", "industrial first aid medication", "employee wellness pharmacy"], "high": ["chronic disease management pharmacy", "injury medication protocols", "on-site clinic pharmacy", "substance abuse program support"], "emerging": ["automated medication dispensing", "predictive health pharmacy analytics", "digital employee health platform"]}
    },
    "physical_therapist": {
        "technology":    {"critical": ["telerehabilitation platform", "physical therapy ehr", "digital exercise prescription", "motion capture analysis", "virtual rehabilitation technology"], "high": ["wearable movement sensors", "patient outcome tracking software", "remote therapeutic monitoring", "biomechanical analysis tools"], "emerging": ["ai movement assessment", "vr rehabilitation therapy", "robotic-assisted rehabilitation"]},
        "finance":       {"critical": ["insurance authorization management", "cpt coding physical therapy", "documentation for reimbursement", "utilization review compliance", "value-based pt outcomes"], "high": ["patient financial counseling", "productivity benchmarking", "therapy cap management", "bundled payment rehabilitation"], "emerging": ["ai documentation optimization", "predictive outcome modeling", "digital prior authorization"]},
        "healthcare":    {"critical": ["musculoskeletal rehabilitation", "manual therapy techniques", "therapeutic exercise prescription", "functional capacity evaluation", "patient mobility assessment"], "high": ["neurological rehabilitation", "post-surgical rehabilitation", "gait analysis and training", "pain management strategies", "vestibular rehabilitation"], "emerging": ["blood flow restriction therapy", "dry needling certification", "precision rehabilitation protocols"]},
        "education":     {"critical": ["clinical education coordinator", "physical therapy student supervision", "dpt program instruction", "clinical competency evaluation", "anatomy lab facilitation"], "high": ["standardized patient assessment", "interprofessional education", "clinical reasoning development", "capce continuing education"], "emerging": ["virtual anatomy instruction", "ai movement analysis teaching tools", "simulation-based pt education"]},
        "e-commerce":    {"critical": ["virtual physical therapy sessions", "digital home exercise program", "online patient intake", "remote outcome assessment", "asynchronous telerehab"], "high": ["patient engagement app integration", "digital therapeutic product evaluation", "wearable therapy compliance tracking", "online wellness program"], "emerging": ["ai exercise form correction", "gamified rehabilitation platform", "digital musculoskeletal screening"]},
        "consulting":    {"critical": ["ergonomic consulting", "workplace injury prevention", "functional job analysis", "return-to-work program design", "disability management consulting"], "high": ["wellness program consulting", "injury risk assessment", "rehabilitation program audit", "physical demands analysis"], "emerging": ["ai ergonomic assessment", "digital workplace wellness", "predictive injury prevention consulting"]},
        "manufacturing": {"critical": ["industrial rehabilitation", "workplace ergonomic assessment", "injury prevention program", "functional capacity evaluation", "return-to-work rehabilitation"], "high": ["job site physical demands analysis", "repetitive strain injury treatment", "pre-employment physical screening", "work conditioning program"], "emerging": ["exoskeleton fitting and training", "wearable ergonomic monitoring", "ai injury risk prediction"]},
        "media":         {"critical": ["performing arts physical therapy", "movement analysis for performers", "repetitive use injury treatment", "voice and body mechanics", "production set wellness"], "high": ["stunt performer rehabilitation", "musician injury prevention", "dance medicine", "on-set injury management"], "emerging": ["motion capture rehabilitation", "virtual production ergonomics", "ai movement optimization"]},
        "energy":        {"critical": ["industrial rehabilitation specialist", "remote site physical therapy", "heavy labor injury prevention", "offshore worker rehabilitation", "manual handling training"], "high": ["confined space injury management", "heat-related injury rehabilitation", "fall injury treatment", "industrial ergonomic consulting"], "emerging": ["telerehab for remote workers", "wearable injury prevention", "predictive musculoskeletal analytics"]},
        "automotive":    {"critical": ["assembly line ergonomic assessment", "repetitive motion injury treatment", "industrial physical therapy", "return-to-work program", "workplace injury rehabilitation"], "high": ["pre-shift stretching program", "cumulative trauma disorder treatment", "functional capacity testing", "work hardening program"], "emerging": ["exoskeleton ergonomic support", "ai workstation optimization", "wearable fatigue detection"]}
    },
    "physician": {
        "technology":    {"critical": ["health tech advisory", "clinical validation", "digital health", "medical device consulting", "ai clinical review"], "high": ["telehealth platform", "ehr systems", "clinical decision support", "health data analytics"], "emerging": ["ai diagnostics", "remote patient monitoring", "precision medicine ai"]},
        "finance":       {"critical": ["utilization management", "clinical documentation integrity", "value-based care", "medical cost optimization", "risk adjustment coding"], "high": ["health plan medical director", "clinical underwriting", "population health analytics", "actuarial clinical liaison"], "emerging": ["ai claims review", "predictive risk modeling", "digital health roi"]},
        "healthcare":    {"critical": ["evidence-based medicine", "patient-centered care", "clinical quality metrics", "hipaa compliance", "epic ehr"], "high": ["chronic disease management", "interdisciplinary care team", "clinical pathway design", "patient safety culture"], "emerging": ["genomic medicine", "ai-assisted diagnosis", "social determinants of health", "value-based reimbursement"]},
        "education":     {"critical": ["medical education curriculum", "clinical skills assessment", "residency program director", "competency-based medical education", "simulation-based training"], "high": ["osce examination design", "graduate medical education", "clinical preceptorship", "accreditation compliance"], "emerging": ["virtual reality clinical simulation", "ai-adaptive medical learning", "interprofessional education"]},
        "e-commerce":    {"critical": ["telemedicine platform", "direct-to-consumer health", "online patient consultation", "digital prescription management", "virtual care delivery"], "high": ["remote diagnostic services", "health marketplace advisory", "dtc health compliance", "patient engagement platform"], "emerging": ["ai triage chatbot", "wearable health integration", "digital therapeutics"]},
        "consulting":    {"critical": ["clinical strategy consulting", "healthcare transformation", "physician advisory services", "medical affairs strategy", "clinical operations improvement"], "high": ["healthcare market assessment", "clinical trial design", "regulatory strategy advisory", "health system optimization"], "emerging": ["digital health strategy", "ai clinical implementation", "precision medicine consulting"]},
        "manufacturing": {"critical": ["medical device clinical evaluation", "clinical trial oversight", "product safety assessment", "fda clinical submission", "gcp compliance"], "high": ["clinical investigation design", "post-market surveillance", "medical science liaison", "biocompatibility assessment"], "emerging": ["ai-enabled medical devices", "3d-printed implant evaluation", "digital biomarker validation"]},
        "media":         {"critical": ["medical content review", "clinical accuracy verification", "health communication strategy", "medical journalism advisory", "public health messaging"], "high": ["patient education content", "health literacy advocacy", "clinical editorial board", "medical media consulting"], "emerging": ["ai health content moderation", "digital health influencer strategy", "podcast medical advisory"]},
        "energy":        {"critical": ["occupational health physician", "workplace injury management", "industrial hygiene oversight", "fitness-for-duty evaluation", "hazardous exposure assessment"], "high": ["emergency response medical director", "environmental health risk assessment", "offshore medical operations", "radiation safety officer"], "emerging": ["remote site telemedicine", "wearable health monitoring", "predictive injury analytics"]},
        "automotive":    {"critical": ["occupational medicine", "ergonomic injury prevention", "workplace health program", "return-to-work assessment", "injury case management"], "high": ["industrial health surveillance", "respiratory protection program", "noise exposure management", "heat stress prevention"], "emerging": ["ev battery hazard assessment", "autonomous vehicle safety research", "biometric driver monitoring"]}
    },
    "project_manager": {
        "technology":    {"critical": ["agile methodology", "scrum master", "sprint planning", "jira", "stakeholder management"], "high": ["product roadmap", "release management", "cross-functional coordination", "risk mitigation"], "emerging": ["ai project tracking", "github projects", "predictive project analytics"]},
        "finance":       {"critical": ["regulatory project management", "pmp certification", "waterfall methodology", "risk management", "compliance deliverables"], "high": ["change management", "vendor management", "budget tracking", "audit project coordination"], "emerging": ["rpa implementation management", "digital banking transformation", "agile in financial services"]},
        "healthcare":    {"critical": ["clinical project management", "hipaa compliance", "ehr implementation", "quality improvement projects", "regulatory submissions"], "high": ["clinical trial management", "patient safety initiatives", "cross-departmental coordination", "go-live management"], "emerging": ["digital health deployment", "telehealth rollout", "ai clinical tool implementation"]},
        "education":     {"critical": ["curriculum implementation", "accreditation projects", "grant-funded project management", "campus renovation", "stakeholder coordination"], "high": ["lms deployment", "academic program launches", "cross-departmental planning", "budget management"], "emerging": ["edtech platform rollout", "hybrid learning infrastructure", "ai tool pilot programs"]},
        "e-commerce":    {"critical": ["platform migration", "product launch management", "cross-functional coordination", "agile delivery", "vendor integration"], "high": ["site redesign projects", "payment system integration", "warehouse automation projects", "seasonal planning"], "emerging": ["headless commerce migration", "ai feature deployment", "composable architecture projects"]},
        "consulting":    {"critical": ["engagement management", "client delivery", "workstream management", "resource planning", "milestone tracking"], "high": ["proposal development", "multi-workstream coordination", "executive steering committees", "deliverable management"], "emerging": ["ai-assisted project planning", "digital delivery frameworks", "remote engagement management"]},
        "manufacturing": {"critical": ["new product introduction", "capital project management", "production line setup", "lean project management", "safety compliance projects"], "high": ["supplier qualification projects", "factory expansion", "equipment installation", "process improvement"], "emerging": ["smart factory implementation", "digital twin deployment", "mes system rollout"]},
        "media":         {"critical": ["production management", "content delivery schedules", "launch campaigns", "cross-platform coordination", "budget management"], "high": ["live event management", "post-production workflows", "vendor coordination", "talent scheduling"], "emerging": ["virtual production management", "ai content pipeline", "streaming platform launches"]},
        "energy":        {"critical": ["capital project management", "epc project delivery", "safety compliance", "regulatory approvals", "contractor management"], "high": ["plant turnaround management", "environmental impact projects", "commissioning management", "procurement coordination"], "emerging": ["renewable energy project management", "battery storage deployment", "grid modernization projects"]},
        "automotive":    {"critical": ["vehicle program management", "apqp", "gate review management", "supplier coordination", "launch readiness"], "high": ["design validation projects", "tooling projects", "production readiness reviews", "cost reduction initiatives"], "emerging": ["ev platform development", "adas integration projects", "connected vehicle feature rollouts"]}
    },
    "qa_engineer": {
        "technology":    {"critical": ["test automation", "selenium", "cypress", "ci/cd testing", "api testing"], "high": ["playwright", "performance testing", "jest", "test strategy", "bdd"], "emerging": ["ai-assisted testing", "visual regression testing", "chaos engineering", "shift-left testing"]},
        "finance":       {"critical": ["test automation", "selenium", "api testing", "regression testing", "ci/cd testing"], "high": ["performance testing", "security testing", "compliance testing", "jmeter", "test data management"], "emerging": ["ai test generation", "continuous compliance testing", "chaos engineering for fintech", "real-time transaction testing"]},
        "healthcare":    {"critical": ["test automation", "selenium", "api testing", "regulatory testing", "ci/cd testing"], "high": ["hipaa compliance testing", "hl7 fhir testing", "performance testing", "accessibility testing", "test documentation"], "emerging": ["ai test automation for healthcare", "medical device software testing", "telehealth testing", "clinical workflow testing"]},
        "education":     {"critical": ["test automation", "selenium", "cypress", "api testing", "ci/cd testing"], "high": ["accessibility testing", "cross-browser testing", "performance testing", "lms testing", "mobile testing"], "emerging": ["ai-assisted testing", "adaptive learning testing", "lti integration testing", "gamification qa"]},
        "e-commerce":    {"critical": ["test automation", "selenium", "cypress", "api testing", "performance testing"], "high": ["load testing", "payment gateway testing", "a/b test validation", "ci/cd testing", "mobile testing"], "emerging": ["ai test generation", "visual regression testing", "checkout flow automation", "real-time inventory testing"]},
        "consulting":    {"critical": ["test automation", "selenium", "test strategy", "api testing", "ci/cd testing"], "high": ["playwright", "performance testing", "test framework design", "cross-platform testing", "bdd"], "emerging": ["ai-powered test consulting", "test platform strategy", "quality engineering", "continuous testing frameworks"]},
        "manufacturing": {"critical": ["test automation", "selenium", "api testing", "regression testing", "ci/cd testing"], "high": ["iot testing", "performance testing", "embedded systems testing", "hardware-in-the-loop testing", "scada testing"], "emerging": ["digital twin testing", "industrial iot qa", "predictive quality testing", "edge computing testing"]},
        "media":         {"critical": ["test automation", "selenium", "cypress", "api testing", "ci/cd testing"], "high": ["video streaming testing", "cross-browser testing", "performance testing", "accessibility testing", "mobile testing"], "emerging": ["ai content testing", "streaming quality assurance", "visual regression testing", "real-time collaboration testing"]},
        "energy":        {"critical": ["test automation", "selenium", "api testing", "regression testing", "ci/cd testing"], "high": ["scada system testing", "performance testing", "iot testing", "compliance testing", "security testing"], "emerging": ["smart grid testing", "digital twin qa", "energy management system testing", "edge computing testing"]},
        "automotive":    {"critical": ["test automation", "selenium", "api testing", "regression testing", "ci/cd testing"], "high": ["embedded systems testing", "can bus testing", "performance testing", "iso 26262 testing", "ota update testing"], "emerging": ["autonomous driving qa", "v2x testing", "simulation-based testing", "vehicle cybersecurity testing"]}
    },
    "registered_nurse": {
        "technology":    {"critical": ["nursing informatics", "clinical documentation systems", "telehealth nursing", "ehr workflow optimization", "remote patient triage"], "high": ["health data interoperability", "clinical alert management", "patient portal support", "digital care coordination"], "emerging": ["ai-assisted nursing assessment", "smart infusion pump integration", "virtual nursing station"]},
        "finance":       {"critical": ["case management nursing", "utilization review nurse", "insurance pre-authorization", "clinical claims review", "medical necessity determination"], "high": ["concurrent review nursing", "discharge planning coordination", "risk adjustment auditing", "care cost optimization"], "emerging": ["ai utilization review", "predictive readmission analytics", "digital care management platform"]},
        "healthcare":    {"critical": ["patient assessment", "medication administration", "care plan development", "infection control", "patient advocacy"], "high": ["charge nurse leadership", "clinical nurse specialist", "evidence-based nursing practice", "patient safety reporting", "sepsis protocol"], "emerging": ["genomic nursing", "ai-powered early warning systems", "precision nursing interventions"]},
        "education":     {"critical": ["clinical nursing instructor", "nursing curriculum development", "student clinical supervision", "nclex preparation", "skills lab facilitation"], "high": ["nursing simulation educator", "clinical competency evaluation", "preceptor development", "accreditation standards compliance"], "emerging": ["virtual reality nursing simulation", "adaptive learning platforms", "ai student assessment tools"]},
        "e-commerce":    {"critical": ["telehealth triage nursing", "virtual patient assessment", "digital health coaching", "online symptom evaluation", "remote care coordination"], "high": ["patient engagement specialist", "health product clinical review", "consumer health education", "chronic care remote monitoring"], "emerging": ["ai symptom checker validation", "wearable data nursing interpretation", "digital therapeutics support"]},
        "consulting":    {"critical": ["nurse consultant", "clinical workflow analysis", "healthcare process improvement", "patient experience consulting", "nursing operations advisory"], "high": ["care delivery redesign", "staffing model optimization", "regulatory compliance consulting", "quality improvement facilitation"], "emerging": ["digital nursing transformation", "ai nursing workflow design", "virtual care model consulting"]},
        "manufacturing": {"critical": ["occupational health nursing", "workplace health screening", "injury assessment and treatment", "osha recordkeeping", "workers compensation nursing"], "high": ["wellness program management", "ergonomic assessment nursing", "industrial safety compliance", "health surveillance program"], "emerging": ["wearable injury prevention monitoring", "ai workplace health analytics", "remote occupational health"]},
        "media":         {"critical": ["health content nursing review", "clinical accuracy consulting", "patient education development", "health literacy specialist", "medical content creator"], "high": ["nursing thought leadership", "healthcare media liaison", "clinical editorial review", "wellness content strategy"], "emerging": ["ai health content verification", "nursing podcast host", "social media health advocacy"]},
        "energy":        {"critical": ["remote site nursing", "emergency response nursing", "offshore medical support", "hazmat exposure nursing", "fitness-for-duty screening"], "high": ["industrial first aid coordination", "heat illness prevention", "confined space rescue support", "travel health nursing"], "emerging": ["drone medical supply coordination", "remote telenursing", "ai safety incident triage"]},
        "automotive":    {"critical": ["plant nurse practitioner", "workplace injury triage", "ergonomic injury management", "pre-employment health screening", "return-to-work coordination"], "high": ["hearing conservation program", "respiratory surveillance nursing", "wellness clinic management", "incident investigation support"], "emerging": ["wearable fatigue monitoring", "ev manufacturing health protocols", "predictive injury prevention"]}
    },
    "sales_manager": {
        "technology":    {"critical": ["saas sales", "pipeline management", "salesforce crm", "quota attainment", "solution selling"], "high": ["sales enablement", "product-led growth", "account-based marketing", "revenue operations"], "emerging": ["ai sales forecasting", "conversational intelligence", "intent data platforms"]},
        "finance":       {"critical": ["relationship management", "cross-selling", "wealth management sales", "client acquisition", "regulatory compliant selling"], "high": ["institutional sales", "product distribution", "client retention strategies", "referral networks"], "emerging": ["digital sales platforms", "ai client matching", "fintech partnership sales"]},
        "healthcare":    {"critical": ["medical device sales", "hospital procurement", "value-based selling", "formulary access", "clinical selling"], "high": ["kol management", "territory management", "group purchasing organizations", "contract negotiation"], "emerging": ["telehealth sales enablement", "ai-driven prescriber analytics", "digital health sales"]},
        "education":     {"critical": ["institutional sales", "curriculum sales", "district procurement", "rfp response", "relationship building"], "high": ["edtech sales", "grant-funded purchasing", "pilot program management", "renewal management"], "emerging": ["ai-powered learning sales", "virtual demo platforms", "product-led growth for edtech"]},
        "e-commerce":    {"critical": ["marketplace sales", "b2b e-commerce", "conversion optimization", "customer acquisition", "revenue growth"], "high": ["seller onboarding", "pricing strategy", "promotional planning", "channel management"], "emerging": ["social commerce sales", "ai product recommendations", "live shopping platforms"]},
        "consulting":    {"critical": ["business development", "proposal management", "client relationship management", "cross-selling", "account growth"], "high": ["rfp management", "thought leadership sales", "partner channel sales", "executive relationship building"], "emerging": ["ai proposal generation", "digital sales rooms", "intent-based outreach"]},
        "manufacturing": {"critical": ["b2b sales", "distributor management", "contract negotiation", "territory management", "technical sales"], "high": ["channel partner management", "oem sales", "pricing negotiations", "trade show management"], "emerging": ["digital commerce platforms", "ai demand forecasting", "configure-price-quote automation"]},
        "media":         {"critical": ["ad sales", "programmatic selling", "sponsorship sales", "media buying relationships", "revenue targets"], "high": ["branded content sales", "audience segmentation selling", "cross-platform packaging", "upfront negotiations"], "emerging": ["connected tv sales", "ai audience targeting", "creator partnership sales"]},
        "energy":        {"critical": ["enterprise energy sales", "power purchase agreements", "b2b sales", "contract negotiation", "territory management"], "high": ["wholesale energy trading", "commercial solar sales", "utility partnerships", "government contracts"], "emerging": ["ev charging sales", "carbon offset sales", "green energy subscription models"]},
        "automotive":    {"critical": ["dealer network management", "fleet sales", "oem partnerships", "inventory management", "revenue targets"], "high": ["incentive program management", "regional sales management", "customer retention", "trade-in programs"], "emerging": ["ev sales strategy", "online vehicle sales platforms", "subscription model sales"]}
    },
    "software_architect": {
        "technology":    {"critical": ["system design", "microservices architecture", "cloud architecture", "scalability", "design patterns"], "high": ["event-driven architecture", "domain-driven design", "kubernetes orchestration", "api gateway design", "distributed systems"], "emerging": ["ai system architecture", "platform engineering", "serverless-first design", "wasm architecture"]},
        "finance":       {"critical": ["system design", "high-availability architecture", "security architecture", "scalability", "regulatory compliance"], "high": ["low-latency design", "event sourcing", "cqrs", "disaster recovery", "data governance architecture"], "emerging": ["zero-trust architecture", "blockchain architecture", "quantum-ready systems", "ai risk platform design"]},
        "healthcare":    {"critical": ["system design", "hipaa-compliant architecture", "interoperability", "security architecture", "scalability"], "high": ["hl7 fhir architecture", "microservices", "data lake design", "audit logging", "disaster recovery"], "emerging": ["ai clinical platform design", "federated data architecture", "precision medicine platforms", "digital health ecosystems"]},
        "education":     {"critical": ["system design", "multi-tenant architecture", "scalability", "api design", "cloud architecture"], "high": ["lms architecture", "real-time collaboration design", "content delivery systems", "microservices", "data analytics platform"], "emerging": ["ai learning platform architecture", "adaptive learning systems", "metaverse learning design", "edtech saas architecture"]},
        "e-commerce":    {"critical": ["system design", "microservices architecture", "scalability", "high availability", "api design"], "high": ["cqrs", "event-driven commerce", "cdn architecture", "search infrastructure", "payment system design"], "emerging": ["composable commerce architecture", "ai recommendation architecture", "headless commerce platforms", "edge commerce design"]},
        "consulting":    {"critical": ["system design", "enterprise architecture", "cloud migration strategy", "solution architecture", "technology roadmaps"], "high": ["togaf", "architecture governance", "legacy modernization", "multi-cloud strategy", "integration patterns"], "emerging": ["ai transformation architecture", "platform engineering strategy", "composable enterprise", "sustainable it architecture"]},
        "manufacturing": {"critical": ["system design", "iot architecture", "scalability", "edge computing architecture", "data integration"], "high": ["scada system design", "real-time data architecture", "mes integration", "industrial protocols", "hybrid cloud"], "emerging": ["digital twin architecture", "industry 4.0 platforms", "ai manufacturing systems", "smart factory design"]},
        "media":         {"critical": ["system design", "content delivery architecture", "scalability", "microservices", "streaming architecture"], "high": ["cdn design", "video processing pipelines", "search infrastructure", "real-time systems", "multi-region deployment"], "emerging": ["ai content platform architecture", "creator economy infrastructure", "immersive media systems", "serverless media pipelines"]},
        "energy":        {"critical": ["system design", "scada architecture", "iot architecture", "scalability", "security architecture"], "high": ["real-time data architecture", "geospatial systems", "edge computing design", "data lake architecture", "grid management systems"], "emerging": ["smart grid architecture", "digital twin platforms", "carbon management systems", "ai energy optimization architecture"]},
        "automotive":    {"critical": ["system design", "embedded systems architecture", "iot architecture", "scalability", "safety-critical design"], "high": ["autosar", "v2x architecture", "ota update systems", "telematics platforms", "real-time operating systems"], "emerging": ["autonomous driving platforms", "software-defined vehicle architecture", "ai cockpit systems", "ev charging infrastructure design"]}
    },
    "teacher_educator": {
        "technology":    {"critical": ["edtech integration", "learning management systems", "digital literacy instruction", "stem curriculum design", "computational thinking pedagogy"], "high": ["google classroom", "canvas lms", "adaptive learning platforms", "gamification in education", "coding curriculum development"], "emerging": ["ai-assisted instruction", "immersive learning environments", "generative ai literacy"]},
        "finance":       {"critical": ["financial literacy curriculum", "economics education", "personal finance instruction", "quantitative reasoning pedagogy", "data literacy education"], "high": ["business education program", "entrepreneurship curriculum", "financial simulation exercises", "accounting fundamentals instruction"], "emerging": ["fintech literacy curriculum", "cryptocurrency education modules", "ai financial modeling instruction"]},
        "healthcare":    {"critical": ["health education curriculum", "anatomy and physiology instruction", "clinical skills teaching", "patient simulation education", "health sciences pedagogy"], "high": ["nursing education program", "allied health instruction", "public health curriculum", "medical terminology teaching"], "emerging": ["virtual patient simulation", "ai health education tools", "telehealth skills training"]},
        "education":     {"critical": ["differentiated instruction", "curriculum design and development", "formative assessment strategies", "classroom management techniques", "student-centered learning"], "high": ["universal design for learning", "project-based learning", "social-emotional learning", "data-driven instruction", "culturally responsive teaching"], "emerging": ["ai personalized learning", "competency-based education", "micro-credentialing programs", "neurodiversity-inclusive pedagogy"]},
        "e-commerce":    {"critical": ["online course development", "asynchronous learning design", "virtual classroom facilitation", "digital assessment creation", "learner engagement strategies"], "high": ["mooc platform instruction", "video-based learning production", "online student retention", "learning analytics dashboard"], "emerging": ["ai adaptive course content", "microlearning module design", "virtual reality field trips"]},
        "consulting":    {"critical": ["training program development", "corporate learning design", "instructional design consulting", "learning needs assessment", "workshop facilitation"], "high": ["change management training", "leadership development curriculum", "compliance training design", "performance improvement consulting"], "emerging": ["ai learning path design", "vr corporate training", "skills gap analysis automation"]},
        "manufacturing": {"critical": ["technical skills training", "safety training program", "standard operating procedure instruction", "apprenticeship program coordination", "hands-on skills assessment"], "high": ["lean manufacturing training", "quality control education", "osha compliance training", "equipment operation instruction"], "emerging": ["ar assembly training", "digital twin training simulation", "ai skills gap identification"]},
        "media":         {"critical": ["media literacy instruction", "digital content creation teaching", "journalism education", "visual storytelling pedagogy", "broadcast production teaching"], "high": ["film and video production curriculum", "graphic design instruction", "social media education", "podcast production teaching"], "emerging": ["ai media creation tools instruction", "immersive storytelling education", "digital ethics curriculum"]},
        "energy":        {"critical": ["energy industry safety training", "technical certification instruction", "renewable energy curriculum", "environmental science education", "hazardous materials training"], "high": ["electrical systems instruction", "pipeline safety training", "sustainability education program", "energy efficiency training"], "emerging": ["green energy workforce development", "ev technology training", "ai energy systems education"]},
        "automotive":    {"critical": ["automotive technology instruction", "ase certification preparation", "vehicle diagnostics training", "shop safety education", "engine systems curriculum"], "high": ["hybrid vehicle technology instruction", "automotive electrical systems teaching", "collision repair training", "emissions systems education"], "emerging": ["ev maintenance training", "adas calibration instruction", "autonomous vehicle technology curriculum"]}
    },
    "technical_writer": {
        "technology":    {"critical": ["api documentation", "developer documentation", "docs-as-code workflow", "markdown and restructuredtext", "technical content strategy"], "high": ["openapi specification", "dita xml authoring", "static site generator docs", "code sample documentation", "sdk reference writing"], "emerging": ["ai-assisted documentation", "interactive api documentation", "docs automation pipeline"]},
        "finance":       {"critical": ["regulatory documentation", "compliance procedure writing", "financial system documentation", "audit trail documentation", "risk management documentation"], "high": ["sox compliance documentation", "trading system user guides", "financial product specifications", "internal policy documentation"], "emerging": ["ai compliance document generation", "automated regulatory reporting", "digital policy management"]},
        "healthcare":    {"critical": ["clinical documentation", "medical device user manuals", "hipaa compliance documentation", "standard operating procedures", "regulatory submission writing"], "high": ["patient-facing documentation", "ehr system documentation", "clinical protocol documentation", "fda 510k submission writing"], "emerging": ["ai medical writing assistance", "digital health user documentation", "plain language clinical summaries"]},
        "education":     {"critical": ["curriculum documentation", "instructional design documentation", "student user guides", "lms content authoring", "assessment documentation"], "high": ["faculty training materials", "academic policy documentation", "course catalog writing", "accreditation documentation"], "emerging": ["ai course content creation", "interactive learning documentation", "accessibility documentation standards"]},
        "e-commerce":    {"critical": ["product documentation", "integration guide writing", "api reference documentation", "merchant onboarding guides", "help center content"], "high": ["knowledge base management", "checkout flow documentation", "developer portal content", "marketplace seller guides"], "emerging": ["ai-generated product descriptions", "chatbot knowledge base authoring", "headless commerce documentation"]},
        "consulting":    {"critical": ["proposal and sow writing", "methodology documentation", "client deliverable documentation", "knowledge management content", "best practices documentation"], "high": ["case study development", "white paper authoring", "training material creation", "process documentation standards"], "emerging": ["ai proposal generation", "automated deliverable templates", "digital knowledge platform content"]},
        "manufacturing": {"critical": ["standard operating procedure writing", "equipment user manuals", "quality management documentation", "safety procedure documentation", "work instruction authoring"], "high": ["iso 9001 documentation", "maintenance procedure writing", "parts catalog documentation", "regulatory compliance writing"], "emerging": ["ar-enabled work instructions", "digital twin documentation", "ai sop generation"]},
        "media":         {"critical": ["content management documentation", "production workflow guides", "platform user documentation", "editorial style guide", "cms documentation"], "high": ["broadcast operations documentation", "content distribution guides", "ad platform documentation", "streaming service help content"], "emerging": ["ai content tool documentation", "immersive media guides", "creator platform documentation"]},
        "energy":        {"critical": ["safety procedure documentation", "regulatory compliance writing", "equipment operation manuals", "environmental documentation", "emergency response procedures"], "high": ["nerc compliance documentation", "pipeline operation guides", "scada system documentation", "field operations procedures"], "emerging": ["digital work permit documentation", "renewable energy system guides", "ai-assisted safety documentation"]},
        "automotive":    {"critical": ["vehicle service manual writing", "technical service bulletin", "parts catalog documentation", "diagnostic procedure guides", "recall documentation"], "high": ["adas feature documentation", "infotainment user guide", "workshop repair procedures", "homologation documentation"], "emerging": ["ev maintenance documentation", "ota update release notes", "autonomous feature user guides"]}
    },
}


# Maps user-selected industry names to ROLE_INDUSTRY_KEYWORDS keys
_USER_INDUSTRY_TO_OVERLAY_KEY = {
    "technology": "technology",
    "finance": "finance",
    "healthcare": "healthcare",
    "education": "education",
    "e-commerce": "e-commerce",
    "consulting": "consulting",
    "manufacturing": "manufacturing",
    "media": "media",
    "energy": "energy",
    "automotive": "automotive",
    # New category-based mappings
    "design_creative": "technology",
    "general": "consulting",
    "engineering": "manufacturing",
}


def get_merged_keywords_for_role_industry(role_key: str, industry: str) -> dict:
    """Merge base INDUSTRY_KEYWORDS with ROLE_INDUSTRY_KEYWORDS overlay.

    Returns a dict with 'critical', 'high', 'emerging' lists (deduplicated).
    """
    base = INDUSTRY_KEYWORDS.get(role_key, {})
    industry_lower = (industry or "").lower().strip()
    overlay_key = _USER_INDUSTRY_TO_OVERLAY_KEY.get(industry_lower, "")

    overlay = {}
    if overlay_key and role_key in ROLE_INDUSTRY_KEYWORDS:
        overlay = ROLE_INDUSTRY_KEYWORDS[role_key].get(overlay_key, {})

    merged = {}
    for bucket in ("critical", "high", "emerging"):
        base_kws = list(base.get(bucket, []))
        overlay_kws = list(overlay.get(bucket, []))
        seen = set()
        deduped = []
        for kw in base_kws + overlay_kws:
            kw_lower = kw.lower()
            if kw_lower not in seen:
                seen.add(kw_lower)
                deduped.append(kw)
        merged[bucket] = deduped

    return merged


# Known short acronyms that are always valid as ATS keywords
KNOWN_ACRONYMS = {
    "sql", "aws", "gcp", "api", "rest", "css", "html", "nlp", "ml",
    "ai", "ci", "cd", "etl", "elt", "orm", "sdk", "cli", "ide",
    "crm", "erp", "sre", "iac", "vpc", "dns", "cdn", "jwt", "sso",
    "oauth", "rbac", "oop", "dsa", "llm", "rag", "nlu", "saas",
    "paas", "iaas", "b2b", "b2c", "kpi", "okr", "roi", "sla", "slo",
    "ci/cd", "ui", "ux", "qa", "pm", "hr", "pr", "os", "db",
}

# Tokens that are never valid skills (employment types, filler adjectives)
_FILLER_TOKENS = {
    "part-time", "full-time", "freelance", "remote", "contract",
    "internship", "volunteer", "various", "multiple", "several",
    "other", "etc", "including", "related", "based", "focused",
    "driven", "oriented", "strong", "excellent", "good", "best",
    "various tools", "different", "relevant", "general", "core",
    "present", "current", "previous", "senior", "junior", "mid",
    "level", "entry", "intern", "lead", "staff", "principal",
}

# Words that should never start a keyword token
_STOP_STARTERS = {
    "and", "or", "the", "a", "an", "with", "for", "of",
    "by", "in", "to", "from", "at", "on", "as", "is",
    "are", "was", "were", "be", "been", "being", "that",
    "this", "these", "those", "it", "its", "also", "both",
    "focusing", "using", "including", "such", "between",
    "where", "which", "who", "whom", "what", "when", "how",
    "not", "but", "if", "then", "so", "yet", "while",
}

_MONTH_ABBREVS = {
    "jan", "feb", "mar", "apr", "may", "jun",
    "jul", "aug", "sep", "oct", "nov", "dec",
    "january", "february", "march", "april", "june",
    "july", "august", "september", "october", "november", "december",
}

_COMPANY_INDICATORS = {"ltd", "inc", "llc", "pvt", "corp", "co"}


def validate_keyword_token(token: str) -> bool:
    """Return True only if token is a plausible ATS keyword."""
    token = token.strip()

    # Rule 1 — too short
    if len(token) < 2:
        return False

    words = token.split()
    word_count = len(words)

    # Rule 2 — too many words (real skills are ≤4 words)
    if word_count > 4:
        return False

    # Rule 3 — digits mixed with generic nouns ("7 Students", "3 Years")
    # Allow version-like patterns: "Python 3", "ES6", "Node.js 18"
    if re.search(r"\d+\s+[A-Za-z]{4,}", token):
        return False

    # Rule 4 — starts with a conjunction/preposition/filler verb
    first_word = words[0].lower()
    if first_word in _STOP_STARTERS:
        return False

    # Rule 5 — is a known filler/employment-type token
    if token.lower() in _FILLER_TOKENS:
        return False

    # Rule 6 — contains month names (date fragments)
    token_words_lower = {w.lower() for w in words}
    if token_words_lower.intersection(_MONTH_ABBREVS):
        return False

    # Rule 7 — contains company name indicators ("By" as word boundary)
    # Check lowercase words against company indicators + "by" as connector
    company_flags = _COMPANY_INDICATORS | {"by"}
    if len(words) > 1 and token_words_lower.intersection(company_flags):
        # Allow "powered by" style if it's a known skill, but reject
        # multi-word tokens like "Cognilabs By Cognizeal Feb"
        return False

    # Rule 8 — all uppercase and longer than 8 chars (sentence fragment, not acronym)
    if token.isupper() and len(token) > 8:
        return False

    # Rule 9 — purely lowercase phrase with 3+ words (sentence fragment)
    if token.islower() and word_count > 2:
        return False

    # Rule 10 — 3+ words containing articles (the, a, an) → sentence fragment
    # Real skills never contain articles: "Selects The Best Resume" → reject
    if word_count >= 3:
        _ARTICLES = {"the", "a", "an"}
        if token_words_lower.intersection(_ARTICLES):
            return False

    return True


def preprocess_skills_text(raw_text: str) -> str:
    """Clean skills section text before tokenisation."""
    # Strip leading conjunctions after delimiters: ", And Gemini" → ", Gemini"
    raw_text = re.sub(
        r"[,;|]\s*(?:and|or|also|including|such as|as well as)\s+",
        ", ",
        raw_text,
        flags=re.IGNORECASE,
    )

    # Strip "and X" / "or X" at start of line
    raw_text = re.sub(
        r"^\s*(?:and|or)\s+",
        "",
        raw_text,
        flags=re.IGNORECASE | re.MULTILINE,
    )

    # Normalize "X and Y" within a token → "X, Y" (only single-word skills)
    raw_text = re.sub(
        r"(\b[A-Za-z][A-Za-z0-9.+#\-]{1,20})\s+(?:and|And|AND)\s+([A-Za-z][A-Za-z0-9.+#\-]{1,20}\b)",
        r"\1, \2",
        raw_text,
    )

    return raw_text


def final_keyword_filter(keywords: list, skill_lexicon_set: set = None) -> list:
    """Post-extraction dedup and cleanup. Each stage already validates its own tokens."""
    seen: set = set()
    clean: list = []
    lexicon = skill_lexicon_set or set()

    for kw in keywords:
        kw = kw.strip()
        if not kw:
            continue

        normalized = kw.lower()

        # Case-insensitive dedup
        if normalized in seen:
            continue

        # Skip pure numbers
        if kw.isdigit():
            continue

        # Skip URLs / emails
        if "@" in kw or "http" in kw or "www." in kw:
            continue

        # Skip single characters
        if len(kw) == 1:
            continue

        # For tokens NOT in the lexicon, run the comprehensive validator
        # (lexicon entries are trusted — they were curated by us)
        if normalized not in lexicon and not validate_keyword_token(kw):
            continue

        seen.add(normalized)
        clean.append(normalized)

    return sorted(clean, key=str.lower)


def infer_industry_bucket(role: str, resume_text: str = "") -> str:
    """Map a role string to the best-matching INDUSTRY_KEYWORDS bucket.

    Tries specific role buckets first (e.g. 'ai_engineer', 'backend_developer'),
    then falls back to the legacy broad buckets, then 'default'.
    """
    role_lower = (role or "").lower().strip()
    text_lower = (resume_text or "").lower()

    # Separate specific role buckets from legacy broad ones
    _LEGACY = {
        "software", "data", "product", "design", "graphic_design",
        "marketing", "healthcare", "finance", "legal", "sales",
        "hr", "education", "operations", "engineering", "default",
    }

    # ── Pass 1: exact / substring match against specific role buckets ────
    best_specific = None
    best_specific_len = 0
    for bucket in INDUSTRY_KEYWORDS:
        if bucket in _LEGACY:
            continue
        phrase = bucket.replace("_", " ")
        if phrase in role_lower and len(phrase) > best_specific_len:
            best_specific = bucket
            best_specific_len = len(phrase)

    if best_specific:
        return best_specific

    # ── Pass 2: token overlap — role words appearing in bucket phrase ───
    role_tokens = set(role_lower.split())
    best_overlap = None
    best_overlap_count = 0
    for bucket in INDUSTRY_KEYWORDS:
        if bucket in _LEGACY:
            continue
        phrase_tokens = set(bucket.replace("_", " ").split())
        overlap = len(role_tokens & phrase_tokens)
        if overlap > best_overlap_count:
            best_overlap_count = overlap
            best_overlap = bucket

    if best_overlap_count >= 2:
        return best_overlap

    # ── Pass 3: legacy broad buckets via keyword signals in resume ───────
    signals = {
        "software":     ["python", "java", "javascript", "react", "docker", "kubernetes"],
        "data":         ["pandas", "spark", "machine learning", "tensorflow", "pytorch"],
        "design":       ["figma", "sketch", "wireframe", "prototype", "ux"],
        "graphic_design": ["photoshop", "illustrator", "indesign", "typography"],
        "product":      ["roadmap", "product strategy", "user stories", "go-to-market"],
        "marketing":    ["seo", "sem", "google analytics", "content marketing"],
        "healthcare":   ["patient care", "ehr", "hipaa", "clinical", "bls"],
        "finance":      ["gaap", "ifrs", "financial modeling", "quickbooks", "audit"],
        "legal":        ["litigation", "westlaw", "contract drafting", "legal research"],
        "sales":        ["salesforce", "crm", "pipeline", "quota", "cold calling"],
        "hr":           ["recruiting", "onboarding", "hris", "workday", "payroll"],
        "education":    ["curriculum", "lesson plan", "lms", "classroom management"],
        "operations":   ["lean", "six sigma", "erp", "procurement", "kpi"],
        "engineering":  ["autocad", "solidworks", "matlab", "ansys", "bim"],
    }
    best_legacy = None
    best_legacy_hits = 0
    for bucket, kws in signals.items():
        hits = sum(1 for kw in kws if kw in role_lower or kw in text_lower[:3000])
        if hits > best_legacy_hits:
            best_legacy_hits = hits
            best_legacy = bucket

    return best_legacy if best_legacy_hits >= 2 else "default"


# ── Role-to-keyword-key mapper (strict, deterministic) ─────────────────
_ROLE_MAPPINGS: Dict[str, str] = {
    # Software / Engineering
    "software engineer": "software_engineer",
    "swe": "software_engineer",
    "software developer": "software_engineer",
    "backend engineer": "backend_developer",
    "backend developer": "backend_developer",
    "frontend engineer": "frontend_developer",
    "frontend developer": "frontend_developer",
    "full stack engineer": "full_stack_developer",
    "full stack developer": "full_stack_developer",
    "fullstack developer": "full_stack_developer",
    "fullstack engineer": "full_stack_developer",
    "software architect": "software_architect",
    "solutions architect": "software_architect",
    "engineering manager": "engineering_manager",
    "engineering lead": "engineering_manager",
    "tech lead": "engineering_manager",
    # DevOps / Security
    "devops engineer": "devops_engineer",
    "devops": "devops_engineer",
    "platform engineer": "devops_engineer",
    "site reliability engineer": "devops_engineer",
    "sre": "devops_engineer",
    "devsecops engineer": "devsecops",
    "devsecops": "devsecops",
    "security engineer": "devsecops",
    "cybersecurity analyst": "cybersecurity_analyst",
    "security analyst": "cybersecurity_analyst",
    "information security": "cybersecurity_analyst",
    # QA
    "qa engineer": "qa_engineer",
    "quality assurance engineer": "qa_engineer",
    "test engineer": "qa_engineer",
    "sdet": "qa_engineer",
    # AI / ML
    "ai engineer": "ai_engineer",
    "artificial intelligence engineer": "ai_engineer",
    "machine learning engineer": "machine_learning_engineer",
    "ml engineer": "machine_learning_engineer",
    "ai&ml engineer": "machine_learning_engineer",
    "mlops engineer": "mlops_engineer",
    "mlops": "mlops_engineer",
    # Data
    "data scientist": "data_scientist",
    "data analyst": "data_analyst",
    "data engineer": "data_engineer",
    "analytics engineer": "data_engineer",
    "bi analyst": "bi_analyst",
    "business intelligence analyst": "bi_analyst",
    "bi developer": "bi_analyst",
    "business analyst": "bi_analyst",
    # Mobile
    "android developer": "android_developer",
    "android engineer": "android_developer",
    "ios developer": "ios_developer",
    "ios engineer": "ios_developer",
    # Specialized Dev
    "blockchain developer": "blockchain_developer",
    "web3 developer": "blockchain_developer",
    # Design
    "creative designer": "creative_designer",
    "graphic designer": "creative_designer",
    "brand designer": "creative_designer",
    "visual designer": "creative_designer",
    "art director": "creative_designer",
    "motion designer": "creative_designer",
    "ux designer": "creative_designer",
    "ui designer": "creative_designer",
    "ui/ux designer": "creative_designer",
    "product designer": "creative_designer",
    "ux researcher": "creative_designer",
    # Product / Project
    "product manager": "product_manager",
    "pm": "product_manager",
    "project manager": "project_manager",
    "program manager": "project_manager",
    "technical writer": "technical_writer",
    "developer advocate": "developer_relations",
    "devrel": "developer_relations",
    # Business
    "marketing manager": "marketing_manager",
    "digital marketing manager": "marketing_manager",
    "sales manager": "sales_manager",
    "account executive": "sales_manager",
    "consultant": "consultant",
    "management consultant": "consultant",
    "accountant": "accountant",
    "financial analyst": "financial_analyst",
    "finance analyst": "financial_analyst",
    "hr manager": "hr_manager",
    "human resources manager": "hr_manager",
    "recruiter": "hr_manager",
    "operations manager": "operations_manager",
    # Healthcare
    "registered nurse": "registered_nurse",
    "rn": "registered_nurse",
    "nurse": "registered_nurse",
    "physician": "physician",
    "doctor": "physician",
    "pharmacist": "pharmacist",
    "physical therapist": "physical_therapist",
    "pt": "physical_therapist",
    "medical assistant": "medical_assistant",
    # Other
    "teacher": "teacher_educator",
    "educator": "teacher_educator",
    "professor": "teacher_educator",
    "lawyer": "lawyer",
    "attorney": "lawyer",
    # New field name mappings
    "cloud engineer": "devops_engineer",
    "investment banker": "financial_analyst",
    "customer success manager": "sales_manager",
    "supply chain manager": "operations_manager",
    "administrative professional": "operations_manager",
    "edtech specialist": "teacher_educator",
    "curriculum designer": "teacher_educator",
    "academic administrator": "teacher_educator",
    "research scientist": "data_scientist",
    "creative director": "creative_designer",
    "healthcare administrator": "operations_manager",
    "public health specialist": "registered_nurse",
    "dentist": "physician",
    "ux/ui designer": "creative_designer",
}

_INDUSTRY_FALLBACKS: Dict[str, str] = {
    "software": "software",
    "technology": "software",
    "tech": "software",
    "data": "data",
    "analytics": "data",
    "product": "product",
    "design": "design",
    "marketing": "marketing",
    "healthcare": "healthcare",
    "health": "healthcare",
    "medical": "healthcare",
    "finance": "finance",
    "financial": "finance",
    "legal": "legal",
    "law": "legal",
    "sales": "sales",
    "hr": "hr",
    "human resources": "hr",
    "education": "education",
    "operations": "operations",
    "engineering": "engineering",
    "graphic design": "graphic_design",
}


def get_keyword_key_for_role(target_role: str, target_industry: str = "") -> str:
    """Map user-selected target_role to a single INDUSTRY_KEYWORDS dict key.

    target_industry is used ONLY as a last-resort fallback when the role
    string itself cannot be mapped.  Never merges two keyword pools.
    """
    role = (target_role or "").lower().strip()
    industry = (target_industry or "").lower().strip()

    if not role:
        # No role given — try industry fallback
        for pattern, key in _INDUSTRY_FALLBACKS.items():
            if pattern in industry:
                return key
        return "default"

    # 1. Exact match
    if role in _ROLE_MAPPINGS:
        return _ROLE_MAPPINGS[role]

    # 2. Partial / contains match (longest pattern first for precision)
    best_match = None
    best_len = 0
    for pattern, key in _ROLE_MAPPINGS.items():
        if (pattern in role or role in pattern) and len(pattern) > best_len:
            best_match = key
            best_len = len(pattern)
    if best_match:
        return best_match

    # 3. Fall back to industry-level broad key (from role text first, then industry)
    for pattern, key in _INDUSTRY_FALLBACKS.items():
        if pattern in role:
            return key
    for pattern, key in _INDUSTRY_FALLBACKS.items():
        if pattern in industry:
            return key

    return "default"


@dataclass
class ScoringResult:
    ats_score: int = 0
    keyword_score: int = 0
    matched_keywords: List[str] = field(default_factory=list)
    missing_keywords: List[str] = field(default_factory=list)
    section_scores: Dict[str, int] = field(default_factory=dict)
    breakdown: Dict[str, Any] = field(default_factory=dict)
    notes: Dict[str, Any] = field(default_factory=dict)


class DeterministicATSScorer:
    """
    Deterministic ATS and Skills Scorer.
    No LLM calls - pure algorithmic scoring.
    """

    def __init__(self):
        self.tech_patterns = [re.compile(p, re.IGNORECASE) for p in TECH_PATTERNS]
        self.skill_lexicon = self._build_skill_lexicon()

    def score_resume(
        self, resume_text: str, job_description: str = ""
    ) -> ScoringResult:
        """
        Main entry point - compute both ATS and Skills/Keywords scores.

        Args:
            resume_text: The parsed resume text
            job_description: Optional job description for keyword matching

        Returns:
            ScoringResult with all scores and details
        """
        # Normalize text
        normalized_resume = self._normalize_text(resume_text)
        normalized_jd = self._normalize_text(job_description) if job_description else ""

        # Extract components
        # Note: Use original text for section detection (not normalized)
        sections = self._detect_sections(resume_text)
        resume_tokens = self._tokenize(normalized_resume)
        contact_info = self._extract_contact_info(resume_text)
        dates = self._extract_dates(resume_text)

        # Score ATS
        ats_score = self._compute_ats_score(
            resume_text=resume_text,
            normalized_resume=normalized_resume,
            sections=sections,
            contact_info=contact_info,
            dates=dates,
            tokens=resume_tokens,
        )

        # Extract keywords from JD and resume
        jd_keywords = (
            self._extract_jd_keywords(normalized_jd)
            if normalized_jd
            else self._extract_skills_from_resume(resume_text)
        )
        resume_keywords = self._extract_skills_from_resume(resume_text)

        # Match keywords
        matched, missing = self._match_keywords(jd_keywords, resume_keywords)

        # Compute keyword score
        keyword_score = self._compute_keyword_score(
            matched=matched,
            missing=missing,
            resume_keywords=resume_keywords,
            jd_keywords=jd_keywords,
            resume_text=resume_text,
            normalized_resume=normalized_resume,
        )

        # Compute section scores
        section_scores = self._score_sections(sections, resume_text, normalized_resume)

        # Build breakdown
        breakdown = self._build_breakdown(
            ats_score, keyword_score, sections, matched, missing
        )

        # Build notes
        notes = self._build_notes(
            sections, ats_score, keyword_score, matched, missing, contact_info
        )

        return ScoringResult(
            ats_score=ats_score,
            keyword_score=keyword_score,
            matched_keywords=matched,
            missing_keywords=missing,
            section_scores=section_scores,
            breakdown=breakdown,
            notes=notes,
        )

    def _normalize_text(self, text: str) -> str:
        """Normalize text: lowercase, remove extra whitespace, standardize punctuation."""
        if not text:
            return ""
        # Lowercase
        text = text.lower()
        # Standardize whitespace
        text = re.sub(r"\s+", " ", text)
        # Remove special chars but keep alphanumerics, spaces, and common punctuation
        text = re.sub(r"[^\w\s\.\,\;\:\-\/\(\)]", " ", text)
        return text.strip()

    def _tokenize(self, text: str) -> Set[str]:
        """Tokenize text into words, filter stopwords."""
        if not text:
            return set()
        words = re.findall(r"\b\w+\b", text.lower())
        return {w for w in words if w not in STOPWORDS and len(w) > 1}

    def _detect_sections(self, text: str) -> Dict[str, bool]:
        """Detect which sections exist in the resume."""
        sections = {}
        text_lower = text.lower()

        for section_name, variants in SECTION_HEADERS.items():
            # Check for section header
            found = False
            for variant in variants:
                # Try various patterns
                patterns = [
                    # Header at start of line (with possible prefix like WORK, PROFESSIONAL)
                    rf"^\s*\w+\s+{re.escape(variant)}$",
                    rf"^\s*{re.escape(variant)}$",
                    # Header followed by colon or newline
                    rf"^\s*{re.escape(variant)}[\s\:]{{0,2}}$",
                    rf"^\s*{re.escape(variant)}[\s\:]{{0,2}}\n",
                    # Header anywhere in first 1000 chars (to catch WORK EXPERIENCE etc)
                    rf"(?:^|\n)\s*\w+\s+{re.escape(variant)}(?:\s|:|$)",
                    rf"(?:^|\n)\s*{re.escape(variant)}(?:\s|:|$)",
                ]

                for pattern in patterns:
                    if re.search(pattern, text_lower, re.MULTILINE):
                        found = True
                        break

                if found:
                    break

            sections[section_name] = found
        return sections

    def _extract_contact_info(self, text: str) -> Dict[str, bool]:
        """Extract and validate contact information."""
        contact = {
            "email": False,
            "phone": False,
            "location": False,
            "linkedin": False,
        }

        # Email pattern
        email_pattern = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
        if re.search(email_pattern, text):
            contact["email"] = True

        # Phone pattern (various formats)
        phone_pattern = r"(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}"
        if re.search(phone_pattern, text):
            contact["phone"] = True

        # Location (city, state or city, country)
        location_pattern = (
            r"\b[A-Z][a-z]+,?\s+[A-Z]{2,}\b|\b[A-Z][a-z]+,?\s+[A-Z][a-z]+\b"
        )
        if re.search(location_pattern, text):
            contact["location"] = True

        # LinkedIn
        if re.search(r"linkedin\.com/in/", text, re.IGNORECASE):
            contact["linkedin"] = True

        return contact

    def _extract_dates(self, text: str) -> Dict[str, Any]:
        """Extract and validate dates in resume."""
        # Common date patterns
        date_patterns = [
            r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}\b",
            r"\b\d{1,2}/\d{4}\b",
            r"\b\d{4}\b",
            r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\b",
        ]

        dates_found = []
        for pattern in date_patterns:
            dates_found.extend(re.findall(pattern, text, re.IGNORECASE))

        # Check for date consistency
        years = []
        for match in re.finditer(r"\b(19|20)\d{2}\b", text):
            years.append(int(match.group()))

        years = sorted(set(years))

        # Check for future dates (red flag)
        future_dates = [y for y in years if y > 2030]

        # Check for very old dates (might indicate stale resume)
        very_old = [y for y in years if y < 1990]

        return {
            "count": len(dates_found),
            "years": years,
            "has_future": len(future_dates) > 0,
            "has_very_old": len(very_old) > 0,
            "is_chronological": years == sorted(years) if years else True,
        }

    def _compute_ats_score(
        self,
        resume_text: str,
        normalized_resume: str,
        sections: Dict[str, bool],
        contact_info: Dict[str, bool],
        dates: Dict[str, Any],
        tokens: Set[str],
    ) -> int:
        """
        Compute ATS Compatibility Score (0-100).

        Scoring weights:
        - Contact info completeness: 20 points
        - Section completeness: 25 points
        - Date/timeline validity: 15 points
        - Text quality/parseability: 25 points
        - Keyword presence: 15 points
        """
        score = 0
        breakdown = {}

        # 1. Contact Info (20 points max)
        contact_score = 0
        if contact_info.get("email"):
            contact_score += 7
        if contact_info.get("phone"):
            contact_score += 7
        if contact_info.get("location"):
            contact_score += 3
        if contact_info.get("linkedin"):
            contact_score += 3
        breakdown["contact"] = contact_score
        score += contact_score

        # 2. Section Completeness (25 points max)
        section_score = 0
        required_sections = ["experience", "education", "skills"]
        optional_sections = ["summary", "projects", "certifications"]

        for section in required_sections:
            if sections.get(section, False):
                section_score += 6
            else:
                section_score -= 3  # Penalty for missing required section

        for section in optional_sections:
            if sections.get(section, False):
                section_score += 2

        section_score = max(0, min(25, section_score))
        breakdown["sections"] = section_score
        score += section_score

        # 3. Date/Timeline Validity (15 points max)
        date_score = 15
        if dates.get("has_future"):
            date_score -= 10  # Major penalty for future dates
        if dates.get("has_very_old") and len(dates.get("years", [])) > 5:
            date_score -= 3
        if not dates.get("is_chronological", True):
            date_score -= 5
        if dates.get("count", 0) < 3:
            date_score -= 5  # Too few dates suggests thin resume
        date_score = max(0, date_score)
        breakdown["dates"] = date_score
        score += date_score

        # 4. Text Quality / Parseability (25 points max)
        text_score = 25

        # Check for very short resume
        if len(resume_text) < 500:
            text_score -= 15
        elif len(resume_text) < 1000:
            text_score -= 8
        elif len(resume_text) > 10000:  # Too long
            text_score -= 5

        # Check for truncation indicators (broken words)
        truncation_pattern = r"\b\w{2,6}$"
        truncated = len(
            re.findall(
                truncation_pattern,
                resume_text.split("\n")[-1] if "\n" in resume_text else resume_text,
            )
        )
        if truncated > 3:
            text_score -= 10

        text_score = max(0, text_score)
        breakdown["text_quality"] = text_score
        score += text_score

        # 5. Token/Content richness (15 points max)
        token_score = 15
        if len(tokens) < 50:
            token_score -= 5
        elif len(tokens) < 100:
            token_score -= 2

        # Check for action verbs (strong indicator)
        verb_count = sum(1 for v in STRONG_VERBS if v in normalized_resume)
        if verb_count < 3:
            token_score -= 3
        elif verb_count > 10:
            token_score += 0  # Cap bonus

        token_score = max(0, min(15, token_score))
        breakdown["content"] = token_score
        score += token_score

        return max(0, min(100, score))

    def _extract_jd_keywords(self, jd_text: str) -> List[str]:
        """Extract keywords from job description with priority boosting."""
        if not jd_text:
            return []

        keywords = []

        # Extract multi-word phrases (2-4 words)
        phrase_pattern = r"\b([A-Z][a-z]+(?:\s+[A-Z]?[a-z]+){1,3})\b"
        phrases = re.findall(phrase_pattern, jd_text)

        # Filter and add phrases
        for phrase in phrases:
            phrase_lower = phrase.lower()
            if phrase_lower not in STOPWORDS and len(phrase_lower) > 2:
                keywords.append(phrase_lower)

        # Extract tech patterns
        for pattern in self.tech_patterns:
            matches = pattern.findall(jd_text)
            keywords.extend([m.lower() for m in matches])

        # Boost keywords near "required", "must", "need"
        required_section = ""
        for match in re.finditer(
            r"(required|required|must have|needs|essential)[:\s]+(.{0,200})",
            jd_text,
            re.IGNORECASE,
        ):
            required_section += match.group(2)

        # Add bonus keywords from required section
        for pattern in self.tech_patterns:
            matches = pattern.findall(required_section)
            keywords.extend(
                [f"{m.lower()}*_required" for m in matches]
            )  # Mark as required

        # Dedupe
        keywords = list(set(keywords))

        # Remove duplicates and clean
        return [k for k in keywords if k and len(k) > 1]

    def _extract_skills_from_resume(self, text: str) -> List[str]:
        """Extract skills from resume text with strict filtering to avoid OCR/publication noise."""
        if not text:
            return []

        raw_text = text
        lower_text = text.lower()
        skills: List[str] = []

        # Detect which sections exist so we can gate loose matches
        skills_section_text = "\n".join(self._extract_skill_blocks(raw_text)).lower()

        # ── Stage 1: Regex pattern matching (high-confidence) ───────────
        for pattern in self.tech_patterns:
            matches = pattern.findall(raw_text)
            skills.extend([self._normalize_skill_token(m) for m in matches])

        # ── Stage 2: Skill lexicon matching with context guard ──────────
        for term in self.skill_lexicon:
            if not re.search(rf"(?<!\w){re.escape(term)}(?!\w)", lower_text):
                continue

            # Short generic words (< 5 chars, not a known acronym):
            # only accept if they appear inside the skills section
            if len(term) < 5 and term.lower() not in KNOWN_ACRONYMS:
                if term not in skills_section_text:
                    continue

            skills.append(term)

        # ── Stage 3: Skills section parsing with preprocessing ──────────
        skills_blocks = self._extract_skill_blocks(raw_text)
        for block in skills_blocks:
            # Preprocess: strip conjunctions, split "X and Y" → "X, Y"
            block = preprocess_skills_text(block)
            tokens = re.split(r"[,;\|\n•·✓✔/]+", block)
            for token in tokens:
                cleaned = self._normalize_skill_token(token)
                if self._is_plausible_skill_token(cleaned):
                    skills.append(cleaned)

        # ── Final filter: dedup + comprehensive validation ──────────────
        return final_keyword_filter(skills, skill_lexicon_set=set(self.skill_lexicon))

    def _build_skill_lexicon(self) -> List[str]:
        """Build searchable skill lexicon from industry keyword banks."""
        lexicon = set()
        for industry_data in INDUSTRY_KEYWORDS.values():
            for bucket in ("critical", "high", "emerging"):
                for keyword in industry_data.get(bucket, []):
                    norm = self._normalize_skill_token(keyword)
                    if norm:
                        lexicon.add(norm.lower())

        # Also index overlay keywords from role×industry matrix
        for role_overlays in ROLE_INDUSTRY_KEYWORDS.values():
            for ind_data in role_overlays.values():
                for bucket in ("critical", "high", "emerging"):
                    for keyword in ind_data.get(bucket, []):
                        norm = self._normalize_skill_token(keyword)
                        if norm:
                            lexicon.add(norm.lower())

        lexicon.update(
            {
                "git",
                "sql",
                "docker",
                "aws",
                "ai",
                "python",
                "devops",
                "ci/cd",
                "unit testing",
                "integration testing",
                "mentoring",
                "coaching",
                "research",
                "academic writing",
                "communication",
                "leadership",
            }
        )

        return sorted(lexicon, key=len, reverse=True)

    # Headers that open a skills section
    _SKILLS_HEADERS_RE = re.compile(
        r"^\s*(?:skills|technical skills|core competencies|technologies|"
        r"tech stack|tools\s*(?:&|and)\s*technologies|programming languages|"
        r"software|expertise|competencies|proficiencies|professional skills|"
        r"key skills|skillset|technical competencies|technical proficiency|tech skills)"
        r"\s*[:\-]?\s*$",
        re.IGNORECASE,
    )

    # Headers that signal the END of a skills section
    _BOUNDARY_HEADERS_RE = re.compile(
        r"^\s*(?:experience|work experience|employment|professional experience|"
        r"projects|personal projects|education|certifications|certificates|"
        r"awards|publications|languages|interests|hobbies|references|"
        r"volunteer|activities|summary|objective|profile|about|"
        r"work history|career history|academic|qualifications)"
        r"\s*[:\-]?\s*$",
        re.IGNORECASE,
    )

    def _extract_skill_blocks(self, text: str) -> List[str]:
        """Extract text from skills sections only, with strict boundary detection."""
        if not text:
            return []

        lines = text.split("\n")
        blocks: List[str] = []
        i = 0

        while i < len(lines):
            line = lines[i]
            # Check if this line is a skills section header
            if self._SKILLS_HEADERS_RE.match(line.strip()):
                # Collect lines until next section boundary or 30-line cap
                block_lines: List[str] = []
                i += 1
                cap = 0
                while i < len(lines) and cap < 30:
                    next_line = lines[i].strip()
                    # Stop at the next section header
                    if next_line and self._BOUNDARY_HEADERS_RE.match(next_line):
                        break
                    block_lines.append(lines[i])
                    i += 1
                    cap += 1
                block = "\n".join(block_lines).strip()
                if block:
                    blocks.append(block)
            else:
                i += 1

        # Fallback: if the regex approach above found nothing, try the
        # original inline pattern so we don't regress on single-line headers
        # like "Skills: Python, React, ..."
        if not blocks:
            pattern = (
                r"(?is)(?:^|\n)\s*(?:skills|technical skills|core competencies|"
                r"professional skills)\s*[:\-]\s*"
                r"(.*?)"
                r"(?=\n\s*(?:experience|work experience|education|projects|"
                r"certifications|publications|languages)\b|$)"
            )
            for match in re.finditer(pattern, text):
                block = (match.group(1) or "").strip()
                if block:
                    blocks.append(block)

        return blocks

    def _normalize_skill_token(self, token: str) -> str:
        """Normalize skill token for comparison."""
        text = str(token or "").strip().lower()
        text = re.sub(r"[^\w\+\#\/\.\-\s]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        aliases = {
            "ci": "ci/cd",
            "cd": "ci/cd",
            "dev ops": "devops",
        }
        return aliases.get(text, text)

    def _is_plausible_skill_token(self, token: str) -> bool:
        """Filter noisy OCR fragments and publication-like strings."""
        if not token:
            return False
        if len(token) < 2 or len(token) > 32:
            return False
        if token in STOPWORDS:
            return False

        # Reject merged OCR words like "mentoringandcoachingresearch..."
        if " " not in token and token.isalpha() and len(token) > 18:
            return False
        # Reject numeric or mostly numeric tokens.
        if re.fullmatch(r"[\d\.\-\/]+", token):
            return False
        # Reject likely person-name fragments.
        if token.count(".") > 2:
            return False

        # Lexicon-backed tokens are trusted — skip strict validation
        if token in self.skill_lexicon:
            return True

        # Known tech patterns are also trusted
        if re.search(
            r"\b(python|java|javascript|typescript|react|node\.?js|aws|docker|kubernetes|sql|git|devops|ci/cd|figma|photoshop|illustrator|indesign)\b",
            token,
        ):
            return True

        # Non-lexicon, non-tech tokens must pass the comprehensive validator
        if not validate_keyword_token(token):
            return False

        return False

    def _match_keywords(
        self, jd_keywords: List[str], resume_keywords: List[str]
    ) -> Tuple[List[str], List[str]]:
        """Match JD keywords against resume keywords."""

        # Normalize for comparison
        jd_set = set()
        for kw in jd_keywords:
            # Remove markers
            clean = kw.replace("*_required", "")
            jd_set.add(clean)
            # Also add without special chars
            jd_set.add(re.sub(r"[^\w]", "", clean))

        resume_set = set()
        for kw in resume_keywords:
            resume_set.add(kw)
            resume_set.add(re.sub(r"[^\w]", "", kw))

        matched = []
        missing = []

        # Check each JD keyword
        for jd_kw in jd_keywords:
            clean = jd_kw.replace("*_required", "")
            is_required = "*_required" in jd_kw

            # Check exact or fuzzy match
            found = False
            for res_kw in resume_keywords:
                if clean in res_kw or res_kw in clean:
                    matched.append(clean)
                    found = True
                    break

            if not found:
                missing.append(clean)

        return matched, missing

    def _compute_keyword_score(
        self,
        matched: List[str],
        missing: List[str],
        resume_keywords: List[str],
        jd_keywords: List[str],
        resume_text: str,
        normalized_resume: str,
    ) -> int:
        """
        Compute Skills & Keywords Score (0-100).

        Weights:
        - JD Match Rate: 40 points (if JD provided) or Skills Coverage: 50 points
        - Skill Richness: 20 points
        - Action Verb Strength: 20 points
        - Keyword Stuffing Penalty: up to -30 points
        """
        score = 0

        # 1. JD Match Rate (if JD provided) or Skills Coverage
        if jd_keywords:
            # Match rate based on JD keywords
            match_rate = len(matched) / len(jd_keywords) if jd_keywords else 0

            # Boost for required keywords
            required_matches = sum(1 for m in matched if "*_required" in m)
            required_match_bonus = (
                (required_matches / len(jd_keywords)) * 10 if jd_keywords else 0
            )

            score += min(40, int(match_rate * 40) + int(required_match_bonus))
        else:
            # No JD - score based on skills richness
            if len(resume_keywords) >= 15:
                score += 50
            elif len(resume_keywords) >= 10:
                score += 40
            elif len(resume_keywords) >= 5:
                score += 30
            elif len(resume_keywords) > 0:
                score += 20
            else:
                score += 0

        # 2. Skill Richness (variety)
        skill_variety = len(set(resume_keywords))
        if skill_variety >= 15:
            score += 20
        elif skill_variety >= 10:
            score += 15
        elif skill_variety >= 5:
            score += 10
        else:
            score += 5

        # 3. Action Verb Strength
        verb_score = 0
        strong_verb_count = sum(1 for v in STRONG_VERBS if v in normalized_resume)
        weak_verb_count = sum(1 for v in WEAK_VERBS if v in normalized_resume)

        if strong_verb_count >= 8:
            verb_score = 20
        elif strong_verb_count >= 5:
            verb_score = 15
        elif strong_verb_count >= 3:
            verb_score = 10
        else:
            verb_score = 5

        # Penalty for weak verbs
        if weak_verb_count > strong_verb_count:
            verb_score = max(0, verb_score - 10)

        score += verb_score

        # 4. Keyword Stuffing Penalty
        # Check if same keyword appears too many times
        keyword_counts = Counter(resume_keywords)
        max_repeat = max(keyword_counts.values()) if keyword_counts else 0
        repeated_count = sum(1 for c in keyword_counts.values() if c > 3)

        if max_repeat > 5 or repeated_count > 2:
            score -= 30  # Severe penalty for stuffing
        elif max_repeat > 3:
            score -= 15

        return max(0, min(100, score))

    def _score_sections(
        self, sections: Dict[str, bool], resume_text: str, normalized: str
    ) -> Dict[str, int]:
        """Score individual sections."""
        scores = {}

        # Experience
        if sections.get("experience"):
            exp_section = re.search(
                r"experience[\s\:]+(.{500,3000})", resume_text, re.IGNORECASE
            )
            if exp_section:
                exp_text = exp_section.group(1)
                # Score based on bullet points and metrics
                bullets = len(re.findall(r"^[•\-\*]\s", exp_text, re.MULTILINE))
                metrics = len(
                    re.findall(
                        r"\d+%|\$\d+|\d+x|\d+\s*(year|month|day|hour)",
                        exp_text,
                        re.IGNORECASE,
                    )
                )

                exp_score = min(100, 50 + bullets * 5 + metrics * 5)
                scores["experience"] = exp_score
            else:
                scores["experience"] = 50
        else:
            scores["experience"] = 0

        # Education
        if sections.get("education"):
            scores["education"] = 80
        else:
            scores["education"] = 0

        # Skills
        if sections.get("skills"):
            skills_section = re.search(
                r"skills[\s\:]+(.{200,1500})", resume_text, re.IGNORECASE
            )
            if skills_section:
                skills_text = skills_section.group(1)
                skill_count = len(self._extract_skills_from_resume(skills_text))
                if skill_count >= 10:
                    scores["skills"] = 100
                elif skill_count >= 5:
                    scores["skills"] = 80
                else:
                    scores["skills"] = 60
            else:
                scores["skills"] = 70
        else:
            scores["skills"] = 20

        # Summary
        if sections.get("summary"):
            summary_section = re.search(
                r"summary[\s\:]+(.{50,500})", resume_text, re.IGNORECASE
            )
            if summary_section and len(summary_section.group(1)) > 100:
                scores["summary"] = 80
            else:
                scores["summary"] = 50
        else:
            scores["summary"] = 30

        return scores

    def _build_breakdown(
        self,
        ats_score: int,
        keyword_score: int,
        sections: Dict[str, bool],
        matched: List[str],
        missing: List[str],
    ) -> Dict[str, Any]:
        """Build detailed breakdown for frontend display."""
        return {
            "ats": {
                "score": ats_score,
                "contact": min(100, ats_score + 10),  # Estimated component
                "sections": min(100, ats_score + 5),
                "dates": min(100, ats_score + 15),
            },
            "keywords": {
                "score": keyword_score,
                "match_rate": len(matched) / (len(matched) + len(missing))
                if (len(matched) + len(missing)) > 0
                else 0,
                "matched_count": len(matched),
                "missing_count": len(missing),
            },
            "sections": sections,
        }

    def _build_notes(
        self,
        sections: Dict[str, bool],
        ats_score: int,
        keyword_score: int,
        matched: List[str],
        missing: List[str],
        contact_info: Dict[str, bool],
    ) -> Dict[str, Any]:
        """Build notes for frontend display."""
        notes = {
            "strengths": [],
            "improvements": [],
            "section_feedback": {},
        }

        # ATS strengths
        if ats_score >= 70:
            notes["strengths"].append("Good ATS parseability")
        if contact_info.get("email") and contact_info.get("phone"):
            notes["strengths"].append("Complete contact information")
        if (
            sections.get("experience")
            and sections.get("education")
            and sections.get("skills")
        ):
            notes["strengths"].append("All major sections present")

        # Improvements needed
        if ats_score < 60:
            notes["improvements"].append("Improve ATS compatibility by adding required sections and dates")
        if not contact_info.get("email"):
            notes["improvements"].append("Add email address")
        if not contact_info.get("phone"):
            notes["improvements"].append("Add phone number")
        if not sections.get("skills"):
            notes["improvements"].append("Add a skills section")
        if not sections.get("summary"):
            notes["improvements"].append("Add a professional summary")

        # Keyword-specific feedback
        if missing:
            notes["improvements"].append(
                f"Add missing keywords: {', '.join(missing[:5])}"
            )

        # Section feedback
        for section, present in sections.items():
            if section == "experience":
                notes["section_feedback"][section] = (
                    "Present" if present else "Missing - Add work experience section"
                )
            elif section == "education":
                notes["section_feedback"][section] = (
                    "Present" if present else "Missing - Add education section"
                )
            elif section == "skills":
                notes["section_feedback"][section] = (
                    "Present" if present else "Missing - Add skills section"
                )
            elif section == "summary":
                notes["section_feedback"][section] = (
                    "Present" if present else "Optional - Consider adding summary"
                )
            elif section == "projects":
                notes["section_feedback"][section] = (
                    "Present" if present else "Optional - Consider adding projects"
                )

        return notes
