import { useState, useEffect, useRef } from 'react';
import { Star, Award, FileText, TrendingUp, AlertCircle, CheckCircle, Lightbulb, Target, Zap, Briefcase, BarChart3, Check, AlertTriangle, BookOpen, Shield, Layers, X, ArrowLeft, ArrowRight, Code, Wrench, Landmark, Palette, Stethoscope, GraduationCap, Cpu, PenTool, Rocket, ChevronDown, ChevronUp, Info, LayoutList } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import Toast from './Toast';
import MarkdownRenderer from './MarkdownRenderer';
import { parseResumePDF, parseResumeDOCX } from '../lib/parseResume';
import { useAppStore, useResumeRatingFile, useEnhanceResumeFile } from '../store/useAppStore';
import { API_BASE_URL, fetchWithRetry, reportCreditCharge } from '../api/client';
import { CATEGORIES, CATEGORY_TO_INDUSTRY_KEY } from '../config/categories';

const TABS = [
    { id: 'overview', label: 'Score Overview', icon: BarChart3 },
    { id: 'keywords', label: 'Missing Keywords', icon: Target },
    { id: 'career', label: 'Career Insights', icon: TrendingUp },
    { id: 'certifications', label: 'Certifications', icon: Award },
    { id: 'strategy', label: 'Adaptation Strategy', icon: Shield },
    { id: 'growth', label: 'AI Tools & Growth', icon: Rocket },
];

