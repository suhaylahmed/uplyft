import pytest
from unittest.mock import patch, MagicMock, AsyncMock

from app.services.keyword_distributor import KeywordDistributor
from app.services.archetype_framer import ArchetypeFramer
from app.services.ats_normalizer import ATSNormalizer
from app.services.ats_pdf_generator import ATSPDFGenerator


# ---------------------------------------------------------------------------
# KeywordDistributor tests
# ---------------------------------------------------------------------------

class TestKeywordDistributor:
    def setup_method(self):
        self.distributor = KeywordDistributor()

    def test_extract_keywords_returns_sorted_by_frequency(self):
        jd = (
            "Python Python Python developer with experience in "
            "machine learning and Python engineering. "
            "Strong machine learning skills required."
        )
        keywords = self.distributor.extract_keywords(jd, top_n=5)
        assert len(keywords) > 0
        # Results are (keyword, count) tuples sorted descending
        counts = [c for _, c in keywords]
        assert counts == sorted(counts, reverse=True)
        # "python" should be the top keyword
        assert keywords[0][0] == "python"

    def test_extract_keywords_filters_stop_words(self):
        jd = "the a an is are for to in on with and or but"
        keywords = self.distributor.extract_keywords(jd)
        keyword_words = [kw for kw, _ in keywords]
        for stop in ["the", "a", "an", "is", "are"]:
            assert stop not in keyword_words

    def test_extract_keywords_includes_bigrams(self):
        jd = (
            "machine learning machine learning machine learning "
            "deep learning deep learning"
        )
        keywords = self.distributor.extract_keywords(jd, top_n=10)
        keyword_words = [kw for kw, _ in keywords]
        assert "machine learning" in keyword_words

    def test_find_missing_keywords(self):
        jd_keywords = ["python", "kubernetes", "react", "terraform"]
        resume_text = "Experienced Python developer with React expertise"
        missing = self.distributor.find_missing_keywords(jd_keywords, resume_text)
        assert "kubernetes" in missing
        assert "terraform" in missing
        assert "python" not in missing
        assert "react" not in missing

    def test_plan_distribution(self):
        keywords = [f"kw{i}" for i in range(20)]
        plan = self.distributor.plan_distribution(keywords)
        assert "summary" in plan
        assert "skills" in plan
        assert "experience" in plan
        assert plan["summary"] == keywords[:5]
        assert plan["skills"] == keywords[5:15]
        assert plan["experience"] == keywords[:10]


# ---------------------------------------------------------------------------
# ArchetypeFramer tests
# ---------------------------------------------------------------------------

class TestArchetypeFramer:
    def setup_method(self):
        self.framer = ArchetypeFramer()

    def test_frame_summary_appends_keywords(self):
        config = {"summary_tone": "technical_depth", "resume_emphasis": "backend"}
        summary = "Senior engineer"
        keywords = ["python", "aws", "docker", "kubernetes", "terraform"]
        result = self.framer.frame_summary(summary, config, keywords)
        assert result.startswith("Senior engineer")
        assert "Key expertise:" in result
        assert "python" in result
        assert "terraform" in result

    def test_frame_summary_handles_empty_keywords(self):
        config = {"summary_tone": "business_impact"}
        result = self.framer.frame_summary("Leader", config, [])
        assert "Leader" in result
        assert "Key expertise: ." in result

    def test_prioritize_bullets_reorders_by_relevance(self):
        config = {"resume_emphasis": "cloud, infrastructure"}
        bullets = [
            "Built REST API endpoints",
            "Managed cloud infrastructure on AWS",
            "Wrote unit tests for services",
            "Led infrastructure migration to Kubernetes",
        ]
        result = self.framer.prioritize_bullets(bullets, config)
        # Bullets with "cloud" or "infrastructure" should come first
        assert "cloud" in result[0].lower() or "infrastructure" in result[0].lower()

    def test_prioritize_bullets_preserves_all_items(self):
        config = {"resume_emphasis": "python"}
        bullets = ["Used Python daily", "Managed servers", "Wrote docs"]
        result = self.framer.prioritize_bullets(bullets, config)
        assert len(result) == 3
        assert set(result) == set(bullets)


