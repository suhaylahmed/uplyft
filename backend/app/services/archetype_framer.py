from typing import Dict, Any, List


class ArchetypeFramer:
    """Adjust resume content emphasis based on detected archetype."""

    TONE_TEMPLATES = {
        "technical_depth": (
            "Engineer with deep expertise in {domain}, "
            "specializing in {specialties}."
        ),
        "business_impact": (
            "Results-driven professional who {key_impact} "
            "across {scope}."
        ),
        "delivery_velocity": (
            "Prolific builder and communicator, shipping "
            "{deliverables} to {audience}."
        ),
    }

    def frame_summary(
        self,
        current_summary: str,
        archetype_config: Dict,
        keywords: List[str],
    ) -> str:
        """Enhance resume summary with archetype tone and top keywords."""
        tone = archetype_config.get("summary_tone", "technical_depth")
        emphasis = archetype_config.get("resume_emphasis", "")
        keyword_phrase = ", ".join(keywords[:5])
        framed = f"{current_summary} Key expertise: {keyword_phrase}."
        return framed

    def prioritize_bullets(
        self, bullets: List[str], archetype_config: Dict
    ) -> List[str]:
        """Reorder experience bullets by relevance to archetype emphasis."""
        emphasis_keywords = (
            archetype_config.get("resume_emphasis", "").lower().split(", ")
        )

        def relevance_score(bullet: str) -> int:
            return sum(1 for kw in emphasis_keywords if kw in bullet.lower())

        return sorted(bullets, key=relevance_score, reverse=True)
