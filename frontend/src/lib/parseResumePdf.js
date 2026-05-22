import * as pdfjsLib from "pdfjs-dist";
import pdfjsWorker from "pdfjs-dist/build/pdf.worker.min.mjs?url";

pdfjsLib.GlobalWorkerOptions.workerSrc = pdfjsWorker;

/**
 * Detect whether items are laid out in multiple columns by finding a
 * significant horizontal gap in the middle of the page.
 * Returns the X center of the gap if found, or null for single-column.
 */
function detectColumns(items) {
    if (items.length < 5) return null;

    const xPositions = items.map(i => i.x).sort((a, b) => a - b);
    const minX = xPositions[0];
    const maxX = Math.max(...items.map(i => i.x + (i.width || 50)));
    const pageWidth = maxX - minX;

    if (pageWidth < 100) return null;

    // Histogram: divide page into bins and count items per bin
    const binCount = 50;
    const binWidth = pageWidth / binCount;
    const bins = new Array(binCount).fill(0);

    for (const item of items) {
        const bin = Math.min(Math.floor((item.x - minX) / binWidth), binCount - 1);
        bins[bin]++;
    }

    // Find longest run of empty/near-empty bins in the middle 60% of the page
    const startBin = Math.floor(binCount * 0.2);
    const endBin = Math.floor(binCount * 0.8);
    let bestGap = 0;
    let bestGapCenter = 0;
    let runStart = -1;
    let runLen = 0;

    for (let b = startBin; b < endBin; b++) {
        if (bins[b] <= 1) {
            if (runStart < 0) runStart = b;
            runLen++;
        } else {
            if (runLen > bestGap) {
                bestGap = runLen;
                bestGapCenter = (runStart + runLen / 2) * binWidth + minX;
            }
            runStart = -1;
            runLen = 0;
        }
    }
    if (runLen > bestGap) {
        bestGap = runLen;
        bestGapCenter = (runStart + runLen / 2) * binWidth + minX;
    }

    // Require gap to be at least 5% of page width
    const gapWidth = bestGap * binWidth;
    if (gapWidth < pageWidth * 0.05) return null;

    return bestGapCenter;
}

/**
 * Given a list of normalized items ({x, width, y, text}), group by Y,
 * sort within each Y by X, and join into lines (top-to-bottom).
 */
function itemsToText(items) {
    const lineMap = new Map();
    for (const item of items) {
        const y = item.y;
        if (!lineMap.has(y)) lineMap.set(y, []);
        lineMap.get(y).push(item);
    }
    const sortedYs = [...lineMap.keys()].sort((a, b) => b - a);
    let text = '';
    for (const y of sortedYs) {
        const sorted = lineMap.get(y).sort((a, b) => a.x - b.x);
        text += sorted.map(i => i.text).join(' ') + '\n';
    }
    return text;
}

/**
 * Extract text from a single page's textContent, handling multi-column
 * layouts by detecting a horizontal gap and processing columns separately.
 */
function extractPageText(textContent) {
    const items = [];
    for (const item of textContent.items) {
        if (!item.str) continue;
        items.push({
            x: item.transform[4],
            y: Math.round(item.transform[5]),
            width: item.width || 0,
            text: item.str,
        });
    }

    const colBoundary = detectColumns(items);

    if (colBoundary === null) {
        // Single-column: original behaviour
        return itemsToText(items);
    }

    // Multi-column: partition items and process each column separately
    const leftItems = items.filter(i => i.x < colBoundary);
    const rightItems = items.filter(i => i.x >= colBoundary);

    let text = '';
    if (leftItems.length) text += itemsToText(leftItems);
    if (leftItems.length && rightItems.length) text += '\n';
    if (rightItems.length) text += itemsToText(rightItems);
    return text;
}

/**
 * Parse text content from a PDF file.
 * Returns raw text with line breaks preserved as best as possible.
 *
 * @param {File} file - PDF file to parse
 * @returns {Promise<string>} - Extracted text content
 */
export const parseResumePDF = async (file) => {
    try {
        const arrayBuffer = await file.arrayBuffer();
        const pdf = await pdfjsLib.getDocument({ data: arrayBuffer }).promise;

        const pagePromises = [];
        for (let pageNum = 1; pageNum <= pdf.numPages; pageNum++) {
            pagePromises.push(pdf.getPage(pageNum).then(page => page.getTextContent()));
        }
        const pageContents = await Promise.all(pagePromises);

        let fullText = '';
        for (let i = 0; i < pageContents.length; i++) {
            fullText += extractPageText(pageContents[i]);
            if (i < pageContents.length - 1) fullText += '\n';
        }

        return fullText.trim();
    } catch (error) {
        console.error('PDF parsing error:', error);
        throw new Error('Failed to parse PDF. Please try a different file.');
    }
};

/**
 * Parse text from PDF with metadata (page count, extraction method).
 *
 * @param {File} file - PDF file to parse
 * @returns {Promise<{ raw_text: string, page_count: number }>}
 */
export const parseResumePDFWithMeta = async (file) => {
    try {
        const arrayBuffer = await file.arrayBuffer();
        const pdf = await pdfjsLib.getDocument({ data: arrayBuffer }).promise;
        const pageCount = pdf.numPages;

        const pagePromises = [];
        for (let pageNum = 1; pageNum <= pageCount; pageNum++) {
            pagePromises.push(pdf.getPage(pageNum).then(page => page.getTextContent()));
        }
        const pageContents = await Promise.all(pagePromises);

        let fullText = '';
        for (let i = 0; i < pageContents.length; i++) {
            fullText += extractPageText(pageContents[i]);
            if (i < pageContents.length - 1) fullText += '\n';
        }

        return {
            raw_text: fullText.trim(),
            page_count: pageCount,
        };
    } catch (error) {
        console.error('PDF parsing error:', error);
        throw new Error('Failed to parse PDF. Please try a different file.');
    }
};

export default parseResumePDF;
