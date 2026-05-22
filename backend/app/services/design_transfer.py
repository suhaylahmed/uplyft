"""
Design Transfer orchestrator — manages the full pipeline and in-memory job storage.

Security improvements:
- Job IDs use secrets.token_urlsafe(32) instead of uuid4
- Jobs store user_id for ownership validation
- Jobs have a TTL of 1 hour; stale jobs are cleaned up on creation
- Ownership is verified before any job data is returned
"""
import secrets
import asyncio
import logging
import time
import traceback
from typing import Dict, Any, Optional

from app.services.resume_extractor import ResumeExtractor
from app.services.design_analyzer import DesignAnalyzer
from app.services.template_generator import TemplateGenerator
from app.services.template_renderer import TemplateRenderer
from app.services.design_pdf_exporter import DesignPDFExporter

logger = logging.getLogger(__name__)

# ── In-memory job store ────────────────────────────────────────────────────────
# Structure per job:
# {
#   "status": str,
#   "step": str,
#   "progress": int,
#   "error": Optional[str],
#   "created_at": float,   ← time.time() for TTL checks
#   "user_id": str,        ← owner; required for authorization
#   "resume_json": ...,
#   "original_resume_json": ...,
#   "template_spec": ...,
#   "template_html": ...,
#   "template_css": ...,
#   "preview_html": ...,
# }
_jobs: Dict[str, Dict[str, Any]] = {}

JOB_TTL_SECONDS = 3600  # 1 hour


def _cleanup_stale_jobs() -> None:
    """Remove jobs older than JOB_TTL_SECONDS from the in-memory store."""
    now = time.time()
    stale = [jid for jid, job in _jobs.items() if now - job.get("created_at", 0) > JOB_TTL_SECONDS]
    for jid in stale:
        del _jobs[jid]
    if stale:
        logger.info("Cleaned up %d stale design-transfer job(s)", len(stale))


