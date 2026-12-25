"""
Tailor Resume Recommender Service

This service provides intelligent recommendations for:
- Certifications
- Learning resources (docs/tutorials)
- Project ideas (with GitHub references)

Features:
- Deterministic ranking based on skill overlap, source trust, freshness
- Optional OpenAI ranking for top candidates (only from provided DB results)
- No live scraping during request time
- All results come from cached DB entries
"""

import logging
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.crud import LearningItemCRUD
from app.db.models import LearningItem, LearningItemType

logger = logging.getLogger(__name__)

# Source trust weights (higher = more trusted)
SOURCE_TRUST_WEIGHTS = {
    "aws.amazon.com": 1.0,
    "docs.microsoft.com": 1.0,
    "learn.microsoft.com": 1.0,
    "cloud.google.com": 1.0,
    "developer.mozilla.org": 0.95,
    "docs.python.org": 0.95,
    "github.com": 0.9,
    "www.comptia.org": 0.85,
    "www.cisco.com": 0.85,
}

# Default weight for unknown sources
DEFAULT_SOURCE_WEIGHT = 0.7

# Level matching scores
LEVEL_MATCH_SCORES = {
    "exact": 1.0,
    "adjacent": 0.7,
    "different": 0.3,
}


@dataclass
class RankedItem:
    """Wrapper for a learning item with ranking score"""
    item: LearningItem
    score: float
    why_relevant: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API response"""
        return {
            "id": self.item.id,
            "title": self.item.title,
            "provider": self.item.provider,
            "url": self.item.url,
            "summary": self.item.summary,
            "tags": self.item.tags or [],
            "level": self.item.level,
            "cost": self.item.cost,
            "duration": self.item.duration,
            "popularity_signals": self.item.popularity_signals or {},
            "source_domain": self.item.source_domain,
            "score": round(self.score, 3),
            "why_relevant": self.why_relevant,
        }


class TailorRecommender:
    """
    Recommendation engine for resume tailoring.
    
    Uses deterministic ranking by default.
    Optional OpenAI enhancement for top candidates only.
    """
    
    def __init__(self, db: Session, openai_client=None):
        self.db = db
        self.openai_client = openai_client
        self.logger = logger
    
    def get_recommendations(
        self,
        target_role: str,
        skills: List[str],
        experience_level: str,
        country: Optional[str] = None,
        max_each: int = 10,
        use_openai: bool = True,
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Get recommendations for certifications, resources, and projects.
        
        Args:
            target_role: Target job role (e.g., "Software Engineer")
            skills: List of user's skills
            experience_level: User's experience level (beginner/intermediate/advanced)
            country: User's country (for cost considerations)
            max_each: Maximum items to return per category
            use_openai: Whether to use OpenAI for ranking enhancement
        
        Returns:
            Dictionary with "certifications", "resources", and "projects" lists
        """
        normalized_skills = [s.lower().strip() for s in skills]
        normalized_level = self._normalize_level(experience_level)
        
        self.logger.info(
            f"Getting recommendations for role={target_role}, "
            f"level={normalized_level}, skills={len(normalized_skills)}"
        )
        
        # Get candidates from DB for each type
        certifications = self._get_candidates("certification", normalized_skills, max_each * 5)
        resources = self._get_candidates("resource", normalized_skills, max_each * 5)
        projects = self._get_candidates("project", normalized_skills, max_each * 5)
        
        self.logger.info(
            f"Found candidates: {len(certifications)} certs, "
            f"{len(resources)} resources, {len(projects)} projects"
        )
        
        # Rank each category
        ranked_certs = self._rank_items(
            certifications, normalized_skills, normalized_level, target_role
        )
        ranked_resources = self._rank_items(
            resources, normalized_skills, normalized_level, target_role
        )
        ranked_projects = self._rank_items(
            projects, normalized_skills, normalized_level, target_role
        )
        
        # Optional OpenAI enhancement for top candidates
        if use_openai and self.openai_client and os.getenv("OPENAI_API_KEY"):
            try:
                ranked_certs = self._enhance_with_openai(
                    ranked_certs, normalized_skills, target_role, "certification"
                )
                ranked_resources = self._enhance_with_openai(
                    ranked_resources, normalized_skills, target_role, "resource"
                )
                ranked_projects = self._enhance_with_openai(
                    ranked_projects, normalized_skills, target_role, "project"
                )
            except Exception as e:
                self.logger.warning(f"OpenAI enhancement failed, using deterministic ranking: {e}")
        
        # Return top N from each category
        return {
            "certifications": [r.to_dict() for r in ranked_certs[:max_each]],
            "resources": [r.to_dict() for r in ranked_resources[:max_each]],
            "projects": [r.to_dict() for r in ranked_projects[:max_each]],
        }
    
    def _get_candidates(
        self,
        item_type: str,
        skills: List[str],
        limit: int = 50,
    ) -> List[LearningItem]:
        """Get candidate items from database"""
        # Get items with skill overlap
        candidates = LearningItemCRUD.get_items_by_skill_overlap(
            self.db, skills, item_type, limit=limit
        )
        
        # If not enough with skill overlap, supplement with recent items
        if len(candidates) < limit // 2:
            additional = LearningItemCRUD.get_learning_items(
                self.db, item_type=item_type, limit=limit - len(candidates)
            )
            # Merge without duplicates
            seen_ids = {c.id for c in candidates}
            for item in additional:
                if item.id not in seen_ids:
                    candidates.append(item)
        
        return candidates
    
    def _rank_items(
        self,
        items: List[LearningItem],
        skills: List[str],
        level: str,
        target_role: str,
    ) -> List[RankedItem]:
        """
        Rank items using deterministic algorithm.
        
        Factors:
        1. Skill overlap (40%)
        2. Source trust (20%)
        3. Freshness/recency (15%)
        4. Popularity signals (15%)
        5. Level match (10%)
        """
        ranked = []
        
        for item in items:
            score = self._calculate_score(item, skills, level)
            ranked.append(RankedItem(item=item, score=score))
        
        # Sort by score descending
        ranked.sort(key=lambda x: x.score, reverse=True)
        return ranked
    
    def _calculate_score(
        self,
        item: LearningItem,
        skills: List[str],
        user_level: str,
    ) -> float:
        """Calculate composite score for an item"""
        
        # 1. Skill overlap score (40%)
        item_tags = set(t.lower() for t in (item.tags or []))
        user_skills = set(s.lower() for s in skills)
        
        if item_tags and user_skills:
            overlap = len(item_tags & user_skills)
            skill_score = min(overlap / max(len(user_skills) * 0.3, 1), 1.0)
        else:
            skill_score = 0.5  # Neutral if no tags
        
        # 2. Source trust score (20%)
        source_weight = SOURCE_TRUST_WEIGHTS.get(
            item.source_domain, DEFAULT_SOURCE_WEIGHT
        )
        source_score = source_weight
        
        # 3. Freshness score (15%)
        freshness_score = self._calculate_freshness_score(item)
        
        # 4. Popularity score (15%)
        popularity_score = self._calculate_popularity_score(item)
        
        # 5. Level match score (10%)
        level_score = self._calculate_level_match(item.level, user_level)
        
        # Weighted sum
        final_score = (
            skill_score * 0.40 +
            source_score * 0.20 +
            freshness_score * 0.15 +
            popularity_score * 0.15 +
            level_score * 0.10
        )
        
        return final_score
    
    def _calculate_freshness_score(self, item: LearningItem) -> float:
        """Calculate freshness score based on last verification date"""
        if not item.last_verified_at:
            return 0.5
        
        age_days = (datetime.utcnow() - item.last_verified_at).days
        
        # Score decreases with age
        if age_days < 7:
            return 1.0
        elif age_days < 30:
            return 0.9
        elif age_days < 90:
            return 0.8
        elif age_days < 180:
            return 0.6
        else:
            return 0.4
    
    def _calculate_popularity_score(self, item: LearningItem) -> float:
        """Calculate popularity score from signals"""
        signals = item.popularity_signals or {}
        
        # Different scoring for different item types
        if item.item_type == LearningItemType.PROJECT:
            stars = signals.get("stars", 0)
            forks = signals.get("forks", 0)
            
            # Normalize scores
            star_score = min(stars / 10000, 1.0)  # 10k stars = max
            fork_score = min(forks / 1000, 1.0)   # 1k forks = max
            
            return (star_score * 0.7 + fork_score * 0.3)
        
        elif item.item_type == LearningItemType.CERTIFICATION:
            # Certifications don't have popularity signals, use source trust
            return 0.8
        
        else:  # Resource
            # Resources get neutral score unless they have explicit signals
            return signals.get("quality_rating", 0.75)
    
    def _calculate_level_match(self, item_level: Optional[str], user_level: str) -> float:
        """Calculate how well item level matches user level"""
        if not item_level:
            return 0.5  # Neutral if no level specified
        
        item_level = item_level.lower()
        user_level = user_level.lower()
        
        levels = ["beginner", "intermediate", "advanced"]
        
        if item_level == user_level:
            return LEVEL_MATCH_SCORES["exact"]
        
        # Check if adjacent levels
        try:
            item_idx = levels.index(item_level)
            user_idx = levels.index(user_level)
            if abs(item_idx - user_idx) == 1:
                return LEVEL_MATCH_SCORES["adjacent"]
        except ValueError:
            pass
        
        return LEVEL_MATCH_SCORES["different"]
    
    def _enhance_with_openai(
        self,
        ranked_items: List[RankedItem],
        skills: List[str],
        target_role: str,
        item_type: str,
    ) -> List[RankedItem]:
        """
        Enhance top candidates with OpenAI ranking.
        
        IMPORTANT: Only selects from provided candidates. Does NOT browse or invent.
        """
        if not ranked_items:
            return ranked_items
        
        # Take top 30 for OpenAI ranking
        top_candidates = ranked_items[:30]
        
        try:
            # Build prompt with only provided candidates
            candidates_text = self._build_candidates_text(top_candidates)
            
            prompt = f"""You are a career advisor helping a job seeker find relevant {item_type}s.

Target Role: {target_role}
User Skills: {', '.join(skills)}

Below are CANDIDATE {item_type.upper()}S from our database. You MUST select ONLY from these candidates.
Do NOT invent or suggest any items not listed below.

CANDIDATES:
{candidates_text}

Task:
1. Rank the top 10 most relevant candidates for this role and skill set
2. For each selected candidate, provide a brief "why_relevant" (1 sentence)
3. Return as JSON: {{"selections": [{{"id": "...", "why_relevant": "..."}}]}}

Rules:
- ONLY use candidates from the list above
- Be concise in why_relevant
- Consider career progression and skill gaps
"""
            
            # Call OpenAI
            response = self.openai_client.chat.completions.create(
                model=get_settings().openai_model,
                messages=[
                    {"role": "system", "content": "You are a helpful career advisor. You only recommend items from the provided list."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                reasoning_effort="none",
                max_completion_tokens=800,
                response_format={"type": "json_object"},
            )
            
            # Parse response
            content = response.choices[0].message.content
            import json
            result = json.loads(content)
            
            # Apply OpenAI rankings and explanations
            selected_ids = {s["id"]: s.get("why_relevant", "") for s in result.get("selections", [])}
            
            # Update ranked items with OpenAI explanations
            for ranked in ranked_items:
                if ranked.item.id in selected_ids:
                    ranked.why_relevant = selected_ids[ranked.item.id]
                    # Slight boost for OpenAI-selected items
                    ranked.score *= 1.1
            
            # Re-sort after score adjustments
            ranked_items.sort(key=lambda x: x.score, reverse=True)
            
        except Exception as e:
            self.logger.warning(f"OpenAI enhancement error: {e}")
        
        return ranked_items
    
    def _build_candidates_text(self, candidates: List[RankedItem]) -> str:
        """Build text representation of candidates for OpenAI prompt"""
        lines = []
        for i, ranked in enumerate(candidates, 1):
            item = ranked.item
            tags_str = ', '.join(item.tags or [])
            lines.append(
                f"{i}. ID: {item.id}\n"
                f"   Title: {item.title}\n"
                f"   Provider: {item.provider}\n"
                f"   Level: {item.level or 'N/A'}\n"
                f"   Tags: {tags_str}\n"
                f"   Summary: {item.summary or 'N/A'}[:100]"
            )
        return "\n\n".join(lines)
    
    def _normalize_level(self, level: str) -> str:
        """Normalize experience level string"""
        level = level.lower().strip()
        
        if level in ["entry", "junior", "beginner", "0-1 years", "0-2 years",
                      "intern/trainee", "junior/associate", "intern", "trainee",
                      "entry-level", "entry level", "associate"]:
            return "beginner"
        elif level in ["mid", "intermediate", "mid-level", "2-5 years", "3-5 years",
                        "mid-level/specialist", "specialist"]:
            return "intermediate"
        elif level in ["senior", "advanced", "lead", "principal", "5+ years",
                        "5-10 years", "10+ years", "staff", "director"]:
            return "advanced"
        
        return "intermediate"  # Default


class TailorRecommenderService:
    """Service layer for recommendation operations"""
    
    @staticmethod
    def create_recommender(db: Session) -> TailorRecommender:
        """Factory method to create a recommender with optional OpenAI client"""
        openai_client = None
        
        if os.getenv("OPENAI_API_KEY"):
            try:
                from openai import OpenAI
                openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            except ImportError:
                logger.warning("OpenAI package not installed")
            except Exception as e:
                logger.warning(f"Failed to initialize OpenAI client: {e}")
        
        return TailorRecommender(db, openai_client)
