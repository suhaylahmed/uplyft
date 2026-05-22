"""
Business logic services
"""

from app.services.resume_parser import ResumeParser
from app.services.job_scraper import JobScraper
from app.services.openai_client import OpenAIClient
from app.services.prompt_builder import PromptBuilder
from app.services.matcher import MatcherService as Matcher
from app.services.template_converter import TemplateConverter
from app.services.layout_analyzer import LayoutAnalyzer
from app.services.resume_exporter import ResumeExporter

# Enhanced gap analysis modules
from app.services.enhanced_gap_catalog import (
    SKILLS_CATALOG,
    lookup_skill,
    get_all_certifications,
    is_credible_url,
    get_catalog_stats,
)
from app.services.enhanced_gap_analyzer import (
    EnhancedGapAnalyzer,
    analyze_gaps,
    get_gap_analysis_stats,
)
from app.services.jd_term_classifier import (
    classify_and_filter_jd_terms,
    get_ats_relevant_terms,
    ClassifiedJDTerms,
)

__all__ = [
    "ResumeParser",
    "JobScraper",
    "OpenAIClient",
    "PromptBuilder",
    "Matcher",
    "TemplateConverter",
    "LayoutAnalyzer",
    "ResumeExporter",
    # Enhanced gap analysis
    "SKILLS_CATALOG",
    "lookup_skill",
    "get_all_certifications",
    "is_credible_url",
    "get_catalog_stats",
    "EnhancedGapAnalyzer",
    "analyze_gaps",
    "get_gap_analysis_stats",
    # JD term classifier
    "classify_and_filter_jd_terms",
    "get_ats_relevant_terms",
    "ClassifiedJDTerms",
]
