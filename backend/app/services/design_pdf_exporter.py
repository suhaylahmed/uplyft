"""
Design PDF exporter — converts rendered HTML to PDF using Playwright headless Chromium.
Also generates ATS-safe PDFs from resume JSON.
"""
import asyncio
from typing import Optional


class DesignPDFExporter:
    """Exports rendered resume HTML to PDF using Playwright."""

    async def html_to_pdf(self, html_content: str) -> bytes:
        """
        Convert rendered HTML to PDF using Playwright headless Chromium.

        Args:
            html_content: Complete rendered HTML string

        Returns:
            PDF bytes
        """
        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()

            # Set the HTML content
            await page.set_content(html_content, wait_until="networkidle")

            # Wait for fonts to load
            await page.wait_for_timeout(1000)

            # Generate PDF at US Letter size
            pdf_bytes = await page.pdf(
                width="8.5in",
                height="11in",
                print_background=True,
                margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
            )

            await browser.close()

        return pdf_bytes

    def generate_ats_html(self, resume_json: dict) -> str:
        """
        Generate a clean, ATS-friendly HTML resume from resume JSON.
        Uses simple, semantic HTML without complex styling.

        Args:
            resume_json: Structured resume data

        Returns:
            ATS-safe HTML string
        """
        contact = resume_json.get("contact", {})
        summary = resume_json.get("summary", "")
        experience = resume_json.get("experience", [])
        education = resume_json.get("education", [])
        projects = resume_json.get("projects", [])
        skills = resume_json.get("skills", [])

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>{contact.get('name', 'Resume')}</title>
    <style>
        @page {{
            size: 8.5in 11in;
            margin: 0.5in;
        }}
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: 'Times New Roman', Georgia, serif;
            font-size: 11pt;
            line-height: 1.4;
            color: #000000;
            width: 7.5in;
            margin: 0 auto;
            padding: 0.5in;
        }}
        h1 {{
            font-size: 18pt;
            text-align: center;
            margin-bottom: 4px;
        }}
        .contact-info {{
            text-align: center;
            font-size: 10pt;
            margin-bottom: 12px;
            color: #333;
        }}
        .contact-info span {{
            margin: 0 6px;
        }}
        h2 {{
            font-size: 12pt;
            text-transform: uppercase;
            border-bottom: 1px solid #000;
            padding-bottom: 2px;
            margin-top: 10px;
            margin-bottom: 6px;
            letter-spacing: 0.5px;
        }}
        .entry-header {{
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            margin-bottom: 2px;
        }}
        .entry-header .left {{
            font-weight: bold;
        }}
        .entry-header .right {{
            font-size: 10pt;
            color: #444;
        }}
        .entry-subtitle {{
            font-style: italic;
            margin-bottom: 3px;
            display: flex;
            justify-content: space-between;
        }}
        ul {{
            margin-left: 18px;
            margin-bottom: 6px;
        }}
        li {{
            margin-bottom: 2px;
        }}
        .skills-section {{
            margin-bottom: 4px;
        }}
        .skills-section strong {{
            margin-right: 6px;
        }}
        .summary {{
            margin-bottom: 8px;
        }}
    </style>
</head>
<body>
"""
        # Name
        name = contact.get("name", "")
        if name:
            html += f"    <h1>{name}</h1>\n"

        # Contact info line
        contact_parts = []
        for field in ["email", "phone", "location", "website", "linkedin"]:
            val = contact.get(field, "")
            if val:
                contact_parts.append(val)
        if contact_parts:
            html += f'    <div class="contact-info"><span>{" | ".join(contact_parts)}</span></div>\n'

        # Summary
        if summary:
            html += f'    <h2>Summary</h2>\n    <p class="summary">{summary}</p>\n'

        # Experience
        if experience:
            html += "    <h2>Experience</h2>\n"
            for exp in experience:
                html += '    <div class="entry">\n'
                html += f'        <div class="entry-header"><span class="left">{exp.get("company", "")}</span><span class="right">{exp.get("dates", "")}</span></div>\n'
                role = exp.get("role", "")
                loc = exp.get("location", "")
                if role:
                    html += f'        <div class="entry-subtitle"><span>{role}</span><span>{loc}</span></div>\n'
                bullets = exp.get("bullets", [])
                if bullets:
                    html += "        <ul>\n"
                    for b in bullets:
                        html += f"            <li>{b}</li>\n"
                    html += "        </ul>\n"
                html += "    </div>\n"

        # Education
        if education:
            html += "    <h2>Education</h2>\n"
            for edu in education:
                html += '    <div class="entry">\n'
                html += f'        <div class="entry-header"><span class="left">{edu.get("institution", "")}</span><span class="right">{edu.get("dates", "")}</span></div>\n'
                degree = edu.get("degree", "")
                gpa = edu.get("gpa", "")
                subtitle = degree
                if gpa:
                    subtitle += f" — GPA: {gpa}"
                if subtitle:
                    html += f'        <div class="entry-subtitle"><span>{subtitle}</span></div>\n'
                details = edu.get("details", [])
                if details:
                    html += "        <ul>\n"
                    for d in details:
                        html += f"            <li>{d}</li>\n"
                    html += "        </ul>\n"
                html += "    </div>\n"

        # Projects
        if projects:
            html += "    <h2>Projects</h2>\n"
            for proj in projects:
                html += '    <div class="entry">\n'
                proj_title = proj.get("name", "")
                tech = proj.get("technologies", "")
                if tech:
                    proj_title += f" | {tech}"
                html += f'        <div class="entry-header"><span class="left">{proj_title}</span></div>\n'
                desc = proj.get("description", "")
                if desc:
                    html += f'        <p>{desc}</p>\n'
                bullets = proj.get("bullets", [])
                if bullets:
                    html += "        <ul>\n"
                    for b in bullets:
                        html += f"            <li>{b}</li>\n"
                    html += "        </ul>\n"
                html += "    </div>\n"

        # Skills
        if skills:
            html += "    <h2>Skills</h2>\n"
            for cat in skills:
                cat_name = cat.get("category", "")
                items = cat.get("items", [])
                if items:
                    html += f'    <div class="skills-section"><strong>{cat_name}:</strong>{", ".join(items)}</div>\n'

        html += "</body>\n</html>"
        return html

    async def export_ats_pdf(self, resume_json: dict) -> bytes:
        """Generate ATS-safe PDF from resume JSON."""
        ats_html = self.generate_ats_html(resume_json)
        return await self.html_to_pdf(ats_html)
