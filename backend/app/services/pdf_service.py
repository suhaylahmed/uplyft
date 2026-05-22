import logging
from html import escape as html_escape

logger = logging.getLogger(__name__)

_HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  body {{
    font-family: 'Arial', sans-serif;
    font-size: 11pt;
    line-height: 1.6;
    max-width: 750px;
    margin: 40px auto;
    color: #1a1a1a;
    white-space: pre-wrap;
    word-wrap: break-word;
  }}
</style>
</head>
<body>{content}</body>
</html>"""


def text_to_pdf(text: str) -> bytes:
    """Convert plain resume text → PDF bytes. Uses Playwright, falls back to WeasyPrint."""
    html = _HTML_TEMPLATE.format(content=html_escape(text))

    # Try Playwright first (already a dependency via resume_builder)
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_content(html, wait_until="networkidle")
            pdf_bytes = page.pdf(
                format="Letter",
                margin={"top": "0.75in", "bottom": "0.75in", "left": "0.75in", "right": "0.75in"},
            )
            browser.close()
        return pdf_bytes
    except ImportError:
        pass

    # Fallback: WeasyPrint
    try:
        import io
        from weasyprint import HTML as WeasyprintHTML
        pdf_bytes = WeasyprintHTML(string=html).write_pdf()
        return pdf_bytes
    except ImportError:
        pass

    raise RuntimeError("No PDF renderer available (install playwright or weasyprint)")
