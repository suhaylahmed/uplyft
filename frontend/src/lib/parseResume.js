/**
 * Combined resume parsing utilities
 * Exports parsing functions and content analysis
 */

import { parseResumePDF as pdfParser } from './parseResumePdf';
import { parseResumeDOCX as docxParser } from './parseResumeDocx';
import { deriveBulletsFromResume } from './deriveBulletsFromText';

/**
 * Parse PDF resume file
 * @param {File} file - PDF file
 * @returns {Promise<string>} - Extracted text
 */
export const parseResumePDF = pdfParser;

/**
 * Parse DOCX resume file
 * @param {File} file - DOCX file
 * @returns {Promise<string>} - Extracted text
 */
export const parseResumeDOCX = docxParser;

/**
 * Analyze resume content and extract key points for display
 * @param {string} text - Resume text content
 * @returns {string[]} - Array of bullet points
 */
export const analyzeResumeContent = (text) => {
    return deriveBulletsFromResume(text);
};

export default {
    parseResumePDF,
    parseResumeDOCX,
    analyzeResumeContent,
};
