"""Interview preparation service: story bank CRUD, company intel caching, story-to-question matching."""

import json
import logging
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from sqlalchemy.orm import Session

from app.db import models
from app.schemas.interview_prep import StoryCreate, StoryUpdate
from app.services.openai_client import OpenAIClient

logger = logging.getLogger(__name__)

CACHE_TTL_DAYS = 30


class InterviewPrepService:
    def __init__(self):
        self.openai = OpenAIClient()

    # ── Story bank CRUD ────────────────────────────────────────────────

    def get_stories(
        self, user_id: str, db: Session, tags: Optional[List[str]] = None
    ) -> List[models.UserStory]:
        query = db.query(models.UserStory).filter(models.UserStory.user_id == user_id)
        if tags:
            # Filter stories that contain ANY of the requested tags (JSON column)
            stories = query.order_by(models.UserStory.created_at.desc()).all()
            return [
                s for s in stories
                if s.tags and any(t in s.tags for t in tags)
            ]
        return query.order_by(models.UserStory.created_at.desc()).all()

    def create_story(
        self, user_id: str, data: StoryCreate, db: Session
    ) -> models.UserStory:
        story = models.UserStory(
            user_id=user_id,
            situation=data.situation,
            task=data.task,
            action=data.action,
            result=data.result,
            reflection=data.reflection,
            tags=data.tags,
            is_favorite=data.is_favorite,
        )
        db.add(story)
        db.commit()
        db.refresh(story)
        return story

    def update_story(
        self, story_id: str, user_id: str, data: StoryUpdate, db: Session
    ) -> Optional[models.UserStory]:
        story = (
            db.query(models.UserStory)
            .filter(models.UserStory.id == story_id, models.UserStory.user_id == user_id)
            .first()
        )
        if not story:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(story, field, value)

        db.commit()
        db.refresh(story)
        return story

    def delete_story(self, story_id: str, user_id: str, db: Session) -> bool:
        story = (
            db.query(models.UserStory)
            .filter(models.UserStory.id == story_id, models.UserStory.user_id == user_id)
            .first()
        )
        if not story:
            return False
        db.delete(story)
        db.commit()
        return True

    def toggle_favorite(
        self, story_id: str, user_id: str, db: Session
    ) -> Optional[models.UserStory]:
        story = (
            db.query(models.UserStory)
            .filter(models.UserStory.id == story_id, models.UserStory.user_id == user_id)
            .first()
        )
        if not story:
            return None
        story.is_favorite = not story.is_favorite
        db.commit()
        db.refresh(story)
        return story

    # ── Company intel (cached 30 days) ─────────────────────────────────

    async def get_or_refresh_company_intel(
        self, company_name: str, db: Session, force_refresh: bool = False
    ) -> models.CompanyIntel:
        normalized = company_name.strip().lower()

        existing = (
            db.query(models.CompanyIntel)
            .filter(models.CompanyIntel.company_name == normalized)
            .first()
        )

        if existing and not force_refresh:
            age = datetime.now(timezone.utc) - existing.last_updated.replace(tzinfo=timezone.utc)
            if age < timedelta(days=CACHE_TTL_DAYS):
                return existing

        # Fetch fresh intel via LLM with web search
        prompt = (
            f"Research the company '{company_name}' and return a JSON object with these keys:\n"
            f"- process_overview: object describing their typical interview process (stages, timeline, format)\n"
            f"- common_questions: object with categories of common interview questions they ask\n"
            f"- culture_signals: object describing company culture, values, what they look for\n"
            f"- known_quirks: string describing any unique or notable aspects of their interview process\n"
            f"- sources: object listing sources consulted\n"
            f"Return ONLY valid JSON."
        )

        try:
            result = await self.openai.generate_with_web_search(prompt)
        except Exception as e:
            logger.error("Failed to fetch company intel for %s: %s", company_name, e)
            if existing:
                return existing
            raise

        if existing:
            existing.process_overview = result.get("process_overview")
            existing.common_questions = result.get("common_questions")
            existing.culture_signals = result.get("culture_signals")
            existing.known_quirks = result.get("known_quirks", "")
            existing.sources = result.get("sources")
            existing.last_updated = datetime.now(timezone.utc)
            db.commit()
            db.refresh(existing)
            return existing

        intel = models.CompanyIntel(
            company_name=normalized,
            process_overview=result.get("process_overview"),
            common_questions=result.get("common_questions"),
            culture_signals=result.get("culture_signals"),
            known_quirks=result.get("known_quirks", ""),
            sources=result.get("sources"),
            last_updated=datetime.now(timezone.utc),
        )
        db.add(intel)
        db.commit()
        db.refresh(intel)
        return intel

    # ── Story-to-question matching ─────────────────────────────────────

    async def match_stories_to_role(
        self,
        user_id: str,
        company: str,
        role: Optional[str],
        jd_text: Optional[str],
        db: Session,
    ) -> dict:
        stories = self.get_stories(user_id, db)
        intel = await self.get_or_refresh_company_intel(company, db)

        stories_text = "\n\n".join(
            f"Story #{i+1} (id={s.id}, tags={s.tags}):\n"
            f"Situation: {s.situation}\nTask: {s.task}\nAction: {s.action}\nResult: {s.result}"
            for i, s in enumerate(stories)
        )

        role_info = f"Role: {role}\n" if role else ""
        jd_info = f"Job Description:\n{jd_text}\n" if jd_text else ""

        prompt = (
            f"You are an interview preparation assistant.\n\n"
            f"Company: {company}\n{role_info}{jd_info}\n"
            f"Company Intel:\n{json.dumps({'process': intel.process_overview, 'questions': intel.common_questions, 'culture': intel.culture_signals}, default=str)}\n\n"
            f"Candidate's Stories:\n{stories_text}\n\n"
            f"Return a JSON object with:\n"
            f"- matched_story_ids: list of story IDs (strings) most relevant to likely interview questions\n"
            f"- suggested_questions: list of 5-10 likely interview questions for this role/company\n"
            f"Return ONLY valid JSON."
        )

        result = await self.openai.generate(prompt)

        matched_ids = set(result.get("matched_story_ids", []))
        matched_stories = [s for s in stories if s.id in matched_ids]

        return {
            "company_intel": intel,
            "matched_stories": matched_stories,
            "suggested_questions": result.get("suggested_questions", []),
        }

    # ── STAR+R strategy generation ─────────────────────────────────────

    async def generate_starr_templates(
        self,
        questions: list[dict],
        job_title: str = "",
        company: str = "",
        job_description_summary: str = "",
    ) -> dict:
        """Generate STAR+R answer templates for interview questions using LLM."""
        if not questions:
            return {"strategies": []}

        questions_text = "\n".join(
            f"{i+1}. [{q.get('category', 'General')}] {q['question']}"
            for i, q in enumerate(questions)
        )

        context_parts = []
        if job_title:
            context_parts.append(f"Role: {job_title}")
        if company:
            context_parts.append(f"Company: {company}")
        if job_description_summary:
            context_parts.append(f"Job Description Summary: {job_description_summary}")
        context_text = "\n".join(context_parts) if context_parts else "No additional context."

        prompt = (
            "You are an expert interview coach. Generate STAR+R answer templates for each interview question.\n\n"
            f"Context:\n{context_text}\n\n"
            f"Questions:\n{questions_text}\n\n"
            "For EACH question, provide a realistic, specific STAR+R answer template:\n"
            "- Situation: A concrete scenario the candidate could describe (2-3 sentences)\n"
            "- Task: What the candidate's specific goal or responsibility was (1-2 sentences)\n"
            "- Action: Specific steps the candidate took (2-3 sentences)\n"
            "- Result: Quantifiable or concrete outcome (1-2 sentences)\n"
            "- Reflection: Key takeaway or lesson learned (1 sentence)\n\n"
            "Return a JSON object with a single key 'strategies' containing a list of objects. "
            "Each object must have: question, category, situation, task, action, result, reflection.\n"
            "Return ONLY valid JSON."
        )

        result = await self.openai.generate(prompt)
        return result
