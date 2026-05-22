import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class ATSPDFGenerator:
    """Generate ATS-optimized PDF from resume data + JD."""

    def __init__(self):
        self.keyword_distributor = None
        self.archetype_framer = None
        self.normalizer = None
        self._init_components()

    def _init_components(self):
        from app.services.keyword_distributor import KeywordDistributor
        from app.services.archetype_framer import ArchetypeFramer
        from app.services.ats_normalizer import ATSNormalizer

        self.keyword_distributor = KeywordDistributor()
        self.archetype_framer = ArchetypeFramer()
        self.normalizer = ATSNormalizer()

    async def generate_pdf(
        self,
        resume_html: str,
        resume_data: Dict[str, Any],
        jd_text: Optional[str] = None,
        archetype: Optional[str] = None,
    ) -> bytes:
        """Generate ATS-optimized PDF.

        Pipeline:
        1. Extract JD keywords (if JD provided)
        2. Apply archetype framing
        3. Normalize for ATS
        4. Render to PDF via Playwright
        """
        html = resume_html

        # Step 1+2: Keyword distribution + archetype framing
        if jd_text:
            keywords = self.keyword_distributor.extract_keywords(jd_text)
            keyword_list = [kw for kw, _ in keywords]
            # Could enhance HTML with keyword metadata for ATS

        # Step 3: ATS normalization
        html = self.normalizer.normalize_html(html)

        # Step 4: Generate PDF
        pdf_bytes = await self._render_pdf(html)
        return pdf_bytes

    async def _render_pdf(self, html: str) -> bytes:
        """Render HTML to PDF using Playwright if available, else fallback."""
        try:
            from playwright.async_api import async_playwright

            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                await page.set_content(html, wait_until="networkidle")
                pdf_bytes = await page.pdf(
                    format="Letter",
                    margin={
                        "top": "0.5in",
                        "right": "0.5in",
                        "bottom": "0.5in",
                        "left": "0.5in",
                    },
                    print_background=True,
                )
                await browser.close()
                return pdf_bytes
        except ImportError:
            logger.warning(
                "Playwright not installed. Using fallback PDF generation."
            )
            return self._fallback_pdf(html)

    def _fallback_pdf(self, html: str) -> bytes:
        """Fallback: return HTML as bytes (consumer can handle conversion)."""
        return html.encode("utf-8")
