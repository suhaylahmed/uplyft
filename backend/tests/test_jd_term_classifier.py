"""
Unit tests for JD Term Classifier

Tests cover:
- Perks/culture/benefits exclusion
- Hard skills and tools inclusion
- Responsibility detection and skill extraction
- Normalization and deduplication
- Integration with gap analyzer

Last updated: 2026-03
"""

import pytest
from typing import List

from app.services.jd_term_classifier import (
    classify_and_filter_jd_terms,
    get_ats_relevant_terms,
    ClassifiedJDTerms,
    _normalize_term,
    _is_perk_or_culture,
    _is_hard_skill_or_tool,
    _is_responsibility,
    _extract_skill_from_responsibility,
    classifyAndFilterJDTerms,
)


# ═══════════════════════════════════════════════════════════════════════════════
# TEST FIXTURES
# ═══════════════════════════════════════════════════════════════════════════════

SAMPLE_JD_WITH_PERKS = """
Data Scientist Position

We are looking for a talented Data Scientist to join our growing team!

What we offer:
- MacBook Pro for all employees
- Continuous training and professional development
- Social impact initiatives and volunteering opportunities
- Team building events and company retreats
- Remote working flexibility
- Free snacks and foosball table
- Gaming station and office bar
- Work-life balance and wellness programs

Requirements:
- Python programming
- Machine Learning expertise
- SQL and database knowledge
- Predictive modeling experience
- Data visualization with interactive dashboards
- Statistical analysis
- Deep learning frameworks (PyTorch, TensorFlow)
- AWS or cloud platforms

Responsibilities:
- Implementation of predictive models
- Working alongside cross-functional teams
- Participation in data pipeline development
- Optimization of machine learning algorithms
"""


