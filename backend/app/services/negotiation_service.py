"""Salary negotiation strategy service."""

import json
import logging
from typing import Any, Dict, List, Optional

from app.services.openai_client import OpenAIClient

logger = logging.getLogger(__name__)

NEGOTIATION_SCHEMA = {
    "type": "object",
    "properties": {
        "counter_offer_framework": {
            "type": "string",
            "description": "Structured approach for presenting a counter-offer",
        },
        "talking_points": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Key talking points for the negotiation conversation",
        },
        "geographic_discount_pushback": {
            "type": "string",
            "description": "Argument against location-based pay adjustments, if applicable",
        },
        "downlevel_negotiation": {
            "type": "string",
            "description": "Strategy for negotiating up if evaluation shows overqualification",
        },
        "risk_assessment": {
            "type": "string",
            "description": "Assessment of negotiation risks and how to mitigate them",
        },
    },
    "required": ["counter_offer_framework", "talking_points", "risk_assessment"],
}


class NegotiationService:
    def __init__(self):
        self.openai = OpenAIClient()

    async def prepare_negotiation(
        self,
        company: str,
        role: str,
        current_offer: Optional[str] = None,
        target_comp: Optional[str] = None,
        evaluation_data: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """Generate negotiation strategy using LLM.

        Returns dict with:
        - counter_offer_framework: str (structured approach)
        - talking_points: List[str]
        - geographic_discount_pushback: Optional[str]
        - downlevel_negotiation: Optional[str]
        - risk_assessment: str
        """
        prompt_parts = [
            "You are an expert salary negotiation coach.",
            f"Company: {company}",
            f"Role: {role}",
        ]

        if current_offer:
            prompt_parts.append(f"Current offer: {current_offer}")
        if target_comp:
            prompt_parts.append(f"Target compensation: {target_comp}")

        if evaluation_data:
            block_c = evaluation_data.get("block_c")
            block_d = evaluation_data.get("block_d")
            if block_c:
                prompt_parts.append(
                    f"Compensation analysis (Block C): {json.dumps(block_c)}"
                )
            if block_d:
                prompt_parts.append(
                    f"Career trajectory analysis (Block D): {json.dumps(block_d)}"
                )

        prompt_parts.append(
            "\nProvide a comprehensive negotiation strategy as JSON with these fields:\n"
            "- counter_offer_framework: A structured step-by-step approach for presenting a counter-offer\n"
            "- talking_points: Array of key talking points to use during the negotiation\n"
            "- geographic_discount_pushback: If the role is remote or location-adjusted, "
            "provide arguments against geographic pay discounts (null if not applicable)\n"
            "- downlevel_negotiation: If the candidate appears overqualified based on evaluation data, "
            "provide a strategy for negotiating a higher level (null if not applicable)\n"
            "- risk_assessment: Honest assessment of negotiation risks and mitigation strategies"
        )

        prompt = "\n".join(prompt_parts)
        logger.info("Generating negotiation strategy for %s at %s", role, company)

        result = await self.openai.generate(
            prompt=prompt,
            response_schema=NEGOTIATION_SCHEMA,
        )

        return result
