"""LinkedIn / email outreach drafting service."""

import logging
from typing import Any, Dict, Optional

from app.services.openai_client import OpenAIClient

logger = logging.getLogger(__name__)

OUTREACH_SCHEMA = {
    "type": "object",
    "properties": {
        "suggested_contacts": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Types of people to reach out to at the company",
        },
        "initial_message": {
            "type": "string",
            "description": "Personalized first outreach message",
        },
        "follow_up_template": {
            "type": "string",
            "description": "Follow-up message template if no response after 1 week",
        },
        "post_interview_thank_you": {
            "type": "string",
            "description": "Thank-you note template to send after an interview",
        },
    },
    "required": [
        "suggested_contacts",
        "initial_message",
        "follow_up_template",
        "post_interview_thank_you",
    ],
}


class OutreachService:
    def __init__(self):
        self.openai = OpenAIClient()

    async def draft_outreach(
        self,
        company: str,
        role: str,
        contact_type: str = "recruiter",
        resume_summary: Optional[str] = None,
        additional_context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Draft LinkedIn/email outreach messages.

        Returns dict with:
        - suggested_contacts: List[str] (types of people to reach out to)
        - initial_message: str (personalized first outreach)
        - follow_up_template: str (if no response after 1 week)
        - post_interview_thank_you: str
        """
        prompt_parts = [
            "You are an expert career networking coach who writes compelling, "
            "concise outreach messages that get responses.",
            f"Company: {company}",
            f"Role: {role}",
            f"Target contact type: {contact_type}",
        ]

        if resume_summary:
            prompt_parts.append(f"Candidate background: {resume_summary}")
        if additional_context:
            prompt_parts.append(f"Additional context: {additional_context}")

        prompt_parts.append(
            "\nProvide outreach templates as JSON with these fields:\n"
            "- suggested_contacts: Array of types of people to reach out to "
            "(e.g. 'Engineering Manager for the team', 'Technical Recruiter')\n"
            "- initial_message: A personalized, concise first outreach message "
            "suitable for LinkedIn or email. Keep it under 150 words.\n"
            "- follow_up_template: A polite follow-up message to send if no response "
            "after 1 week. Keep it under 100 words.\n"
            "- post_interview_thank_you: A professional thank-you note template "
            "to send after an interview. Keep it under 150 words."
        )

        prompt = "\n".join(prompt_parts)
        logger.info("Drafting outreach for %s at %s (%s)", role, company, contact_type)

        result = await self.openai.generate(
            prompt=prompt,
            response_schema=OUTREACH_SCHEMA,
        )

        return result