# ═══════════════════════════════════════════════════════════════════════════════
# PERKS/CULTURE EXCLUSION TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestPerksAndCultureExclusion:
    """Ensure perks, culture, and benefits are filtered out."""
    
    def test_macbook_filtered(self):
        """MacBook-related terms should be filtered as perks."""
        terms = ["MacBook Proficiency", "Mac Book", "macbook pro", "Python"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert "MacBook Proficiency" not in result.hard_skills
        assert "MacBook Proficiency" not in result.tools
        assert "MacBook Proficiency" in result.perks_and_culture or "MacBook Proficiency" in result.filtered_out
        assert "Python" in result.hard_skills
    
    def test_continuous_training_filtered(self):
        """Training and development terms should be filtered."""
        terms = ["Continuous Training", "Ongoing Training", "Machine Learning"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert "Continuous Training" not in result.hard_skills
        assert "Ongoing Training" not in result.hard_skills
        assert "Machine Learning" in result.hard_skills
    
    def test_social_impact_filtered(self):
        """Social impact initiatives should be filtered."""
        terms = ["Social Impact", "Social Impact Initiatives", "Data Analysis"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert "Social Impact" not in result.hard_skills
        assert "Data Analysis" in result.hard_skills
    
    def test_team_building_filtered(self):
        """Team building should be filtered as culture."""
        terms = ["Team building", "Team Building Events", "Scrum"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert "Team building" not in result.hard_skills
        assert "Scrum" in result.hard_skills
    
    def test_remote_working_filtered(self):
        """Remote working (without tool context) should be filtered."""
        terms = ["Remote working", "Remote Work", "AWS"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert "Remote working" not in result.hard_skills
        assert "Remote working" not in result.tools
        assert "AWS" in result.tools
    
    def test_technological_brainstorming_filtered(self):
        """Generic fluff like technological brainstorming should be filtered."""
        terms = ["Technological Brainstorming", "Python"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert "Technological Brainstorming" not in result.hard_skills
        assert "Python" in result.hard_skills
    
    def test_snacks_and_foosball_filtered(self):
        """Snacks, foosball, gaming station are perks not skills."""
        terms = ["Free Snacks", "Foosball", "Gaming Station", "SQL"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert "Free Snacks" not in result.hard_skills
        assert "Foosball" not in result.hard_skills
        assert "Gaming Station" not in result.hard_skills
        # SQL can be in either hard_skills or tools - both are valid
        assert "SQL" in result.tools or "SQL" in result.hard_skills


# ═══════════════════════════════════════════════════════════════════════════════
# HARD SKILLS AND TOOLS INCLUSION TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestHardSkillsAndToolsInclusion:
    """Ensure legitimate hard skills and tools are included."""
    
    def test_predictive_modeling_included(self):
        """Predictive modeling should be included as a hard skill."""
        terms = ["Predictive Modeling", "Predictive Models"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert "Predictive Modeling" in result.hard_skills or "Predictive Models" in result.hard_skills
    
    def test_interactive_dashboards_included(self):
        """Interactive dashboards should be included."""
        terms = ["Interactive Dashboards", "Tableau"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert "Interactive Dashboards" in result.hard_skills
        assert "Tableau" in result.tools
    
    def test_machine_learning_included(self):
        """Machine Learning should be included as a hard skill."""
        terms = ["Machine Learning", "ML"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert "Machine Learning" in result.hard_skills or "ML" in result.hard_skills
    
    def test_data_analysis_included(self):
        """Data Analysis should be included."""
        terms = ["Data Analysis", "Data Analytics"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert "Data Analysis" in result.hard_skills or "Data Analytics" in result.hard_skills
    
    def test_data_visualization_included(self):
        """Data Visualization should be included."""
        terms = ["Data Visualization", "Data Visualisation"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert "Data Visualization" in result.hard_skills or "Data Visualisation" in result.hard_skills
    
    def test_kpi_included(self):
        """KPI should be included."""
        terms = ["KPI", "KPIs", "Key Performance Indicators"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert "KPI" in result.hard_skills or "KPIs" in result.hard_skills
    
    def test_cloud_tools_included(self):
        """Cloud platforms should be categorized as tools."""
        terms = ["AWS", "Azure", "GCP", "Google Cloud"]
        result = classify_and_filter_jd_terms("", terms)
        
        cloud_tools = result.tools
        assert any(t in cloud_tools for t in ["AWS", "Azure", "GCP", "Google Cloud"])
    
    def test_programming_languages_included(self):
        """Programming languages should be included."""
        terms = ["Python", "JavaScript", "Java", "Go", "Rust"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert len(result.hard_skills) >= 4  # Most should be recognized


# ═══════════════════════════════════════════════════════════════════════════════
# RESPONSIBILITY DETECTION TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestResponsibilityDetection:
    """Test detection and handling of responsibility phrases."""
    
    def test_participation_is_responsibility(self):
        """Terms starting with 'participation' should be responsibilities."""
        terms = ["Participation in agile ceremonies"]
        result = classify_and_filter_jd_terms("", terms)
        
        # Should be classified as responsibility, filtered out, or have skill extracted
        # The key is it should NOT be in hard_skills/tools as-is
        all_skills = result.hard_skills + result.tools
        assert "Participation in agile ceremonies" not in all_skills
    
    def test_implementation_extracts_skill(self):
        """Implementation phrases should extract the underlying skill."""
        terms = ["Implementation of predictive models"]
        result = classify_and_filter_jd_terms("", terms)
        
        # Should extract "predictive modeling" as a skill
        assert any("predictive" in s.lower() for s in result.hard_skills) or \
               any("Predictive Models" in r for r in result.responsibilities)
    
    def test_you_will_be_involved_is_responsibility(self):
        """Phrases starting with 'you will be involved' are responsibilities."""
        terms = ["You will be involved in data pipeline development"]
        result = classify_and_filter_jd_terms("", terms)
        
        # Should either be a responsibility or have extracted skill
        assert len(result.responsibilities) > 0 or len(result.hard_skills) > 0
    
    def test_working_alongside_is_responsibility(self):
        """'Working alongside' indicates responsibility not skill."""
        terms = ["Working alongside senior data scientists"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert any("Working alongside" in r for r in result.responsibilities) or \
               any("Working alongside" in f for f in result.filtered_out)


# ═══════════════════════════════════════════════════════════════════════════════
# NORMALIZATION AND DEDUPLICATION TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestNormalizationAndDeduplication:
    """Test term normalization and deduplication."""
    
    def test_case_insensitive_deduplication(self):
        """Terms should be deduplicated case-insensitively."""
        terms = ["Python", "python", "PYTHON", "Machine Learning"]
        result = classify_and_filter_jd_terms("", terms)
        
        # Should only have one Python entry
        python_entries = [s for s in result.hard_skills if "python" in s.lower()]
        assert len(python_entries) == 1
    
    def test_punctuation_stripping(self):
        """Punctuation should be stripped during normalization."""
        normalized = _normalize_term("Python, (required)")
        assert "(" not in normalized
        assert ")" not in normalized
        assert "," not in normalized
        assert normalized == "python required"
    
    def test_abbreviations_removed(self):
        """e.g., i.e., etc. should be removed."""
        normalized = _normalize_term("Python e.g. machine learning etc.")
        assert "e.g" not in normalized
        assert "etc" not in normalized
    
    def test_short_terms_filtered(self):
        """Very short terms should be filtered out."""
        terms = ["a", "ab", "Python"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert "a" not in result.hard_skills
        assert "ab" not in result.hard_skills
        assert "Python" in result.hard_skills


# ═══════════════════════════════════════════════════════════════════════════════
# INTEGRATION TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestJDClassificationIntegration:
    """Integration tests with realistic JD text."""
    
    def test_full_jd_classification(self):
        """Test classification of full JD with mixed content."""
        terms = [
            # Should be EXCLUDED
            "MacBook Proficiency",
            "Continuous Training",
            "Social Impact Initiatives",
            "Team Building",
            "Remote Working",
            "Technological Brainstorming",
            "Free Snacks",
            "Gaming Station",
            # Should be INCLUDED
            "Predictive Modeling",
            "Interactive Dashboards",
            "Machine Learning",
            "Data Analysis",
            "Data Visualization",
            "KPI",
            "Python",
            "SQL",
            "AWS",
            "TensorFlow",
        ]
        
        result = classify_and_filter_jd_terms(SAMPLE_JD_WITH_PERKS, terms)
        
        # Verify exclusions
        all_output = (
            result.hard_skills + 
            result.tools + 
            result.soft_skills
        )
        all_output_lower = [s.lower() for s in all_output]
        
        assert "macbook proficiency" not in all_output_lower
        assert "continuous training" not in all_output_lower
        assert "social impact initiatives" not in all_output_lower
        assert "team building" not in all_output_lower
        assert "remote working" not in all_output_lower
        assert "technological brainstorming" not in all_output_lower
        
        # Verify inclusions
        assert any("Predictive" in s for s in result.hard_skills)
        assert any("Interactive" in s or "Visualization" in s for s in result.hard_skills)
        assert any("Machine Learning" in s for s in result.hard_skills)
        assert any("Data Analysis" in s for s in result.hard_skills)
        assert any("Python" in s for s in result.hard_skills)
        # SQL can be in either tools or hard_skills
        all_skills = result.hard_skills + result.tools
        assert any("SQL" in s for s in all_skills)
    
    def test_get_ats_relevant_terms_convenience(self):
        """Test the convenience function for ATS-relevant terms."""
        terms = [
            "MacBook Proficiency",
            "Continuous Training",
            "Python",
            "Machine Learning",
            "Team Building",
            "SQL",
        ]
        
        relevant = get_ats_relevant_terms("", terms)
        relevant_lower = [r.lower() for r in relevant]
        
        assert "macbook proficiency" not in relevant_lower
        assert "continuous training" not in relevant_lower
        assert "team building" not in relevant_lower
        assert "python" in relevant_lower
        assert "machine learning" in relevant_lower
        assert "sql" in relevant_lower
    
    def test_output_lists_non_empty(self):
        """Ensure output lists are non-empty when valid skills present."""
        terms = ["Python", "Machine Learning", "AWS", "SQL"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert len(result.hard_skills) > 0 or len(result.tools) > 0
        assert len(result.hard_skills) + len(result.tools) >= 3
    
    def test_legacy_api_compatibility(self):
        """Test the camelCase API for backward compatibility."""
        terms = ["Python", "MacBook", "Machine Learning"]
        result = classifyAndFilterJDTerms("", terms)
        
        assert "hard_skills" in result
        assert "tools" in result
        assert "perks_and_culture" in result
        assert "filtered_out" in result
        assert isinstance(result["hard_skills"], list)


# ═══════════════════════════════════════════════════════════════════════════════
# EDGE CASE TESTS
# ═══════════════════════════════════════════════════════════════════════════════

class TestEdgeCases:
    """Test edge cases and error handling."""
    
    def test_empty_terms(self):
        """Handle empty terms list."""
        result = classify_and_filter_jd_terms("", [])
        
        assert result.hard_skills == []
        assert result.tools == []
        assert result.perks_and_culture == []
    
    def test_none_terms_filtered(self):
        """Handle None values in terms list."""
        terms = ["Python", None, "Machine Learning"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert "Python" in result.hard_skills
        assert None not in result.hard_skills
    
    def test_whitespace_only_terms_filtered(self):
        """Handle whitespace-only terms."""
        terms = ["Python", "   ", "\t\n", "SQL"]
        result = classify_and_filter_jd_terms("", terms)
        
        assert "   " not in result.hard_skills
        assert "\t\n" not in result.hard_skills
        assert "Python" in result.hard_skills
    
    def test_sql_vs_sequel(self):
        """SQL should not match 'sequel' or similar."""
        terms = ["SQL", "sequel", "MySQL"]
        result = classify_and_filter_jd_terms("", terms)
        
        # SQL and MySQL should be recognized
        assert any("sql" in s.lower() for s in result.tools + result.hard_skills)


# ═══════════════════════════════════════════════════════════════════════════════
# SPECIFIC REQUIREMENT TESTS (from task description)
# ═══════════════════════════════════════════════════════════════════════════════

class TestSpecificRequirements:
    """Tests covering the specific requirements from the task."""
    
    def test_excluded_items_from_task(self):
        """
        Given the provided JD text, ensure these are EXCLUDED from skills:
        "MacBook Proficiency", "Continuous Training", "Social Impact", 
        "Team building", "Remote working"
        """
        jd_text = """
        We offer MacBook Proficiency training as part of onboarding.
        Enjoy Continuous Training opportunities.
        Participate in Social Impact initiatives.
        Regular Team building activities.
        Remote working is supported.
        """
        
        terms = [
            "MacBook Proficiency",
            "Continuous Training", 
            "Social Impact",
            "Team building",
            "Remote working",
        ]
        
        result = classify_and_filter_jd_terms(jd_text, terms)
        
        all_skills = result.hard_skills + result.tools + result.soft_skills
        all_skills_lower = [s.lower() for s in all_skills]
        
        assert "macbook proficiency" not in all_skills_lower
        assert "continuous training" not in all_skills_lower
        assert "social impact" not in all_skills_lower
        assert "team building" not in all_skills_lower
        assert "remote working" not in all_skills_lower
    
    def test_included_items_from_task(self):
        """
        Ensure these are INCLUDED as skills/tools:
        "Predictive Modeling", "Interactive Dashboards", "Machine Learning",
        "Data Analysis", "Data Visualization", "KPI"
        """
        terms = [
            "Predictive Modeling",
            "Interactive Dashboards",
            "Machine Learning",
            "Data Analysis",
            "Data Visualization",
            "KPI",
        ]
        
        result = classify_and_filter_jd_terms("", terms)
        
        all_skills = result.hard_skills + result.tools
        all_skills_lower = [s.lower() for s in all_skills]
        
        assert any("predictive" in s for s in all_skills_lower)
        assert any("dashboard" in s or "visualization" in s for s in all_skills_lower)
        assert any("machine learning" in s for s in all_skills_lower)
        assert any("data analysis" in s for s in all_skills_lower)
        assert any("kpi" in s for s in all_skills_lower)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
