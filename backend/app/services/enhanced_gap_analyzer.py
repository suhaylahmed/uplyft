"""
Enhanced Gap Analyzer Service

Provides evidence-based gap detection with structured extraction, validation,
and enrichment. Combines catalog-based recommendations with LLM fallbacks.

Key features:
- Structured extraction of JD and resume requirements
- Diff-based gap detection
- Count validation and enforcement
- Catalog + LLM hybrid recommendations
- Priority-based ranking and ordering
- Credibility validation for all outputs

Last updated: 2026-03
"""

from __future__ import annotations
from typing import Dict, List, Optional, Any, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum
import re
from collections import defaultdict

from app.services.enhanced_gap_catalog import (
    SKILLS_CATALOG,
    SKILL_ALIASES,
    lookup_skill,
    get_skills_by_domain,
    get_certifications_by_domain,
    get_projects_for_skills,
    get_resources_for_skills,
    is_credible_url,
    CatalogSkillEntry,
    CatalogCertification,
    CatalogProject,
    CatalogResource,
    SkillTier,
    ResourceType,
    CostType,
)
from app.services.jd_term_classifier import (
    classify_and_filter_jd_terms,
    get_ats_relevant_terms,
)


# ─── Configuration ───────────────────────────────────────────────────────────

class GapConfig:
    """Configuration for gap analysis output requirements"""
    MIN_SKILLS = 12
    MAX_SKILLS = 30
    MIN_CERTIFICATIONS = 8
    MAX_CERTIFICATIONS = 15
    MIN_PROJECTS = 6
    MAX_PROJECTS = 12
    MIN_RESOURCES = 10
    MAX_RESOURCES = 20
    MIN_ATS_KEYWORDS = 10
    MAX_ATS_KEYWORDS = 25
    
    # Priority weights for ranking
    PRIORITY_WEIGHTS = {
        "Critical": 100,
        "High": 75,
        "Medium": 50,
        "Low": 25,
    }
    
    TIER_WEIGHTS = {
        "core": 100,
        "role_specific": 60,
        "bonus": 30,
    }


# ─── Data Classes ────────────────────────────────────────────────────────────

@dataclass
class ExtractedSkill:
    """A skill extracted from text with metadata"""
    name: str
    source: str  # "resume" or "job_description"
    confidence: float = 1.0
    context: str = ""  # Surrounding text
    category: str = ""  # language, framework, tool, domain, etc.
    is_required: bool = False  # From JD analysis


@dataclass
class GapSkill:
    """Missing skill with full context"""
    skill: str
    tier: str = "core"
    priority: str = "High"
    why: str = ""
    category: str = ""
    evidence_from_jd: str = ""
    catalog_match: Optional[CatalogSkillEntry] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "skill": self.skill,
            "tier": self.tier,
            "priority": self.priority,
            "why": self.why,
            "category": self.category,
            "evidence_from_jd": self.evidence_from_jd,
        }


@dataclass
class GapCertification:
    """Recommended certification"""
    name: str
    provider: str = ""
    url: str = ""
    time_to_complete: str = ""
    cost: str = "paid"
    why: str = ""
    level: str = ""
    catalog_match: Optional[CatalogCertification] = None
    relevance_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "provider": self.provider,
            "url": self.url if is_credible_url(self.url) else "",
            "time_to_complete": self.time_to_complete,
            "cost": self.cost,
            "why": self.why,
            "level": self.level,
        }


@dataclass
class GapProject:
    """Suggested portfolio project"""
    name: str
    description: str = ""
    skills_demonstrated: List[str] = field(default_factory=list)
    tools: List[str] = field(default_factory=list)
    datasets: List[str] = field(default_factory=list)
    time_estimate: str = ""
    difficulty: str = ""
    why: str = ""
    outcome_metrics: List[str] = field(default_factory=list)
    catalog_match: Optional[CatalogProject] = None
    relevance_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "skills_demonstrated": self.skills_demonstrated,
            "tools": self.tools,
            "datasets": self.datasets,
            "time_estimate": self.time_estimate,
            "difficulty": self.difficulty,
            "why": self.why,
            "outcome_metrics": self.outcome_metrics,
        }


