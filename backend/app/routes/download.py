"""
Document download endpoints for resume and cover letter PDFs

Security improvements:
- Error responses do not leak internal details
"""

import logging
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from typing import Dict, Any
from io import BytesIO
from pydantic import BaseModel

from app.services.pdf_generator import PDFGenerator

logger = logging.getLogger(__name__)

router = APIRouter()


class ResumePDFRequest(BaseModel):
    """Request body for resume PDF generation"""
    resume_text: str


class CoverLetterPDFRequest(BaseModel):
    """Request body for cover letter PDF generation"""
    cover_letter_text: str


@router.post("/resume-pdf")
async def generate_resume_pdf(request: ResumePDFRequest):
    """
    Generate a PDF for the tailored resume
    
    Request body:
    {
        "resume_text": "The resume content as text"
    }
    """
    try:
        if not request.resume_text:
            raise ValueError("Missing 'resume_text' field")
        
        pdf_gen = PDFGenerator()
        pdf_bytes = pdf_gen.generate_resume_pdf(request.resume_text)
        
        return StreamingResponse(
            BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=tailored_resume.pdf"}
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Resume PDF generation failed: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="PDF generation failed")


@router.post("/cover-letter-pdf")
async def generate_cover_letter_pdf(request: CoverLetterPDFRequest):
    """
    Generate a PDF for the cover letter
    
    Request body:
    {
        "cover_letter_text": "The cover letter content as text"
    }
    """
    try:
        if not request.cover_letter_text:
            raise ValueError("Missing 'cover_letter_text' field")
        
        pdf_gen = PDFGenerator()
        pdf_bytes = pdf_gen.generate_cover_letter_pdf(request.cover_letter_text)
        
        return StreamingResponse(
            BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=cover_letter.pdf"}
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Cover letter PDF generation failed: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="PDF generation failed")