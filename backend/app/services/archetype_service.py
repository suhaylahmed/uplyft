"""
Role archetype detection and configuration.
Classifies jobs into 6 archetypes that influence evaluation, resume framing,
and interview prep strategy.
"""

import re
from typing import Dict, Any, List


ARCHETYPE_KEYWORDS: Dict[str, List[str]] = {
    "PLATFORM_INFRA": [
        "platform", "infrastructure", "devops", "sre", "site reliability",
        "kubernetes", "k8s", "docker", "terraform", "ansible", "ci/cd",
        "pipeline", "cloud", "aws", "gcp", "azure", "monitoring",
        "observability", "uptime", "scalability", "reliability",
        "microservices", "deployment", "linux", "networking",
    ],
    "AGENTIC_ML": [
        "machine learning", "ml engineer", "ai engineer", "llm", "large language",
        "deep learning", "neural", "nlp", "computer vision", "pytorch",
        "tensorflow", "transformers", "fine-tune", "rag", "retrieval",
        "vector database", "embeddings", "agents", "agentic", "model training",
        "inference", "mlops", "data science", "research scientist",
    ],
    "PRODUCT_MANAGEMENT": [
        "product manager", "product management", "roadmap", "kpi", "okr",
        "user research", "a/b test", "prioritization", "stakeholder",
        "product strategy", "feature", "backlog", "sprint", "agile",
        "user story", "customer feedback", "metrics", "growth", "retention",
    ],
    "SOLUTIONS_ARCHITECT": [
        "solutions architect", "pre-sales", "technical consulting",
        "system integration", "customer-facing", "architecture review",
        "enterprise", "client engagement", "proof of concept", "poc",
        "rfp", "rfi", "technical account", "implementation partner",
    ],
    "FIELD_DEVELOPER_ENGINEER": [
        "developer advocate", "developer relations", "devrel", "developer experience",
        "dx", "technical writer", "documentation", "sample app", "sdk",
        "api", "community", "conference", "workshop", "tutorial",
        "enablement", "onboarding", "developer tools",
    ],
    "TRANSFORMATION": [
        "transformation", "modernization", "legacy", "replatform",
        "organizational change", "change management", "scale team",
        "digital transformation", "process improvement", "agile transformation",
        "engineering leadership", "vp of engineering", "cto",
        "team building", "culture", "restructuring",
    ],
}

ARCHETYPE_CONFIGS: Dict[str, Dict[str, Any]] = {
    "PLATFORM_INFRA": {
        "resume_emphasis": "Uptime metrics, system design scale, infrastructure automation achievements",
        "interview_focus": "System design, on-call/incident response, capacity planning",
        "scoring_weights": {"technical_depth": 0.4, "scale_experience": 0.3, "reliability_track_record": 0.3},
        "summary_tone": "technical_depth",
    },
    "AGENTIC_ML": {
        "resume_emphasis": "Model metrics (accuracy, latency, throughput), agent architectures, research publications",
        "interview_focus": "ML system design, paper discussions, coding (Python/ML frameworks)",
        "scoring_weights": {"ml_expertise": 0.4, "system_design": 0.3, "research_contribution": 0.3},
        "summary_tone": "technical_depth",
    },
    "PRODUCT_MANAGEMENT": {
        "resume_emphasis": "Revenue impact, user growth, feature launches, cross-functional leadership",
        "interview_focus": "Product sense, prioritization frameworks, metrics definition",
        "scoring_weights": {"business_impact": 0.4, "user_empathy": 0.3, "analytical_skills": 0.3},
        "summary_tone": "business_impact",
    },
    "SOLUTIONS_ARCHITECT": {
        "resume_emphasis": "Customer-facing projects, architecture decisions, deal sizes influenced",
        "interview_focus": "Whiteboard design, customer scenario handling, technical communication",
        "scoring_weights": {"architecture_breadth": 0.4, "customer_skills": 0.3, "technical_depth": 0.3},
        "summary_tone": "business_impact",
    },
    "FIELD_DEVELOPER_ENGINEER": {
        "resume_emphasis": "Developer adoption metrics, docs/content produced, community growth",
        "interview_focus": "Live coding demos, content creation, community building strategy",
        "scoring_weights": {"communication": 0.4, "technical_skills": 0.3, "community_impact": 0.3},
        "summary_tone": "delivery_velocity",
    },
    "TRANSFORMATION": {
        "resume_emphasis": "Before/after metrics, team scaling, process improvements, org-level changes",
        "interview_focus": "Change management, stakeholder alignment, executive communication",
        "scoring_weights": {"leadership": 0.4, "execution": 0.3, "strategic_thinking": 0.3},
        "summary_tone": "business_impact",
    },
}


class ArchetypeService:
    """Detects and configures role archetypes for job evaluation."""

    def detect_archetype_from_keywords(self, jd_text: str) -> str:
        """Detect the most likely archetype from job description text using keyword matching."""
        jd_lower = jd_text.lower()
        scores: Dict[str, int] = {}

        for archetype, keywords in ARCHETYPE_KEYWORDS.items():
            score = 0
            for keyword in keywords:
                pattern = re.compile(r'\b' + re.escape(keyword) + r'\b', re.IGNORECASE)
                matches = pattern.findall(jd_lower)
                score += len(matches)
            scores[archetype] = score

        if not scores or max(scores.values()) == 0:
            return "PLATFORM_INFRA"

        return max(scores, key=scores.get)

    def get_archetype_config(self, archetype: str) -> Dict[str, Any]:
        """Get the configuration for a given archetype."""
        return ARCHETYPE_CONFIGS.get(archetype, ARCHETYPE_CONFIGS["PLATFORM_INFRA"])

    def get_all_archetypes(self) -> List[Dict[str, Any]]:
        """Return all archetypes with their configs."""
        return [
            {"name": name, **config}
            for name, config in ARCHETYPE_CONFIGS.items()
        ]