@dataclass
class GapResource:
    """Curated learning resource"""
    name: str
    url: str = ""
    resource_type: str = "course"
    provider: str = ""
    cost: str = "free"
    why: str = ""
    duration: str = ""
    catalog_match: Optional[CatalogResource] = None
    relevance_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "url": self.url if is_credible_url(self.url) else "",
            "resource_type": self.resource_type,
            "provider": self.provider,
            "cost": self.cost,
            "why": self.why,
            "duration": self.duration,
        }


@dataclass
class StructuredRequirements:
    """Structured requirements from job description"""
    required_skills: List[ExtractedSkill] = field(default_factory=list)
    preferred_skills: List[ExtractedSkill] = field(default_factory=list)
    tools: List[str] = field(default_factory=list)
    domains: List[str] = field(default_factory=list)
    seniority: str = ""
    years_experience: Optional[int] = None
    responsibilities: List[str] = field(default_factory=list)
    certifications_mentioned: List[str] = field(default_factory=list)
    education_requirements: List[str] = field(default_factory=list)


@dataclass
class StructuredResume:
    """Structured content from resume"""
    skills: List[ExtractedSkill] = field(default_factory=list)
    tools_used: List[str] = field(default_factory=list)
    domains: List[str] = field(default_factory=list)
    experience_years: Optional[int] = None
    seniority: str = ""
    certifications: List[str] = field(default_factory=list)
    projects: List[str] = field(default_factory=list)


# ─── Skill Taxonomy for Extraction ───────────────────────────────────────────

SKILL_PATTERNS = {
    "language": [
        r"\b(python|java|javascript|typescript|go|golang|rust|java|c\+\+|c#|ruby|php|swift|kotlin|scala|r|matlab|sql|bash|powershell)\b",
    ],
    "framework": [
        r"\b(react|angular|vue|svelte|next\.?js|nuxt|django|flask|fastapi|spring|express|laravel|rails|\.net|tensorflow|pytorch|keras|scikit[- ]?learn|pandas|numpy)\b",
    ],
    "database": [
        r"\b(postgresql|postgres|mysql|mongodb|mongo|redis|elasticsearch|cassandra|dynamodb|sqlite|cockroachdb|neo4j|couchbase)\b",
    ],
    "cloud": [
        r"\b(aws|amazon web services|gcp|google cloud|azure|microsoft azure|heroku|digitalocean|linode|vercel|netlify)\b",
    ],
    "tool": [
        r"\b(docker|kubernetes|k8s|terraform|ansible|jenkins|gitlab ci|github actions|airflow|kafka|spark|hadoop|elk|prometheus|grafana|nginx)\b",
    ],
    "ml_ai": [
        r"\b(machine learning|ml|deep learning|dl|nlp|natural language processing|computer vision|cv|llm|llms|generative ai|genai|rag|retrieval augmented generation|transformers|hugging face|langchain|llamaindex)\b",
    ],
    "concept": [
        r"\b(rest api|graphql|grpc|microservices|serverless|ci/cd|cicd|devops|git|agile|scrum|oop|functional programming|system design)\b",
    ],
}


def normalize_skill_name(name: str) -> str:
    """Normalize skill name for matching."""
    name = name.lower().strip()
    # Remove common suffixes
    name = re.sub(r"\s*(programming|language|framework|library)$", "", name)
    # Check aliases
    if name in SKILL_ALIASES:
        name = SKILL_ALIASES[name]
    return name


# ─── Enhanced Gap Analyzer Class ─────────────────────────────────────────────

