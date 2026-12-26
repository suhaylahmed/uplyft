import { useState, useEffect, useRef } from 'react';
import { RefreshCw, Check, Loader2 } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import ParsingPanel from './ParsingPanel';
import MatchScore from './MatchScore';
import SkillChips from './SkillChips';
import SkillsToLearn from './SkillsToLearn';
import InterviewQuestions from './InterviewQuestions';
import StarRStrategy from './StarRStrategy';
import { generateStarR } from '../api/interviewPrep';
import GapSuggestions from './GapSuggestions';
import ResumeEditReview from './ResumeEditReview';
import CoverLetterPreview from './CoverLetterPreview';
import SampleResumes from './SampleResumes';
import AtsKeywords from './AtsKeywords';
import Toast from './Toast';
import LoadingTipsOverlay from './LoadingTipsOverlay';
import { parseResumePDF, parseResumeDOCX, analyzeResumeContent } from '../lib/parseResume';
import { analyzeJobContent } from '../lib/parseJob';
import { analyzeResumeJob, tailorWithKeywords } from '../api/analyze';
import SkillSelectionModal from './SkillSelectionModal';
import { useAppStore, useTailorResumeFile } from '../store/useAppStore';

const DemoSection = ({ initialResumeFile, initialJobText, isLocked = false, lockMessage = 'Upgrade to access Tailor.' }) => {
    const navigate = useNavigate();
    // Use Zustand store for persistence
    const { file: resumeFile, setFile: setPersistedResumeFile, clearFile: clearPersistedResumeFile } = useTailorResumeFile();
    const persistedJobText = useAppStore((state) => state.tailorResume.jobText);
    const persistedResults = useAppStore((state) => state.tailorResume.results);
    const persistedShowResults = useAppStore((state) => state.tailorResume.showResults);
    const setTailorResumeJobText = useAppStore((state) => state.setTailorResumeJobText);
    const setTailorResumeResults = useAppStore((state) => state.setTailorResumeResults);
    const setTailorResumeShowResults = useAppStore((state) => state.setTailorResumeShowResults);
    const resetTailorResume = useAppStore((state) => state.resetTailorResume);

    const [jobText, setJobText] = useState(persistedJobText || '');
    const [isAnalyzing, setIsAnalyzing] = useState(false);
    const [resumeBullets, setResumeBullets] = useState([]);
    const [jobBullets, setJobBullets] = useState([]);
    const [results, setResults] = useState(persistedResults);
    const [showResults, setShowResults] = useState(persistedShowResults);
    const [error, setError] = useState('');
    const [toast, setToast] = useState(null);
    const [savedResumeId, setSavedResumeId] = useState(null);
    const hasAutoAnalyzed = useRef(false);
    const editReviewRef = useRef(null);
    const [interviewTab, setInterviewTab] = useState('questions');
    const [starrStrategies, setStarrStrategies] = useState(null);
    const [starrLoading, setStarrLoading] = useState(false);
    const [starrError, setStarrError] = useState('');
    const [showSkillModal, setShowSkillModal] = useState(false);
    const [keywordCategories, setKeywordCategories] = useState([]);
    const [isTailoring, setIsTailoring] = useState(false);
    const [phase1Results, setPhase1Results] = useState(null);

    const handleStarrGenerate = async () => {
        if (starrStrategies) {
            setInterviewTab('starr');
            return;
        }

        setStarrLoading(true);
        setStarrError('');
        setInterviewTab('starr');

        try {
            const questions = results.interviewQuestions.map(q => ({
                question: typeof q === 'string' ? q : q?.question || '',
                category: typeof q === 'string' ? 'General' : q?.category || 'General',
            }));

            const response = await generateStarR({
                questions,
                job_title: results.jobTitle || '',
                company: results.company || '',
                job_description_summary: results.jobDescription?.substring(0, 500) || '',
            });

            setStarrStrategies(response.strategies);
        } catch (err) {
            setStarrError(err.message || 'Failed to generate STAR+R strategies');
            setInterviewTab('questions');
        } finally {
            setStarrLoading(false);
        }
    };

    // Sync local state with persisted values and handle initial props
    useEffect(() => {
        // Priority: initial props > persisted values > defaults
        if (initialResumeFile) {
            setPersistedResumeFile(initialResumeFile);
        }

        if (initialJobText) {
            setJobText(initialJobText);
            setTailorResumeJobText(initialJobText);
        }

        // Restore persisted results
        if (persistedResults) {
            setResults(persistedResults);
        }
        if (persistedShowResults) {
            setShowResults(true);
        }
    }, []);

    useEffect(() => {
        if (initialResumeFile && initialJobText && !isLocked && !hasAutoAnalyzed.current) {
            hasAutoAnalyzed.current = true;
            handleAnalyze(initialResumeFile, initialJobText);
        }
    }, [initialResumeFile, initialJobText, isLocked]);

    const handleFileChange = async (e) => {
        const file = e.target.files[0];
        if (file) {
            const validTypes = [
                'application/pdf',
                'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            ];
            if (validTypes.includes(file.type)) {
                await setPersistedResumeFile(file);
                setError('');
                setSavedResumeId(null);
                setResults(null);
                setPhase1Results(null);
                setTailorResumeResults(null);
                setShowResults(false);
            } else {
                setError('Please upload a PDF or DOCX file');
            }
        }
    };

    const handleJobTextChange = (e) => {
        const newText = e.target.value;
        setJobText(newText);
        setTailorResumeJobText(newText);
        setResults(null);
        setPhase1Results(null);
        setTailorResumeResults(null);
        setShowResults(false);
    };

    const handleReset = () => {
        // Clear all inputs and outputs
        setJobText('');
        setResults(null);
        setShowResults(false);
        setResumeBullets([]);
        setJobBullets([]);
        setError('');
        setSavedResumeId(null);

        // Clear persisted data
        resetTailorResume();
    };

    const handleAnalyze = async (sourceFile = resumeFile, posting = jobText) => {
        if (isLocked) {
            setError(lockMessage);
            return;
        }

        if (!sourceFile) {
            setError('Please upload a resume');
            return;
        }

        if (!posting || !posting.trim()) {
            setError('Please provide a job description');
            return;
        }

        setError('');
        setIsAnalyzing(true);
        setShowResults(false);
        setResumeBullets([]);
        setJobBullets([]);
        setToast(null);

        try {
            // This only fills the parsing panel. The server reads the file itself.
            try {
                const parseInBrowser = sourceFile.type === 'application/pdf' ? parseResumePDF : parseResumeDOCX;
                setResumeBullets(analyzeResumeContent(await parseInBrowser(sourceFile)));
                setJobBullets(analyzeJobContent(posting));
            } catch (parseError) {
                console.warn('Parsing preview unavailable:', parseError);
            }

            const { data: apiResponse, warning } = await analyzeResumeJob(sourceFile, '', posting);
            if (warning) {
                setToast({ message: warning, type: 'warning' });
            }

            const backendResult = apiResponse.result || apiResponse;
            if (backendResult?.notice) setToast({ message: backendResult.notice, type: 'warning' });

            // Store saved resume ID if returned
            if (apiResponse.saved_resume_id) {
                setSavedResumeId(apiResponse.saved_resume_id);
            }

            // Phase 1 results
            const phase1Data = {
                matchScore: backendResult?.match_score ?? 0,
                matchedSkills: backendResult?.matched_skills || [],
                missingSkills: backendResult?.missing_skills || [],
                gapAnalysis: backendResult?.gap_analysis || null,
                atsKeywords: backendResult?.ats_keywords || [],
                originalResume: backendResult?.original_resume || '',
                requirements: backendResult?.requirements || [],
                edits: [],
                jobDescription: posting,
                coverLetter: backendResult?.cover_letter || '',
                interviewQuestions: backendResult?.interview_questions || [],
                sampleResumes: backendResult?.sample_resumes || [],
                skillsToLearn: [],
                jobTitle: apiResponse?.job_title || '',
                company: apiResponse?.company || '',
            };

            setPhase1Results(phase1Data);

            const categories = apiResponse?.keyword_categories || [];
            const supported = phase1Data.requirements.filter((term) => term.evidence).map((term) => term.keyword);
            if (supported.length) {
                categories.push({ category: 'supported', display_name: 'Evidence found', keywords: supported });
            }
            setKeywordCategories(categories);
            setResults(phase1Data);
            setShowResults(true);
            setTailorResumeResults(phase1Data);
            setTailorResumeShowResults(true);
            setShowSkillModal(true);
        } catch (err) {
            console.error('Analysis error:', err);
            const errorMessage = err.message || err.originalError?.response?.data?.detail || 'Please try again.';
            setError(errorMessage);
        } finally {
            setIsAnalyzing(false);
        }
    };

    const handleTailorWithKeywords = async ({ selectedKeywords, enhancementMode, examples }) => {
        if (isLocked || !resumeFile || !jobText) return;
        const original = phase1Results || results;
        setIsTailoring(true);
        setShowSkillModal(false);
        try {
            const { data } = await tailorWithKeywords(resumeFile, jobText, selectedKeywords, examples, enhancementMode);
            const reviewed = {
                ...original,
                // Edits point at lines of this text, so keep the two together.
                originalResume: data.result?.original_resume || original.originalResume,
                edits: data.result?.edits || [],
                notice: [
                    data.result?.notice,
                    ...(data.result?.keywords_skipped || []).map((term) => `${term.keyword}: ${term.reason}`),
                ].filter(Boolean).join(' '),
            };
            setResults(reviewed);
            setTailorResumeResults(reviewed);
            setTimeout(() => editReviewRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 100);
        } catch (error) {
            setToast({ message: error.message || 'Could not prepare the edits.', type: 'error' });
        } finally {
            setIsTailoring(false);
        }
    };

    const handleAutoSelectKeywords = () => (
        (phase1Results || results)?.requirements?.filter((term) => term.evidence).map((term) => term.keyword) || []
    );

    return (
        <div id="demo-section" className="w-full max-w-7xl mx-auto space-y-8">
            <SkillSelectionModal
                isOpen={showSkillModal}
                onClose={() => setShowSkillModal(false)}
                keywordCategories={keywordCategories}
                requirements={(phase1Results || results)?.requirements || []}
                onSubmit={handleTailorWithKeywords}
                onAutoSelect={handleAutoSelectKeywords}
                isSubmitting={isTailoring}
            />
            <LoadingTipsOverlay isVisible={isTailoring} feature="tailor" />
            <LoadingTipsOverlay isVisible={isAnalyzing} feature="tailor" />
            {toast && (
                <Toast
                    message={toast.message}
                    type={toast.type}
                    onClose={() => setToast(null)}
                />
            )}

            <div className="mb-8 text-center">
                <h2 className="text-3xl lg:text-4xl font-bold mb-4 text-primary flex items-center justify-center gap-3">
                    <RefreshCw className="w-8 h-8 text-[#2563b8]" />
                    Tailor Resume to Job Description
                </h2>
                <p className="text-[var(--text-muted)] text-lg max-w-2xl mx-auto">
                    Upload your resume and paste a job description to get personalized recommendations
                    and see how well your resume matches the job requirements.
                </p>
            </div>

            {isLocked && (
                <div className="rounded-2xl border border-[#f0d0b7] bg-[#fff6ef] p-5">
                    <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
                        <div>
                            <h3 className="text-lg font-semibold text-[#8f4a1d]">Tailor to JD is locked</h3>
                            <p className="mt-1 text-sm text-[#aa6232]">{lockMessage}</p>
                        </div>
                        <button
                            type="button"
                            onClick={() => navigate('/pricing')}
                            className="rounded-xl px-4 py-2 text-sm font-semibold text-white"
                            style={{ background: 'linear-gradient(135deg, #4a93db, #2563b8)' }}
                        >
                            View plans
                        </button>
                    </div>
                </div>
            )}

                {/* Input Section */}
                <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-8 mb-8">
                    <div className="grid md:grid-cols-2 gap-8">
                        {/* Resume Upload Section */}
                        <div>
                            <label className="block text-sm font-medium mb-3 text-[var(--text-primary)]">
                                Upload Resume (PDF/DOCX)
                            </label>
                            <div className="relative">
                                <input
                                    type="file"
                                    accept=".pdf,.docx"
                                    onChange={handleFileChange}
                                    className="hidden"
                                    id="resume-upload"
                                    disabled={isLocked}
                                />
                                <label
                                    htmlFor="resume-upload"
                                    className={`flex items-center justify-center w-full h-48 border-2 border-dashed border-[var(--border-subtle)] rounded-xl transition-all group ${
                                        isLocked
                                            ? 'cursor-not-allowed opacity-70'
                                            : 'cursor-pointer hover:border-[var(--border-active)] hover:bg-[var(--bg-elevated)]'
                                    }`}
                                >
                                    <div className="text-center">
                                        {resumeFile ? (
                                            <div className="flex flex-col items-center">
                                                <div className="w-12 h-12 rounded-full bg-[var(--bg-elevated)] flex items-center justify-center mb-3">
                                                    <Check className="w-6 h-6 text-[#1a9e60]" />
                                                </div>
                                                <p className="text-sm font-medium text-[var(--text-primary)]">{resumeFile.name}</p>
                                                <p className="text-xs text-[var(--text-muted)] mt-1">Click to change</p>
                                                <button
                                                    onClick={(e) => {
                                                        e.preventDefault();
                                                        e.stopPropagation();
                                                        clearPersistedResumeFile();
                                                    }}
                                                    className="text-xs text-red-500 hover:text-red-600 mt-2 underline"
                                                >
                                                    Remove file
                                                </button>
                                            </div>
                                        ) : (
                                            <div className="flex flex-col items-center">
                                                <div className="w-12 h-12 rounded-full bg-[var(--bg-elevated)] flex items-center justify-center mb-3 group-hover:bg-[var(--bg-elevated)] transition-colors">
                                                    <span className="text-[var(--text-muted)] text-2xl group-hover:text-[#2563b8] transition-colors">+</span>
                                                </div>
                                                <p className="text-sm font-medium text-[var(--text-muted)]">Upload Resume</p>
                                                <p className="text-xs text-[var(--text-muted)]">PDF or DOCX</p>
                                            </div>
                                        )}
                                    </div>
                                </label>
                            </div>
                        </div>

                        {/* Job Description Section */}
                        <div>
                            <label className="block text-sm font-medium mb-3 text-[var(--text-primary)]">
                                Job Description
                            </label>
                            <textarea
                                value={jobText}
                                onChange={handleJobTextChange}
                                placeholder="Paste the full job description here..."
                                disabled={isLocked}
                                className="w-full h-48 px-4 py-3 border border-[var(--border-subtle)] rounded-xl focus:outline-none focus:border-[#4a93db] focus:ring-2 focus:ring-[#4a93db]/20 resize-none transition-all text-[var(--text-primary)] placeholder:text-[var(--text-muted)]"
                            />
                        </div>
                    </div>

                    {error && (
                        <div className="mt-6 p-4 bg-red-50 border border-red-200 rounded-xl">
                            <p className="text-red-600 text-sm">{error}</p>
                        </div>
                    )}

                    <button
                        onClick={() => handleAnalyze()}
                        disabled={isAnalyzing || isLocked}
                        className="mt-6 w-full btn-primary py-4 text-lg disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
                    >
                        {isAnalyzing ? (
                            <span className="flex items-center justify-center gap-3">
                                <span className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                                Analyzing...
                            </span>
                        ) : isLocked ? (
                            'Upgrade to unlock Tailor'
                        ) : (
                            'Tailor Resume to Job'
                        )}
                    </button>
                </div>

                {/* Parsing Visualization */}
                {(resumeBullets.length > 0 || jobBullets.length > 0) && (
                    <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-8 mb-8">
                        <div className="grid md:grid-cols-2 gap-8">
                            <ParsingPanel
                                title="Resume Parsing"
                                bullets={resumeBullets}
                                isActive={true}
                            />
                            <div className="border-t md:border-t-0 md:border-l border-[var(--border-subtle)] pt-8 md:pt-0 md:pl-8">
                                <ParsingPanel
                                    title="Job Parsing"
                                    bullets={jobBullets}
                                    isActive={true}
                                />
                            </div>
                        </div>
                    </div>
                )}

                {/* Results Dashboard */}
                {showResults && results && (
                    <div className="space-y-6">
                        {/* Debug Info */}

                        {/* Match Score */}
                        <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-8">
                            <MatchScore score={results.matchScore} />
                            {results.originalResume && (
                                <button type="button" className="mt-3 text-sm font-semibold text-[#2563b8] hover:underline" onClick={() => {
                                    if (!keywordCategories.length && results.requirements?.length) {
                                        setKeywordCategories([{ category: 'posting', display_name: 'Job posting', keywords: results.requirements.map((term) => term.keyword) }]);
                                    }
                                    setShowSkillModal(true);
                                }}>Review keywords</button>
                            )}
                        </div>

                        {/* Skills */}
                        <div className="grid md:grid-cols-2 gap-6">
                            <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6">
                                <h3 className="text-xl font-semibold mb-4 text-[var(--text-primary)]">Matched Skills</h3>
                                <SkillChips skills={results.matchedSkills} type="matched" />
                            </div>
                            <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6">
                                <h3 className="text-xl font-semibold mb-4 text-[var(--text-primary)]">Missing Skills</h3>
                                <SkillChips skills={results.missingSkills} type="missing" />
                            </div>
                        </div>

                        {/* Skills to Learn */}
                        {results.skillsToLearn && results.skillsToLearn.length > 0 && (
                            <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6">
                                <h3 className="text-xl font-semibold mb-4 text-[var(--text-primary)]">Skills You Need to Learn</h3>
                                <SkillsToLearn skills={results.skillsToLearn} />
                            </div>
                        )}

                        {/* Gap Analysis */}
                        {results.gapAnalysis && (
                            <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6">
                                <GapSuggestions gapAnalysis={results.gapAnalysis} />
                            </div>
                        )}

                        {/* ATS Keywords */}
                        {results.atsKeywords && results.atsKeywords.length > 0 && (
                            <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6">
                                <AtsKeywords keywords={results.atsKeywords} />
                            </div>
                        )}

                        {/* Resume & Cover Letter */}
                        <div ref={editReviewRef} className="grid lg:grid-cols-2 gap-6 scroll-mt-24">
                            {results.originalResume && (
                                <ResumeEditReview
                                    original={results.originalResume}
                                    edits={results.edits}
                                    requirements={results.requirements}
                                    notice={results.notice}
                                />
                            )}
                            {results.coverLetter && (
                                <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6">
                                    <CoverLetterPreview
                                        coverLetter={results.coverLetter}
                                        jobTitle={results.jobTitle}
                                        company={results.company}
                                        savedResumeId={savedResumeId}
                                    />
                                </div>
                            )}
                        </div>

                        {/* Interview Prep */}
                        {results.interviewQuestions && results.interviewQuestions.length > 0 && (
                            <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6">
                                <div className="flex items-center justify-between mb-4">
                                    <h3 className="text-xl font-semibold text-[var(--text-primary)]">Interview Prep</h3>
                                    <div className="flex bg-[var(--bg-elevated)] rounded-lg p-0.5">
                                        <button
                                            onClick={() => setInterviewTab('questions')}
                                            className={`px-3 py-1.5 text-xs font-medium rounded-md transition-all ${
                                                interviewTab === 'questions'
                                                    ? 'bg-[var(--bg-secondary)] text-[var(--text-primary)] shadow-sm'
                                                    : 'text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
                                            }`}
                                        >
                                            Interview Questions
                                        </button>
                                        <button
                                            onClick={handleStarrGenerate}
                                            className={`px-3 py-1.5 text-xs font-medium rounded-md transition-all ${
                                                interviewTab === 'starr'
                                                    ? 'bg-[var(--bg-secondary)] text-[var(--text-primary)] shadow-sm'
                                                    : 'text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
                                            }`}
                                        >
                                            STAR+R Strategy
                                        </button>
                                    </div>
                                </div>

                                {interviewTab === 'questions' && (
                                    <InterviewQuestions questions={results.interviewQuestions} />
                                )}

                                {interviewTab === 'starr' && starrLoading && (
                                    <div className="flex flex-col items-center py-10 gap-3">
                                        <Loader2 className="w-6 h-6 text-[var(--accent-primary)] animate-spin" />
                                        <p className="text-sm text-[var(--text-muted)]">Generating STAR+R strategies...</p>
                                    </div>
                                )}

                                {interviewTab === 'starr' && starrError && (
                                    <p className="text-sm text-red-500 py-4">{starrError}</p>
                                )}

                                {interviewTab === 'starr' && !starrLoading && starrStrategies && (
                                    <StarRStrategy strategies={starrStrategies} />
                                )}
                            </div>
                        )}

                        {/* Sample Resumes */}
                        {results.sampleResumes && results.sampleResumes.length > 0 && (
                            <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6">
                                <SampleResumes samples={results.sampleResumes} />
                            </div>
                        )}

                        {/* Tailor Another Resume Button */}
                        <div className="flex justify-center pt-4">
                            <button
                                onClick={handleReset}
                                className="flex items-center gap-2 px-6 py-3 bg-[var(--bg-secondary)] border-2 border-[var(--border-active)] text-[#2563b8] rounded-xl font-medium hover:bg-[var(--bg-elevated)] hover:border-[var(--border-active)] transition-all duration-300"
                            >
                                <RefreshCw className="w-5 h-5" />
                                Tailor Another Resume
                            </button>
                        </div>
                    </div>
                )}
        </div>
    );
};

export default DemoSection;