# ---------------------------------------------------------------------------
# ATSNormalizer tests
# ---------------------------------------------------------------------------

class TestATSNormalizer:
    def setup_method(self):
        self.normalizer = ATSNormalizer()

    def test_normalize_replaces_special_chars(self):
        text = "Senior \u2013 Engineer \u2014 Lead"
        result = self.normalizer.normalize(text)
        assert "\u2013" not in result
        assert "\u2014" not in result
        assert "Senior - Engineer - Lead" == result

    def test_normalize_strips_zero_width_chars(self):
        text = "Hello\u200bWorld\u200c!\ufeff"
        result = self.normalizer.normalize(text)
        assert "\u200b" not in result
        assert "\u200c" not in result
        assert "\ufeff" not in result
        assert "HelloWorld!" == result

    def test_normalize_curly_quotes(self):
        text = "\u201cHello\u201d and \u2018world\u2019"
        result = self.normalizer.normalize(text)
        assert '"Hello"' in result
        assert "'world'" in result

    def test_normalize_collapses_whitespace(self):
        text = "too   many    spaces"
        result = self.normalizer.normalize(text)
        assert result == "too many spaces"

    def test_normalize_collapses_newlines(self):
        text = "para1\n\n\n\n\npara2"
        result = self.normalizer.normalize(text)
        assert result == "para1\n\npara2"

    def test_normalize_html_preserves_tags(self):
        html = "<p>Hello\u2013World</p><span>Test\u2019s</span>"
        result = self.normalizer.normalize_html(html)
        assert "<p>" in result
        assert "</p>" in result
        assert "<span>" in result
        assert "\u2013" not in result
        assert "\u2019" not in result

    def test_normalize_html_handles_nested_tags(self):
        html = "<div><p>Smart \u201cquotes\u201d</p></div>"
        result = self.normalizer.normalize_html(html)
        assert "<div>" in result
        assert '<p>' in result
        assert '"quotes"' in result


# ---------------------------------------------------------------------------
# ATSPDFGenerator tests
# ---------------------------------------------------------------------------

class TestATSPDFGenerator:
    def test_init_creates_components(self):
        gen = ATSPDFGenerator()
        assert gen.keyword_distributor is not None
        assert gen.archetype_framer is not None
        assert gen.normalizer is not None

    def test_fallback_pdf_returns_bytes(self):
        gen = ATSPDFGenerator()
        html = "<html><body>Test Resume</body></html>"
        result = gen._fallback_pdf(html)
        assert isinstance(result, bytes)
        assert result == html.encode("utf-8")

    def test_fallback_pdf_handles_unicode(self):
        gen = ATSPDFGenerator()
        html = "<html><body>Résumé — Pro</body></html>"
        result = gen._fallback_pdf(html)
        assert isinstance(result, bytes)
        assert "Résumé".encode("utf-8") in result

    @pytest.mark.asyncio
    async def test_generate_pdf_uses_fallback_without_playwright(self):
        gen = ATSPDFGenerator()
        html = "<html><body><p>Test</p></body></html>"
        result = await gen.generate_pdf(
            resume_html=html,
            resume_data={"name": "Test User"},
        )
        assert isinstance(result, bytes)
        assert len(result) > 0

    @pytest.mark.asyncio
    async def test_generate_pdf_with_jd_text(self):
        gen = ATSPDFGenerator()
        html = "<html><body><p>Resume</p></body></html>"
        jd = "Looking for Python developer with AWS experience"
        result = await gen.generate_pdf(
            resume_html=html,
            resume_data={"name": "Test"},
            jd_text=jd,
        )
        assert isinstance(result, bytes)

    @pytest.mark.asyncio
    async def test_generate_pdf_normalizes_html(self):
        gen = ATSPDFGenerator()
        html = "<html><body><p>Smart\u2013dash</p></body></html>"
        # Mock _render_pdf to return the HTML it receives so we can inspect it
        async def capture_html(h):
            return h.encode("utf-8")
        gen._render_pdf = capture_html
        result = await gen.generate_pdf(
            resume_html=html,
            resume_data={},
        )
        assert isinstance(result, bytes)
        decoded = result.decode("utf-8")
        assert "\u2013" not in decoded
        assert "Smart-dash" in decoded