class EnhancedGapAnalyzer:
    """
    Enhanced gap analyzer with structured extraction and catalog enrichment.
    """
    
    def __init__(self):
        self.config = GapConfig()
    
    def analyze(
        self,
        resume_text: str,
        job_description: str,
        llm_gaps: Optional[Dict[str, List[Dict]]] = None,
    ) -> Dict[str, Any]:
        """
        Perform complete gap analysis.
        
        Args:
            resume_text: Raw resume text
            job_description: Raw job description text
            llm_gaps: Optional pre-computed gaps from LLM
            
        Returns:
            Complete gap analysis with skills, certs, projects, resources
        """
        # Step 1: Structured extraction
        jd_requirements = self._extract_jd_requirements(job_description)
        resume_content = self._extract_resume_content(resume_text)
        
        # Step 2: Compute diff
        gaps = self._compute_gaps(jd_requirements, resume_content)
        
        # Step 3: Enrich with catalog (or merge with LLM gaps)
        if llm_gaps:
            gaps = self._merge_with_llm_gaps(gaps, llm_gaps)
        
        # Step 4: Enrich with catalog data
        gaps = self._enrich_with_catalog(gaps)
        
        # Step 5: Validate and enforce counts
        gaps = self._enforce_count_requirements(gaps)
        
        # Step 6: Rank and order
        gaps = self._rank_and_order(gaps)
        
        # Step 7: Validate credibility
        gaps = self._validate_credibility(gaps)
        
        # Convert to output format
        return {
            "skills": [s.to_dict() for s in gaps.get("skills", [])],
            "certifications": [c.to_dict() for c in gaps.get("certifications", [])],
            "projects": [p.to_dict() for p in gaps.get("projects", [])],
            "resources": [r.to_dict() for r in gaps.get("resources", [])],
            "extraction_metadata": {
                "jd_skills_found": len(jd_requirements.required_skills),
                "resume_skills_found": len(resume_content.skills),
                "catalog_skills_used": sum(
                    1 for s in gaps.get("skills", []) 
                    if s.catalog_match is not None
                ),
            },
        }
    
    def _extract_jd_requirements(self, job_description: str) -> StructuredRequirements:
        """Extract structured requirements from job description."""
        req = StructuredRequirements()
        text_lower = job_description.lower()
        
        # Extract skills by category
        skill_positions = []  # (position, skill_name, category, is_required)
        
        for category, patterns in SKILL_PATTERNS.items():
            for pattern in patterns:
                for match in re.finditer(pattern, text_lower):
                    skill_name = match.group(1)
                    skill_name = normalize_skill_name(skill_name)
                    
                    # Check if required (in requirements, must have, etc.)
                    context_start = max(0, match.start() - 100)
                    context_end = min(len(text_lower), match.end() + 100)
                    context = text_lower[context_start:context_end]
                    
                    is_required = any(
                        kw in context for kw in [
                            "required", "must have", "must-have", "essential",
                            "necessary", "mandatory", "required skills",
                        ]
                    )
                    
                    skill_positions.append((
                        match.start(), skill_name, category, is_required
                    ))
        
        # Sort by position and deduplicate
        skill_positions.sort()
        seen = set()
        
        # Collect extracted skill names for filtering
        extracted_skill_names = []
        for pos, name, category, is_required in skill_positions:
            if name not in seen:
                seen.add(name)
                extracted_skill_names.append(name)
        
        # Filter out perks/culture/non-ATS terms using the classifier
        ats_relevant_skills = get_ats_relevant_terms(job_description, extracted_skill_names)
        ats_relevant_set = set(s.lower() for s in ats_relevant_skills)
        
        # Rebuild skill lists with only ATS-relevant skills
        filtered_positions = [
            (pos, name, cat, req_flag)
            for pos, name, cat, req_flag in skill_positions
            if name.lower() in ats_relevant_set
        ]
        
        # Create ExtractedSkill objects for filtered skills only
        for pos, name, category, is_required in filtered_positions:
            skill = ExtractedSkill(
                name=name,
                source="job_description",
                confidence=0.9 if is_required else 0.7,
                category=category,
                is_required=is_required,
            )
            if is_required:
                req.required_skills.append(skill)
            else:
                req.preferred_skills.append(skill)
        
        # Extract years of experience
        exp_patterns = [
            r"(\d+)\+?\s*years?\s*(of\s*)?experience",
            r"minimum\s*(of\s*)?(\d+)\s*years?",
            r"at\s*least\s*(\d+)\s*years?",
        ]
        for pattern in exp_patterns:
            match = re.search(pattern, text_lower)
            if match:
                req.years_experience = int(match.group(1))
                break
        
        # Extract seniority
        seniority_patterns = {
            "entry": ["entry level", "junior", "associate", "0-2 years", "1-2 years"],
            "mid": ["mid-level", "mid level", "intermediate", "2-5 years", "3-5 years"],
            "senior": ["senior", r"sr\.", "lead", r"5\+ years", "5-8 years", "6-10 years"],
            "staff": ["staff", "principal", "architect", r"8\+ years", r"10\+ years"],
        }
        for level, patterns in seniority_patterns.items():
            if any(p in text_lower for p in patterns):
                req.seniority = level
                break
        
        # Extract responsibilities (bullet points)
        bullets = re.findall(r"[•\-\*]\s*([^\n]+)", job_description)
        req.responsibilities = [b.strip() for b in bullets[:15]]
        
        return req
    
    def _extract_resume_content(self, resume_text: str) -> StructuredResume:
        """Extract structured content from resume."""
        content = StructuredResume()
        text_lower = resume_text.lower()
        
        # Extract skills
        skill_positions = []
        for category, patterns in SKILL_PATTERNS.items():
            for pattern in patterns:
                for match in re.finditer(pattern, text_lower):
                    skill_name = match.group(1)
                    skill_name = normalize_skill_name(skill_name)
                    skill_positions.append((match.start(), skill_name, category))
        
        # Sort and deduplicate
        skill_positions.sort()
        seen = set()
        for pos, name, category in skill_positions:
            if name not in seen:
                seen.add(name)
                content.skills.append(ExtractedSkill(
                    name=name,
                    source="resume",
                    category=category,
                ))
        
        # Extract years of experience
        # Look for date ranges
        year_pattern = r"(20\d{2})\s*-\s*(present|current|20\d{2})"
        years = re.findall(year_pattern, text_lower)
        if years:
            start_years = [int(y[0]) for y in years]
            earliest = min(start_years)
            current_year = 2026
            content.experience_years = current_year - earliest
        
        # Extract certifications
        cert_patterns = [
            r"\b(aws certified|google cloud certified|azure certified|microsoft certified)\b[^\n]*",
            r"\b(certified|certificate)\s+(?:in\s+)?([^\n,]+)",
        ]
        for pattern in cert_patterns:
            for match in re.finditer(pattern, text_lower):
                cert_name = match.group(0).strip()
                content.certifications.append(cert_name)
        
        return content
    
    def _compute_gaps(
        self,
        jd: StructuredRequirements,
        resume: StructuredResume,
    ) -> Dict[str, List[Any]]:
        """Compute gaps between JD requirements and resume."""
        gaps = {
            "skills": [],
            "certifications": [],
            "projects": [],
            "resources": [],
        }
        
        # Get resume skill names
        resume_skills = {s.name.lower() for s in resume.skills}
        
        # Find missing required skills
        for jd_skill in jd.required_skills:
            if jd_skill.name.lower() not in resume_skills:
                gap = GapSkill(
                    skill=jd_skill.name,
                    priority="Critical" if jd_skill.is_required else "High",
                    category=jd_skill.category,
                    evidence_from_jd=f"Required {jd_skill.category} skill",
                )
                gaps["skills"].append(gap)
        
        # Find missing preferred skills
        for jd_skill in jd.preferred_skills:
            if jd_skill.name.lower() not in resume_skills:
                # Check if already added as required
                if not any(g.skill.lower() == jd_skill.name.lower() for g in gaps["skills"]):
                    gap = GapSkill(
                        skill=jd_skill.name,
                        priority="Medium",
                        category=jd_skill.category,
                        evidence_from_jd=f"Preferred {jd_skill.category} skill",
                    )
                    gaps["skills"].append(gap)
        
        # Determine domains from JD
        domains = set()
        for skill in jd.required_skills + jd.preferred_skills:
            entry = lookup_skill(skill.name)
            if entry and entry.domain:
                domains.add(entry.domain)
        
        # If few gaps found, add domain-relevant skills from catalog
        if len(gaps["skills"]) < self.config.MIN_SKILLS:
            for domain in domains:
                domain_skills = get_skills_by_domain(domain)
                for skill_entry in domain_skills:
                    if skill_entry.skill.lower() not in resume_skills:
                        if len(gaps["skills"]) >= self.config.MIN_SKILLS:
                            break
                        if not any(g.skill.lower() == skill_entry.skill.lower() for g in gaps["skills"]):
                            gap = GapSkill(
                                skill=skill_entry.skill,
                                tier=skill_entry.tier.value,
                                priority="Medium",
                                category=skill_entry.subcategory,
                                why=f"Valuable {skill_entry.domain} skill for this role",
                                catalog_match=skill_entry,
                            )
                            gaps["skills"].append(gap)
        
        return gaps
    
    def _merge_with_llm_gaps(
        self,
        gaps: Dict[str, List[Any]],
        llm_gaps: Dict[str, List[Dict]],
    ) -> Dict[str, List[Any]]:
        """Merge catalog-computed gaps with LLM-generated gaps."""
        # Merge skills
        existing_skills = {g.skill.lower() for g in gaps["skills"]}
        for skill_data in llm_gaps.get("skills", []):
            skill_name = skill_data.get("skill", skill_data.get("name", ""))
            if skill_name.lower() not in existing_skills:
                gap = GapSkill(
                    skill=skill_name,
                    tier=skill_data.get("tier", "core"),
                    priority=skill_data.get("priority", "Medium"),
                    why=skill_data.get("why", ""),
                    category=skill_data.get("category", ""),
                )
                gaps["skills"].append(gap)
                existing_skills.add(skill_name.lower())
        
        # Merge certifications
        for cert_data in llm_gaps.get("certifications", []):
            cert = GapCertification(
                name=cert_data.get("name", ""),
                provider=cert_data.get("provider", ""),
                url=cert_data.get("url", ""),
                time_to_complete=cert_data.get("time_to_complete", ""),
                cost=cert_data.get("cost", "paid"),
                why=cert_data.get("why", ""),
                level=cert_data.get("level", ""),
            )
            gaps["certifications"].append(cert)
        
        # Merge projects
        for proj_data in llm_gaps.get("projects", []):
            proj = GapProject(
                name=proj_data.get("name", ""),
                description=proj_data.get("description", ""),
                skills_demonstrated=proj_data.get("skills_demonstrated", []),
                tools=proj_data.get("tools", []),
                time_estimate=proj_data.get("time_estimate", ""),
                difficulty=proj_data.get("difficulty", ""),
                why=proj_data.get("why", ""),
                outcome_metrics=proj_data.get("outcome_metrics", []),
            )
            gaps["projects"].append(proj)
        
        # Merge resources
        for res_data in llm_gaps.get("resources", []):
            res = GapResource(
                name=res_data.get("name", res_data.get("title", "")),
                url=res_data.get("url", ""),
                resource_type=res_data.get("resource_type", res_data.get("type", "course")),
                provider=res_data.get("provider", ""),
                cost=res_data.get("cost", "free"),
                why=res_data.get("why", ""),
                duration=res_data.get("duration", ""),
            )
            gaps["resources"].append(res)
        
        return gaps
    
    def _enrich_with_catalog(self, gaps: Dict[str, List[Any]]) -> Dict[str, List[Any]]:
        """Enrich gaps with catalog data."""
        # Enrich skills
        for gap in gaps["skills"]:
            if isinstance(gap, GapSkill) and not gap.catalog_match:
                catalog_entry = lookup_skill(gap.skill)
                if catalog_entry:
                    gap.catalog_match = catalog_entry
                    gap.tier = catalog_entry.tier.value
                    if not gap.why:
                        gap.why = f"Key {catalog_entry.domain} skill with high market demand"
        
        # Add certifications from catalog for missing skills
        skill_names = [g.skill for g in gaps["skills"] if isinstance(g, GapSkill)]
        existing_certs = {c.name.lower() for c in gaps["certifications"]}
        
        for skill_name in skill_names:
            entry = lookup_skill(skill_name)
            if entry:
                for cert in entry.certifications:
                    if cert.name.lower() not in existing_certs:
                        gap_cert = GapCertification(
                            name=cert.name,
                            provider=cert.provider,
                            url=cert.url,
                            time_to_complete=cert.time_to_complete,
                            cost=cert.cost.value if isinstance(cert.cost, CostType) else cert.cost,
                            why=f"Validates {skill_name} expertise - {cert.why}",
                            level=cert.level,
                            catalog_match=cert,
                        )
                        gaps["certifications"].append(gap_cert)
                        existing_certs.add(cert.name.lower())
        
        # Add projects from catalog
        existing_projects = {p.name.lower() for p in gaps["projects"]}
        catalog_projects = get_projects_for_skills(skill_names)
        for proj in catalog_projects:
            if proj.name.lower() not in existing_projects:
                gap_proj = GapProject(
                    name=proj.name,
                    description=proj.description,
                    skills_demonstrated=proj.skills_demonstrated,
                    tools=proj.tools,
                    datasets=proj.datasets,
                    time_estimate=proj.time_estimate,
                    difficulty=proj.difficulty,
                    why=proj.why,
                    outcome_metrics=proj.outcome_metrics,
                    catalog_match=proj,
                )
                gaps["projects"].append(gap_proj)
                existing_projects.add(proj.name.lower())
        
        # Add resources from catalog
        existing_resources = {r.url for r in gaps["resources"] if r.url}
        catalog_resources = get_resources_for_skills(skill_names)
        for res in catalog_resources:
            if res.url and res.url not in existing_resources:
                gap_res = GapResource(
                    name=res.name,
                    url=res.url,
                    resource_type=res.resource_type.value if isinstance(res.resource_type, ResourceType) else res.resource_type,
                    provider=res.provider,
                    cost=res.cost.value if isinstance(res.cost, CostType) else res.cost,
                    why=res.why,
                    duration=res.duration,
                    catalog_match=res,
                )
                gaps["resources"].append(gap_res)
                existing_resources.add(res.url)
        
        return gaps
    
    def _enforce_count_requirements(self, gaps: Dict[str, List[Any]]) -> Dict[str, List[Any]]:
        """Ensure minimum and maximum counts are met."""
        # Enforce skill counts
        skills = gaps["skills"]
        if len(skills) < self.config.MIN_SKILLS:
            # Add generic skills from catalog
            generic_skills = [
                "Git", "Docker", "SQL", "CI/CD", "System Design",
                "Testing", "Agile", "REST APIs", "Linux", "Bash",
            ]
            existing = {s.skill.lower() for s in skills if isinstance(s, GapSkill)}
            for skill_name in generic_skills:
                if skill_name.lower() not in existing:
                    entry = lookup_skill(skill_name)
                    if entry:
                        skills.append(GapSkill(
                            skill=skill_name,
                            tier=entry.tier.value,
                            priority="Medium",
                            why=f"Fundamental skill for modern software development",
                            catalog_match=entry,
                        ))
                        if len(skills) >= self.config.MIN_SKILLS:
                            break
        
        gaps["skills"] = skills[:self.config.MAX_SKILLS]
        
        # Enforce certification counts
        certs = gaps["certifications"]
        if len(certs) < self.config.MIN_CERTIFICATIONS:
            # Add popular certifications
            popular_certs = get_all_certifications_by_popularity()
            existing = {c.name.lower() for c in certs}
            for cert in popular_certs:
                if cert.name.lower() not in existing:
                    certs.append(GapCertification(
                        name=cert.name,
                        provider=cert.provider,
                        url=cert.url,
                        time_to_complete=cert.time_to_complete,
                        cost=cert.cost.value if isinstance(cert.cost, CostType) else cert.cost,
                        why=f"Industry-recognized certification: {cert.why}",
                        level=cert.level,
                        catalog_match=cert,
                    ))
                    if len(certs) >= self.config.MIN_CERTIFICATIONS:
                        break
        
        gaps["certifications"] = certs[:self.config.MAX_CERTIFICATIONS]
        
        # Enforce project counts
        projects = gaps["projects"]
        if len(projects) < self.config.MIN_PROJECTS:
            # Add generic projects
            generic_projects = [
                ("Personal Portfolio Website", "Build a modern portfolio with blog and project showcase",
                 ["HTML", "CSS", "JavaScript"], ["React", "Tailwind", "Vercel"]),
                ("REST API Service", "Build a production-ready REST API with documentation",
                 ["API Design", "Backend"], ["Node.js", "Express", "PostgreSQL"]),
                ("Data Pipeline", "ETL pipeline processing and transforming data",
                 ["Data Engineering", "Python"], ["Pandas", "Airflow", "PostgreSQL"]),
            ]
            existing = {p.name.lower() for p in projects}
            for name, desc, skills_demo, tools in generic_projects:
                if name.lower() not in existing:
                    projects.append(GapProject(
                        name=name,
                        description=desc,
                        skills_demonstrated=skills_demo,
                        tools=tools,
                        time_estimate="3-4 weeks",
                        difficulty="intermediate",
                        why="Demonstrates practical application of technical skills",
                    ))
                    if len(projects) >= self.config.MIN_PROJECTS:
                        break
        
        gaps["projects"] = projects[:self.config.MAX_PROJECTS]
        
        # Enforce resource counts
        resources = gaps["resources"]
        if len(resources) < self.config.MIN_RESOURCES:
            # Add popular resources
            popular_resources = [
                ("LeetCode", "https://leetcode.com/", "hands_on_lab", "LeetCode", "Practice coding interviews"),
                ("HackerRank", "https://www.hackerrank.com/", "hands_on_lab", "HackerRank", "Coding challenges and skill tests"),
                ("freeCodeCamp", "https://www.freecodecamp.org/", "course", "freeCodeCamp", "Free comprehensive curriculum"),
            ]
            existing = {r.url for r in resources if r.url}
            for name, url, rtype, provider, why in popular_resources:
                if url not in existing:
                    resources.append(GapResource(
                        name=name,
                        url=url,
                        resource_type=rtype,
                        provider=provider,
                        cost="free",
                        why=why,
                    ))
                    if len(resources) >= self.config.MIN_RESOURCES:
                        break
        
        gaps["resources"] = resources[:self.config.MAX_RESOURCES]
        
        return gaps
    
    def _rank_and_order(self, gaps: Dict[str, List[Any]]) -> Dict[str, List[Any]]:
        """Rank gaps by priority and relevance."""
        # Rank skills
        def skill_score(gap):
            if not isinstance(gap, GapSkill):
                return 0
            priority_score = self.config.PRIORITY_WEIGHTS.get(gap.priority, 50)
            tier_score = self.config.TIER_WEIGHTS.get(gap.tier, 50)
            return priority_score + tier_score
        
        gaps["skills"].sort(key=skill_score, reverse=True)
        
        # Rank certifications (by relevance to top skills)
        top_skills = {g.skill.lower() for g in gaps["skills"][:10]}
        
        def cert_score(gap):
            if not isinstance(gap, GapCertification):
                return 0
            score = 0
            if gap.catalog_match:
                score += 50
            if gap.level in ["professional", "expert"]:
                score += 30
            return score
        
        gaps["certifications"].sort(key=cert_score, reverse=True)
        
        # Rank projects by relevance to skills
        def project_score(gap):
            if not isinstance(gap, GapProject):
                return 0
            score = 0
            if gap.catalog_match:
                score += 50
            # Check overlap with top skills
            if gap.skills_demonstrated:
                overlap = sum(1 for s in gap.skills_demonstrated if s.lower() in top_skills)
                score += overlap * 10
            return score
        
        gaps["projects"].sort(key=project_score, reverse=True)
        
        # Sort resources by type priority then skill relevance
        type_priority = {
            "official_docs": 100,
            "course": 80,
            "hands_on_lab": 70,
            "tutorial": 60,
            "book": 50,
            "video": 40,
        }
        
        def resource_score(gap):
            if not isinstance(gap, GapResource):
                return 0
            return type_priority.get(gap.resource_type, 50)
        
        gaps["resources"].sort(key=resource_score, reverse=True)
        
        return gaps
    
    def _validate_credibility(self, gaps: Dict[str, List[Any]]) -> Dict[str, List[Any]]:
        """Validate and clean URLs and content."""
        # Validate certification URLs
        for cert in gaps["certifications"]:
            if isinstance(cert, GapCertification):
                if cert.url and not is_credible_url(cert.url):
                    cert.url = ""
                # Ensure certifications are current (2024+)
                if cert.catalog_match and cert.catalog_match.updated_year < 2024:
                    cert.why = f"[Verify current availability] {cert.why}"
        
        # Validate resource URLs
        for res in gaps["resources"]:
            if isinstance(res, GapResource):
                if res.url and not is_credible_url(res.url):
                    res.url = ""
        
        return gaps