class DesignTransferService:
    """
    Orchestrates the design transfer pipeline:
    1. Extract resume content → resume.json
    2. Analyze target design → template_spec.json
    3. Generate template → template.html + template.css
    4. Render → preview HTML
    """

    def __init__(self):
        self.extractor = ResumeExtractor()
        self.analyzer = DesignAnalyzer()
        self.generator = TemplateGenerator()
        self.renderer = TemplateRenderer()
        self.pdf_exporter = DesignPDFExporter()

    async def start_job(
        self,
        source_bytes: bytes,
        source_filename: str,
        design_bytes: bytes,
        design_filename: str,
        user_id: str,
    ) -> str:
        """
        Start a new design transfer job.
        Runs the pipeline in the background and returns a job_id immediately.
        """
        # Clean up stale jobs before creating a new one
        _cleanup_stale_jobs()

        # Use cryptographically secure random ID
        job_id = secrets.token_urlsafe(32)

        _jobs[job_id] = {
            "status": "processing",
            "step": "queued",
            "progress": 0,
            "error": None,
            "created_at": time.time(),
            "user_id": user_id,
            "resume_json": None,
            "original_resume_json": None,
            "template_spec": None,
            "template_html": None,
            "template_css": None,
            "preview_html": None,
        }

        # Run pipeline in background
        asyncio.create_task(
            self._run_pipeline(job_id, source_bytes, source_filename, design_bytes, design_filename)
        )

        return job_id

    async def _run_pipeline(
        self,
        job_id: str,
        source_bytes: bytes,
        source_filename: str,
        design_bytes: bytes,
        design_filename: str
    ):
        """Run the full design transfer pipeline."""
        job = _jobs.get(job_id)
        if not job:
            return

        try:
            # Step 1: Extract resume content
            job["step"] = "extracting"
            job["progress"] = 10
            logger.info("[Job %s] Step 1: Extracting resume content...", job_id[:8])

            resume_json = await self.extractor.extract(source_bytes, source_filename)
            job["resume_json"] = resume_json
            job["original_resume_json"] = self._deep_copy(resume_json)
            job["progress"] = 30

            # Step 2: Analyze target design
            job["step"] = "analyzing"
            job["progress"] = 35
            logger.info("[Job %s] Step 2: Analyzing target design...", job_id[:8])

            template_spec = await self.analyzer.analyze(design_bytes, design_filename)
            job["template_spec"] = template_spec
            job["progress"] = 55

            # Step 3: Generate HTML template
            job["step"] = "generating"
            job["progress"] = 60
            logger.info("[Job %s] Step 3: Generating HTML template...", job_id[:8])

            template_html, template_css = await self.generator.generate(template_spec)
            job["template_html"] = template_html
            job["template_css"] = template_css
            job["progress"] = 80

            # Step 4: Render preview
            job["step"] = "rendering"
            job["progress"] = 85
            logger.info("[Job %s] Step 4: Rendering preview...", job_id[:8])

            preview_html = self.renderer.auto_fit(template_html, template_css, resume_json)
            job["preview_html"] = preview_html
            job["progress"] = 100

            # Done
            job["status"] = "completed"
            job["step"] = "done"
            logger.info("[Job %s] Pipeline completed successfully!", job_id[:8])

        except Exception as e:
            job["status"] = "failed"
            # Store a safe error message — do not expose internal details
            job["error"] = "Processing failed. Please try again."
            logger.error("[Job %s] Pipeline FAILED: %s", job_id[:8], type(e).__name__)
            logger.debug("[Job %s] Pipeline error details: %s", job_id[:8], str(e))

    def verify_ownership(self, job_id: str, user_id: str) -> bool:
        """Return True if the job exists and belongs to the given user."""
        job = _jobs.get(job_id)
        if not job:
            return False
        # Also check TTL
        if time.time() - job.get("created_at", 0) > JOB_TTL_SECONDS:
            del _jobs[job_id]
            return False
        return job.get("user_id") == user_id

    def get_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get current job status."""
        job = _jobs.get(job_id)
        if not job:
            return None
        return {
            "job_id": job_id,
            "status": job["status"],
            "step": job["step"],
            "progress": job["progress"],
            "error": job.get("error"),
        }

    def get_resume_json(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get the current resume JSON for a job."""
        job = _jobs.get(job_id)
        if not job:
            return None
        return job.get("resume_json")

    def update_resume_json(self, job_id: str, new_data: Dict[str, Any]) -> bool:
        """Update the resume JSON and re-render preview."""
        job = _jobs.get(job_id)
        if not job:
            return False

        job["resume_json"] = new_data

        # Re-render preview with updated data
        if job.get("template_html"):
            try:
                preview_html = self.renderer.auto_fit(
                    job["template_html"],
                    job.get("template_css", ""),
                    new_data
                )
                job["preview_html"] = preview_html
            except Exception as e:
                logger.error("[Job %s] Re-render failed: %s", job_id[:8], type(e).__name__)
                # Keep old preview

        return True

    def get_preview_html(self, job_id: str) -> Optional[str]:
        """Get the current rendered preview HTML."""
        job = _jobs.get(job_id)
        if not job:
            return None
        return job.get("preview_html")

    def get_original_resume_json(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get the original (unedited) resume JSON for reset."""
        job = _jobs.get(job_id)
        if not job:
            return None
        return job.get("original_resume_json")

    def reset_resume_json(self, job_id: str) -> bool:
        """Reset resume JSON back to original and re-render."""
        job = _jobs.get(job_id)
        if not job or not job.get("original_resume_json"):
            return False

        original = self._deep_copy(job["original_resume_json"])
        return self.update_resume_json(job_id, original)

    async def export_pdf(self, job_id: str, format_type: str = "design") -> Optional[bytes]:
        """Export PDF — either design or ATS format."""
        job = _jobs.get(job_id)
        if not job:
            return None

        if format_type == "ats":
            resume_json = job.get("resume_json", {})
            return await self.pdf_exporter.export_ats_pdf(resume_json)
        else:
            # Design PDF from preview HTML
            preview_html = job.get("preview_html")
            if not preview_html:
                return None
            return await self.pdf_exporter.html_to_pdf(preview_html)

    def _deep_copy(self, obj):
        """Simple deep copy for JSON-serializable dicts."""
        import json
        return json.loads(json.dumps(obj))
