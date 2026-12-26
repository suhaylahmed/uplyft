import { createRoot } from 'react-dom/client';
import { flushSync } from 'react-dom';
import { TEMPLATES } from '../templates/index.js';

const PRINT_CSS = `
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
        width: 100%;
        background: #fff;
        -webkit-print-color-adjust: exact !important;
        print-color-adjust: exact !important;
    }
    body { display: flex; justify-content: center; }
    body > div { width: 100%; max-width: 850px; }
    /* Keep a section's heading on the same page as its content. */
    section > :not(:last-child) { break-after: avoid; }
    /* One printed page, so a template's on-screen min-height can't spill onto a blank second page. */
    body > div > * { min-height: 10.3in !important; }
    @page { size: letter; margin: 0.3in; }
`;

/**
 * Open the window the resume prints from. Call it directly from the click
 * handler: browsers block popups opened after an await.
 */
export function openPrintWindow() {
    const printWindow = window.open('', '_blank', 'width=850,height=1100');
    if (!printWindow) return null;
    printWindow.document.title = 'Resume';
    printWindow.document.body.textContent = 'Preparing your resume…';
    return printWindow;
}

/** Fill the window with resume HTML and open the browser's Save as PDF dialog. */
export function printResumeHtml(printWindow, html, name) {
    const { document } = printWindow;
    const style = document.createElement('style');
    style.textContent = PRINT_CSS;
    document.head.append(style);
    document.title = `Resume - ${name || 'Download'}`;
    document.body.innerHTML = `<div>${html}</div>`;

    setTimeout(() => {
        if (printWindow.closed) return;
        printWindow.focus();
        printWindow.print();
    }, 400);
}

/** Render a resume in one of the shared templates and return its HTML. */
export function renderTemplateHtml(templateId, resume) {
    const { component: Template } = TEMPLATES[templateId];
    const container = document.createElement('div');
    const root = createRoot(container);
    try {
        flushSync(() => root.render(<Template resume={resume} />));
        return container.innerHTML;
    } finally {
        root.unmount();
    }
}

const wordsOf = (text) => text.toLowerCase().match(/[\p{L}\p{N}]{3,}/gu) ?? [];

/** Source lines with two or more words that appear nowhere in the rendered resume. Short lines (headings) are skipped. */
export function findLeftOutLines(sourceText, html) {
    const rendered = new Set(wordsOf(new DOMParser().parseFromString(html.replaceAll('<', ' <'), 'text/html').body.textContent));
    return sourceText.split('\n').map((line) => line.trim()).filter((line) => {
        const words = wordsOf(line);
        return words.length >= 3 && words.filter((word) => !rendered.has(word)).length >= 2;
    });
}
