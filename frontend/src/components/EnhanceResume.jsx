import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Sparkles, Upload, Download, RefreshCw, FileText, CheckCircle, AlertCircle, ChevronLeft, ChevronRight, Search, ArrowRight, FileEdit, Wrench, Wand2 } from 'lucide-react';
import Toast from './Toast';
import ResumeEditReview from './ResumeEditReview';
import TemplateSelectionModal from './TemplateSelectionModal';
import { parseResumeText } from '../api/resumeBuilder';
import { findLeftOutLines, openPrintWindow, printResumeHtml, renderTemplateHtml } from '../lib/printResume';
import LoadingTipsOverlay from './LoadingTipsOverlay';
import { parseResumePDF, parseResumeDOCX } from '../lib/parseResume';
import { useAppStore, useEnhanceResumeFile } from '../store/useAppStore';
import { API_BASE_URL, fetchWithRetry, reportCreditCharge } from '../api/client';

/**
 * EnhanceResume Component
 * Allows users to upload their resume and get AI-powered enhancements
 * Shows side-by-side comparison of original vs enhanced resume
 */
const EnhanceResume = ({ initialResumeFile }) => {
    const navigate = useNavigate();

    // Use Zustand store for persistence
    const { file: resumeFile, setFile: setPersistedResumeFile, clearFile: clearPersistedResumeFile } = useEnhanceResumeFile();
    const persistedResults = useAppStore((state) => state.enhanceResume.results);
    const persistedShowResults = useAppStore((state) => state.enhanceResume.showResults);
    const persistedOriginalText = useAppStore((state) => state.enhanceResume.originalText);
    const setEnhanceResumeResults = useAppStore((state) => state.setEnhanceResumeResults);
    const setEnhanceResumeShowResults = useAppStore((state) => state.setEnhanceResumeShowResults);
    const setEnhanceResumeOriginalText = useAppStore((state) => state.setEnhanceResumeOriginalText);
    const resetEnhanceResume = useAppStore((state) => state.resetEnhanceResume);
    const ratingContext = useAppStore((state) => state.enhanceResume.ratingContext);
    const setRatingContext = useAppStore((state) => state.setEnhanceResumeRatingContext);
    const setJobsForYouFile = useAppStore((state) => state.setJobsForYouFile);
    const setJobsForYouData = useAppStore((state) => state.setJobsForYouData);
    const [acceptedResume, setAcceptedResume] = useState('');
    const [showTemplateModal, setShowTemplateModal] = useState(false);
    const [selectedTemplate, setSelectedTemplate] = useState('ats_classic');
    const [isDownloading, setIsDownloading] = useState(false);
    const [leftOutLines, setLeftOutLines] = useState([]);
    const finalResume = () => acceptedResume || originalText;

    // State
    const [originalText, setOriginalText] = useState(persistedOriginalText || '');
    const [isAnalyzing, setIsAnalyzing] = useState(false);
    const [results, setResults] = useState(persistedResults);
    const [showResults, setShowResults] = useState(persistedShowResults);
    const [error, setError] = useState('');
    const [toast, setToast] = useState(null);
    const [activeTab, setActiveTab] = useState('comparison'); // 'comparison', 'original', 'enhanced'
    const [enhancementProgress, setEnhancementProgress] = useState(0);
    const [enhancementMode, setEnhancementMode] = useState('full'); // 'full' | 'keywords_grammar'

    // Sync local state with persisted values and handle initial props
    useEffect(() => {
        if (initialResumeFile) {
            setPersistedResumeFile(initialResumeFile);
        }

        if (persistedResults) {
            setResults(persistedResults);
        }
        if (persistedShowResults) {
            setShowResults(true);
        }
        if (persistedOriginalText) {
            setOriginalText(persistedOriginalText);
        }
    }, []);

    const handleFileChange = async (e) => {
        const file = e.target.files[0];
        if (file) {
            const validTypes = [
                'application/pdf',
                'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            ];
            if (validTypes.includes(file.type)) {
                await setPersistedResumeFile(file);
                setRatingContext(null);
                setAcceptedResume('');
                setError('');
                setShowResults(false);
                setEnhanceResumeShowResults(false);
                setResults(null);
                setEnhanceResumeResults(null);
            } else {
                setError('Please upload a PDF or DOCX file');
            }
        }
    };

    const handleReset = () => {
        setOriginalText('');
        setResults(null);
        setShowResults(false);
        setError('');
        setActiveTab('comparison');
        setEnhancementProgress(0);

        resetEnhanceResume();
    };

    const handleEnhance = async () => {
        if (!resumeFile) {
            setError('Please upload a resume');
            return;
        }

        setError('');
        setIsAnalyzing(true);
        setShowResults(false);
        setEnhanceResumeShowResults(false);
        setToast(null);

        setEnhancementProgress(0);
        setAcceptedResume('');
        setLeftOutLines([]);

        try {
            // Parse resume text
            let resumeTextContent = '';
            if (resumeFile.type === 'application/pdf') {
                resumeTextContent = await parseResumePDF(resumeFile);
            } else {
                resumeTextContent = await parseResumeDOCX(resumeFile);
            }

            setOriginalText(resumeTextContent);
            setEnhanceResumeOriginalText(resumeTextContent);

            // Call backend API for enhancement
            const formData = new FormData();
            formData.append('resume_file', resumeFile);
            formData.append('enhancement_mode', enhancementMode);

            if (ratingContext?.fingerprint) {
                formData.append('resume_fingerprint', ratingContext.fingerprint);
                formData.append('inferred_role', ratingContext.role || '');
                formData.append('target_industry', ratingContext.industry || '');
            }

            // Build headers with auth token (fetchWithRetry is raw fetch, not axios)
            const headers = {};
            const authToken = localStorage.getItem('authToken');
            if (authToken) {
                headers['Authorization'] = `Bearer ${authToken}`;
            }

            const response = await fetchWithRetry(`${API_BASE_URL}/enhance`, {
                method: 'POST',
                headers,
                body: formData,
            });

            if (!response.ok) {
                let errorMsg = 'Enhancement failed';
                try {
                    const errorData = await response.json();
                    errorMsg = errorData.detail || errorMsg;
                } catch {
                    errorMsg = `Server error (${response.status}). Please check that the backend is running and try again.`;
                }
                throw new Error(errorMsg);
            }

            const data = await response.json();

            setEnhancementProgress(100);

            const reviewedOriginal = data.result?.original_resume || resumeTextContent;
            setOriginalText(reviewedOriginal);
            setEnhanceResumeOriginalText(reviewedOriginal);
            setAcceptedResume(reviewedOriginal);
            const safeResults = {
                originalResume: reviewedOriginal,
                edits: data.result?.edits || [],
                notice: data.result?.review_notice || '',
                enhancedResume: data.result?.enhanced_resume || data?.enhanced_resume || '',
                improvements: data.result?.improvements || data?.improvements || [],
                atsKeywordsAdded: data.result?.ats_keywords_added || data?.ats_keywords_added || [],
                verifiedKeywordsAdded: data.result?.verified_keywords_added || data?.verified_keywords_added || [],
                grammarFixes: data.result?.grammar_fixes || data?.grammar_fixes || [],
                actionVerbs: data.result?.action_verbs || data?.action_verbs || [],
                formattingImprovements: data.result?.formatting_improvements || data?.formatting_improvements || [],
                overallScore: data.result?.overall_score || data?.overall_score || 0,
                beforeScore: data.result?.before_score || data?.before_score || null,
                afterScore: data.result?.after_score || data?.after_score || null,
                enhancementSummary: data.result?.enhancement_summary || data?.enhancement_summary || null,
                top3Changes: data.result?.top_3_changes || data?.top_3_changes || [],
                detectedRole: data.detected_role || null,
                keywordsTargeted: data.keywords_targeted || [],
            };


            // If enhanced resume is empty, show error
            if (!safeResults.enhancedResume) {
                throw new Error('No enhanced resume returned. Please try again.');
            }

            setResults(safeResults);
            setEnhanceResumeResults(safeResults);
            setShowResults(true);
            setEnhanceResumeShowResults(true);

            reportCreditCharge(response.headers.get('x-credits-charged'));

            // Track enhancement count for dashboard
            try {
                const count = parseInt(localStorage.getItem('uplyft-enhancements-count') || '0');
                localStorage.setItem('uplyft-enhancements-count', String(count + 1));
            } catch { /* ignore */ }

            setToast({
                message: 'Resume enhanced successfully!',
                type: 'success'
            });

        } catch (err) {
            console.error('Enhancement error:', err);
            const msg = err.message || 'Please try again.';
            if (msg.includes('Failed to fetch') || msg.includes('NetworkError')) {
                setError('Cannot connect to server. Please make sure the backend is running.');
            } else {
                setError(`Enhancement failed: ${msg}`);
            }
        } finally {
            setIsAnalyzing(false);
        }
    };

    const fetchEnhancedPdf = async () => {
        if (!finalResume()) return null;

        const pdfHeaders = { 'Content-Type': 'application/json' };
        const authToken = localStorage.getItem('authToken');
        if (authToken) {
            pdfHeaders['Authorization'] = `Bearer ${authToken}`;
        }

        const response = await fetchWithRetry(`${API_BASE_URL}/download/resume-pdf`, {
            method: 'POST',
            headers: pdfHeaders,
            body: JSON.stringify({ resume_text: finalResume() }),
        });

        if (!response.ok) {
            throw new Error('Failed to generate PDF');
        }

        const blob = await response.blob();
        return new File([blob], "enhanced_resume.pdf", { type: "application/pdf" });
    };

    const handleDownload = async (templateId) => {
        setSelectedTemplate(templateId);
        const printWindow = openPrintWindow();
        if (!printWindow) {
            setToast({ message: 'Allow popups for this site to download your resume.', type: 'error' });
            return;
        }

        setIsDownloading(true);
        setLeftOutLines([]);
        try {
            const resumeText = finalResume();
            const { resume } = await parseResumeText({ raw_text: resumeText, source: 'enhanced' }, { saveDraft: false });
            const html = renderTemplateHtml(templateId, resume);
            setLeftOutLines(findLeftOutLines(resumeText, html));
            printResumeHtml(printWindow, html, resume.contact?.name);
        } catch (err) {
            console.error('Resume download failed:', err);
            printWindow.close();
            setToast({ message: 'Could not prepare your resume. Try again.', type: 'error' });
        } finally {
            setIsDownloading(false);
        }
    };

    const handleSearchJobs = async () => {
        try {
            setToast({ message: 'Preparing resume for job search...', type: 'info' });
            const file = await fetchEnhancedPdf();
            if (!file) throw new Error('No resume to search with');
            // Results from an earlier search belong to a different resume.
            setJobsForYouData({ jobs: [], profile: null, searchSummary: '', hasSearched: false, targetExperience: '' });
            await setJobsForYouFile(file);
            navigate('/jobs-for-you');
        } catch (err) {
            console.error('Error preparing resume:', err);
            setToast({ message: 'Failed to proceed. Try downloading locally.', type: 'error' });
        }
    };

    const handleTailorResume = async () => {
        try {
            setToast({ message: 'Preparing resume for tailoring...', type: 'info' });
            const file = await fetchEnhancedPdf();
            navigate('/tailor-resume', { state: { resumeFile: file } });
        } catch (err) {
            console.error('Error preparing resume:', err);
            setToast({ message: 'Failed to proceed. Try downloading locally.', type: 'error' });
        }
    };

    const renderComparison = () => {
        if (!results) return null;

        return (
            <div className="grid md:grid-cols-2 gap-6">
                {/* Original Resume */}
                <div className="bg-[var(--bg-secondary)] rounded-xl border border-[var(--border-subtle)] overflow-hidden">
                    <div className="bg-[var(--bg-elevated)] px-4 py-3 border-b border-[var(--border-subtle)]">
                        <h4 className="font-semibold text-[var(--text-secondary)] flex items-center gap-2">
                            <FileText className="w-4 h-4" />
                            Original Resume
                        </h4>
                    </div>
                    <div className="p-4 max-h-[600px] overflow-y-auto">
                        <pre className="whitespace-pre-wrap text-sm text-[var(--text-secondary)] font-sans leading-relaxed">
                            {originalText}
                        </pre>
                    </div>
                </div>

                {/* Enhanced Resume */}
                <div className="bg-[var(--bg-secondary)] rounded-xl border-2 border-[var(--border-active)] overflow-hidden">
                    <div className="bg-gradient-to-r from-[#4a93db] to-[#2563b8] px-4 py-3">
                        <h4 className="font-semibold text-white flex items-center gap-2">
                            <Sparkles className="w-4 h-4" />
                            Enhanced Resume
                        </h4>
                    </div>
                    <div className="p-4 max-h-[600px] overflow-y-auto">
                        <pre className="whitespace-pre-wrap text-sm text-[var(--text-primary)] font-sans leading-relaxed">
                            {results.enhancedResume}
                        </pre>
                    </div>
                </div>
            </div>
        );
    };

    const renderImprovements = () => {
        if (!results) {
            return (
                <div className="text-center py-12 text-[var(--text-muted)]">
                    No improvement data available.
                </div>
            );
        }

        const hasAnyData = (
            (results.improvements && results.improvements.length > 0) ||
            (results.grammarFixes && results.grammarFixes.length > 0) ||
            (results.atsKeywordsAdded && results.atsKeywordsAdded.length > 0) ||
            (results.actionVerbs && results.actionVerbs.length > 0) ||
            (results.formattingImprovements && results.formattingImprovements.length > 0) ||
            (results.top3Changes && results.top3Changes.length > 0)
        );

        if (!hasAnyData) {
            return (
                <div className="bg-yellow-50 border border-yellow-200 rounded-xl p-6 text-center">
                    <p className="text-yellow-700 mb-2">No detailed improvements were generated.</p>
                    <p className="text-sm text-yellow-600">Any evidence-backed changes are listed in the edit review.</p>
                </div>
            );
        }

        const isDetailedFormat = (item) => typeof item === 'object' && item !== null;

        const renderContentImprovements = () => {
            const items = results.improvements || [];
            if (items.length === 0) return null;

            return (
                <div className="bg-[var(--bg-secondary)] rounded-xl border border-[var(--border-subtle)] p-6">
                    <h4 className="font-semibold text-green-600 flex items-center gap-2 mb-4 text-lg">
                        <CheckCircle className="w-5 h-5" />
                        Content Improvements
                        <span className="ml-auto text-sm font-normal text-[var(--text-muted)]">{items.length} changes</span>
                    </h4>
                    <div className="space-y-4">
                        {items.map((item, idx) => {
                            if (isDetailedFormat(item)) {
                                return (
                                    <div key={idx} className="border border-[var(--border-subtle)] rounded-lg p-4 bg-[var(--bg-elevated)]">
                                        <div className="flex items-center gap-2 mb-2">
                                            <span className="text-xs font-medium px-2 py-0.5 bg-[var(--bg-elevated)] text-[#A855A7] rounded-full">
                                                {item.location || 'General'}
                                            </span>
                                            <span className="text-xs px-2 py-0.5 bg-[var(--bg-elevated)] text-[var(--text-secondary)] rounded-full">
                                                {item.category || 'content'}
                                            </span>
                                        </div>
                                        <div className="grid md:grid-cols-2 gap-3 mb-2">
                                            <div className="bg-red-50 rounded-lg p-3">
                                                <p className="text-xs font-medium text-red-600 mb-1">Before:</p>
                                                <p className="text-sm text-[var(--text-secondary)]">{item.before || 'N/A'}</p>
                                            </div>
                                            <div className="bg-green-50 rounded-lg p-3">
                                                <p className="text-xs font-medium text-green-600 mb-1">After:</p>
                                                <p className="text-sm text-[var(--text-secondary)]">{item.after || 'N/A'}</p>
                                            </div>
                                        </div>
                                        <p className="text-xs text-[var(--text-secondary)] italic">
                                            <span className="font-medium">Why:</span> {item.reason || 'Improved clarity and impact'}
                                        </p>
                                    </div>
                                );
                            }
                            return (
                                <div key={idx} className="flex items-start gap-2 text-sm text-[var(--text-secondary)]">
                                    <CheckCircle className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                                    <span>{item}</span>
                                </div>
                            );
                        })}
                    </div>
                </div>
            );
        };

        const renderAtsKeywords = () => {
            const verified = results.verifiedKeywordsAdded || [];
            const rawItems = results.atsKeywordsAdded || [];
            if (verified.length === 0) return null;

            // Filter raw LLM items to only those that were verified in the enhanced text
            const verifiedSet = new Set(verified.map(k => k.toLowerCase()));
            const items = rawItems.filter(item => {
                const kw = (typeof item === 'string' ? item : item?.keyword || '').toLowerCase();
                return verifiedSet.has(kw);
            });
            // If raw items didn't match (e.g. format mismatch), fall back to plain verified list
            const displayItems = items.length > 0 ? items : verified;

            return (
                <div className="bg-[var(--bg-secondary)] rounded-xl border border-[var(--border-subtle)] p-6">
                    <h4 className="font-semibold text-[#B45309] flex items-center gap-2 mb-4 text-lg">
                        <Sparkles className="w-5 h-5 text-[#2563b8]" />
                        ATS Keywords Added
                        <span className="ml-auto text-sm font-normal text-[var(--text-muted)]">{displayItems.length} keywords</span>
                    </h4>
                    <div className="flex flex-wrap gap-3">
                        {displayItems.map((item, idx) => {
                            if (isDetailedFormat(item)) {
                                return (
                                    <div key={idx} className="border border-[var(--border-active)] rounded-lg p-3 bg-[var(--bg-elevated)] max-w-xs">
                                        <p className="font-semibold text-[#B45309] text-sm">{item.keyword || item}</p>
                                        {item.location && (
                                            <p className="text-xs text-[var(--text-secondary)] mt-1">
                                                <span className="font-medium">Location:</span> {item.location}
                                            </p>
                                        )}
                                        {item.relevance && (
                                            <p className="text-xs text-[var(--text-muted)] mt-0.5">{item.relevance}</p>
                                        )}
                                        {item.industry_frequency && (
                                            <p className="text-xs text-[#2563b8] mt-0.5 font-medium">{item.industry_frequency}</p>
                                        )}
                                    </div>
                                );
                            }
                            return (
                                <span key={idx} className="px-3 py-1 bg-[var(--bg-elevated)] text-[#B45309] rounded-full text-sm font-medium">
                                    {item}
                                </span>
                            );
                        })}
                    </div>
                </div>
            );
        };

        const renderGrammarFixes = () => {
            const items = results.grammarFixes || [];
            if (items.length === 0) return null;

            const getSeverityColor = (severity) => {
                switch (severity) {
                    case 'critical': return 'bg-red-100 text-red-700 border-red-200';
                    case 'major': return 'bg-[var(--bg-elevated)] text-[#2563b8] border-[var(--border-active)]';
                    default: return 'bg-yellow-100 text-yellow-700 border-yellow-200';
                }
            };

            const getIssueTypeLabel = (type) => {
                const labels = {
                    'passive_voice': 'Passive Voice',
                    'tense_inconsistency': 'Tense Inconsistency',
                    'subject_verb_agreement': 'Subject-Verb Agreement',
                    'punctuation': 'Punctuation',
                    'capitalization': 'Capitalization',
                    'run_on_sentence': 'Run-on Sentence',
                    'fragment': 'Sentence Fragment',
                    'word_choice': 'Word Choice',
                    'spelling': 'Spelling',
                    'article_usage': 'Article Usage',
                    'parallelism': 'Parallelism',
                    'other': 'Grammar Issue'
                };
                return labels[type] || type || 'Grammar Issue';
            };

            return (
                <div className="bg-[var(--bg-secondary)] rounded-xl border border-[var(--border-subtle)] p-6">
                    <h4 className="font-semibold text-[#2563b8] flex items-center gap-2 mb-4 text-lg">
                        <AlertCircle className="w-5 h-5" />
                        Grammar & Language Fixes
                        <span className="ml-auto text-sm font-normal text-[var(--text-muted)]">{items.length} fixes</span>
                    </h4>
                    <div className="space-y-4">
                        {items.map((item, idx) => {
                            if (isDetailedFormat(item)) {
                                return (
                                    <div key={idx} className="border border-[var(--border-active)] rounded-xl p-5 bg-[var(--bg-elevated)]">
                                        {/* Header with tags */}
                                        <div className="flex flex-wrap items-center gap-2 mb-4">
                                            <span className="text-xs font-semibold px-2.5 py-1 bg-[var(--bg-elevated)] text-[#2563b8] rounded-full border border-[var(--border-active)]">
                                                {getIssueTypeLabel(item.issue_type)}
                                            </span>
                                            <span className={`text-xs font-medium px-2 py-0.5 rounded-full border ${getSeverityColor(item.severity)}`}>
                                                {item.severity || 'minor'} severity
                                            </span>
                                            {item.location && (
                                                <span className="text-xs text-[var(--text-muted)] flex items-center gap-1">
                                                    <FileText className="w-3 h-3" />
                                                    {item.location}
                                                </span>
                                            )}
                                        </div>

                                        {/* Before/After comparison */}
                                        <div className="space-y-3 mb-4">
                                            <div className="bg-red-50 rounded-lg p-4 border border-red-100">
                                                <div className="flex items-center gap-2 mb-1">
                                                    <span className="text-xs font-semibold text-red-600 uppercase tracking-wide">Before</span>
                                                </div>
                                                <p className="text-sm text-[var(--text-primary)]">{item.before_example || item.original || 'N/A'}</p>
                                            </div>
                                            <div className="flex justify-center">
                                                <ArrowRight className="w-5 h-5 text-green-500" />
                                            </div>
                                            <div className="bg-green-50 rounded-lg p-4 border border-green-100">
                                                <div className="flex items-center gap-2 mb-1">
                                                    <span className="text-xs font-semibold text-green-600 uppercase tracking-wide">After</span>
                                                </div>
                                                <p className="text-sm text-[var(--text-primary)]">{item.after_example || item.corrected || 'N/A'}</p>
                                            </div>
                                        </div>

                                        {/* Explanation */}
                                        {item.explanation && (
                                            <div className="bg-[var(--bg-elevated)] rounded-lg p-3 mb-3 border border-[var(--border-active)]">
                                                <p className="text-xs font-semibold text-[#2563b8] mb-1">Explanation</p>
                                                <p className="text-sm text-[var(--text-secondary)]">{item.explanation}</p>
                                            </div>
                                        )}

                                        {/* Grammar Rule */}
                                        {item.grammar_rule && (
                                            <div className="mb-3">
                                                <p className="text-xs text-[var(--text-muted)] mb-1">
                                                    <span className="font-semibold text-[var(--text-secondary)]">Grammar Rule:</span> {item.grammar_rule}
                                                </p>
                                            </div>
                                        )}

                                        {/* Professional Impact */}
                                        {item.professional_impact && (
                                            <div className="bg-amber-50 rounded-lg p-3 mb-3 border border-amber-100">
                                                <p className="text-xs font-semibold text-amber-700 mb-1">Professional Impact</p>
                                                <p className="text-sm text-[var(--text-secondary)]">{item.professional_impact}</p>
                                            </div>
                                        )}

                                        {/* Suggestion */}
                                        {item.suggestion && (
                                            <div className="border-t border-[var(--border-subtle)] pt-3 mt-3">
                                                <p className="text-xs text-[var(--text-muted)]">
                                                    <span className="font-semibold text-[var(--text-secondary)]">Tip:</span> {item.suggestion}
                                                </p>
                                            </div>
                                        )}
                                    </div>
                                );
                            }
                            return (
                                <div key={idx} className="flex items-start gap-2 text-sm text-[var(--text-secondary)] p-3 bg-[var(--bg-elevated)] rounded-lg">
                                    <CheckCircle className="w-4 h-4 text-[#2563b8] mt-0.5 flex-shrink-0" />
                                    <span>{item}</span>
                                </div>
                            );
                        })}
                    </div>
                </div>
            );
        };

        const renderActionVerbs = () => {
            const items = results.actionVerbs || [];
            if (items.length === 0) return null;

            return (
                <div className="bg-[var(--bg-secondary)] rounded-xl border border-[var(--border-subtle)] p-6">
                    <h4 className="font-semibold text-[#A855A7] flex items-center gap-2 mb-4 text-lg">
                        <CheckCircle className="w-5 h-5" />
                        Power Verbs Enhanced
                        <span className="ml-auto text-sm font-normal text-[var(--text-muted)]">{items.length} verbs</span>
                    </h4>
                    <div className="space-y-3">
                        {items.map((item, idx) => {
                            if (isDetailedFormat(item)) {
                                return (
                                    <div key={idx} className="border border-[var(--border-active)] rounded-lg p-4 bg-[var(--bg-elevated)]">
                                        <div className="flex items-center gap-3 mb-2">
                                            <span className="px-3 py-1 bg-red-100 text-red-700 rounded-lg text-sm font-medium line-through">
                                                {item.original_verb || 'weak verb'}
                                            </span>
                                            <ArrowRight className="w-4 h-4 text-[#A855A7]" />
                                            <span className="px-3 py-1 bg-green-100 text-green-700 rounded-lg text-sm font-bold">
                                                {item.enhanced_verb || 'power verb'}
                                            </span>
                                        </div>
                                        {item.location && (
                                            <p className="text-xs text-[var(--text-muted)] mb-1">
                                                <span className="font-medium">Location:</span> {item.location}
                                            </p>
                                        )}
                                        {item.impact && (
                                            <p className="text-xs text-[var(--text-secondary)] mb-2">{item.impact}</p>
                                        )}
                                        {item.alternatives && item.alternatives.length > 0 && (
                                            <div className="mt-2">
                                                <p className="text-xs text-[var(--text-muted)] mb-1">Other strong alternatives:</p>
                                                <div className="flex flex-wrap gap-1">
                                                    {item.alternatives.map((alt, altIdx) => (
                                                        <span key={altIdx} className="px-2 py-0.5 bg-[var(--bg-elevated)] text-[var(--text-secondary)] rounded text-xs">
                                                            {alt}
                                                        </span>
                                                    ))}
                                                </div>
                                            </div>
                                        )}
                                    </div>
                                );
                            }
                            return (
                                <div key={idx} className="flex items-center gap-3 p-2 bg-[var(--bg-elevated)] rounded-lg">
                                    <span className="text-sm text-red-600 line-through">
                                        {typeof item === 'string' ? item.split(' -> ')[0] : item}
                                    </span>
                                    <ArrowRight className="w-4 h-4 text-green-500" />
                                    <span className="text-sm text-green-700 font-medium">
                                        {typeof item === 'string' ? item.split(' -> ')[1] : item}
                                    </span>
                                </div>
                            );
                        })}
                    </div>
                </div>
            );
        };

        const renderFormattingImprovements = () => {
            const items = results.formattingImprovements || [];
            if (items.length === 0) return null;

            const getSeverityColor = (severity) => {
                switch (severity) {
                    case 'critical': return 'bg-red-100 text-red-700 border-red-200';
                    case 'major': return 'bg-[var(--bg-elevated)] text-[#2563b8] border-[var(--border-active)]';
                    default: return 'bg-[var(--bg-elevated)] text-[#2563b8] border-[var(--border-active)]';
                }
            };

            const getCategoryLabel = (category) => {
                const labels = {
                    'spacing': 'Spacing',
                    'alignment': 'Alignment',
                    'capitalization': 'Capitalization',
                    'bullet_style': 'Bullet Style',
                    'section_headers': 'Section Headers',
                    'date_format': 'Date Format',
                    'contact_info': 'Contact Info',
                    'length': 'Length',
                    'consistency': 'Consistency',
                    'hierarchy': 'Visual Hierarchy',
                    'white_space': 'White Space',
                    'font_style': 'Font Style',
                    'readability': 'Readability',
                    'structure': 'Structure'
                };
                return labels[category] || 'Formatting';
            };

            return (
                <div className="bg-[var(--bg-secondary)] rounded-xl border border-[var(--border-subtle)] p-6">
                    <h4 className="font-semibold text-[#2563b8] flex items-center gap-2 mb-4 text-lg">
                        <CheckCircle className="w-5 h-5" />
                        Formatting Improvements
                        <span className="ml-auto text-sm font-normal text-[var(--text-muted)]">{items.length} fixes</span>
                    </h4>
                    <div className="space-y-4">
                        {items.map((item, idx) => {
                            if (isDetailedFormat(item)) {
                                return (
                                    <div key={idx} className="border border-[var(--border-active)] rounded-xl p-5 bg-[var(--bg-elevated)]">
                                        {/* Header with tags */}
                                        <div className="flex flex-wrap items-center gap-2 mb-4">
                                            <span className="text-xs font-semibold px-2.5 py-1 bg-[var(--bg-elevated)] text-[#2563b8] rounded-full border border-[var(--border-active)]">
                                                {getCategoryLabel(item.issue_category)}
                                            </span>
                                            <span className={`text-xs font-medium px-2 py-0.5 rounded-full border ${getSeverityColor(item.severity)}`}>
                                                {item.severity || 'minor'} severity
                                            </span>
                                            {item.location && (
                                                <span className="text-xs text-[var(--text-muted)] flex items-center gap-1">
                                                    <FileText className="w-3 h-3" />
                                                    {item.location}
                                                </span>
                                            )}
                                        </div>

                                        {/* Issue and Fix */}
                                        <div className="space-y-3 mb-4">
                                            <div className="bg-red-50 rounded-lg p-4 border border-red-100">
                                                <p className="text-xs font-semibold text-red-600 uppercase tracking-wide mb-1">Issue Identified</p>
                                                <p className="text-sm text-[var(--text-primary)]">{item.issue || 'N/A'}</p>
                                            </div>
                                            <div className="flex justify-center">
                                                <ArrowRight className="w-5 h-5 text-green-500" />
                                            </div>
                                            <div className="bg-green-50 rounded-lg p-4 border border-green-100">
                                                <p className="text-xs font-semibold text-green-600 uppercase tracking-wide mb-1">Fix Applied</p>
                                                <p className="text-sm text-[var(--text-primary)]">{item.fix || 'N/A'}</p>
                                            </div>
                                        </div>

                                        {/* Before/After examples if available */}
                                        {(item.before_example || item.after_example) && (
                                            <div className="grid md:grid-cols-2 gap-3 mb-4">
                                                {item.before_example && (
                                                    <div className="bg-[var(--bg-elevated)] rounded-lg p-3 border border-[var(--border-subtle)]">
                                                        <p className="text-xs font-semibold text-[var(--text-muted)] uppercase mb-1">Before</p>
                                                        <p className="text-sm text-[var(--text-secondary)] font-mono whitespace-pre-wrap">{item.before_example}</p>
                                                    </div>
                                                )}
                                                {item.after_example && (
                                                    <div className="bg-[var(--bg-elevated)] rounded-lg p-3 border border-[var(--border-active)]">
                                                        <p className="text-xs font-semibold text-[#2563b8] uppercase mb-1">After</p>
                                                        <p className="text-sm text-[var(--text-secondary)] font-mono whitespace-pre-wrap">{item.after_example}</p>
                                                    </div>
                                                )}
                                            </div>
                                        )}

                                        {/* ATS Impact */}
                                        {item.ats_impact && (
                                            <div className="bg-[var(--bg-elevated)] rounded-lg p-3 mb-3 border border-[var(--border-active)]">
                                                <p className="text-xs font-semibold text-[#2563b8] mb-1">ATS Impact</p>
                                                <p className="text-sm text-[var(--text-secondary)]">{item.ats_impact}</p>
                                            </div>
                                        )}

                                        {/* Recruiter Impact */}
                                        {item.recruiter_impact && (
                                            <div className="bg-amber-50 rounded-lg p-3 mb-3 border border-amber-100">
                                                <p className="text-xs font-semibold text-amber-700 mb-1">Recruiter Impact</p>
                                                <p className="text-sm text-[var(--text-secondary)]">{item.recruiter_impact}</p>
                                            </div>
                                        )}

                                        {/* Best Practice */}
                                        {item.best_practice && (
                                            <div className="bg-green-50 rounded-lg p-3 mb-3 border border-green-100">
                                                <p className="text-xs font-semibold text-green-700 mb-1">Industry Best Practice</p>
                                                <p className="text-sm text-[var(--text-secondary)]">{item.best_practice}</p>
                                            </div>
                                        )}

                                        {/* Quantified Benefit */}
                                        {item.quantified_benefit && (
                                            <div className="flex items-center gap-2 bg-[var(--bg-elevated)] rounded-full px-3 py-1 w-fit">
                                                <span className="text-xs font-semibold text-[#2563b8]">Expected Benefit:</span>
                                                <span className="text-xs text-[#2563b8]">{item.quantified_benefit}</span>
                                            </div>
                                        )}

                                        {/* General Impact (fallback) */}
                                        {item.impact && !item.ats_impact && !item.recruiter_impact && (
                                            <div className="border-t border-[var(--border-subtle)] pt-3 mt-3">
                                                <p className="text-xs text-[var(--text-muted)]">
                                                    <span className="font-semibold text-[var(--text-secondary)]">Impact:</span> {item.impact}
                                                </p>
                                            </div>
                                        )}
                                    </div>
                                );
                            }
                            return (
                                <div key={idx} className="flex items-start gap-2 text-sm text-[var(--text-secondary)] p-3 bg-[var(--bg-elevated)] rounded-lg">
                                    <CheckCircle className="w-4 h-4 text-[#2563b8] mt-0.5 flex-shrink-0" />
                                    <span>{item}</span>
                                </div>
                            );
                        })}
                    </div>
                </div>
            );
        };

        const renderSummary = () => {
            const summary = results.enhancementSummary || {};
            const topChanges = results.top3Changes || [];

            return (
                <div className="bg-[var(--bg-elevated)] rounded-xl border border-[var(--border-active)] p-6">
                    <h4 className="font-semibold text-[var(--text-primary)] flex items-center gap-2 mb-4 text-lg">
                        <Sparkles className="w-5 h-5 text-[#2563b8]" />
                        Enhancement Summary
                    </h4>

                    {/* Score Improvement */}
                    {(results.beforeScore || results.afterScore) && (
                        <div className="flex items-center justify-center gap-6 mb-4 p-4 bg-[var(--bg-secondary)] rounded-lg">
                            <div className="text-center">
                                <p className="text-3xl font-bold text-[var(--text-muted)]">{results.beforeScore || '--'}</p>
                                <p className="text-xs text-[var(--text-muted)]">Before</p>
                            </div>
                            <ArrowRight className="w-6 h-6 text-[#2563b8]" />
                            <div className="text-center">
                                <p className="text-3xl font-bold text-green-600">{results.afterScore || results.overallScore || '--'}</p>
                                <p className="text-xs text-[var(--text-muted)]">After</p>
                            </div>
                        </div>
                    )}

                    {/* Stats Grid */}
                    <div className="grid grid-cols-2 md:grid-cols-3 gap-3 mb-4">
                        {summary.total_improvements > 0 && (
                            <div className="bg-[var(--bg-secondary)] rounded-lg p-3 text-center">
                                <p className="text-2xl font-bold text-[var(--text-primary)]">{summary.total_improvements}</p>
                                <p className="text-xs text-[var(--text-muted)]">Total Improvements</p>
                            </div>
                        )}
                        {(summary.ats_keywords_added_count > 0 || (results.verifiedKeywordsAdded && results.verifiedKeywordsAdded.length > 0)) && (
                            <div className="bg-[var(--bg-secondary)] rounded-lg p-3 text-center">
                                <p className="text-2xl font-bold text-[#2563b8]">{results.verifiedKeywordsAdded?.length || summary.ats_keywords_added_count}</p>
                                <p className="text-xs text-[var(--text-muted)]">ATS Keywords</p>
                            </div>
                        )}
                        {summary.action_verbs_enhanced_count > 0 && (
                            <div className="bg-[var(--bg-secondary)] rounded-lg p-3 text-center">
                                <p className="text-2xl font-bold text-[#2563b8]">{summary.action_verbs_enhanced_count}</p>
                                <p className="text-xs text-[var(--text-muted)]">Power Verbs</p>
                            </div>
                        )}
                        {summary.grammar_fixes_count > 0 && (
                            <div className="bg-[var(--bg-secondary)] rounded-lg p-3 text-center">
                                <p className="text-2xl font-bold text-[#2563b8]">{summary.grammar_fixes_count}</p>
                                <p className="text-xs text-[var(--text-muted)]">Grammar Fixes</p>
                            </div>
                        )}
                        {summary.formatting_fixes_count > 0 && (
                            <div className="bg-[var(--bg-secondary)] rounded-lg p-3 text-center">
                                <p className="text-2xl font-bold text-[#2563b8]">{summary.formatting_fixes_count}</p>
                                <p className="text-xs text-[var(--text-muted)]">Formatting</p>
                            </div>
                        )}
                    </div>

                    {/* Top 3 Changes */}
                    {topChanges.length > 0 && (
                        <div>
                            <p className="text-sm font-medium text-[var(--text-secondary)] mb-2">Top Impactful Changes:</p>
                            <ul className="space-y-1">
                                {topChanges.map((change, idx) => (
                                    <li key={idx} className="text-sm text-[var(--text-secondary)] flex items-start gap-2">
                                        <span className="w-5 h-5 bg-[var(--bg-elevated)] text-[#2563b8] rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0">
                                            {idx + 1}
                                        </span>
                                        {change}
                                    </li>
                                ))}
                            </ul>
                        </div>
                    )}
                </div>
            );
        };

        return (
            <div className="space-y-6">
                {/* {renderSummary()} */}
                {renderContentImprovements()}
                {renderAtsKeywords()}
                {renderActionVerbs()}
                {renderGrammarFixes()}
                {renderFormattingImprovements()}
            </div>
        );
    };

    return (
        <div id="enhance-resume-section" className="py-12 px-4 bg-[var(--bg-secondary)] min-h-screen">
            <LoadingTipsOverlay isVisible={isAnalyzing} feature="enhance" />
            {toast && (
                <Toast
                    message={toast.message}
                    type={toast.type}
                    onClose={() => setToast(null)}
                />
            )}

            <div className="max-w-7xl mx-auto">
                {/* Header */}
                <div className="text-center mb-10">
                    <h2 className="text-3xl font-bold mb-3 text-[var(--text-primary)] flex items-center justify-center gap-3">
                        <Sparkles className="w-8 h-8 text-[#2563b8]" />
                        Enhance Your Resume
                    </h2>
                    <p className="text-secondary max-w-2xl mx-auto">
                        Upload your resume and let our AI improve it with better wording, ATS keywords,
                        and professional formatting while maintaining your original experience.
                    </p>
                </div>

                {/* Input Section */}
                {!showResults && (
                    <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-8 mb-8 max-w-2xl mx-auto">
                        <div className="space-y-6">
                            {/* Resume Upload */}
                            <div>
                                <label className="block text-sm font-medium mb-3 text-primary">
                                    Upload Your Resume (PDF/DOCX)
                                </label>
                                <div className="relative">
                                    <input
                                        type="file"
                                        accept=".pdf,.docx"
                                        onChange={handleFileChange}
                                        className="hidden"
                                        id="resume-upload"
                                    />
                                    <label
                                        htmlFor="resume-upload"
                                        className={`flex flex-col items-center justify-center w-full h-40 border-2 border-dashed rounded-xl cursor-pointer transition-all duration-200 ${resumeFile
                                            ? 'border-[#2563b8] bg-[var(--bg-elevated)]'
                                            : 'border-[var(--border-subtle)] hover:border-[#4a93db] hover:bg-[var(--bg-elevated)]'
                                            }`}
                                    >
                                        {resumeFile ? (
                                            <div className="flex flex-col items-center">
                                                <FileText className="w-10 h-10 text-[#2563b8] mb-2" />
                                                <span className="text-sm font-medium text-[#2563b8]">
                                                    {resumeFile.name}
                                                </span>
                                                <span className="text-xs text-[var(--text-muted)] mt-1">
                                                    Click to change file
                                                </span>
                                            </div>
                                        ) : (
                                            <div className="flex flex-col items-center">
                                                <Upload className="w-10 h-10 text-[var(--text-muted)] mb-2" />
                                                <span className="text-sm font-medium text-[var(--text-secondary)]">
                                                    Click to upload your resume
                                                </span>
                                                <span className="text-xs text-[var(--text-muted)] mt-1">
                                                    PDF or DOCX files only
                                                </span>
                                            </div>
                                        )}
                                    </label>
                                </div>
                            </div>

                            {/* Enhancement Mode Toggle */}
                            <div className="space-y-3">
                                <label className="block text-sm font-medium text-primary">
                                    Enhancement Mode
                                </label>
                                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                                    <button
                                        onClick={() => setEnhancementMode('full')}
                                        className={`flex items-start gap-3 p-4 rounded-xl border-2 transition-all duration-200 text-left ${
                                            enhancementMode === 'full'
                                                ? 'border-[#2563b8] bg-[var(--bg-elevated)] shadow-[#2563b8]/10'
                                                : 'border-[var(--border-subtle)] bg-[var(--bg-elevated)] hover:border-[#4a93db]/50 hover:bg-[var(--bg-elevated)]'
                                        }`}
                                    >
                                        <div className={`w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0 mt-0.5 ${
                                            enhancementMode === 'full' ? 'bg-[var(--bg-elevated)]' : 'bg-[var(--bg-elevated)]'
                                        }`}>
                                            <Wand2 className={`w-5 h-5 ${enhancementMode === 'full' ? 'text-[#2563b8]' : 'text-[var(--text-muted)]'}`} />
                                        </div>
                                        <div className="min-w-0">
                                            <p className={`text-sm font-semibold ${enhancementMode === 'full' ? 'text-[#2563b8]' : 'text-[var(--text-secondary)]'}`}>
                                                Full Enhancement
                                            </p>
                                            <p className="text-xs text-[var(--text-muted)] mt-1">
                                                Review clearer wording and relevant skills already supported by your resume.
                                            </p>
                                        </div>
                                    </button>
                                    <button
                                        onClick={() => setEnhancementMode('keywords_grammar')}
                                        className={`flex items-start gap-3 p-4 rounded-xl border-2 transition-all duration-200 text-left ${
                                            enhancementMode === 'keywords_grammar'
                                                ? 'border-[#1a9e60] bg-[var(--bg-elevated)] shadow-[#1a9e60]/10'
                                                : 'border-[var(--border-subtle)] bg-[var(--bg-elevated)] hover:border-[#1a9e60]/50 hover:bg-[var(--bg-elevated)]'
                                        }`}
                                    >
                                        <div className={`w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0 mt-0.5 ${
                                            enhancementMode === 'keywords_grammar' ? 'bg-[var(--bg-elevated)]' : 'bg-[var(--bg-elevated)]'
                                        }`}>
                                            <Wrench className={`w-5 h-5 ${enhancementMode === 'keywords_grammar' ? 'text-[#2563b8]' : 'text-[var(--text-muted)]'}`} />
                                        </div>
                                        <div className="min-w-0">
                                            <p className={`text-sm font-semibold ${enhancementMode === 'keywords_grammar' ? 'text-[#2563b8]' : 'text-[var(--text-secondary)]'}`}>
                                                Smart Keywords & Grammar
                                            </p>
                                            <p className="text-xs text-[var(--text-muted)] mt-1">
                                                Minimal changes — only inject missing keywords for skills you already possess and fix grammar issues. Preserves your original wording.
                                            </p>
                                        </div>
                                    </button>
                                </div>
                            </div>

                            {/* Error Message */}
                            {error && (
                                <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-red-600 text-sm">
                                    {error}
                                </div>
                            )}

                            {/* Enhance Button */}
                            <button
                                onClick={handleEnhance}
                                disabled={!resumeFile || isAnalyzing}
                                className="w-full py-4 px-6 btn-primary disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                            >
                                {isAnalyzing ? (
                                    <>
                                        <RefreshCw className="w-5 h-5 animate-spin" />
                                        Reviewing your resume…
                                    </>
                                ) : (
                                    <>
                                        <Sparkles className="w-5 h-5" />
                                        Enhance My Resume
                                    </>
                                )}
                            </button>

                            {/* Progress Bar */}
                            {isAnalyzing && (
                                <div className="w-full bg-[var(--bg-elevated)] rounded-full h-2">
                                    <div
                                        className="bg-gradient-to-r from-[#4a93db] to-[#2563b8] h-2 rounded-full transition-all duration-300"
                                        style={{ width: enhancementProgress === 100 ? '100%' : '35%' }}
                                    />
                                </div>
                            )}

                            {/* Features List */}
                            <div className="grid grid-cols-2 gap-4 pt-4 border-t border-[var(--border-subtle)]">
                                {[
                                    'ATS Keyword Optimization',
                                    'Grammar & Spelling Fixes',
                                    'Action Verb Enhancement',
                                    'Professional Formatting',
                                ].map((feature, idx) => (
                                    <div key={idx} className="flex items-center gap-2 text-sm text-[var(--text-secondary)]">
                                        <CheckCircle className="w-4 h-4 text-green-500" />
                                        {feature}
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>
                )}

                {/* Results Section */}
                {showResults && results && (
                    <div className="space-y-6">
                        {/* Detected Role & Keywords Info Bar */}
                        {(results.detectedRole || (results.verifiedKeywordsAdded && results.verifiedKeywordsAdded.length > 0)) && (
                            <div className="bg-[var(--bg-elevated)] rounded-xl border border-[var(--border-active)] p-4">
                                <div className="flex flex-wrap items-center gap-3 mb-2">
                                    <Search className="w-4 h-4 text-[#2563b8]" />
                                    <span className="text-sm font-semibold text-[#2563b8]">
                                        {results.detectedRole
                                            ? `Detected Role: ${results.detectedRole}`
                                            : 'Role-Based Enhancement'}
                                    </span>
                                    {results.verifiedKeywordsAdded && results.verifiedKeywordsAdded.length > 0 && (
                                        <span className="text-xs font-medium px-2 py-0.5 bg-green-100 text-green-700 rounded-full">
                                            {results.verifiedKeywordsAdded.length} ATS keywords added
                                        </span>
                                    )}
                                </div>
                                {results.verifiedKeywordsAdded && results.verifiedKeywordsAdded.length > 0 && (
                                    <div className="flex flex-wrap gap-1.5 mt-2">
                                        {results.verifiedKeywordsAdded.map((kw, idx) => (
                                            <span
                                                key={idx}
                                                className="px-2 py-0.5 rounded text-xs font-medium bg-green-100 text-green-700 border border-green-200"
                                            >
                                                ✓ {kw}
                                            </span>
                                        ))}
                                    </div>
                                )}
                            </div>
                        )}

                        {results.originalResume && (
                            <ResumeEditReview
                                original={results.originalResume}
                                edits={results.edits}
                                notice={results.notice}
                                onApply={setAcceptedResume}
                                showDownload={false}
                            />
                        )}
                        {/* Header & Tabs */}
                        <div className="bg-[var(--bg-secondary)] rounded-xl border border-[var(--border-subtle)] p-6">
                            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[var(--border-subtle)] pb-4 mb-4">
                                <h3 className="text-lg font-semibold text-[var(--text-primary)] flex items-center gap-2">
                                    <Sparkles className="w-5 h-5 text-[#2563b8]" />
                                    Review your enhancement
                                </h3>
                                <button
                                    onClick={() => setShowTemplateModal(true)}
                                    disabled={isDownloading}
                                    className="flex items-center gap-2 px-4 py-2 bg-[var(--bg-elevated)] text-[var(--text-secondary)] font-medium rounded-lg hover:bg-[var(--bg-elevated)] transition-all text-sm disabled:opacity-50"
                                >
                                    <Download className="w-4 h-4" />
                                    {isDownloading ? 'Preparing...' : 'Download Resume'}
                                </button>
                            </div>

                            {results.edits?.length > 0 && finalResume() === originalText && (
                                <p role="status" className="mb-4 text-sm text-amber-700">
                                    You haven't accepted any edits yet, so downloads and job search will use your original text. Accept the edits you want above.
                                </p>
                            )}

                            {leftOutLines.length > 0 && (
                                <div role="alert" className="mb-4 text-sm text-amber-700">
                                    <p>These lines didn't fit the template and are missing from your download:</p>
                                    <ul className="mt-1 list-disc pl-5">
                                        {leftOutLines.map((line, idx) => <li key={idx}>{line}</li>)}
                                    </ul>
                                </div>
                            )}

                            {/* View Toggle */}
                            <div className="flex justify-center">
                                <div className="inline-flex items-center bg-[var(--bg-elevated)] rounded-lg p-1">
                                    <button
                                        onClick={() => setActiveTab('comparison')}
                                        className={`px-4 py-2 text-sm font-medium rounded-md transition-all ${activeTab === 'comparison'
                                            ? 'bg-[var(--bg-secondary)] text-[#2563b8]'
                                            : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
                                            }`}
                                    >
                                        Side-by-Side Comparison
                                    </button>
                                    <button
                                        onClick={() => setActiveTab('improvements')}
                                        className={`px-4 py-2 text-sm font-medium rounded-md transition-all ${activeTab === 'improvements'
                                            ? 'bg-[var(--bg-secondary)] text-[#1a9e60]'
                                            : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
                                            }`}
                                    >
                                        Detailed Improvements
                                    </button>
                                </div>
                            </div>
                        </div>

                        {/* Content */}
                        {activeTab === 'comparison' ? renderComparison() : renderImprovements()}

                        {/* Action Buttons (At Bottom) */}
                        <div className="grid md:grid-cols-3 gap-4">
                            <button
                                onClick={handleReset}
                                className="flex flex-col items-center justify-center p-6 bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-xl hover:bg-[var(--bg-elevated)] hover:border-[var(--border-subtle)] transition-all group text-center h-full"
                            >
                                <div className="w-12 h-12 rounded-full bg-[var(--bg-elevated)] flex items-center justify-center mb-3 group-hover:scale-110 transition-transform">
                                    <RefreshCw className="w-6 h-6 text-[var(--text-secondary)]" />
                                </div>
                                <span className="font-semibold text-[var(--text-primary)] mb-1 text-lg">Enhance Another</span>
                                <span className="text-sm text-[var(--text-muted)]">Start over with a new file</span>
                            </button>

                            <button
                                onClick={handleSearchJobs}
                                className="flex flex-col items-center justify-center p-6 bg-gradient-to-br from-[var(--bg-secondary)] to-[var(--bg-elevated)] border border-[var(--border-active)] rounded-xl hover:transition-all group text-center h-full"
                            >
                                <div className="w-12 h-12 rounded-full bg-[var(--bg-elevated)] flex items-center justify-center mb-3 group-hover:scale-110 transition-transform">
                                    <Search className="w-6 h-6 text-[#2563b8]" />
                                </div>
                                <span className="font-semibold text-[var(--text-primary)] mb-1 text-lg">Detailed Job Search</span>
                                <span className="text-sm text-[var(--text-muted)]">Find jobs matching this resume</span>
                            </button>

                            <button
                                onClick={handleTailorResume}
                                className="flex flex-col items-center justify-center p-6 bg-gradient-to-br from-[var(--bg-secondary)] to-[var(--bg-elevated)] border border-[var(--border-active)] rounded-xl hover:transition-all group text-center h-full"
                            >
                                <div className="w-12 h-12 rounded-full bg-[var(--bg-elevated)] flex items-center justify-center mb-3 group-hover:scale-110 transition-transform">
                                    <ArrowRight className="w-6 h-6 text-[#2563b8]" />
                                </div>
                                <span className="font-semibold text-[var(--text-primary)] mb-1 text-lg">Tailor to Specific User</span>
                                <span className="text-sm text-[var(--text-muted)]">Customize for a job description</span>
                            </button>
                        </div>


                    </div>
                )}
            </div>
            <TemplateSelectionModal
                isOpen={showTemplateModal}
                onClose={() => setShowTemplateModal(false)}
                initialTemplate={selectedTemplate}
                onApplyTemplate={handleDownload}
                applyLabel="Download Resume"
                hint="Choose Save as PDF in the print window"
            />
        </div>
    );
};

export default EnhanceResume;