# Helper function for popular certifications
def get_all_certifications_by_popularity() -> List[CatalogCertification]:
    """Get all certifications sorted by industry value."""
    certs = []
    seen = set()
    
    # Priority certifications
    priority_providers = ["AWS", "Google Cloud", "Microsoft", "CNCF", "Python Institute"]
    
    for skill_key, entry in SKILLS_CATALOG.items():
        for cert in entry.certifications:
            key = (cert.name.lower(), cert.provider.lower())
            if key not in seen:
                seen.add(key)
                certs.append(cert)
    
    # Sort by provider priority
    def cert_priority(c):
        for i, provider in enumerate(priority_providers):
            if provider.lower() in c.provider.lower():
                return i
        return 999
    
    certs.sort(key=cert_priority)
    return certs


# ─── Utility Functions ───────────────────────────────────────────────────────

def analyze_gaps(
    resume_text: str,
    job_description: str,
    llm_gaps: Optional[Dict[str, List[Dict]]] = None,
) -> Dict[str, Any]:
    """
    Main entry point for gap analysis.
    
    Args:
        resume_text: Raw resume text
        job_description: Raw job description
        llm_gaps: Optional LLM-generated gaps to merge
        
    Returns:
        Complete gap analysis dictionary
    """
    analyzer = EnhancedGapAnalyzer()
    return analyzer.analyze(resume_text, job_description, llm_gaps)


def get_gap_analysis_stats() -> Dict[str, Any]:
    """Get statistics about the gap analyzer."""
    from app.services.enhanced_gap_catalog import get_catalog_stats
    
    return {
        "catalog": get_catalog_stats(),
        "config": {
            "min_skills": GapConfig.MIN_SKILLS,
            "max_skills": GapConfig.MAX_SKILLS,
            "min_certifications": GapConfig.MIN_CERTIFICATIONS,
            "max_certifications": GapConfig.MAX_CERTIFICATIONS,
            "min_projects": GapConfig.MIN_PROJECTS,
            "max_projects": GapConfig.MAX_PROJECTS,
            "min_resources": GapConfig.MIN_RESOURCES,
            "max_resources": GapConfig.MAX_RESOURCES,
        },
    }


__all__ = [
    "EnhancedGapAnalyzer",
    "GapSkill",
    "GapCertification",
    "GapProject",
    "GapResource",
    "StructuredRequirements",
    "StructuredResume",
    "GapConfig",
    "analyze_gaps",
    "get_gap_analysis_stats",
]