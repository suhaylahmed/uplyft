import { useEffect, useState } from 'react';
import TemplateSelectionModal from '../components/TemplateSelectionModal';
import { parseResumeText } from '../api/resumeBuilder';
import { findLeftOutLines, openPrintWindow, printResumeHtml, renderTemplateHtml } from '../lib/printResume';

/**
 * Download resume text as a PDF in a template the user picks.
 * Render `picker` and `notices` anywhere in the page, and call `openPicker` from the download button.
 */
export function useTemplateDownload(resumeText) {
    const [isOpen, setIsOpen] = useState(false);
    const [template, setTemplate] = useState('ats_classic');
    const [isDownloading, setIsDownloading] = useState(false);
    const [error, setError] = useState('');
    const [leftOutLines, setLeftOutLines] = useState([]);

    useEffect(() => {
        setError('');
        setLeftOutLines([]);
    }, [resumeText]);

    async function download(templateId) {
        setTemplate(templateId);
        setError('');
        setLeftOutLines([]);
        const printWindow = openPrintWindow();
        if (!printWindow) {
            setError('Allow popups for this site to download your resume.');
            return;
        }

        setIsDownloading(true);
        try {
            const { resume } = await parseResumeText({ raw_text: resumeText, source: 'enhanced' }, { saveDraft: false });
            const html = renderTemplateHtml(templateId, resume);
            setLeftOutLines(findLeftOutLines(resumeText, html));
            printResumeHtml(printWindow, html, resume.contact?.name);
        } catch (err) {
            console.error('Resume download failed:', err);
            printWindow.close();
            setError('Could not prepare your resume. Try again.');
        } finally {
            setIsDownloading(false);
        }
    }

    return {
        openPicker: () => setIsOpen(true),
        isDownloading,
        picker: (
            <TemplateSelectionModal
                isOpen={isOpen}
                onClose={() => setIsOpen(false)}
                initialTemplate={template}
                onApplyTemplate={download}
                applyLabel="Download Resume"
                hint="Choose Save as PDF in the print window"
            />
        ),
        notices: (
            <>
                {error && <p role="alert" className="mb-4 text-sm text-red-700">{error}</p>}
                {leftOutLines.length > 0 && (
                    <div role="alert" className="mb-4 text-sm text-amber-700">
                        <p>These lines didn't fit the template and are missing from your download:</p>
                        <ul className="mt-1 list-disc pl-5">
                            {leftOutLines.map((line, idx) => <li key={idx}>{line}</li>)}
                        </ul>
                    </div>
                )}
            </>
        ),
    };
}
