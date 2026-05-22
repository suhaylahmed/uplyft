import mammoth from 'mammoth';

/**
 * Parse text content from a DOCX file
 * @param {File} file - DOCX file to parse
 * @returns {Promise<string>} - Extracted text content
 */
export const parseResumeDOCX = async (file) => {
    try {
        const arrayBuffer = await file.arrayBuffer();
        const result = await mammoth.extractRawText({ arrayBuffer });

        return result.value.trim();
    } catch (error) {
        console.error('DOCX parsing error:', error);
        throw new Error('Failed to parse DOCX. Please try a different file.');
    }
};

export default parseResumeDOCX;
