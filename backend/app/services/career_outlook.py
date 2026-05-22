"""
Career Outlook Service - Generates market trends and career guidance using AI
"""

import json
import re
from typing import Dict, Any, List
from datetime import datetime

from app.services.openai_client import OpenAIClient


class CareerOutlookService:
    """Service to generate career outlook and market trends analysis"""

    def __init__(self):
        self.openai_client = OpenAIClient()

    async def generate_career_outlook(
        self, resume_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate comprehensive career outlook based on resume data.

        Args:
            resume_data: Parsed resume data with skills, experience, etc.

        Returns:
            Structured career outlook JSON
        """
        try:
            # Build the prompt
            prompt = self._build_prompt(resume_data)

            # Generate using Gemini
            response = await self.openai_client.generate(prompt)

            # Validate and clean the response
            validated_response = self._validate_response(response)

            return validated_response

        except Exception as e:
            print(f"Error generating career outlook: {e}")
            # Return safe fallback
            return self._get_fallback_response(resume_data)

    def _build_prompt(self, resume_data: Dict[str, Any]) -> str:
        """Build the prompt for Gemini to generate career outlook"""

        # Extract key info from resume
        skills = resume_data.get("skills", [])
        experience = resume_data.get("experience", [])
        projects = resume_data.get("projects", [])
        certifications = resume_data.get("certifications", [])
        raw_text = resume_data.get("raw_text", "")

        # Get job titles from experience
        titles = [exp.get("title", "") for exp in experience if exp.get("title")]

        prompt = f"""You are an expert career strategist and labor market analyst. Analyze this resume and provide actionable career guidance.

RESUME DATA:
- Skills: {", ".join(skills) if skills else "Not specified"}
- Job Titles: {", ".join(titles) if titles else "Not specified"}
- Certifications: {", ".join(certifications) if certifications else "None"}
- Projects: {len(projects)} projects
- Raw Text Summary: {raw_text[:2000] if raw_text else "Not available"}

TASK: Generate a comprehensive career outlook analysis in the following JSON structure. Be specific, data-driven, and actionable.

CRITICAL RULES:
1. ALL recommendations MUST be derived from the person's ACTUAL skills, job titles, and experience shown above.
2. The inferred_role, pivot suggestions, and action plans MUST match the person's real profession and industry.
3. Do NOT default to tech/software/AI roles unless the resume clearly shows a tech background.
4. If the person is a nurse, suggest healthcare pivots. If they are a teacher, suggest education pivots. If they are an accountant, suggest finance pivots. Etc.
5. Career pivot suggestions must be adjacent roles reachable from their actual background.

{{
  "inferred_role": {{
    "primary_role": "The most likely current/next role based on skills and experience",
    "secondary_roles": ["2-3 alternative roles they could target"],
    "confidence": 85
  }},
  "market_snapshot": {{
    "india_demand_score": 78,
    "global_demand_score": 82,
    "hiring_outlook": "Strong|Moderate|Weak",
    "summary": "2-3 sentence market overview specific to their role"
  }},
  "trends": {{
    "hot_skills": ["3-5 skills currently in high demand"],
    "hot_tools": ["3-5 tools/frameworks trending now"],
    "declining_skills": ["2-3 skills becoming obsolete"],
    "emerging_skills": ["3-5 skills gaining traction"],
    "trend_notes": "Brief context on industry shifts"
  }},
  "ai_impact": {{
    "ai_takeover_probability": 45,
    "risk_level": "Low|Medium|High",
    "explanation": "Specific analysis of AI impact on their role",
    "time_horizon": "2-5 years"
  }},
  "pivot_guidance": {{
    "pivot_needed": true,
    "reason": "Why pivot is or isn't needed",
    "recommended_pivots": [
      {{
        "target_role": "Specific role name",
        "why_this_role": "Why this is a good fit",
        "bridge_skills_to_learn": ["3-5 specific skills"],
        "first_project_to_build": "Concrete project idea"
      }}
    ]
  }},
  "stay_relevant_plan": {{
    "skills_to_learn_next": ["5-7 specific skills with clear progression"],
    "certifications_to_consider": ["2-3 valuable certifications"],
    "portfolio_projects": [
      {{
        "name": "Project name",
        "description": "What to build",
        "skills_proven": ["Skills demonstrated"],
        "difficulty": "Medium",
        "why_recruiters_like_it": "Value proposition"
      }}
    ],
    "next_30_days": ["3-5 specific actionable tasks"],
    "next_90_days": ["3-5 milestone achievements"]
  }}
}}

SCORING RULES:
- ai_takeover_probability: 0-100 based on automation risk for THIS SPECIFIC role
- If ai_takeover_probability >= 50: pivot_needed = true, provide 2-4 pivot roles from adjacent fields
- If 40-49: pivot_needed = true but lower urgency, focus on defensive skills
- If < 40: pivot_needed = false, focus on strengthening current path

REQUIREMENTS:
1. All recommendations must be SPECIFIC to their skills and experience
2. No generic advice like "learn coding" or "improve communication"
3. Portfolio projects must be realistic and relevant to THEIR profession
4. Keep all text concise and punchy (UI content, not essays)
5. Use current market data (2024-2026)
6. Focus on actionable, measurable outcomes
7. Pivot roles MUST be reachable from their actual background — do NOT suggest unrelated industries

Respond ONLY with valid JSON. No markdown, no explanations outside the JSON."""

        return prompt

    def _validate_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and ensure all required fields are present"""

        # Ensure inferred_role exists
        if "inferred_role" not in response:
            response["inferred_role"] = {
                "primary_role": "Professional",
                "secondary_roles": [],
                "confidence": 50,
            }

        # Ensure market_snapshot exists
        if "market_snapshot" not in response:
            response["market_snapshot"] = {
                "india_demand_score": 65,
                "global_demand_score": 70,
                "hiring_outlook": "Moderate",
                "summary": "Market conditions vary by specialization. Focus on in-demand skills within your field.",
            }

        # Ensure trends exists
        if "trends" not in response:
            response["trends"] = {
                "hot_skills": [
                    "Data literacy",
                    "AI tool proficiency",
                    "Cross-functional collaboration",
                ],
                "hot_tools": ["AI assistants", "Automation platforms", "Analytics dashboards"],
                "declining_skills": ["Manual data entry", "Routine report generation"],
                "emerging_skills": ["AI-augmented workflows", "Digital transformation", "Remote collaboration"],
                "trend_notes": "AI is augmenting roles across all industries. Adaptability and continuous learning are key.",
            }

        # Ensure ai_impact exists
        if "ai_impact" not in response:
            ai_prob = response.get("ai_impact", {}).get("ai_takeover_probability", 35)
            response["ai_impact"] = {
                "ai_takeover_probability": ai_prob,
                "risk_level": "Medium" if ai_prob >= 40 else "Low",
                "explanation": "AI will augment rather than replace most roles. Focus on skills that complement AI capabilities.",
                "time_horizon": "3-7 years",
            }

        # Ensure pivot_guidance exists
        if "pivot_guidance" not in response:
            ai_prob = response.get("ai_impact", {}).get("ai_takeover_probability", 35)
            response["pivot_guidance"] = {
                "pivot_needed": ai_prob >= 40,
                "reason": "Consider exploring adjacent roles that leverage your existing expertise."
                if ai_prob >= 40
                else "Your current path has solid prospects. Focus on deepening specialization.",
                "recommended_pivots": [],
            }

        # Ensure stay_relevant_plan exists
        if "stay_relevant_plan" not in response:
            response["stay_relevant_plan"] = {
                "skills_to_learn_next": [
                    "AI tool proficiency for your field",
                    "Data-driven decision making",
                    "Cross-functional leadership",
                ],
                "certifications_to_consider": [
                    "Industry-specific professional certification",
                ],
                "portfolio_projects": [
                    {
                        "name": "Process Improvement Initiative",
                        "description": "Document and implement a measurable improvement in your current workflow",
                        "skills_proven": [
                            "Problem solving",
                            "Process optimization",
                            "Stakeholder management",
                        ],
                        "difficulty": "Medium",
                        "why_recruiters_like_it": "Shows initiative and measurable impact",
                    }
                ],
                "next_30_days": [
                    "Identify one skill gap in your current role",
                    "Start an industry-relevant online course",
                ],
                "next_90_days": [
                    "Complete a professional development milestone",
                    "Expand your professional network in your field",
                ],
            }

        return response

    def _get_fallback_response(self, resume_data: Dict[str, Any]) -> Dict[str, Any]:
        """Return a safe fallback response when AI generation fails.
        
        Attempts to detect the profession from skills/titles and returns
        industry-appropriate defaults instead of always defaulting to tech.
        """

        skills = resume_data.get("skills", [])
        experience = resume_data.get("experience", [])
        titles = [exp.get("title", "").lower() for exp in experience if exp.get("title")]
        skills_lower = [s.lower() for s in skills]
        all_text = " ".join(skills_lower + titles)

        # Detect profession category from skills and titles
        if any(kw in all_text for kw in ["nurse", "nursing", "patient care", "clinical", "rn", "lpn", "healthcare"]):
            primary_role = "Healthcare Professional"
            ai_prob = 20
            secondary_roles = ["Healthcare Administrator", "Clinical Coordinator", "Health Informatics Specialist"]
            pivot_role = "Health Informatics Specialist"
            pivot_skills = ["EHR systems", "Health data analytics", "Clinical workflow optimization"]
            certs = ["Certified Healthcare Professional", "Health Informatics Certification"]
        elif any(kw in all_text for kw in ["teacher", "teaching", "education", "curriculum", "instructor", "professor"]):
            primary_role = "Education Professional"
            ai_prob = 25
            secondary_roles = ["Instructional Designer", "Education Coordinator", "Academic Advisor"]
            pivot_role = "Instructional Designer"
            pivot_skills = ["E-learning platforms", "Curriculum design tools", "Learning analytics"]
            certs = ["Instructional Design Certificate", "EdTech Certification"]
        elif any(kw in all_text for kw in ["accountant", "accounting", "cpa", "audit", "bookkeep", "tax"]):
            primary_role = "Accounting Professional"
            ai_prob = 40
            secondary_roles = ["Financial Analyst", "Tax Specialist", "Compliance Officer"]
            pivot_role = "Financial Analyst"
            pivot_skills = ["Financial modeling", "Data analytics", "BI tools"]
            certs = ["CPA", "CFA Level 1"]
        elif any(kw in all_text for kw in ["lawyer", "attorney", "legal", "paralegal", "litigation", "law"]):
            primary_role = "Legal Professional"
            ai_prob = 30
            secondary_roles = ["Legal Consultant", "Compliance Officer", "Legal Operations Manager"]
            pivot_role = "Legal Operations Manager"
            pivot_skills = ["Legal tech platforms", "Process automation", "Contract management tools"]
            certs = ["Legal Project Management", "Compliance Certification"]
        elif any(kw in all_text for kw in ["sales", "business development", "account manager", "revenue"]):
            primary_role = "Sales Professional"
            ai_prob = 35
            secondary_roles = ["Account Executive", "Sales Operations Manager", "Customer Success Manager"]
            pivot_role = "Customer Success Manager"
            pivot_skills = ["CRM analytics", "Customer lifecycle management", "Retention strategies"]
            certs = ["Salesforce Administrator", "HubSpot Certification"]
        elif any(kw in all_text for kw in ["python", "tensorflow", "pytorch", "ml", "machine learning"]):
            primary_role = "AI/ML Engineer"
            ai_prob = 25
            secondary_roles = ["Data Scientist", "ML Infrastructure Engineer", "AI Product Manager"]
            pivot_role = "AI Product Manager"
            pivot_skills = ["Product strategy", "Stakeholder management", "AI ethics"]
            certs = ["AWS Machine Learning Specialty", "Google Professional ML Engineer"]
        elif any(kw in all_text for kw in ["javascript", "react", "node", "frontend", "web", "html", "css"]):
            primary_role = "Full Stack Developer"
            ai_prob = 45
            secondary_roles = ["Frontend Engineer", "UX Engineer", "Technical Lead"]
            pivot_role = "UX Engineer"
            pivot_skills = ["User research", "Design systems", "Accessibility"]
            certs = ["AWS Solutions Architect", "Google UX Design"]
        elif any(kw in all_text for kw in ["marketing", "seo", "content", "brand", "digital marketing", "social media"]):
            primary_role = "Marketing Professional"
            ai_prob = 40
            secondary_roles = ["Digital Marketing Manager", "Content Strategist", "Growth Manager"]
            pivot_role = "Growth Manager"
            pivot_skills = ["Product analytics", "A/B testing", "Growth frameworks"]
            certs = ["Google Analytics", "HubSpot Marketing"]
        elif any(kw in all_text for kw in ["hr", "human resources", "recruiting", "talent", "people operations"]):
            primary_role = "HR Professional"
            ai_prob = 35
            secondary_roles = ["People Operations Manager", "Talent Acquisition Lead", "HR Business Partner"]
            pivot_role = "People Operations Manager"
            pivot_skills = ["HR analytics", "HRIS platforms", "Workforce planning"]
            certs = ["SHRM-CP", "PHR"]
        else:
            primary_role = "Professional"
            ai_prob = 35
            secondary_roles = ["Operations Specialist", "Project Coordinator", "Business Analyst"]
            pivot_role = "Business Analyst"
            pivot_skills = ["Data analysis", "Process mapping", "Stakeholder management"]
            certs = ["PMP", "Lean Six Sigma Green Belt"]

        return {
            "inferred_role": {
                "primary_role": primary_role,
                "secondary_roles": secondary_roles,
                "confidence": 60,
            },
            "market_snapshot": {
                "india_demand_score": 70,
                "global_demand_score": 72,
                "hiring_outlook": "Moderate",
                "summary": f"{primary_role} roles are evolving with AI augmentation. Candidates who embrace technology within their domain have a competitive edge.",
            },
            "trends": {
                "hot_skills": [
                    "AI tool proficiency",
                    "Data-driven decision making",
                    "Cross-functional collaboration",
                    "Digital literacy",
                ],
                "hot_tools": ["AI assistants", "Automation platforms", "Analytics dashboards", "Collaboration tools"],
                "declining_skills": ["Manual data entry", "Routine report generation", "Paper-based processes"],
                "emerging_skills": ["AI-augmented workflows", "Digital transformation", "Remote-first collaboration"],
                "trend_notes": "AI is augmenting roles across all industries. Professionals who leverage AI tools in their domain will thrive.",
            },
            "ai_impact": {
                "ai_takeover_probability": ai_prob,
                "risk_level": "Medium" if ai_prob >= 40 else "Low",
                "explanation": f"{primary_role} roles face {'moderate' if ai_prob >= 40 else 'low'} automation risk. AI will handle routine tasks while humans focus on judgment, relationships, and strategy.",
                "time_horizon": "3-7 years",
            },
            "pivot_guidance": {
                "pivot_needed": ai_prob >= 40,
                "reason": f"{'Consider exploring adjacent roles that leverage your expertise with additional tech skills.' if ai_prob >= 40 else 'Your current path has solid prospects. Focus on deepening expertise and embracing AI tools.'}",
                "recommended_pivots": [
                    {
                        "target_role": pivot_role,
                        "why_this_role": "Leverages your existing domain expertise with growing market demand",
                        "bridge_skills_to_learn": pivot_skills,
                        "first_project_to_build": f"Create a case study showing how you applied new skills in your {primary_role.lower()} context",
                    }
                ]
                if ai_prob >= 40
                else [],
            },
            "stay_relevant_plan": {
                "skills_to_learn_next": [
                    "AI tools relevant to your field",
                    "Data analytics fundamentals",
                    "Digital collaboration platforms",
                ],
                "certifications_to_consider": certs,
                "portfolio_projects": [
                    {
                        "name": "Industry Process Improvement",
                        "description": "Document and implement a measurable improvement using modern tools in your current role",
                        "skills_proven": ["Problem solving", "Process optimization", "Technology adoption"],
                        "difficulty": "Medium",
                        "why_recruiters_like_it": "Demonstrates initiative and measurable real-world impact",
                    }
                ],
                "next_30_days": [
                    "Identify the top AI tool used in your field and complete a tutorial",
                    "Connect with 5 professionals in your target growth area",
                ],
                "next_90_days": [
                    "Complete a relevant professional development course",
                    "Start building your portfolio with a domain-specific project",
                ],
            },
        }


# Singleton instance
career_outlook_service = CareerOutlookService()
