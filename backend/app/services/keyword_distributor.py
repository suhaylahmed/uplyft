import re
from collections import Counter
from typing import List, Dict, Tuple


class KeywordDistributor:
    """Extract keywords from JD and plan their placement in resume sections."""

    STOP_WORDS = {
        "the", "a", "an", "is", "are", "was", "were", "be", "been",
        "being", "have", "has", "had", "do", "does", "did", "will",
        "would", "could", "should", "may", "might", "shall", "can",
        "and", "or", "but", "if", "for", "of", "to", "in", "on",
        "at", "by", "with", "from", "up", "about", "into", "through",
        "during", "before", "after", "above", "below", "between",
        "this", "that", "these", "those", "it", "its", "we", "our",
        "you", "your", "they", "their", "not", "no", "all", "each",
        "every", "both", "few", "more", "most", "other", "some",
        "such", "than", "too", "very", "just", "also", "as", "so",
    }

    def extract_keywords(self, jd_text: str, top_n: int = 20) -> List[Tuple[str, int]]:
        """Extract top N keywords from JD using TF scoring (no LLM)."""
        words = re.findall(r'\b[a-zA-Z][a-zA-Z+#.-]{1,}\b', jd_text.lower())
        filtered = [w for w in words if w not in self.STOP_WORDS and len(w) > 2]
        # Also extract 2-word phrases
        bigrams = [
            f"{words[i]} {words[i+1]}"
            for i in range(len(words) - 1)
            if words[i] not in self.STOP_WORDS
            and words[i+1] not in self.STOP_WORDS
        ]
        counts = Counter(filtered + bigrams)
        return counts.most_common(top_n)

    def find_missing_keywords(
        self, jd_keywords: List[str], resume_text: str
    ) -> List[str]:
        """Find keywords from JD that are NOT in resume text."""
        resume_lower = resume_text.lower()
        return [kw for kw in jd_keywords if kw.lower() not in resume_lower]

    def plan_distribution(self, keywords: List[str]) -> Dict[str, List[str]]:
        """Plan keyword placement: top 5 → summary, rest → skills + experience."""
        return {
            "summary": keywords[:5],
            "skills": keywords[5:15],
            "experience": keywords[:10],  # Overlap intentional for ATS
        }