const ResumeRating = () => {
    const navigate = useNavigate();

    // Use Zustand store for persistence
    const { file: resumeFile, setFile: setPersistedResumeFile, clearFile: clearPersistedResumeFile } = useResumeRatingFile();
    const persistedResults = useAppStore((state) => state.resumeRating.results);
    const persistedShowResults = useAppStore((state) => state.resumeRating.showResults);
    const persistedAiInsights = useAppStore((state) => state.resumeRating.aiInsights);
    const setResumeRatingResults = useAppStore((state) => state.setResumeRatingResults);
    const clearResumeRatingResults = useAppStore((state) => state.clearResumeRatingResults);
    const setResumeRatingShowResults = useAppStore((state) => state.setResumeRatingShowResults);
    const clearResumeRatingShowResults = useAppStore((state) => state.clearResumeRatingShowResults);
    const setResumeRatingAiInsights = useAppStore((state) => state.setResumeRatingAiInsights);
    const clearResumeRatingAiInsights = useAppStore((state) => state.clearResumeRatingAiInsights);
    const resetResumeRating = useAppStore((state) => state.resetResumeRating);

    // Enhance Resume store actions
    const { setFile: setEnhanceResumeFile } = useEnhanceResumeFile();
    const setEnhanceResumeRatingContext = useAppStore((state) => state.setEnhanceResumeRatingContext);

    const [isAnalyzing, setIsAnalyzing] = useState(false);
    const [results, setResults] = useState(persistedResults);
    const [showResults, setShowResults] = useState(persistedShowResults);
    const [error, setError] = useState('');
    const [toast, setToast] = useState(null);
    const [saveOriginal, setSaveOriginal] = useState(false);
    const resultsRef = useRef(null);
    const [revealedSections, setRevealedSections] = useState({});

    // Tab state
    const [activeTab, setActiveTab] = useState('overview');

    // AI Insights state (lazy-loaded or persisted)
    const [aiInsights, setAiInsights] = useState(persistedAiInsights || null);
    const [aiInsightsLoading, setAiInsightsLoading] = useState(false);
    const [aiInsightsError, setAiInsightsError] = useState('');
    const [resumeTextCache, setResumeTextCache] = useState('');

    // Pre-analysis popup state
    const [showRatingModal, setShowRatingModal] = useState(false);
    const [ratingStep, setRatingStep] = useState(1); // 1: Category, 2: Field, 3: Experience
    const [ratingCategory, setRatingCategory] = useState('');
    const [ratingField, setRatingField] = useState('');
    const [ratingExperience, setRatingExperience] = useState('');

    // Auto-scroll to center of webpage when popup opens
    useEffect(() => {
        if (showRatingModal) {
            const pageCenter = (document.documentElement.scrollHeight - window.innerHeight) / 2;
            window.scrollTo({
                top: pageCenter,
                behavior: 'auto'
            });
        }
    }, [showRatingModal]);

    // Sync local state with persisted results on mount
    useEffect(() => {
        if (persistedResults) {
            setResults(persistedResults);
        }
        if (persistedShowResults) {
            setShowResults(true);
            setRevealedSections({
                overallScore: true,
                categoryScores: true,
                sectionScores: true,
                keywordsAnalysis: true,
                strengthsWeaknesses: true,
                suggestions: true,
                grammarErrors: true,
            });
            if (persistedAiInsights) {
                setAiInsights(persistedAiInsights);
            }
        }
    }, [persistedResults, persistedShowResults, persistedAiInsights]);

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
            } else {
                setError('Please upload a PDF or DOCX file');
            }
        }
    };

    const handleReset = () => {
        setResults(null);
        setShowResults(false);
        setError('');
        setRevealedSections({});
        setActiveTab('overview');
        setAiInsights(null);
        clearResumeRatingAiInsights();
        setAiInsightsError('');
        setResumeTextCache('');

        resetResumeRating();
    };

    // Open the pre-analysis popup when "Rate Resume" is clicked
    const handleRateClick = () => {
        if (!resumeFile) {
            setError('Please upload a resume');
            return;
        }
        setRatingStep(1);
        setRatingCategory('');
        setRatingField('');
        setRatingExperience('');
        setShowRatingModal(true);
    };

    // Called when user confirms the rating modal
    const handleRatingModalSubmit = () => {
        const role = ratingField;
        const industry = CATEGORY_TO_INDUSTRY_KEY[ratingCategory] || ratingCategory;
        setShowRatingModal(false);
        handleAnalyze({
            targetRole: role,
            targetIndustry: industry,
            targetExperience: ratingExperience,
        });
    };

    // Auto-advance: move to next step after user selects an option
    useEffect(() => {
        if (showRatingModal && ratingStep === 1 && ratingCategory) {
            const t = setTimeout(() => setRatingStep(2), 400);
            return () => clearTimeout(t);
        }
    }, [ratingCategory]);

    useEffect(() => {
        if (showRatingModal && ratingStep === 2 && ratingField) {
            const t = setTimeout(() => setRatingStep(3), 400);
            return () => clearTimeout(t);
        }
    }, [ratingField]);

    useEffect(() => {
        if (showRatingModal && ratingStep === 3 && ratingExperience) {
            const t = setTimeout(() => handleRatingModalSubmit(), 400);
            return () => clearTimeout(t);
        }
    }, [ratingExperience]);

    const handleAnalyze = async (context = {}) => {
        if (!resumeFile) {
            setError('Please upload a resume');
            return;
        }

        setError('');
        setIsAnalyzing(true);
        setShowResults(false);
        setToast(null);
        setAiInsights(null);
        setAiInsightsError('');
        setActiveTab('overview');

        try {
            let resumeTextContent = '';
            if (resumeFile.type === 'application/pdf') {
                resumeTextContent = await parseResumePDF(resumeFile);
            } else {
                resumeTextContent = await parseResumeDOCX(resumeFile);
            }

            // Cache resume text for AI insights calls
            setResumeTextCache(resumeTextContent);

            const detectRoleHint = (text) => {
                const normalized = String(text || '').toLowerCase();
                if (!normalized) return '';
                const resumeHead = normalized.split('\n').slice(0, 80).join('\n');

                const rolePatterns = [
                    { role: 'Software Engineer', patterns: [/\b(software engineer|software developer|full[-\s]?stack|frontend developer|backend developer|web developer|mobile developer)\b/gi, /\b(api|microservices|backend|frontend|react|node\.?js|java|javascript|typescript)\b/gi] },
                    { role: 'Data Scientist', patterns: [/\b(data scientist|senior data scientist|machine learning scientist|research scientist)\b/gi, /\b(scikit-learn|pytorch|tensorflow|feature engineering|statistical modeling|ml model|deep learning)\b/gi] },
                    { role: 'Machine Learning Engineer', patterns: [/\b(machine learning engineer|ml engineer|ai engineer|ai\/ml engineer|mlops engineer)\b/gi, /\b(model deployment|inference|feature store|mlops|model training)\b/gi] },
                    { role: 'Data Analyst', patterns: [/\b(data analyst|business analyst|bi analyst|analytics engineer)\b/gi, /\b(tableau|power bi|dashboard|data visualization|sql|reporting)\b/gi] },
                    { role: 'Data Engineer', patterns: [/\b(data engineer|etl developer|data platform)\b/gi, /\b(airflow|spark|kafka|data pipeline|data warehouse|snowflake|redshift)\b/gi] },
                    { role: 'DevOps Engineer', patterns: [/\b(devops engineer|site reliability engineer|sre|platform engineer)\b/gi, /\b(kubernetes|terraform|ci\/cd|infrastructure as code|docker|ansible)\b/gi] },
                    { role: 'Cloud Engineer', patterns: [/\b(cloud engineer|cloud architect|solutions architect)\b/gi, /\b(aws|azure|gcp|cloud infrastructure|cloudformation)\b/gi] },
                    { role: 'Creative Designer', patterns: [/\b(creative designer|ui\/ux designer|ux\/ui designer|ui designer|ux designer|product designer|graphic designer|visual designer|brand designer|art director|interaction designer|motion designer|web designer)\b/gi, /\b(wireframe|prototype|design system|usability|user research|figma|typography|branding|photoshop|illustrator|indesign|motion graphics|after effects)\b/gi] },
                    { role: 'Product Manager', patterns: [/\b(product manager|product owner|program manager)\b/gi, /\b(roadmap|stakeholder|agile|user research|jira|product strategy)\b/gi] },
                    { role: 'Project Manager', patterns: [/\b(project manager|scrum master|delivery manager)\b/gi, /\b(pmp|gantt|project planning|risk management|waterfall|prince2)\b/gi] },
                    { role: 'Cybersecurity Analyst', patterns: [/\b(cybersecurity analyst|security engineer|information security|penetration tester)\b/gi, /\b(siem|vulnerability|firewall|incident response|soc|nist)\b/gi] },
                    { role: 'QA Engineer', patterns: [/\b(qa engineer|quality assurance|test engineer|sdet)\b/gi, /\b(selenium|test automation|cypress|jest|unit test|regression)\b/gi] },
                    { role: 'Financial Analyst', patterns: [/\b(financial analyst|investment banker|portfolio manager|accountant|cpa)\b/gi, /\b(financial modeling|valuation|bloomberg|excel|forecasting|gaap)\b/gi] },
                    { role: 'Marketing Manager', patterns: [/\b(marketing manager|digital marketing|content strategist|seo specialist)\b/gi, /\b(seo|sem|google analytics|campaign|social media|content marketing)\b/gi] },
                    { role: 'Sales Manager', patterns: [/\b(sales manager|account executive|business development)\b/gi, /\b(salesforce|crm|pipeline|quota|revenue|b2b|b2c)\b/gi] },
                    { role: 'HR Manager', patterns: [/\b(hr manager|human resources|talent acquisition|recruiter)\b/gi, /\b(onboarding|performance management|hris|compensation|benefits)\b/gi] },
                    { role: 'Mechanical Engineer', patterns: [/\b(mechanical engineer|design engineer|manufacturing engineer)\b/gi, /\b(solidworks|autocad|cad|fea|thermodynamics|cnc)\b/gi] },
                    { role: 'Civil Engineer', patterns: [/\b(civil engineer|structural engineer|construction manager)\b/gi, /\b(autocad|revit|structural analysis|geotechnical|surveying)\b/gi] },
                    { role: 'Registered Nurse', patterns: [/\b(registered nurse|nurse practitioner|rn|lpn|clinical nurse)\b/gi, /\b(patient care|ehr|medication|triage|nursing|hipaa)\b/gi] },
                    { role: 'Teacher', patterns: [/\b(teacher|professor|instructor|educator|curriculum developer)\b/gi, /\b(lesson plan|classroom|pedagogy|student|curriculum|assessment)\b/gi] },
                    { role: 'Lawyer', patterns: [/\b(lawyer|attorney|legal counsel|paralegal|associate attorney)\b/gi, /\b(litigation|contract|compliance|legal research|bar exam|case law)\b/gi] },
                ];

                const explicitTitleLine = (() => {
                    const match = normalized.match(/(?:^|\n)\s*(?:current\s+)?(?:role|title|position)\s*[:\-]\s*([^\n]+)/i);
                    return match ? match[1] : '';
                })();

                let bestRole = '';
                let bestScore = 0;

                for (const candidate of rolePatterns) {
                    const textScore = candidate.patterns.reduce(
                        (sum, pattern) => sum + ((normalized.match(pattern) || []).length),
                        0
                    );
                    const headScore = candidate.patterns.reduce(
                        (sum, pattern) => sum + ((resumeHead.match(pattern) || []).length),
                        0
                    );
                    const explicitBoost = explicitTitleLine && candidate.patterns.some((pattern) => new RegExp(pattern.source, 'i').test(explicitTitleLine))
                        ? 4
                        : 0;
                    const score = textScore + headScore * 2 + explicitBoost;

                    if (score > bestScore) {
                        bestScore = score;
                        bestRole = candidate.role;
                    }
                }

                return bestScore >= 2 ? bestRole : '';
            };

            const roleHint = context.targetRole || detectRoleHint(resumeTextContent);

            // Call backend API for resume rating
            const formData = new FormData();
            formData.append('resume_file', resumeFile);
            if (context.targetRole) formData.append('target_role', context.targetRole);
            else if (roleHint) formData.append('role_hint', roleHint);
            if (context.targetIndustry) {
                formData.append('target_industry', context.targetIndustry);
            }
            if (context.targetExperience) {
                formData.append('target_experience', context.targetExperience);
            }

            const authToken = localStorage.getItem('authToken');
            if (authToken && saveOriginal) {
                formData.append('save_resume', 'true');
                formData.append('resume_name', resumeFile.name);
            }


            const baseUrl = API_BASE_URL;

            // Allow enough time for source-backed market research + AI analysis
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 180000); // 180 second timeout
            const headers = {};
            if (authToken) {
                headers['Authorization'] = `Bearer ${authToken}`;
            }

            const response = await fetchWithRetry(`${baseUrl}/analyze/rate-resume`, {
                method: 'POST',
                body: formData,
                headers,
                signal: controller.signal,
            });

            clearTimeout(timeoutId);

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                const errorMessage = errorData.detail || errorData.error || 'Failed to analyze resume';
                throw new Error(errorMessage);
            }

            const data = await response.json();

            const safeResults = {
                overallScore: data.result?.overall_score ?? 0,
                fingerprint: data.resume_fingerprint || '',
                targetRole: context.targetRole || data.result?.market_trends?.inferred_role || '',
                targetIndustry: context.targetIndustry || '',
                grade: data.result?.grade || '',
                verdict: data.result?.verdict || '',
                atsScore: data.result?.ats_score ?? 0,
                contentScore: data.result?.content_score ?? 0,
                skillsScore: data.result?.skills_score ?? 0,
                strengths: data.result?.strengths || [],
                weaknesses: data.result?.weaknesses || [],
                suggestions: data.result?.suggestions || [],
                grammarErrors: data.result?.grammar_errors || [],
                marketTrends: data.result?.market_trends || {},
                keywordsAnalysis: data.result?.keywords_analysis || null,
                projectsEvaluation: data.result?.projects_evaluation || null,
                growthRecommendations: data.result?.growth_recommendations || null,
                contentCriteria: data.result?.content_criteria || null,
                contentOverallFeedback: data.result?.content_overall_feedback || null,
                contentTopPriorities: data.result?.content_top_priorities || null,
            };

            setResults(safeResults);
            setShowResults(true);
            setResumeRatingResults(safeResults);
            setResumeRatingShowResults(true);

            reportCreditCharge(response.headers.get('x-credits-charged'));

            // Track review count for dashboard
            try {
                const count = parseInt(localStorage.getItem('uplyft-reviews-count') || '0');
                localStorage.setItem('uplyft-reviews-count', String(count + 1));
            } catch { /* ignore */ }

            setTimeout(() => {
                if (resultsRef.current) {
                    resultsRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
                }
            }, 100);

            setRevealedSections({});
            // Faster staggered reveals for better UX
            const sections = [
                { key: 'overallScore', delay: 100 },
                { key: 'categoryScores', delay: 250 },
                { key: 'sectionScores', delay: 400 },
                { key: 'keywordsAnalysis', delay: 550 },
                { key: 'strengthsWeaknesses', delay: 700 },
                { key: 'suggestions', delay: 850 },
                { key: 'grammarErrors', delay: 1000 },
            ];

            sections.forEach(({ key, delay }) => {
                setTimeout(() => {
                    setRevealedSections(prev => ({ ...prev, [key]: true }));
                }, delay);
            });

        } catch (err) {
            console.error('Analysis error:', err);
            let errorMessage = 'Please try again.';

            if (err.name === 'AbortError') {
                errorMessage = 'Request timed out. The analysis is taking longer than expected. Please try with a smaller file or try again later.';
            } else if (err.message) {
                errorMessage = err.message;
            }

            setError(`Analysis failed: ${errorMessage}`);
        } finally {
            setIsAnalyzing(false);
        }
    };

    // Fetch AI insights (lazy, called when user clicks a non-overview tab)
    const fetchAiInsights = async () => {
        if (aiInsights || aiInsightsLoading) return;

        setAiInsightsLoading(true);
        setAiInsightsError('');

        try {
            const inferredRole = results?.marketTrends?.inferred_role || results?.marketTrends?.role || '';
            const formData = new FormData();
            formData.append('resume_text', resumeTextCache);
            formData.append('inferred_role', inferredRole);

            const authToken = localStorage.getItem('authToken');
            const headers = {};
            if (authToken) {
                headers['Authorization'] = `Bearer ${authToken}`;
            }

            const response = await fetchWithRetry(`${API_BASE_URL}/analyze/ai-insights`, {
                method: 'POST',
                body: formData,
                headers,
            });

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.detail || 'Failed to fetch AI insights');
            }

            const data = await response.json();
            setAiInsights(data.insights || {});
            setResumeRatingAiInsights(data.insights || {});
        } catch (err) {
            console.error('AI insights error:', err);
            setAiInsightsError(err.message || 'Failed to load AI insights');
        } finally {
            setAiInsightsLoading(false);
        }
    };

    // Handle tab click — trigger AI insights fetch for tabs that need LLM data
    const handleTabClick = (tabId) => {
        setActiveTab(tabId);
        // Keywords tab is now fully deterministic — no AI insights needed
        if (tabId !== 'overview' && tabId !== 'keywords' && tabId !== 'growth' && !aiInsights && !aiInsightsLoading) {
            fetchAiInsights();
        }
    };

    const getScoreColor = (score) => {
        if (score >= 80) return 'text-green-500';
        if (score >= 60) return 'text-yellow-500';
        return 'text-red-500';
    };

    const getScoreBg = (score) => {
        if (score >= 80) return 'bg-green-500';
        if (score >= 60) return 'bg-yellow-500';
        return 'bg-red-500';
    };

    const getScoreLabel = (score) => {
        if (score >= 90) return 'Excellent';
        if (score >= 80) return 'Very Good';
        if (score >= 70) return 'Good';
        if (score >= 60) return 'Fair';
        if (score >= 50) return 'Needs Improvement';
        return 'Poor';
    };

    const getPriorityColor = (priority) => {
        const p = (priority || '').toLowerCase();
        if (p === 'critical' || p === 'essential' || p === 'immediate') return 'bg-red-100 text-red-700 border-red-200';
        if (p === 'high' || p === 'highly recommended' || p === 'short-term') return 'bg-amber-50 text-amber-700 border-amber-200';
        if (p === 'medium' || p === 'nice to have' || p === 'medium-term') return 'bg-yellow-100 text-yellow-700 border-yellow-200';
        return 'bg-[#eef7fb] text-[#4a93db] border-[rgba(74,147,219,0.15)]';
    };

    // ── Helper Handlers ──
    const handleFixGrammar = async () => {
        if (resumeFile) {
            await setEnhanceResumeFile(resumeFile);
        }
        setEnhanceResumeRatingContext({
            fingerprint: results?.fingerprint,
            role: results?.targetRole || results?.marketTrends?.inferred_role,
            industry: results?.targetIndustry,
        });
        navigate('/enhance-resume');
    };

    // ── AI Tab Loading Spinner ──
    const AILoadingSpinner = () => (
        <div className="flex flex-col items-center justify-center py-16">
            <div className="w-12 h-12 border-3 border-[var(--border-subtle)] border-t-[#4a93db] rounded-full animate-spin mb-4" />
            <p className="text-secondary text-sm font-medium">Generating AI-powered insights...</p>
            <p className="text-muted text-xs mt-1">This may take 5-10 seconds</p>
        </div>
    );

    // ── AI Tab Error State ──
    const AIErrorState = ({ onRetry }) => (
        <div className="p-6 bg-red-50 border border-red-200 rounded-xl text-center">
            <AlertCircle className="w-8 h-8 text-red-400 mx-auto mb-3" />
            <p className="text-red-700 font-medium text-sm">{aiInsightsError}</p>
            <button onClick={onRetry} className="mt-4 px-4 py-2 bg-red-100 text-red-700 rounded-lg text-sm font-medium hover:bg-red-200 transition-colors">
                Try Again
            </button>
        </div>
    );

    // ── Tab Content Renderers ──

    const renderOverviewTab = () => (
        <div className="space-y-6">
            {/* Overall Score */}
            <div className={`bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-8 transition-all duration-700 ${revealedSections.overallScore ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
                <div className="flex flex-col md:flex-row items-center gap-8">
                    <div className="relative">
                        <svg className="transform -rotate-90 w-48 h-48">
                            <circle cx="96" cy="96" r="90" stroke="#F0F0F0" strokeWidth="12" fill="none" />
                            <circle
                                cx="96"
                                cy="96"
                                r="90"
                                stroke="url(#ratingGradient)"
                                strokeWidth="12"
                                fill="none"
                                strokeDasharray={2 * Math.PI * 90}
                                strokeDashoffset={2 * Math.PI * 90 - (results.overallScore / 100) * 2 * Math.PI * 90}
                                strokeLinecap="round"
                                className="transition-all duration-1000"
                            />
                            <defs>
                                <linearGradient id="ratingGradient" x1="0%" y1="0%" x2="100%" y2="100%">
                                    <stop offset="0%" stopColor="#4a93db" />
                                    <stop offset="100%" stopColor="#2563b8" />
                                </linearGradient>
                            </defs>
                        </svg>
                        <div className="absolute inset-0 flex items-center justify-center">
                            <div className="text-center">
                                <div className={`text-5xl font-bold ${getScoreColor(results.overallScore)}`}>
                                    {results.overallScore}%
                                </div>
                                <div className="text-sm text-muted">Overall Score</div>
                            </div>
                        </div>
                    </div>
                    <div className="flex-1 text-center md:text-left">
                        <h3 className="text-2xl font-bold text-primary mb-2">
                            {getScoreLabel(results.overallScore)}
                        </h3>
                        <p className="text-secondary mb-4">
                            This review combines role benchmark coverage, writing quality, and how clearly you present your skills.
                        </p>
                        <div className="flex flex-wrap gap-2 justify-center md:justify-start">
                            <span className={`px-3 py-1 rounded-full text-sm font-medium ${getScoreBg(results.overallScore)} text-white`}>
                                {results.overallScore >= 80 ? 'Strong Draft' : results.overallScore >= 60 ? 'Needs Polish' : 'Major Updates Needed'}
                            </span>
                            {results.marketTrends?.inferred_role && (
                                <span className="px-3 py-1 rounded-full text-sm font-medium bg-[var(--bg-elevated)] text-[#2563b8] flex items-center gap-1.5">
                                    <Briefcase className="w-3.5 h-3.5" />
                                    {results.marketTrends.inferred_role}
                                </span>
                            )}
                            {results.marketTrends?.experience_level && (
                                <span className="px-3 py-1 rounded-full text-sm font-medium bg-[var(--bg-elevated)] text-[#2563b8] flex items-center gap-1.5">
                                    <Layers className="w-3.5 h-3.5" />
                                    {results.marketTrends.experience_level}
                                </span>
                            )}
                        </div>
                    </div>
                </div>
            </div>

            {/* Category Scores */}
            <div className={`grid md:grid-cols-2 ${results?.projectsEvaluation?.has_projects ? 'lg:grid-cols-3' : ''} gap-4 transition-all duration-700 ${revealedSections.categoryScores ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
                {results.keywordsAnalysis?.evidence?.length > 0
                    ? <ScoreCard title="Role benchmark coverage" score={results.atsScore} icon={<Target className="w-5 h-5" />} description="Distinct benchmark terms supported by the resume" />
                    : <p className="rounded-xl border border-[var(--border-subtle)] p-5 text-sm text-secondary">Role benchmark coverage is unavailable for this review.</p>}
                <ScoreCard title="Content Quality" score={results.contentScore} icon={<FileText className="w-5 h-5" />} description="Strength of your experience descriptions and achievements" />
                {results?.projectsEvaluation?.has_projects && (
                    <ScoreCard title="Projects Quality" score={results.projectsEvaluation.projects_score} icon={<Briefcase className="w-5 h-5" />} description="Technical quality and complexity of your listed projects" />
                )}
            </div>

            {/* Content Criteria Breakdown (Expandable) */}
            {results.contentCriteria && (
                <ContentCriteriaBreakdown
                    criteria={results.contentCriteria}
                    overallFeedback={results.contentOverallFeedback}
                    topPriorities={results.contentTopPriorities}
                    revealed={revealedSections.categoryScores}
                />
            )}

            {/* Keywords Analysis Summary */}
            {results.keywordsAnalysis && (
                <div className={`bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-6 transition-all duration-700 ${revealedSections.keywordsAnalysis ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
                    <h3 className="text-xl font-semibold mb-4 text-primary flex items-center gap-2">
                        <Target className="w-5 h-5 text-[#475569]" />
                        Keywords Analysis
                    </h3>
                    {results.keywordsAnalysis.keyword_pool === 'default' ? (
                        <div className="bg-[var(--bg-elevated)] border border-[var(--border-subtle)] rounded-xl px-5 py-4">
                            <p className="text-sm text-secondary flex items-center gap-2">
                                <Info className="w-4 h-4 text-[var(--text-muted)] flex-shrink-0" />
                                No role benchmark is available for this review.
                            </p>
                        </div>
                    ) : (
                    <div>
                        <h4 className="text-sm font-medium text-green-600 mb-2 flex items-center gap-1">
                            <CheckCircle className="w-4 h-4" />
                            Present Keywords ({(results.keywordsAnalysis.present || []).length})
                        </h4>
                        <div className="flex flex-wrap gap-2 max-h-64 overflow-y-auto pr-1">
                            {(results.keywordsAnalysis.present || []).length > 0 ? (
                                (results.keywordsAnalysis.present || []).map((keyword, idx) => (
                                    <span key={idx} className={`px-3 py-1 rounded-full text-sm flex items-center gap-1 ${keyword.strength === 'Strong' ? 'bg-green-100 text-green-800' : 'bg-green-50 text-green-700'}`} title={keyword.category || ''}>
                                        {keyword.keyword || keyword}
                                        {keyword.strength === 'Strong' && <Check className="w-3 h-3" />}
                                    </span>
                                ))
                            ) : (
                                <p className="text-sm text-muted">No parsed keywords were detected from this resume text.</p>
                            )}
                        </div>
                        {(results.keywordsAnalysis.missing || []).length > 0 && (
                            <div className="mt-4 flex items-center justify-between bg-red-50 border border-red-100 rounded-xl px-4 py-3">
                                <span className="text-sm text-red-700 flex items-center gap-1.5">
                                    <AlertCircle className="w-4 h-4" />
                                    <strong>{(results.keywordsAnalysis.missing || []).length}</strong> keywords missing for your role
                                </span>
                                <button
                                    onClick={() => handleTabClick('keywords')}
                                    className="text-sm font-medium text-[#475569] hover:text-[#1e293b] flex items-center gap-1 ml-4 whitespace-nowrap"
                                >
                                    See Missing Keywords →
                                </button>
                            </div>
                        )}
                    </div>
                    )}
                </div>
            )}

            {/* Strengths & Weaknesses */}
            <div className={`grid md:grid-cols-2 gap-6 transition-all duration-700 ${revealedSections.strengthsWeaknesses ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
                <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-6">
                    <h3 className="text-xl font-semibold mb-4 text-primary flex items-center gap-2">
                        <CheckCircle className="w-5 h-5 text-green-500" />
                        Strengths
                    </h3>
                    <ul className="space-y-4">
                        {results.strengths.map((strength, idx) => (
                            <li key={idx} className="text-secondary">
                                <div className="flex items-start gap-2 mb-1">
                                    <Check className="w-4 h-4 text-green-500 mt-1 flex-shrink-0" />
                                    <span className="font-medium">{strength.point || strength}</span>
                                </div>
                                {strength.evidence && (
                                    <p className="text-xs text-muted ml-5 italic">"{strength.evidence}"</p>
                                )}
                                {strength.impact && (
                                    <p className="text-xs text-green-600 ml-5 mt-1">{strength.impact}</p>
                                )}
                            </li>
                        ))}
                    </ul>
                </div>
                <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-6">
                    <h3 className="text-xl font-semibold mb-4 text-primary flex items-center gap-2">
                        <AlertCircle className="w-5 h-5 text-red-500" />
                        Areas for Improvement
                    </h3>
                    <ul className="space-y-4">
                        {results.weaknesses.map((weakness, idx) => (
                            <li key={idx} className="text-secondary">
                                <div className="flex items-start gap-2 mb-1">
                                    <span className="text-red-500 mt-1">!</span>
                                    <span className="font-medium">
                                        {weakness.severity && (
                                            <span className={`text-xs font-bold mr-2 px-2 py-0.5 rounded ${weakness.severity === 'Critical' ? 'bg-red-100 text-red-700' : weakness.severity === 'Major' ? 'bg-rose-50 text-rose-700' : 'bg-yellow-100 text-yellow-700'}`}>
                                                {weakness.severity}
                                            </span>
                                        )}
                                        {weakness.point || weakness}
                                    </span>
                                </div>
                                {weakness.evidence && (
                                    <p className="text-xs text-muted ml-5 italic">"{weakness.evidence}"</p>
                                )}
                                {weakness.impact && (
                                    <p className="text-xs text-red-600 ml-5 mt-1">{weakness.impact}</p>
                                )}
                            </li>
                        ))}
                    </ul>
                </div>
            </div>

            {/* Suggestions */}
            <div className={`bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6 transition-all duration-700 ${revealedSections.suggestions ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
                <h3 className="text-xl font-semibold mb-4 text-primary flex items-center gap-2">
                    <Lightbulb className="w-5 h-5 text-[var(--color-warning)]" />
                    Improvement Suggestions
                </h3>
                <div className="space-y-4">
                    {(results.suggestions || []).length > 0 ? (
                        [...results.suggestions].sort((a, b) => {
                            const order = { Critical: 0, High: 1, Medium: 2, Low: 3 };
                            return (order[a.priority] ?? 4) - (order[b.priority] ?? 4);
                        }).map((suggestion, idx) => (
                            <div key={idx} className="p-4 bg-[var(--bg-elevated)] rounded-xl border border-[var(--border-subtle)]">
                                <div className="flex items-start gap-3 mb-2">
                                    <div className="w-8 h-8 rounded-full bg-[var(--bg-primary)] flex items-center justify-center flex-shrink-0">
                                        <span className="text-[var(--accent-deep)] font-bold text-sm">{idx + 1}</span>
                                    </div>
                                    <div className="flex-1">
                                        <div className="flex items-center gap-2 mb-1">
                                            {suggestion.priority && (
                                                <span className={`text-xs font-bold px-2 py-0.5 rounded ${suggestion.priority === 'Critical' ? 'bg-red-100 text-red-700' : suggestion.priority === 'High' ? 'bg-amber-50 text-amber-700' : suggestion.priority === 'Medium' ? 'bg-yellow-100 text-yellow-700' : 'bg-blue-100 text-[var(--accent-deep)]'}`}>
                                                    {suggestion.priority}
                                                </span>
                                            )}
                                            <span className="font-medium text-[var(--text-primary)]">{suggestion.action || suggestion}</span>
                                        </div>
                                        {suggestion.location && (
                                            <p className="text-xs text-[var(--text-muted)]">Location: {suggestion.location}</p>
                                        )}
                                    </div>
                                </div>
                                {suggestion.implementation_brief && (
                                    <div className="ml-11 mt-3 p-4 bg-[var(--bg-primary)] rounded-xl border border-[var(--border-active)]">
                                        <div className="flex items-start gap-2">
                                            <div className="w-5 h-5 rounded-full bg-[var(--bg-elevated)] flex items-center justify-center flex-shrink-0 mt-0.5">
                                                <span className="text-[var(--accent-primary)] text-xs font-bold">i</span>
                                            </div>
                                            <div className="flex-1">
                                                <p className="text-xs font-semibold text-[var(--accent-primary)] mb-2 uppercase tracking-wide">Implementation Guide</p>
                                                <p className="text-sm text-[var(--text-secondary)] leading-relaxed">{suggestion.implementation_brief}</p>
                                            </div>
                                        </div>
                                    </div>
                                )}
                                {suggestion.expected_impact && (
                                    <p className="ml-11 mt-2 text-xs text-[var(--color-success)]">
                                        Expected Impact: {suggestion.expected_impact}
                                    </p>
                                )}
                            </div>
                        ))
                    ) : (
                        <div className="p-4 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)]">
                            <p className="text-sm text-[var(--text-secondary)] font-medium">Detailed suggestion output was not returned for this run.</p>
                        </div>
                    )}
                </div>
            </div>

            {/* Grammar Errors */}
            <div className={`bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-6 transition-all duration-700 ${revealedSections.grammarErrors ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
                <div className="flex items-center justify-between gap-3 mb-4">
                    <h3 className="text-xl font-semibold text-primary flex items-center gap-2">
                        <AlertCircle className="w-5 h-5 text-[#EA580C]" />
                        Grammar & Writing Issues
                    </h3>
                    <button
                        onClick={handleFixGrammar}
                        className="px-4 py-2 rounded-lg bg-[#EA580C] text-white text-sm font-semibold hover:transition-all"
                    >
                        Fix in Enhance Resume
                    </button>
                </div>

                {(results.grammarErrors || []).length > 0 ? (
                    <div className="space-y-3">
                        {results.grammarErrors.map((issue, idx) => (
                            <div key={idx} className="p-4 rounded-xl border border-[var(--border-active)] bg-[var(--bg-elevated)]">
                                <div className="flex items-center gap-2 mb-1">
                                    <span className={`text-[11px] font-bold px-2 py-0.5 rounded ${issue.severity === 'Major' ? 'bg-red-100 text-red-700' :
                                        issue.severity === 'Critical' ? 'bg-red-200 text-red-800' :
                                            'bg-yellow-100 text-yellow-700'
                                        }`}>
                                        {issue.severity || 'Minor'}
                                    </span>
                                    <span className="text-sm font-semibold text-primary">{issue.issue_type || 'Writing issue'}</span>
                                </div>
                                {issue.snippet && (
                                    <p className="text-sm text-secondary italic mt-1">"{issue.snippet}"</p>
                                )}
                                {issue.suggestion && (
                                    <p className="text-sm text-[#EA580C] mt-2">{issue.suggestion}</p>
                                )}
                            </div>
                        ))}
                    </div>
                ) : (
                    <div className="p-4 rounded-xl border border-green-200 bg-green-50">
                        <p className="text-sm text-green-800 font-medium">No clear grammar issues were detected in the parsed text.</p>
                        <p className="text-xs text-green-700 mt-1">If your file is OCR-heavy, use Enhance Resume for deeper line-by-line rewriting.</p>
                    </div>
                )}
            </div>
        </div>
    );

    const getCategoryIcon = (category) => {
        const c = (category || '').toLowerCase();
        if (c.includes('technical')) return { label: 'Technical', color: 'bg-[#eef7fb] text-[#4a93db]' };
        if (c.includes('tool') || c.includes('platform')) return { label: 'Tool/Platform', color: 'bg-[#eef7fb] text-[#4a93db]' };
        if (c.includes('methodology')) return { label: 'Methodology', color: 'bg-cyan-100 text-cyan-700' };
        if (c.includes('certification')) return { label: 'Certification', color: 'bg-emerald-100 text-emerald-700' };
        if (c.includes('domain')) return { label: 'Domain', color: 'bg-[rgba(74,147,219,0.1)] text-[#4a93db]' };
        if (c.includes('soft')) return { label: 'Soft Skill', color: 'bg-[var(--bg-elevated)] text-[var(--text-secondary)]' };
        return { label: category || 'Skill', color: 'bg-[var(--bg-elevated)] text-[var(--text-secondary)]' };
    };

    const renderKeywordsTab = () => {
        const missingKeywords = results?.keywordsAnalysis?.missing || [];
        const inferredRole = results?.marketTrends?.inferred_role || '';
        const keywordPool = results?.keywordsAnalysis?.keyword_pool || '';

        // If role not in keyword database, show unavailable message
        if (keywordPool === 'default') {
            return (
                <div className="space-y-4">
                    <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-6">
                        <h3 className="text-xl font-semibold mb-4 text-primary flex items-center gap-2">
                            <Target className="w-5 h-5 text-[#475569]" />
                            Missing Keywords
                        </h3>
                        <div className="bg-[var(--bg-elevated)] border border-[var(--border-subtle)] rounded-xl px-5 py-4">
                            <p className="text-sm text-secondary flex items-center gap-2">
                                <Info className="w-4 h-4 text-[var(--text-muted)] flex-shrink-0" />
                                No role benchmark is available for this review.
                            </p>
                        </div>
                    </div>
                </div>
            );
        }

        // Format keyword_pool key for display: "data_analyst" → "Data Analyst"
        const formatPoolName = (pool) => {
            if (!pool) return '';
            return pool.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
        };

        // Count keywords by tier
        const criticalCount = missingKeywords.filter(kw => kw.priority === 'High').length;
        const mediumCount = missingKeywords.filter(kw => kw.priority === 'Medium').length;
        const emergingCount = missingKeywords.filter(kw => kw.priority === 'Emerging').length;

        if (missingKeywords.length === 0) {
            return (
                <div className="space-y-4">
                    <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-6">
                        <h3 className="text-xl font-semibold mb-2 text-primary flex items-center gap-2">
                            <Target className="w-5 h-5 text-[#475569]" />
                            Missing Keywords for Your Role
                        </h3>
                        {(keywordPool || inferredRole) && (
                            <p className="text-xs text-muted mb-3 flex items-center gap-1">
                                <span className="inline-block w-2 h-2 rounded-full bg-[#2563b8]" />
                                Showing keywords for: <span className="font-semibold text-primary">{keywordPool ? formatPoolName(keywordPool) : inferredRole}</span>
                            </p>
                        )}
                        <div className="p-4 rounded-xl border border-green-200 bg-green-50">
                            <p className="text-sm text-green-800 font-medium">No missing keywords detected — your resume has strong keyword coverage for this role!</p>
                        </div>
                    </div>
                </div>
            );
        }

        // Sort by priority: High > Medium > Emerging
        const sorted = [...missingKeywords].sort((a, b) => {
            const getWeight = (p) => {
                const priority = (p || '').toLowerCase();
                if (priority === 'critical' || priority === 'high') return 3;
                if (priority === 'medium') return 2;
                return 1;
            };
            return getWeight(b.priority) - getWeight(a.priority);
        });

        // Separate project-sourced keywords from role keywords
        const projectKeywords = sorted.filter(kw => (kw.frequency || '').startsWith('Required by project:'));
        const roleKeywords = sorted.filter(kw => !(kw.frequency || '').startsWith('Required by project:'));

        return (
            <div className="space-y-4">
                <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-6">
                    <h3 className="text-xl font-semibold mb-2 text-primary flex items-center gap-2">
                        <Target className="w-5 h-5 text-[#475569]" />
                        Missing Keywords for Your Role
                    </h3>
                    {(keywordPool || inferredRole) && (
                        <p className="text-xs text-muted mb-3 flex items-center gap-1">
                            <span className="inline-block w-2 h-2 rounded-full bg-[#2563b8]" />
                            Showing keywords for: <span className="font-semibold text-primary">{keywordPool ? formatPoolName(keywordPool) : inferredRole}</span>
                        </p>
                    )}
                    <div className="flex flex-wrap gap-2 mb-4 text-xs text-muted">
                        {criticalCount > 0 && <span className="px-2 py-1 rounded-md bg-red-50 text-red-600 font-medium">Critical Missing ({criticalCount})</span>}
                        {mediumCount > 0 && <span className="px-2 py-1 rounded-md bg-amber-50 text-amber-700 font-medium">Recommended ({mediumCount})</span>}
                        {emergingCount > 0 && <span className="px-2 py-1 rounded-md bg-[#eef7fb] text-[#4a93db] font-medium">Emerging ({emergingCount})</span>}
                    </div>
                    <p className="text-sm text-muted mb-4">
                        These terms come from the role benchmark. Include a term when your work supports it.
                    </p>

                    <div className="flex flex-wrap gap-2">
                        {roleKeywords.map((kw, idx) => (
                            <span key={idx} className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium border ${kw.priority === 'High' ? 'border-red-200 bg-red-50 text-red-700' : kw.priority === 'Medium' ? 'border-amber-200 bg-amber-50 text-amber-700' : 'border-[rgba(74,147,219,0.15)] bg-[#eef7fb] text-[#4a93db]'}`}>
                                {kw.keyword}
                                <span className={`text-[10px] font-bold px-1 py-0.5 rounded ${getPriorityColor(kw.priority)}`}>
                                    {kw.priority}
                                </span>
                            </span>
                        ))}
                    </div>

                    {projectKeywords.length > 0 && (
                        <div className="mt-6">
                            <h4 className="text-sm font-semibold text-[#2563b8] mb-2 flex items-center gap-1.5">
                                <Briefcase className="w-4 h-4" />
                                Missing from Your Projects
                            </h4>
                            <p className="text-xs text-muted mb-3">
                                Skills that your projects require but are not mentioned in your resume.
                            </p>
                            <div className="flex flex-wrap gap-2">
                                {projectKeywords.map((kw, idx) => (
                                    <span key={idx} className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium border border-[rgba(74,147,219,0.15)] bg-[#eef7fb] text-[#4a93db]">
                                        {kw.keyword}
                                        <span className="text-[10px] font-bold px-1 py-0.5 rounded bg-[#eef7fb] text-[#4a93db]">
                                            Project
                                        </span>
                                    </span>
                                ))}
                            </div>
                        </div>
                    )}
                </div>

                {/* Projects Evaluation Section */}
                {results?.projectsEvaluation?.has_projects && results.projectsEvaluation.projects?.length > 0 && (
                    <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-6">
                        <h3 className="text-xl font-semibold mb-2 text-primary flex items-center gap-2">
                            <Briefcase className="w-5 h-5 text-[#2563b8]" />
                            Projects Evaluation
                        </h3>
                        <p className="text-xs text-muted mb-4">
                            Each project was evaluated for technical level, difficulty, and required skills.
                        </p>
                        <div className="space-y-3">
                            {results.projectsEvaluation.projects.map((proj, idx) => (
                                <div key={idx} className="p-4 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)]">
                                    <div className="flex items-center justify-between mb-2">
                                        <h4 className="font-semibold text-primary text-sm">{proj.name}</h4>
                                        <div className="flex items-center gap-2">
                                            <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${proj.level === 'advanced' ? 'bg-red-100 text-red-700' : proj.level === 'intermediate' ? 'bg-[#eef7fb] text-[#4a93db]' : 'bg-green-100 text-green-700'}`}>
                                                {proj.level}
                                            </span>
                                            <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#eef7fb] text-[#4a93db]">
                                                Difficulty: {proj.difficulty}/10
                                            </span>
                                        </div>
                                    </div>
                                    {proj.summary && <p className="text-xs text-muted mb-2">{proj.summary}</p>}
                                    {proj.required_skills?.length > 0 && (
                                        <div className="flex flex-wrap gap-1.5 mt-2">
                                            {proj.required_skills.map((skill, sIdx) => {
                                                const isMissing = (proj.missing_skills || []).includes(skill);
                                                return (
                                                    <span key={sIdx} className={`text-[11px] px-2 py-0.5 rounded-full font-medium ${isMissing ? 'bg-red-100 text-red-700 border border-red-200' : 'bg-green-100 text-green-700 border border-green-200'}`}>
                                                        {skill} {isMissing ? '✗' : '✓'}
                                                    </span>
                                                );
                                            })}
                                        </div>
                                    )}
                                </div>
                            ))}
                        </div>
                        {results.projectsEvaluation.score_explanation && (
                            <p className="text-xs text-muted mt-3 italic">{results.projectsEvaluation.score_explanation}</p>
                        )}
                    </div>
                )}
            </div>
        );
    };

    const getRiskColor = (risk) => {
        const r = (risk || '').toLowerCase();
        if (r.includes('very high')) return { bg: 'bg-red-100', text: 'text-red-700', bar: 'bg-red-500', pct: 90 };
        if (r.includes('high')) return { bg: 'bg-amber-50', text: 'text-amber-700', bar: 'bg-amber-500', pct: 70 };
        if (r.includes('medium')) return { bg: 'bg-yellow-100', text: 'text-yellow-700', bar: 'bg-yellow-500', pct: 45 };
        return { bg: 'bg-green-100', text: 'text-green-700', bar: 'bg-green-500', pct: 20 };
    };

    const renderAIImpactSection = () => {
        const aiImpact = results?.marketTrends?.ai_impact;
        if (!aiImpact) return null;

        const hasData = aiImpact.ai_job_takeover_risk || aiImpact.ai_impact_percentage ||
            (aiImpact.ai_resistant_skills?.length > 0) || (aiImpact.ai_tools_affecting_role?.length > 0);
        if (!hasData) return null;

        const inferredRole = results?.marketTrends?.inferred_role || 'Your Role';
        const risk = getRiskColor(aiImpact.ai_job_takeover_risk);

        return (
            <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-6">
                {/* Header */}
                <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
                    <h3 className="text-xl font-semibold text-primary flex items-center gap-2">
                        <Zap className="w-5 h-5 text-[#2563b8]" />
                        AI Impact on <span className="text-gradient">{inferredRole}</span>
                    </h3>
                    {aiImpact.ai_job_takeover_risk && (
                        <span className={`px-3 py-1.5 ${risk.bg} ${risk.text} text-xs rounded-full font-semibold`}>
                            {aiImpact.ai_job_takeover_risk} Risk
                        </span>
                    )}
                </div>

                {/* Stats Row */}
                <div className="grid grid-cols-2 md:grid-cols-3 gap-3 mb-6">
                    {aiImpact.ai_impact_percentage && (
                        <div className="bg-[var(--bg-elevated)] rounded-xl border border-[var(--border-active)] p-4">
                            <p className="text-2xl font-bold text-[#2563b8]">{aiImpact.ai_impact_percentage}</p>
                            <p className="text-xs text-[#475569] mt-1">Tasks AI Can Handle</p>
                        </div>
                    )}
                    {aiImpact.timeline_to_ai_impact && (
                        <div className="bg-[var(--bg-elevated)] rounded-xl border border-[var(--border-active)] p-4">
                            <p className="text-sm font-bold text-[#2563b8]">{aiImpact.timeline_to_ai_impact}</p>
                            <p className="text-xs text-[#475569] mt-1">Timeline to Major Impact</p>
                        </div>
                    )}
                    {aiImpact.ai_job_takeover_risk && (
                        <div className="bg-[var(--bg-elevated)] rounded-xl border border-[var(--border-subtle)] p-4">
                            <div className="flex items-center gap-2 mb-2">
                                <p className="text-sm font-bold text-[var(--text-secondary)]">Automation Risk</p>
                            </div>
                            <div className="w-full bg-[var(--border-subtle)] rounded-full h-2">
                                <div className={`h-2 rounded-full ${risk.bar} transition-all duration-700`} style={{ width: `${risk.pct}%` }} />
                            </div>
                        </div>
                    )}
                </div>

                {/* Skills Grid */}
                <div className="grid md:grid-cols-2 gap-4 mb-5">
                    {aiImpact.ai_resistant_skills?.length > 0 && (
                        <div className="p-4 bg-green-50/60 rounded-xl border border-green-200">
                            <p className="text-xs font-semibold text-green-700 mb-2.5 flex items-center gap-1.5">
                                <Shield className="w-3.5 h-3.5" /> AI-Resistant Skills
                            </p>
                            <div className="flex flex-wrap gap-1.5">
                                {aiImpact.ai_resistant_skills.map((skill, i) => (
                                    <span key={i} className="px-2.5 py-1 bg-green-100 text-green-700 text-xs rounded-md font-medium">{skill}</span>
                                ))}
                            </div>
                        </div>
                    )}
                    {aiImpact.ai_augmented_skills?.length > 0 && (
                        <div className="p-4 bg-[var(--bg-elevated)] rounded-xl border border-[var(--border-active)]">
                            <p className="text-xs font-semibold text-[#2563b8] mb-2.5 flex items-center gap-1.5">
                                <Layers className="w-3.5 h-3.5" /> AI-Augmented Skills
                            </p>
                            <div className="flex flex-wrap gap-1.5">
                                {aiImpact.ai_augmented_skills.map((skill, i) => (
                                    <span key={i} className="px-2.5 py-1 bg-[#eef7fb] text-[#4a93db] text-xs rounded-md font-medium">{skill}</span>
                                ))}
                            </div>
                        </div>
                    )}
                    {aiImpact.emerging_skills?.length > 0 && (
                        <div className="p-4 bg-[var(--bg-elevated)] rounded-xl border border-[var(--border-active)]">
                            <p className="text-xs font-semibold text-[#2563b8] mb-2.5 flex items-center gap-1.5">
                                <Zap className="w-3.5 h-3.5" /> Emerging Skills
                            </p>
                            <div className="flex flex-wrap gap-1.5">
                                {aiImpact.emerging_skills.map((skill, i) => (
                                    <span key={i} className="px-2.5 py-1 bg-fuchsia-50 text-fuchsia-700 text-xs rounded-md font-medium">{skill}</span>
                                ))}
                            </div>
                        </div>
                    )}
                    {aiImpact.obsolete_skills?.length > 0 && (
                        <div className="p-4 bg-red-50/60 rounded-xl border border-red-200">
                            <p className="text-xs font-semibold text-red-700 mb-2.5 flex items-center gap-1.5">
                                <AlertTriangle className="w-3.5 h-3.5" /> Becoming Obsolete
                            </p>
                            <div className="flex flex-wrap gap-1.5">
                                {aiImpact.obsolete_skills.map((skill, i) => (
                                    <span key={i} className="px-2.5 py-1 bg-red-100 text-red-700 text-xs rounded-md font-medium line-through decoration-red-400/50">{skill}</span>
                                ))}
                            </div>
                        </div>
                    )}
                </div>

                {/* AI Tools Affecting Role */}
                {aiImpact.ai_tools_affecting_role?.length > 0 && (
                    <div>
                        <p className="text-xs font-semibold text-[var(--text-secondary)] mb-3 uppercase tracking-wide">AI Tools Affecting This Role</p>
                        <div className="grid sm:grid-cols-2 gap-2">
                            {aiImpact.ai_tools_affecting_role.map((tool, i) => (
                                <div key={i} className="flex items-start gap-3 p-3 bg-[var(--bg-elevated)] rounded-lg border border-[var(--border-subtle)]">
                                    <div className="w-7 h-7 rounded-lg bg-[var(--bg-elevated)] flex items-center justify-center flex-shrink-0 mt-0.5">
                                        <Zap className="w-3.5 h-3.5 text-[#2563b8]" />
                                    </div>
                                    <div className="min-w-0">
                                        <p className="text-sm font-medium text-primary truncate">{tool.name || tool.tool || 'AI Tool'}</p>
                                        {(tool.description || tool.impact) && (
                                            <p className="text-xs text-muted mt-0.5 line-clamp-2">{tool.description || tool.impact}</p>
                                        )}
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                )}
            </div>
        );
    };

    const renderCareerTab = () => {
        if (aiInsightsLoading) return <AILoadingSpinner />;
        if (aiInsightsError) return <AIErrorState onRetry={fetchAiInsights} />;
        if (!aiInsights) return <AILoadingSpinner />;

        const insights = aiInsights.career_insights || [];

        return (
            <div className="space-y-4">
                {/* AI Impact Section */}
                {renderAIImpactSection()}

                <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-6">
                    <h3 className="text-xl font-semibold mb-2 text-primary flex items-center gap-2">
                        <TrendingUp className="w-5 h-5 text-[#2563b8]" />
                        Career Pivot & Relevance Plan
                    </h3>
                    <p className="text-sm text-muted mb-6">
                        Personalized career path suggestions powered by AI based on your skills, experience, and market trends.
                    </p>

                    {insights.length > 0 ? (
                        <div className="space-y-4">
                            {insights.map((pivot, idx) => (
                                <div key={idx} className="bg-[var(--bg-elevated)] rounded-xl border border-[var(--border-active)] p-5">
                                    <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                                        <h4 className="font-bold text-lg text-primary">{pivot.role}</h4>
                                        <div className="flex items-center gap-2">
                                            {pivot.growth_potential && (
                                                <span className="px-2.5 py-1 bg-green-100 text-green-700 text-xs rounded-full font-medium">
                                                    {pivot.growth_potential} Growth
                                                </span>
                                            )}
                                            {pivot.timeline && (
                                                <span className="px-2.5 py-1 bg-[#eef7fb] text-[#4a93db] text-xs rounded-full font-medium">
                                                    {pivot.timeline}
                                                </span>
                                            )}
                                        </div>
                                    </div>

                                    {pivot.salary_range && (
                                        <p className="text-sm font-medium text-green-700 mb-2">{pivot.salary_range}</p>
                                    )}

                                    {pivot.why_pivot && (
                                        <div className="p-3 bg-[var(--bg-secondary)] rounded-lg border border-[var(--border-active)] mb-3">
                                            <p className="text-sm text-secondary leading-relaxed">{pivot.why_pivot}</p>
                                        </div>
                                    )}

                                    <div className="grid md:grid-cols-2 gap-3">
                                        {pivot.transferable_skills?.length > 0 && (
                                            <div>
                                                <p className="text-xs font-medium text-green-700 mb-2">Transferable Skills</p>
                                                <div className="flex flex-wrap gap-1.5">
                                                    {pivot.transferable_skills.map((skill, i) => (
                                                        <span key={i} className="px-2 py-1 bg-green-100 text-green-700 text-xs rounded-md">{skill}</span>
                                                    ))}
                                                </div>
                                            </div>
                                        )}
                                        {pivot.skills_to_develop?.length > 0 && (
                                            <div>
                                                <p className="text-xs font-medium text-[#2563b8] mb-2">Skills to Develop</p>
                                                <div className="flex flex-wrap gap-1.5">
                                                    {pivot.skills_to_develop.map((skill, i) => (
                                                        <span key={i} className="px-2 py-1 bg-[#eef7fb] text-[#4a93db] text-xs rounded-md">
                                                            {typeof skill === 'object' ? skill.skill || skill.name || '' : skill}
                                                        </span>
                                                    ))}
                                                </div>
                                            </div>
                                        )}
                                    </div>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <div className="p-4 rounded-xl border border-amber-200 bg-amber-50">
                            <p className="text-sm text-amber-800 font-medium">No career insights were generated for this analysis.</p>
                        </div>
                    )}
                </div>
            </div>
        );
    };

    const renderCertificationsTab = () => {
        if (aiInsightsLoading) return <AILoadingSpinner />;
        if (aiInsightsError) return <AIErrorState onRetry={fetchAiInsights} />;
        if (!aiInsights) return <AILoadingSpinner />;

        const certs = aiInsights.certifications || [];

        return (
            <div className="space-y-4">
                <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-6">
                    <h3 className="text-xl font-semibold mb-2 text-primary flex items-center gap-2">
                        <Award className="w-5 h-5 text-[#2563b8]" />
                        Recommended Certifications
                    </h3>
                    <p className="text-sm text-muted mb-6">
                        Certifications recommended by AI based on your current skills and career trajectory.
                    </p>

                    {certs.length > 0 ? (
                        <div className="grid md:grid-cols-2 gap-4">
                            {certs.map((cert, idx) => (
                                <div key={idx} className="p-5 bg-[var(--bg-elevated)] rounded-xl border border-yellow-200">
                                    <div className="flex items-start justify-between gap-2 mb-2">
                                        <h4 className="font-semibold text-primary">{cert.name}</h4>
                                        {cert.priority && (
                                            <span className={`text-xs font-bold px-2 py-0.5 rounded flex-shrink-0 ${getPriorityColor(cert.priority)}`}>
                                                {cert.priority}
                                            </span>
                                        )}
                                    </div>

                                    {cert.organization && (
                                        <p className="text-xs text-muted mb-2 flex items-center gap-1">
                                            <BookOpen className="w-3 h-3" />
                                            {cert.organization}
                                        </p>
                                    )}

                                    {cert.why_valuable && (
                                        <p className="text-sm text-secondary mt-2 leading-relaxed">{cert.why_valuable}</p>
                                    )}

                                    <div className="flex flex-wrap gap-2 mt-3">
                                        {cert.skill_level && (
                                            <span className="text-xs px-2 py-0.5 bg-amber-50 text-amber-700 rounded-full">
                                                {cert.skill_level}
                                            </span>
                                        )}
                                        {cert.estimated_time && (
                                            <span className="text-xs px-2 py-0.5 bg-[#eef7fb] text-[#4a93db] rounded-full">
                                                {cert.estimated_time}
                                            </span>
                                        )}
                                    </div>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <div className="p-4 rounded-xl border border-amber-200 bg-amber-50">
                            <p className="text-sm text-amber-800 font-medium">No certification recommendations were generated for this analysis.</p>
                        </div>
                    )}
                </div>
            </div>
        );
    };

    const renderStrategyTab = () => {
        if (aiInsightsLoading) return <AILoadingSpinner />;
        if (aiInsightsError) return <AIErrorState onRetry={fetchAiInsights} />;
        if (!aiInsights) return <AILoadingSpinner />;

        const steps = aiInsights.adaptation_strategy || [];

        return (
            <div className="space-y-4">
                <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-6">
                    <h3 className="text-xl font-semibold mb-2 text-primary flex items-center gap-2">
                        <Shield className="w-5 h-5 text-[#2563b8]" />
                        Actionable Adaptation Strategy
                    </h3>
                    <p className="text-sm text-muted mb-6">
                        Personalized strategy steps powered by AI to future-proof your career.
                    </p>

                    {steps.length > 0 ? (
                        <div className="space-y-4">
                            {steps.map((step, idx) => (
                                <div key={idx} className="p-5 bg-gradient-to-br from-[var(--bg-elevated)] via-[#f9fbfd] to-[var(--bg-elevated)] rounded-xl border border-[rgba(74,147,219,0.12)] relative overflow-hidden group hover:border-[rgba(74,147,219,0.2)] transition-all duration-300">
                                    <div className="absolute inset-0 bg-gradient-to-br from-[rgba(74,147,219,0.03)] via-transparent to-[rgba(37,99,184,0.01)] opacity-0 group-hover:opacity-100 transition-opacity duration-300 pointer-events-none" />
                                    <div className="relative z-10">
                                        <div className="flex items-start gap-3">
                                            <div className="mt-0.5 w-8 h-8 rounded-full bg-gradient-to-br from-[#4a93db] to-[#2563b8] border border-[rgba(74,147,219,0.2)] flex items-center justify-center flex-shrink-0 text-white font-bold text-sm">
                                                {idx + 1}
                                            </div>
                                            <div className="flex-1">
                                                <div className="flex items-center gap-2 mb-2">
                                                    <h4 className="font-bold text-primary">{step.title}</h4>
                                                    {step.priority && (
                                                        <span className={`text-xs font-bold px-2 py-0.5 rounded ${getPriorityColor(step.priority)}`}>
                                                            {step.priority}
                                                        </span>
                                                    )}
                                                    {step.timeline && (
                                                        <span className="text-xs px-2 py-0.5 bg-gradient-to-r from-[rgba(74,147,219,0.08)] to-[rgba(74,147,219,0.04)] text-[var(--text-secondary)] rounded-full border border-[rgba(74,147,219,0.1)]">
                                                            {step.timeline}
                                                        </span>
                                                    )}
                                                </div>

                                                {step.description && (
                                                    <p className="text-sm text-secondary leading-relaxed mb-3">{step.description}</p>
                                                )}

                                                {step.skills_to_learn?.length > 0 && (
                                                    <div className="mb-3">
                                                        <p className="text-xs font-medium text-[#4a93db] mb-1.5">Skills to Learn</p>
                                                        <div className="flex flex-wrap gap-1.5">
                                                            {step.skills_to_learn.map((skill, i) => (
                                                                <span key={i} className="px-2 py-0.5 bg-gradient-to-r from-[#eef7fb] to-[rgba(74,147,219,0.05)] text-[#4a93db] text-xs rounded-md font-medium border border-[rgba(74,147,219,0.12)]">
                                                                    {typeof skill === 'object' ? skill.name || skill.skill || '' : skill}
                                                                </span>
                                                            ))}
                                                        </div>
                                                    </div>
                                                )}

                                                {step.actions?.length > 0 && (
                                                    <div>
                                                        <p className="text-xs font-medium text-[#2563b8] mb-1.5">Concrete Actions</p>
                                                        <ul className="space-y-1">
                                                            {step.actions.map((action, i) => (
                                                                <li key={i} className="text-sm text-secondary flex items-start gap-1.5">
                                                                    <span className="text-[#2563b8] mt-0.5">→</span>
                                                                    {typeof action === 'object' ? action.action || action.description || '' : action}
                                                                </li>
                                                            ))}
                                                        </ul>
                                                    </div>
                                                )}
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <div className="p-4 rounded-xl border border-amber-200 bg-amber-50">
                            <p className="text-sm text-amber-800 font-medium">No adaptation strategy was generated for this analysis.</p>
                        </div>
                    )}
                </div>
            </div>
        );
    };

    const renderGrowthTab = () => {
        const growth = results?.growthRecommendations;
        if (!growth) {
            return (
                <div className="p-6 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] text-center">
                    <Rocket className="w-10 h-10 text-[var(--text-muted)] mx-auto mb-3" />
                    <p className="text-sm text-[var(--text-secondary)] font-medium">Growth recommendations were not generated for this analysis.</p>
                    <p className="text-xs text-[var(--text-muted)] mt-1">Try selecting a specific job role to see personalized AI tools and project ideas.</p>
                </div>
            );
        }

        const tools = growth.ai_tools || [];
        const projects = growth.projects || [];
        const tips = growth.productivity_tips || [];

        const tierColors = {
            'entry': { bg: 'bg-green-50', border: 'border-green-200', badge: 'bg-green-100 text-green-700', label: 'Entry Level' },
            'intermediate': { bg: 'bg-[var(--bg-elevated)]', border: 'border-[var(--border-active)]', badge: 'bg-[#eef7fb] text-[#4a93db]', label: 'Intermediate' },
            'advanced': { bg: 'bg-[var(--bg-elevated)]', border: 'border-[var(--border-active)]', badge: 'bg-fuchsia-50 text-fuchsia-700', label: 'Advanced' },
            'expert': { bg: 'bg-amber-50', border: 'border-amber-200', badge: 'bg-amber-100 text-amber-700', label: 'Expert' },
        };

        return (
            <div className="space-y-8">
                {/* Section A: AI Tools */}
                {tools.length > 0 && (
                    <div>
                        <div className="flex items-center gap-2 mb-4">
                            <Cpu className="w-5 h-5 text-[#2563b8]" />
                            <h3 className="text-lg font-bold text-[var(--text-primary)]">AI Tools for Your Role</h3>
                        </div>
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                            {tools.map((tool, i) => (
                                <div key={i} className="p-4 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-secondary)] hover:border-[#4a93db]/50 hover:transition-all">
                                    <h4 className="font-semibold text-[var(--text-primary)] text-sm mb-1">{tool.name}</h4>
                                    <p className="text-xs text-[var(--text-secondary)] mb-2">{tool.desc}</p>
                                    {tool.why && (
                                        <p className="text-xs text-[#2563b8] font-medium">💡 {tool.why}</p>
                                    )}
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Section B: Project Ideas */}
                {projects.length > 0 && (
                    <div>
                        <div className="flex items-center gap-2 mb-4">
                            <Lightbulb className="w-5 h-5 text-[#2563b8]" />
                            <h3 className="text-lg font-bold text-[var(--text-primary)]">Project Ideas for Your Level</h3>
                        </div>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                            {projects.map((project, i) => {
                                const colors = tierColors[project.tier] || tierColors['entry'];
                                return (
                                    <div key={i} className={`p-4 rounded-xl border ${colors.border} ${colors.bg}`}>
                                        <div className="flex items-center gap-2 mb-2">
                                            <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-full ${colors.badge}`}>
                                                {colors.label || project.tier}
                                            </span>
                                        </div>
                                        <h4 className="font-semibold text-[var(--text-primary)] text-sm mb-1">{project.name}</h4>
                                        <p className="text-xs text-[var(--text-secondary)] mb-2">{project.desc}</p>
                                        {project.skills && project.skills.length > 0 && (
                                            <div className="flex flex-wrap gap-1">
                                                {project.skills.map((skill, j) => (
                                                    <span key={j} className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--bg-secondary)] text-[var(--text-secondary)] border border-[var(--border-subtle)]">
                                                        {skill}
                                                    </span>
                                                ))}
                                            </div>
                                        )}
                                    </div>
                                );
                            })}
                        </div>
                    </div>
                )}

                {/* Section C: Productivity Tips */}
                {tips.length > 0 && (
                    <div>
                        <div className="flex items-center gap-2 mb-4">
                            <Zap className="w-5 h-5 text-[#2563b8]" />
                            <h3 className="text-lg font-bold text-[var(--text-primary)]">Productivity Tips</h3>
                        </div>
                        <div className="space-y-2">
                            {tips.map((tip, i) => {
                                const parts = tip.split(':');
                                const title = parts.length > 1 ? parts[0].trim() : '';
                                const desc = parts.length > 1 ? parts.slice(1).join(':').trim() : tip;
                                return (
                                    <div key={i} className="flex items-start gap-3 p-3 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-secondary)]">
                                        <span className="flex-shrink-0 w-6 h-6 rounded-full bg-[var(--bg-elevated)] text-[#2563b8] flex items-center justify-center text-xs font-bold">{i + 1}</span>
                                        <div>
                                            {title && <h4 className="font-semibold text-[var(--text-primary)] text-sm">{title}</h4>}
                                            <p className="text-xs text-[var(--text-secondary)] mt-0.5">{desc}</p>
                                        </div>
                                    </div>
                                );
                            })}
                        </div>
                    </div>
                )}

                {tools.length === 0 && projects.length === 0 && tips.length === 0 && (
                    <div className="p-6 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] text-center">
                        <p className="text-sm text-[var(--text-secondary)]">No growth recommendations available for this role/experience combination.</p>
                    </div>
                )}
            </div>
        );
    };

    const renderBenchmarkEvidence = () => {
        const rows = results?.keywordsAnalysis?.evidence;
        if (!rows?.length) return null;
        return (
            <details className="mt-4 rounded-2xl border border-borderLight bg-[var(--bg-secondary)] p-6">
                <summary className="cursor-pointer font-semibold text-primary">Keyword evidence</summary>
                <p className="mt-2 text-sm text-secondary">{rows[0].source}</p>
                <ul className="mt-3 divide-y divide-[var(--border-subtle)]">
                    {rows.map((row) => (
                        <li key={row.id} className="py-3 text-sm">
                            <strong className="text-primary">{row.keyword}</strong>
                            <span className="ml-2 text-secondary">{row.evidence ? 'Evidence found' : 'Gap'}</span>
                            {row.evidence && <p className="mt-1 text-secondary">{row.evidence}</p>}
                        </li>
                    ))}
                </ul>
            </details>
        );
    };

    const renderActiveTab = () => {
        switch (activeTab) {
            case 'overview': return renderOverviewTab();
            case 'keywords': return <>{renderKeywordsTab()}{renderBenchmarkEvidence()}</>;
            case 'career': return renderCareerTab();
            case 'certifications': return renderCertificationsTab();
            case 'strategy': return renderStrategyTab();
            case 'growth': return renderGrowthTab();
            default: return renderOverviewTab();
        }
    };

    return (
        <div id="resume-rating" className="py-12 px-4 bg-[var(--bg-secondary)] min-h-screen">
            {toast && (
                <Toast
                    message={toast.message}
                    type={toast.type}
                    onClose={() => setToast(null)}
                />
            )}

            <div className="max-w-6xl mx-auto">
                <div className="text-center mb-10">
                    <h2 className="text-3xl font-bold mb-3 text-[var(--text-primary)] flex items-center justify-center gap-3">
                        <Star className="w-8 h-8 text-[#2563b8]" />
                        Rate Your Resume
                    </h2>
                    <p className="text-secondary max-w-2xl mx-auto">
                        See how your resume supports your target role and which writing or formatting changes to review.
                    </p>
                </div>

                {/* Input Section */}
                <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-8 mb-8">
                    <div className="max-w-xl mx-auto">
                        <label className="block text-sm font-medium mb-3 text-primary">
                            Upload Resume (PDF/DOCX)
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
                                className="flex items-center justify-center w-full h-48 border-2 border-dashed border-border rounded-xl cursor-pointer hover:border-[#4a93db] hover:bg-[var(--bg-elevated)] transition-all group"
                            >
                                <div className="text-center">
                                    {resumeFile ? (
                                        <div className="flex flex-col items-center">
                                            <div className="w-12 h-12 rounded-full bg-[var(--bg-elevated)] flex items-center justify-center mb-3">
                                                <FileText className="w-6 h-6 text-[#2563b8]" />
                                            </div>
                                            <p className="text-sm font-medium text-primary">{resumeFile.name}</p>
                                            <p className="text-xs text-muted mt-1">Click to change</p>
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
                                                <span className="text-muted text-2xl group-hover:text-[#2563b8] transition-colors">+</span>
                                            </div>
                                            <p className="text-sm font-medium text-secondary">Upload Resume</p>
                                            <p className="text-xs text-muted">PDF or DOCX</p>
                                        </div>
                                    )}
                                </div>
                            </label>
                        </div>
                    </div>

                    {error && (
                        <div className="mt-6 p-4 bg-red-50 border border-red-200 rounded-xl">
                            <p className="text-red-600 text-sm">{error}</p>
                        </div>
                    )}

                    <label className="mt-4 flex items-center justify-center gap-2 text-sm text-secondary">
                        <input type="checkbox" checked={saveOriginal} onChange={(event) => setSaveOriginal(event.target.checked)} />
                        Save the original resume to my account
                    </label>
                    <button
                        onClick={handleRateClick}
                        disabled={isAnalyzing || !resumeFile}
                        className="mt-6 w-full btn-primary py-4 text-lg disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none relative overflow-hidden"
                    >
                        {isAnalyzing ? (
                            <span className="flex items-center justify-center gap-3">
                                <span className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                                <span>Analyzing your resume...</span>
                                <span className="text-xs opacity-75">(This may take 20-45 seconds)</span>
                            </span>
                        ) : (
                            <span className="flex items-center justify-center gap-2">
                                <Star className="w-5 h-5" />
                                Rate Resume
                            </span>
                        )}
                    </button>
                </div>

                {/* Results Dashboard */}
                {showResults && results && (
                    <div ref={resultsRef} className="space-y-6">
                        {/* Tab Navigation */}
                        <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight overflow-hidden">
                            <div className="flex justify-start lg:justify-center overflow-x-auto scrollbar-hide">
                                {TABS.map((tab) => {
                                    const Icon = tab.icon;
                                    const isActive = activeTab === tab.id;
                                    return (
                                        <button
                                            key={tab.id}
                                            onClick={() => handleTabClick(tab.id)}
                                            className={`flex items-center gap-2 px-5 py-4 text-sm font-medium whitespace-nowrap transition-all border-b-2 ${isActive
                                                ? 'border-[#4a93db] text-[#4a93db] bg-[var(--bg-elevated)]'
                                                : 'border-transparent text-muted hover:text-secondary hover:bg-[var(--bg-elevated)]'
                                                }`}
                                        >
                                            <Icon className="w-4 h-4" />
                                            {tab.label}
                                        </button>
                                    );
                                })}
                            </div>
                        </div>

                        {/* Tab Content */}
                        <div className="min-h-[200px]">
                            {renderActiveTab()}
                        </div>

                        {/* Reset Button */}
                        <div className="flex justify-center">
                            <button
                                onClick={handleReset}
                                className="px-6 py-3 border border-border rounded-xl text-secondary hover:bg-[var(--bg-elevated)] transition-all"
                            >
                                Rate Another Resume
                            </button>
                        </div>
                    </div>
                )}
            </div>

            {/* Rating Preferences Modal */}
            {showRatingModal && (
                <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4 animate-backdrop-in">
                    <div className="bg-[var(--bg-secondary)] rounded-3xl max-w-4xl w-full overflow-hidden animate-scale-in max-h-[90vh] flex flex-col border border-[var(--border-active)]">
                        {/* Modal Header */}
                        <div className="relative px-6 pt-5 pb-4 border-b border-[var(--border-subtle)] flex-shrink-0">
                            <button
                                onClick={() => setShowRatingModal(false)}
                                className="absolute top-4 right-4 p-1.5 rounded-lg text-[var(--text-muted)] hover:text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)] transition-colors"
                            >
                                <X className="w-5 h-5" />
                            </button>
                            <h3 className="text-xl font-bold text-[var(--text-primary)]">Help Us Rate Your Resume Accurately</h3>
                            <p className="text-sm text-[var(--text-muted)] mt-0.5">
                                {ratingStep === 1 && 'Select your professional category'}
                                {ratingStep === 2 && 'Choose your specific field'}
                                {ratingStep === 3 && 'What is your experience level?'}
                            </p>
                        </div>

                        {/* Step Indicator */}
                        <div className="px-6 pt-5 pb-2 flex-shrink-0">
                            <div className="flex items-center justify-center gap-0">
                                {[
                                    { num: 1, label: 'Category' },
                                    { num: 2, label: 'Field' },
                                    { num: 3, label: 'Experience' },
                                ].map((s, i) => (
                                    <div key={s.num} className="flex items-center">
                                        <div className="flex flex-col items-center gap-1.5">
                                            <div className={`w-9 h-9 rounded-full flex items-center justify-center text-sm font-bold transition-all duration-300 ${
                                                ratingStep === s.num
                                                    ? 'bg-gradient-to-br from-[#4a93db] to-[#2563b8] text-white'
                                                    : ratingStep > s.num
                                                        ? 'bg-[var(--bg-elevated)] text-[#4a93db]'
                                                        : 'bg-[var(--bg-elevated)] text-[var(--text-muted)]'
                                            }`}>
                                                {ratingStep > s.num ? <CheckCircle className="w-5 h-5" /> : s.num}
                                            </div>
                                            <span className={`text-xs font-medium ${
                                                ratingStep === s.num ? 'text-[#4a93db]' : ratingStep > s.num ? 'text-[#2563b8]' : 'text-[var(--text-muted)]'
                                            }`}>{s.label}</span>
                                        </div>
                                        {i < 2 && (
                                            <div className={`w-16 h-0.5 mx-1 mb-5 rounded-full transition-all duration-300 ${
                                                ratingStep > s.num ? 'bg-[#2563b8]' : 'bg-[var(--border-subtle)]'
                                            }`} />
                                        )}
                                    </div>
                                ))}
                            </div>
                        </div>

                        {/* Step Content */}
                        <div className="px-6 py-4 overflow-y-auto flex-1">
                            {/* Step 1: Category */}
                            {ratingStep === 1 && (
                                <div className="grid grid-cols-2 md:grid-cols-3 gap-3 animate-step-in" key="step-1">
                                    {CATEGORIES.map((cat, idx) => (
                                        <button
                                            key={cat.id}
                                            onClick={() => setRatingCategory(cat.id)}
                                            className={`animate-card-stagger flex items-center gap-3 p-4 rounded-xl border-2 transition-all duration-200 text-left ${
                                                ratingCategory === cat.id
                                                    ? 'border-[#4a93db] bg-[var(--bg-elevated)] animate-select-pulse'
                                                    : 'border-[var(--border-subtle)] bg-[var(--bg-elevated)] hover:border-[#4a93db]/50 hover:bg-[var(--bg-elevated)]'
                                            }`}
                                            style={{ animationDelay: `${idx * 40}ms` }}
                                        >
                                            <div className={`w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0 ${
                                                ratingCategory === cat.id ? 'bg-[var(--bg-elevated)]' : 'bg-[var(--bg-elevated)]'
                                            }`}>
                                                <cat.icon className={`w-5 h-5 ${
                                                    ratingCategory === cat.id ? 'text-[#4a93db]' : 'text-[var(--text-muted)]'
                                                }`} />
                                            </div>
                                            <div className="min-w-0">
                                                <p className={`text-sm font-semibold truncate ${
                                                    ratingCategory === cat.id ? 'text-[#4a93db]' : 'text-[var(--text-secondary)]'
                                                }`}>{cat.label}</p>
                                                <p className="text-xs text-[var(--text-muted)]">{cat.subtitle}</p>
                                            </div>
                                        </button>
                                    ))}
                                </div>
                            )}

                            {/* Step 2: Field */}
                            {ratingStep === 2 && (
                                <div className="grid grid-cols-2 md:grid-cols-3 gap-3 animate-step-in" key="step-2">
                                    {(CATEGORIES.find(c => c.id === ratingCategory)?.fields || []).map((field, idx) => (
                                        <button
                                            key={field.value}
                                            onClick={() => setRatingField(field.value)}
                                            className={`animate-card-stagger flex items-center gap-3 p-4 rounded-xl border-2 transition-all duration-200 text-left ${
                                                ratingField === field.value
                                                    ? 'border-[#4a93db] bg-[var(--bg-elevated)] animate-select-pulse'
                                                    : 'border-[var(--border-subtle)] bg-[var(--bg-elevated)] hover:border-[#4a93db]/50 hover:bg-[var(--bg-elevated)]'
                                            }`}
                                            style={{ animationDelay: `${idx * 40}ms` }}
                                        >
                                            <div className={`w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0 ${
                                                ratingField === field.value ? 'bg-[var(--bg-elevated)]' : 'bg-[var(--bg-elevated)]'
                                            }`}>
                                                <field.icon className={`w-5 h-5 ${
                                                    ratingField === field.value ? 'text-[#4a93db]' : 'text-[var(--text-muted)]'
                                                }`} />
                                            </div>
                                            <div className="min-w-0">
                                                <p className={`text-sm font-semibold truncate ${
                                                    ratingField === field.value ? 'text-[#4a93db]' : 'text-[var(--text-secondary)]'
                                                }`}>{field.value}</p>
                                                <p className="text-xs text-[var(--text-muted)]">{field.sub}</p>
                                            </div>
                                        </button>
                                    ))}
                                </div>
                            )}

                            {/* Step 3: Experience */}
                            {ratingStep === 3 && (
                                <div className="grid grid-cols-2 md:grid-cols-3 gap-3 animate-step-in" key="step-3">
                                    {[
                                        { value: '0', label: 'Fresher', sub: 'No experience', icon: GraduationCap },
                                        { value: '1', label: '0 – 1 year', sub: 'Just starting out', icon: Zap },
                                        { value: '2', label: '1 – 3 years', sub: 'Early career', icon: BarChart3 },
                                        { value: '5', label: '3 – 5 years', sub: 'Mid-level', icon: Briefcase },
                                        { value: '7', label: '5 – 8 years', sub: 'Senior', icon: Award },
                                        { value: '10', label: '8+ years', sub: 'Lead / Principal', icon: Target },
                                    ].map((exp, idx) => (
                                        <button
                                            key={exp.value}
                                            onClick={() => setRatingExperience(exp.value)}
                                            className={`animate-card-stagger flex items-center gap-3 p-4 rounded-xl border-2 transition-all duration-200 text-left ${
                                                ratingExperience === exp.value
                                                    ? 'border-[#4a93db] bg-[var(--bg-elevated)] animate-select-pulse'
                                                    : 'border-[var(--border-subtle)] bg-[var(--bg-elevated)] hover:border-[#4a93db]/50 hover:bg-[var(--bg-elevated)]'
                                            }`}
                                            style={{ animationDelay: `${idx * 40}ms` }}
                                        >
                                            <div className={`w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0 ${
                                                ratingExperience === exp.value ? 'bg-[var(--bg-elevated)]' : 'bg-[var(--bg-elevated)]'
                                            }`}>
                                                <exp.icon className={`w-5 h-5 ${
                                                    ratingExperience === exp.value ? 'text-[#4a93db]' : 'text-[var(--text-muted)]'
                                                }`} />
                                            </div>
                                            <div className="min-w-0">
                                                <p className={`text-sm font-semibold ${
                                                    ratingExperience === exp.value ? 'text-[#4a93db]' : 'text-[var(--text-secondary)]'
                                                }`}>{exp.label}</p>
                                                <p className="text-xs text-[var(--text-muted)]">{exp.sub}</p>
                                            </div>
                                        </button>
                                    ))}
                                </div>
                            )}
                        </div>

                        {/* Modal Footer — Back / Next / Analyze */}
                        <div className="px-6 py-4 border-t border-[var(--border-subtle)] flex justify-between flex-shrink-0">
                            <button
                                onClick={() => {
                                    if (ratingStep === 1) {
                                        setShowRatingModal(false);
                                    } else {
                                        if (ratingStep === 2) { setRatingCategory(''); setRatingField(''); }
                                        if (ratingStep === 3) { setRatingField(''); setRatingExperience(''); }
                                        setRatingStep(ratingStep - 1);
                                    }
                                }}
                                className="flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-sm font-medium text-[var(--text-muted)] border border-[var(--border-subtle)] hover:bg-[var(--bg-elevated)] transition-colors"
                            >
                                <ArrowLeft className="w-4 h-4" />
                                {ratingStep === 1 ? 'Cancel' : 'Back'}
                            </button>

                            <span className="text-xs text-[var(--text-muted)] italic">
                                Select an option to continue
                            </span>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};

// Helper component for expandable content criteria breakdown
const CRITERIA_ICONS = {
    impact_quantification: BarChart3,
    role_industry_alignment: Target,
    bullet_quality: FileText,
    projects_depth: Wrench,
    structure: LayoutList,
    experience_calibration: TrendingUp,
    writing_quality: PenTool,
};

const CRITERIA_LABELS = {
    impact_quantification: 'Impact & Quantification',
    role_industry_alignment: 'Role & Industry Alignment',
    bullet_quality: 'Bullet Point Quality',
    projects_depth: 'Projects & Technical Depth',
    structure: 'Structure & Scannability',
    experience_calibration: 'Experience Calibration',
    writing_quality: 'Writing Quality',
};

const ContentCriteriaBreakdown = ({ criteria, overallFeedback, topPriorities, revealed }) => {
    const [expanded, setExpanded] = useState(false);

    if (!criteria || typeof criteria !== 'object') return null;

    const criteriaEntries = Object.entries(criteria).filter(
        ([, v]) => v && typeof v === 'object' && typeof v.score === 'number'
    );
    if (criteriaEntries.length === 0) return null;

    return (
        <div className={`bg-[var(--bg-secondary)] rounded-2xl border border-borderLight overflow-hidden transition-all duration-700 ${revealed ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
            <button
                onClick={() => setExpanded(!expanded)}
                className="w-full flex items-center justify-between px-6 py-4 text-left hover:bg-[var(--bg-elevated)] transition-colors"
            >
                <h3 className="text-lg font-semibold text-primary flex items-center gap-2">
                    <BarChart3 className="w-5 h-5 text-[#2563b8]" />
                    Content Quality Breakdown
                </h3>
                {expanded ? <ChevronUp className="w-5 h-5 text-muted" /> : <ChevronDown className="w-5 h-5 text-muted" />}
            </button>

            {expanded && (
                <div className="px-6 pb-6 space-y-4">
                    {overallFeedback && (
                        <p className="text-sm text-secondary bg-[var(--bg-elevated)] rounded-xl p-4 leading-relaxed">{overallFeedback}</p>
                    )}

                    <div className="space-y-3">
                        {criteriaEntries.map(([key, val]) => {
                            const label = CRITERIA_LABELS[key] || key.replace(/_/g, ' ');
                            const IconComp = CRITERIA_ICONS[key] || BarChart3;
                            const pct = val.max > 0 ? Math.round((val.score / val.max) * 100) : 0;
                            const normalizedScore = val.max > 0 ? Math.round((val.score / val.max) * 10 * 10) / 10 : 0;
                            return (
                                <div key={key} className="border border-borderLight rounded-xl p-4">
                                    <div className="flex items-center justify-between mb-2">
                                        <span className="text-sm font-medium text-primary flex items-center gap-1.5">
                                            <IconComp className="w-4 h-4 text-[#2563b8]" /> {label}
                                        </span>
                                        <span className={`text-sm font-bold ${pct >= 75 ? 'text-green-600' : pct >= 50 ? 'text-yellow-600' : 'text-red-600'}`}>
                                            {normalizedScore}/10
                                        </span>
                                    </div>
                                    <div className="w-full bg-[var(--bg-elevated)] rounded-full h-1.5 mb-2">
                                        <div
                                            className={`h-1.5 rounded-full transition-all duration-500 ${pct >= 75 ? 'bg-green-500' : pct >= 50 ? 'bg-yellow-500' : 'bg-red-500'}`}
                                            style={{ width: `${pct}%` }}
                                        />
                                    </div>
                                    {val.feedback && (
                                        <p className="text-xs text-secondary leading-relaxed">{val.feedback}</p>
                                    )}
                                </div>
                            );
                        })}
                    </div>

                    {topPriorities && topPriorities.length > 0 && (
                        <div className="bg-[var(--bg-elevated)] border border-[var(--border-active)] rounded-xl p-4">
                            <h4 className="text-sm font-semibold text-[#2563b8] mb-2 flex items-center gap-1.5">
                                <Zap className="w-4 h-4" /> Top Priorities
                            </h4>
                            <ol className="list-decimal list-inside space-y-1">
                                {topPriorities.map((p, i) => (
                                    <li key={i} className="text-sm text-[#2563b8]">{p}</li>
                                ))}
                            </ol>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
};

// Helper component for score cards
const ScoreCard = ({ title, score, icon, description }) => {
    const getBarColor = (score) => {
        if (score >= 80) return 'from-[#4a93db] to-[#2563b8]';
        if (score >= 60) return 'from-[#4a93db] to-[#2563b8]';
        return 'from-[#ffa94d] to-[#ff922b]';
    };

    return (
        <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-6 hover:transition-all duration-300 hover:-translate-y-1">
            <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-[var(--bg-elevated)] rounded-lg text-[#4a93db]">
                    {icon}
                </div>
                <h4 className="font-semibold text-[var(--text-primary)]">{title}</h4>
            </div>
            <div className="flex items-center justify-between mb-2">
                <p className="text-xs text-[var(--text-muted)]">{description}</p>
                <span className="text-lg font-bold text-[var(--text-primary)] ml-3 flex-shrink-0">{score}%</span>
            </div>
            <div className="w-full h-2 bg-[var(--bg-elevated)] rounded-full overflow-hidden">
                <div
                    className={`h-full rounded-full bg-gradient-to-r ${getBarColor(score)} transition-all duration-1000`}
                    style={{ width: `${score}%` }}
                />
            </div>
        </div>
    );
};

export default ResumeRating;
