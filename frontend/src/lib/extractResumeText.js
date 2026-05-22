/**
 * Unified resume text extraction — runs entirely in the browser (no API calls).
 *
 * Detects file type (PDF / DOCX) and returns:
 *   { raw_text, source: "pdf"|"docx", meta: { page_count?, extraction_method } }
 */

import { parseResumePDFWithMeta } from './parseResumePdf';
import { parseResumeDOCX } from './parseResumeDocx';

/**
 * Detect file type from a File object.
 * @param {File} file
 * @returns {"pdf"|"docx"|null}
 */
function detectFileType(file) {
    const name = (file.name || '').toLowerCase();
    const type = (file.type || '').toLowerCase();

    if (name.endsWith('.pdf') || type === 'application/pdf') {
        return 'pdf';
    }
    if (
        name.endsWith('.docx') ||
        type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    ) {
        return 'docx';
    }
    return null;
}

/**
 * Extract raw text from a resume file (PDF or DOCX) entirely in the browser.
 *
 * @param {File} file - The uploaded resume file
 * @returns {Promise<{ raw_text: string, source: "pdf"|"docx", meta: { page_count?: number, extraction_method: string } }>}
 * @throws {Error} If file type is unsupported or extraction fails
 */
export async function extractResumeText(file) {
    const source = detectFileType(file);

    if (!source) {
        throw new Error(
            'Unsupported file type. Please upload a PDF or DOCX file.'
        );
    }

    if (source === 'pdf') {
        const { raw_text, page_count } = await parseResumePDFWithMeta(file);
        return {
            raw_text,
            source: 'pdf',
            meta: {
                page_count,
                extraction_method: 'pdfjs-dist',
            },
        };
    }

    // DOCX
    const raw_text = await parseResumeDOCX(file);
    return {
        raw_text,
        source: 'docx',
        meta: {
            extraction_method: 'mammoth',
        },
    };
}

export default extractResumeText;
