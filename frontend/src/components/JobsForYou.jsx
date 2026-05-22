import React, { useState, useRef, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Briefcase, Upload, Search, MapPin, DollarSign, Building2, ExternalLink, CheckCircle, Loader2, RefreshCw, ToggleLeft, ToggleRight, Clock, Globe, X, User, Award, Target, ArrowLeft, ArrowRight, Code, Wrench, Palette, Stethoscope, GraduationCap, BarChart3, Cpu, Plane, Zap, ChevronRight, Star, Rocket } from 'lucide-react';
import { findMatchingJobs, findMatchingJobsStream, applyToJob } from '../api/jobs';
import { useAppStore, useJobsForYouFile } from '../store/useAppStore';
import { CATEGORIES, CATEGORY_TO_INDUSTRY_KEY } from '../config/categories';
import LoadingTipsOverlay from './LoadingTipsOverlay';
import ReactMarkdown from 'react-markdown';


/**
 * JobsForYou Component
 * Allows users to upload their resume and find matching job opportunities
 */
const JobsForYou = ({ initialResumeFile }) => {
    const navigate = useNavigate();
    const [searchParams] = useSearchParams();
    const { file: resumeFile, setFile: setResumeFile, clearFile } = useJobsForYouFile();
    const storedState = useAppStore(state => state.jobsForYou);
    const setJobsForYouData = useAppStore(state => state.setJobsForYouData);
    const resetJobsForYouStore = useAppStore(state => state.resetJobsForYou);

    const [isDragging, setIsDragging] = useState(false);
    const [isLoading, setIsLoading] = useState(false);
    const [isStreaming, setIsStreaming] = useState(false);
    const [streamingCount, setStreamingCount] = useState(0);
    const [jobs, setJobs] = useState(storedState.jobs || []);
    const [filteredJobs, setFilteredJobs] = useState(storedState.jobs || []);
    const [error, setError] = useState(null);
    const [hasSearched, setHasSearched] = useState(storedState.hasSearched || false);
    const [profile, setProfile] = useState(storedState.profile || null);
    const [searchSummary, setSearchSummary] = useState(storedState.searchSummary || '');
    const [selectedCountry, setSelectedCountry] = useState(searchParams.get('country') || storedState.country || 'US');

    const [targetExperience, setTargetExperience] = useState(storedState.targetExperience || '');

    const experienceLabels = {
        '0': 'Fresher',
        '1': '0 – 1 year',
        '2': '1 – 3 years',
        '5': '3 – 5 years',
        '7': '5 – 8 years',
        '10': '8+ years',
    };

    const [isInitialized, setIsInitialized] = useState(false);
    const fileInputRef = useRef(null);

    // Preferences modal state
    const [showPrefsModal, setShowPrefsModal] = useState(false);
    const [prefsStep, setPrefsStep] = useState(1); // 1: Category, 2: Field, 3: Experience
    const [prefCategory, setPrefCategory] = useState('');
    const [prefField, setPrefField] = useState('');
    const [prefExperience, setPrefExperience] = useState('');

    // Job filters — initialise from URL query params if present
    const [jobType, setJobType] = useState(searchParams.get('type') || 'all');
    const [workMode, setWorkMode] = useState(searchParams.get('mode') || 'all');


    const [sortBy, setSortBy] = useState('relevance'); // 'relevance' | 'latest'

    const JOBS_PER_PAGE = 15;
    const MIN_STREAMING_JOBS_TO_REVEAL = 5;
    const [visibleCount, setVisibleCount] = useState(JOBS_PER_PAGE);

    // Reset visible count when filtered jobs change
    useEffect(() => {
        setVisibleCount(JOBS_PER_PAGE);
    }, [filteredJobs.length]);

    // Sync filter state → URL (passive, via replaceState to avoid React Router re-renders)
    useEffect(() => {
        const params = new URLSearchParams();
        if (selectedCountry && selectedCountry !== 'US') params.set('country', selectedCountry);
        if (jobType && jobType !== 'all') params.set('type', jobType);
        if (workMode && workMode !== 'all') params.set('mode', workMode);
        const qs = params.toString();
        const newUrl = `${window.location.pathname}${qs ? '?' + qs : ''}`;
        window.history.replaceState(null, '', newUrl);
    }, [selectedCountry, jobType, workMode]);

    // List of countries
    const countries = [
        'US', 'Canada', 'UK', 'Australia', 'Germany', 'France', 'Netherlands', 'Switzerland',
        'Sweden', 'Spain', 'Italy', 'Poland', 'India', 'Singapore', 'Japan', 'UAE',
        'Mexico', 'Brazil', 'Argentina', 'New Zealand', 'Ireland', 'Belgium', 'Austria',
        'Denmark', 'Norway', 'Portugal', 'Greece', 'Hungary', 'Czech Republic', 'Romania'
    ];




    // Check initial file prop on mount
    useEffect(() => {
        if (!isInitialized) {
            if (initialResumeFile && !resumeFile) {
                setResumeFile(initialResumeFile);
            }
            setIsInitialized(true);
        }
    }, [isInitialized, initialResumeFile, resumeFile, setResumeFile]);

    const handleDragOver = (e) => {
        e.preventDefault();
        setIsDragging(true);
    };

    const handleDragLeave = (e) => {
        e.preventDefault();
        setIsDragging(false);
    };

    const handleDrop = (e) => {
        e.preventDefault();
        setIsDragging(false);
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            validateAndSetFile(files[0]);
        }
    };

    const handleFileSelect = (e) => {
        const files = e.target.files;
        if (files.length > 0) {
            validateAndSetFile(files[0]);
        }
    };

    const validateAndSetFile = (file) => {
        const validTypes = ['application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];
        if (!validTypes.includes(file.type)) {
            setError('Please upload a PDF or Word document (.pdf, .doc, .docx)');
            return;
        }
        if (file.size > 10 * 1024 * 1024) {
            setError('File size must be less than 10MB');
            return;
        }
        setError(null);
        setResumeFile(file);
    };

    /**
     * Fetch jobs from the API.
     * Accepts explicit overrides so callers in the same event tick
     * (where setState hasn't committed yet) can pass the new values directly.
     */
    // Open the preferences modal when "Find Jobs" is clicked
    const handleFindJobsClick = () => {
        if (!resumeFile) {
            setError('Please upload your resume first');
            return;
        }
        setPrefsStep(1);
        setPrefCategory('');
        setPrefField('');
        setPrefExperience('');
        setShowPrefsModal(true);
    };

    // Called when user confirms the preferences modal
    const handlePrefsSubmit = () => {
        const role = prefField;
        const industry = CATEGORY_TO_INDUSTRY_KEY[prefCategory] || prefCategory;
        setShowPrefsModal(false);
        handleFindJobs({
            targetRole: role,
            targetIndustry: industry,
            targetExperience: prefExperience,
        });
    };

    // Auto-advance: move to next step after user selects an option
    useEffect(() => {
        if (showPrefsModal && prefsStep === 1 && prefCategory) {
            const t = setTimeout(() => setPrefsStep(2), 400);
            return () => clearTimeout(t);
        }
    }, [prefCategory]);

    useEffect(() => {
        if (showPrefsModal && prefsStep === 2 && prefField) {
            const t = setTimeout(() => setPrefsStep(3), 400);
            return () => clearTimeout(t);
        }
    }, [prefField]);

    useEffect(() => {
        if (showPrefsModal && prefsStep === 3 && prefExperience) {
            const t = setTimeout(() => handlePrefsSubmit(), 400);
            return () => clearTimeout(t);
        }
    }, [prefExperience]);

    const handleFindJobs = async (overrides = {}) => {
        if (!resumeFile) {
            setError('Please upload your resume first');
            return;
        }

        const country = overrides.country ?? selectedCountry;
        const city = '';
        const type = overrides.jobType ?? jobType;
        const mode = overrides.workMode ?? workMode;

        setIsLoading(true);
        setIsStreaming(false);
        setStreamingCount(0);
        setError(null);
        setHasSearched(true);
        setJobs([]);
        setProfile(null);
        setSearchSummary('');
        setJobsForYouData({ hasSearched: true, country });

        const expValue = overrides.targetExperience || '';
        let streamedJobs = [];
        let latestProfile = null;

        try {
            await findMatchingJobsStream(
                resumeFile,
                {
                    country,
                    city,
                    jobType: type,
                    workMode: mode,
                    preferences: {
                        targetRole: overrides.targetRole || '',
                        targetIndustry: overrides.targetIndustry || '',
                        targetExperience: overrides.targetExperience || '',
                    },

                },
                {
                    onProfile: (profileData) => {
                        latestProfile = profileData;
                        setIsStreaming(true);
                        setProfile(profileData);
                    },
                    onJob: (job) => {
                        setIsStreaming(true);
                        streamedJobs.push(job);
                        streamedJobs.sort((a, b) => (b.matchScore || 0) - (a.matchScore || 0));
                        setJobs([...streamedJobs]);
                        setStreamingCount(streamedJobs.length);
                        if (streamedJobs.length >= MIN_STREAMING_JOBS_TO_REVEAL) {
                            setIsLoading(false);
                        }
                    },
                    onComplete: (total, summary) => {
                        const totalJobs = total ?? streamedJobs.length;
                        const finalSummary = summary || `Found ${totalJobs} job listing${totalJobs === 1 ? '' : 's'}.`;

                        setStreamingCount(totalJobs);
                        setSearchSummary(finalSummary);
                        setTargetExperience(expValue);
                        setIsStreaming(false);
                        setIsLoading(false);

                        setJobsForYouData({
                            jobs: streamedJobs,
                            profile: latestProfile,
                            searchSummary: finalSummary,
                            hasSearched: true,
                            targetExperience: expValue,

                        });
                    }
                }
            );
        } catch (err) {
            console.warn('Streaming fetch error:', err);
            const errorMsg = err?.message || 'Failed to find jobs. Please try again.';

            if (streamedJobs.length > 0) {
                const partialSummary = `Found ${streamedJobs.length} job listing${streamedJobs.length === 1 ? '' : 's'} before the search stopped.`;

                setJobs([...streamedJobs]);
                setProfile(latestProfile);
                setSearchSummary(partialSummary);
                setTargetExperience(expValue);
                setIsStreaming(false);
                setIsLoading(false);
                setError(errorMsg);

                setJobsForYouData({
                    jobs: streamedJobs,
                    profile: latestProfile,
                    searchSummary: partialSummary,
                    hasSearched: true,
                    targetExperience: expValue,

                });
                return;
            }

            await handleFindJobsFallback(overrides);
        }
    };

    // Fallback to batch API if streaming fails
    const handleFindJobsFallback = async (overrides = {}) => {
        const country = overrides.country ?? selectedCountry;
        const city = '';
        const type = overrides.jobType ?? jobType;
        const mode = overrides.workMode ?? workMode;

        setIsStreaming(false);
        setIsLoading(true);

        try {
            const data = await findMatchingJobs(
                resumeFile,
                country,
                city,
                type,
                mode,
                {
                    targetRole: overrides.targetRole || '',
                    targetIndustry: overrides.targetIndustry || '',
                    targetExperience: overrides.targetExperience || '',
                },

            );
            const jobsData = data.jobs || [];
            const profileData = data.profile || null;
            const summaryData = data.search_summary || '';

            const expValue = overrides.targetExperience || '';

            setJobs(jobsData);
            setProfile(profileData);
            setSearchSummary(summaryData);
            setTargetExperience(expValue);

            setJobsForYouData({
                jobs: jobsData,
                profile: profileData,
                searchSummary: summaryData,
                hasSearched: true,
                targetExperience: expValue,

            });

        } catch (err) {
            const errorMsg = err?.message || 'Failed to find jobs. Please try again.';
            setError(errorMsg);
            console.error('Error finding jobs:', err);
        } finally {
            setIsLoading(false);
        }
    };

    const handleReset = () => {
        // Clear all state
        clearFile();
        setJobs([]);
        setFilteredJobs([]);
        setProfile(null);
        setSearchSummary('');
        setHasSearched(false);
        setSelectedCountry('US');
        setError(null);
        setJobType('all');
        setWorkMode('all');
        setIsStreaming(false);
        setStreamingCount(0);

        // Clear persisted outputs
        resetJobsForYouStore();

        // Clear URL params
        window.history.replaceState(null, '', window.location.pathname);
    };

    const resetFilters = () => {
        setJobType('all');
        setWorkMode('all');
        setSelectedCountry('US');
        setJobsForYouData({ country: 'US' });
    };

    // Apply filters whenever jobs or filter criteria change
    useEffect(() => {
        if (!jobs.length) {
            setFilteredJobs([]);
            return;
        }

        let filtered = [...jobs];

        // Job Type Filter
        if (jobType !== 'all') {
            filtered = filtered.filter(job => {
                const jt = (job.job_type || job.type || '').toLowerCase();
                const employmentType = (job.employmentType || '').toLowerCase();
                const title = (job.title || '').toLowerCase();
                const combined = `${jt} ${employmentType}`;

                switch (jobType) {
                    case 'fulltime':
                        return combined.includes('full-time') || combined.includes('fulltime') ||
                            combined.includes('full time') || combined.includes('permanent') ||
                            combined.includes('regular') || title.includes('full-time') || title.includes('full time');
                    case 'parttime':
                        return combined.includes('part-time') || combined.includes('parttime') ||
                            combined.includes('part time') || combined.includes('casual') ||
                            title.includes('part-time') || title.includes('part time');

                    case 'internship':
                        return combined.includes('intern') || combined.includes('trainee') ||
                            combined.includes('graduate program') || combined.includes('apprentice') ||
                            title.includes('intern') || title.includes('trainee') ||
                            title.includes('apprentice');
                    default:
                        return true;
                }
            });
        }

        // Work Mode Filter (Remote/Hybrid/On-site)
        if (workMode !== 'all') {
            filtered = filtered.filter(job => {
                const explicitMode = (job.work_mode || job.workplaceType || '').toLowerCase();
                
                // If the backend/API explicitly labeled it, trust that first
                if (explicitMode === workMode) return true;
                if (workMode === 'onsite' && (explicitMode === 'on-site' || explicitMode === 'onsite')) return true;

                const location = (job.location || '').toLowerCase();
                const title = (job.title || '').toLowerCase();
                const desc = (job.description || '').toLowerCase().slice(0, 500);
                const combined = `${location} ${title} ${desc}`;

                const hasRemoteKw = combined.includes('remote') || combined.includes('work from home') || combined.includes('wfh');
                const hasHybridKw = combined.includes('hybrid') || combined.includes('partial remote');

                switch (workMode) {
                    case 'remote':
                        return explicitMode === 'remote' || (hasRemoteKw && !hasHybridKw);
                    case 'hybrid':
                        return explicitMode === 'hybrid' || hasHybridKw;
                    case 'onsite':
                        return explicitMode === 'onsite' || explicitMode === 'on-site' || (!hasRemoteKw && !hasHybridKw);
                    default:
                        return true;
                }
            });
        }

        // Sort
        if (sortBy === 'latest') {
            filtered.sort((a, b) => {
                const dateA = a.postedDate || '';
                const dateB = b.postedDate || '';
                // ISO dates sort lexicographically; relative dates need heuristic
                if (dateA.includes('-') && dateB.includes('-')) {
                    return dateB.localeCompare(dateA);
                }
                // Heuristic for relative dates ("1 day ago" < "3 days ago" < "1 week ago")
                const recency = (d) => {
                    if (!d) return 999;
                    const dl = d.toLowerCase();
                    if (dl.includes('just') || dl.includes('now') || dl.includes('today')) return 0;
                    const num = parseInt(dl) || 99;
                    if (dl.includes('hour')) return num * 0.04;
                    if (dl.includes('day')) return num;
                    if (dl.includes('week')) return num * 7;
                    if (dl.includes('month')) return num * 30;
                    return 99;
                };
                return recency(dateA) - recency(dateB);
            });
        }

        setFilteredJobs(filtered);
    }, [jobs, jobType, workMode, sortBy]);

    const handleCountryChange = (country) => {
        setSelectedCountry(country);
        setJobsForYouData({ country });
    };



    const handleJobTypeChange = (type) => {
        setJobType(type);
    };

    const handleWorkModeChange = (mode) => {
        setWorkMode(mode);
    };

    const handleApply = async (job) => {
        if (!resumeFile) {
            setError('Please upload your resume first');
            return;
        }

        try {
            await applyToJob(resumeFile, job.id, job.applyUrl || job.sourceUrl);

            // Mark job as applied
            setJobs(prev => prev.map(j =>
                j.id === job.id ? { ...j, hasApplied: true } : j
            ));
        } catch (err) {
            setError('Failed to submit application. Please try again.');
            console.error('Error applying:', err);
        }
    };

    const handleTailorResume = (job) => {
        if (!resumeFile) {
            setError('Please upload your resume first');
            return;
        }

        // Navigate to tailor resume page with resume file and full job description
        navigate('/tailor-resume', {
            state: {
                resumeFile: resumeFile,
                jobDescription: job.fullDescription || job.description || ''
            }
        });
    };

    const getSourceColor = (source) => {
        if (!source) return 'bg-[var(--bg-elevated)] text-[var(--text-secondary)]';
        const s = source.toLowerCase();
        if (s.includes('linkedin')) return 'bg-[rgba(74,147,219,0.1)] text-[#4a93db]';
        if (s.includes('indeed')) return 'bg-[var(--bg-elevated)] text-[var(--accent-primary)]';
        if (s.includes('glassdoor')) return 'bg-green-100 text-green-700';
        if (s.includes('naukri')) return 'bg-[#eef7fb] text-[#4a93db]';
        if (s.includes('monster')) return 'bg-red-100 text-red-700';
        if (s.includes('google')) return 'bg-yellow-100 text-yellow-700';
        if (s.includes('remoteok') || s.includes('remote ok')) return 'bg-[rgba(74,147,219,0.1)] text-[#4a93db]';
        if (s.includes('ziprecruiter')) return 'bg-emerald-100 text-emerald-700';
        if (s.includes('dice')) return 'bg-[var(--bg-elevated)] text-[var(--accent-primary)]';
        if (s.includes('simplyhired')) return 'bg-[rgba(74,147,219,0.1)] text-[#4a93db]';
        if (s.includes('careerbuilder')) return 'bg-amber-100 text-amber-700';
        if (s.includes('wellfound') || s.includes('angel')) return 'bg-rose-100 text-rose-700';
        if (s.includes('we work remotely') || s.includes('wwr')) return 'bg-[var(--bg-elevated)] text-[var(--accent-primary)]';
        if (s.includes('timesjobs')) return 'bg-cyan-100 text-cyan-700';
        if (s.includes('shine')) return 'bg-lime-100 text-lime-700';
        if (s.includes('freshersworld')) return 'bg-fuchsia-100 text-fuchsia-700';
        if (s.includes('foundit')) return 'bg-[var(--bg-elevated)] text-[var(--accent-primary)]';
        if (s.includes('getwork')) return 'bg-[var(--bg-elevated)] text-[var(--text-secondary)]';
        if (s.includes('apple')) return 'bg-[var(--bg-elevated)] text-[var(--text-primary)]';
        if (s.includes('amazon')) return 'bg-yellow-100 text-yellow-800';
        if (s.includes('x (twitter)') || s.includes('twitter')) return 'bg-zinc-100 text-zinc-800';
        if (s.includes('microsoft')) return 'bg-[rgba(74,147,219,0.1)] text-[#2563b8]';
        if (s.includes('meta')) return 'bg-[rgba(74,147,219,0.1)] text-[#4a93db]';
        if (s.includes('remote')) return 'bg-[var(--bg-elevated)] text-[var(--accent-primary)]';
        return 'bg-[var(--bg-elevated)] text-[var(--accent-primary)]';
    };

    const isNewJob = (postedDate) => {
        if (!postedDate) return false;
        const dl = postedDate.toLowerCase();
        if (dl.includes('just') || dl.includes('now') || dl.includes('today')) return true;
        if (dl.includes('yesterday') || dl.includes('1 day ago')) return true;
        // Check ISO date within 3 days
        if (postedDate.match(/^\d{4}-\d{2}-\d{2}/)) {
            const posted = new Date(postedDate);
            const threeDaysAgo = new Date();
            threeDaysAgo.setDate(threeDaysAgo.getDate() - 3);
            return posted >= threeDaysAgo;
        }
        // Relative: "X hours ago" or "2 days ago"
        const m = dl.match(/(\d+)\s*(hour|day)s?\s*ago/);
        if (m) {
            const num = parseInt(m[1]);
            const unit = m[2];
            if (unit === 'hour') return true;
            if (unit === 'day' && num <= 3) return true;
        }
        return false;
    };

    return (
        <>
        <LoadingTipsOverlay
            isVisible={(isLoading || isStreaming) && jobs.length < MIN_STREAMING_JOBS_TO_REVEAL}
            feature="jobs"
        />
        <div className="w-full">
            {/* Resume Upload Section */}
            <div className="text-center mb-10">
                <h2 className="text-3xl font-bold mb-3 text-[var(--text-primary)] flex items-center justify-center gap-3">
                    <Briefcase className="w-8 h-8 text-[var(--accent-primary)]" />
                    Find Jobs Suitable for You
                </h2>
                <p className="text-secondary max-w-2xl mx-auto">
                    Upload your resume to discover job opportunities that match your skills and experience.
                </p>
            </div>

            <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-6 lg:p-8 mb-8">

                {/* Job Filters */}
                <div className="mb-6 p-4 bg-[var(--bg-elevated)] rounded-xl border border-[var(--border-subtle)]">
                    <div className="flex items-center gap-2 mb-4">
                        <svg className="w-5 h-5 text-[var(--text-secondary)]" fill="none" viewBox="0 0 24 24" stroke="currentColor" aria-hidden="true">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2.586a1 1 0 01-.293.707l-6.414 6.414a1 1 0 00-.293.707V17l-4 4v-6.586a1 1 0 00-.293-.707L3.293 7.293A1 1 0 013 6.586V4z" />
                        </svg>
                        <h3 className="text-sm font-semibold text-[var(--text-primary)]">Job Filters</h3>
                        {(jobType !== 'all' || workMode !== 'all' || selectedCountry !== 'US') && (
                            <span className="px-2 py-0.5 bg-[var(--bg-elevated)] text-[var(--accent-primary)] text-xs rounded-full">
                                Active
                            </span>
                        )}
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                        {/* Country Selection */}
                        <div>
                            <label htmlFor="filter-country" className="block text-xs font-medium text-[var(--text-muted)] mb-1.5">
                                <MapPin className="w-3 h-3 inline mr-1" />
                                Country
                            </label>
                            <select
                                id="filter-country"
                                value={selectedCountry}
                                onChange={(e) => handleCountryChange(e.target.value)}
                                className="w-full px-3 py-2 border border-[var(--border-subtle)] rounded-lg text-sm text-[var(--text-secondary)] bg-[var(--bg-secondary)] hover:border-[#4a93db] focus:outline-none focus:border-[#4a93db] focus:ring-2 focus:ring-[#4a93db]/20 transition-all"
                            >
                                {countries.map((country) => (
                                    <option key={country} value={country}>
                                        {country}
                                    </option>
                                ))}
                            </select>
                        </div>



                        {/* Job Type */}
                        <div>
                            <label htmlFor="filter-job-type" className="block text-xs font-medium text-[var(--text-muted)] mb-1.5">Job Type</label>
                            <select
                                id="filter-job-type"
                                value={jobType}
                                onChange={(e) => handleJobTypeChange(e.target.value)}
                                className="w-full px-3 py-2 border border-[var(--border-subtle)] rounded-lg text-sm text-[var(--text-secondary)] bg-[var(--bg-secondary)] hover:border-[#4a93db] focus:outline-none focus:border-[#4a93db] focus:ring-2 focus:ring-[#4a93db]/20 transition-all"
                            >
                                <option value="all">All Types</option>
                                <option value="fulltime">Full-time</option>
                                <option value="parttime">Part-time</option>

                                <option value="internship">Internship</option>
                            </select>
                        </div>

                        {/* Work Mode */}
                        <div>
                            <label htmlFor="filter-work-mode" className="block text-xs font-medium text-[var(--text-muted)] mb-1.5">Work Mode</label>
                            <select
                                id="filter-work-mode"
                                value={workMode}
                                onChange={(e) => handleWorkModeChange(e.target.value)}
                                className="w-full px-3 py-2 border border-[var(--border-subtle)] rounded-lg text-sm text-[var(--text-secondary)] bg-[var(--bg-secondary)] hover:border-[#4a93db] focus:outline-none focus:border-[#4a93db] focus:ring-2 focus:ring-[#4a93db]/20 transition-all"
                            >
                                <option value="all">All Modes</option>
                                <option value="remote">Remote</option>
                                <option value="hybrid">Hybrid</option>
                                <option value="onsite">On-site</option>
                            </select>
                        </div>

                        {/* Reset Filters */}
                        <div className="flex items-end">
                            <button
                                onClick={resetFilters}
                                aria-label="Reset all filters"
                                className="w-full px-3 py-2 text-sm text-[var(--text-secondary)] border border-[var(--border-subtle)] rounded-lg hover:bg-[var(--bg-elevated)] hover:text-[var(--text-primary)] focus:outline-none focus:ring-2 focus:ring-[#4a93db]/20 transition-all"
                            >
                                Reset
                            </button>
                        </div>
                    </div>

                </div>

                {/* File Upload Area */}
                <div
                    onClick={() => fileInputRef.current?.click()}
                    onDragOver={handleDragOver}
                    onDragLeave={handleDragLeave}
                    onDrop={handleDrop}
                    className={`
                        relative border-2 border-dashed rounded-xl p-8 text-center cursor-pointer
                        transition-all duration-300
                        ${isDragging
                            ? 'border-[var(--border-active)] bg-[var(--bg-elevated)]'
                            : 'border-[var(--border-subtle)] hover:border-[#4a93db] hover:bg-[var(--bg-elevated)]'
                        }
                        ${resumeFile ? 'bg-green-50 border-green-300' : ''}
                    `}
                >
                    <input
                        ref={fileInputRef}
                        type="file"
                        accept=".pdf,.doc,.docx"
                        onChange={handleFileSelect}
                        className="hidden"
                    />

                    {resumeFile ? (
                        <div className="flex flex-col items-center">
                            <div className="w-12 h-12 rounded-full bg-green-100 flex items-center justify-center mb-3">
                                <CheckCircle className="w-6 h-6 text-green-600" />
                            </div>
                            <p className="text-sm font-medium text-[var(--text-primary)]">{resumeFile.name}</p>
                            <p className="text-xs text-[var(--text-muted)] mt-1">
                                {(resumeFile.size / 1024 / 1024).toFixed(2)} MB
                            </p>
                            <button
                                onClick={(e) => {
                                    e.stopPropagation();
                                    clearFile();
                                    setJobs([]);
                                    setHasSearched(false);
                                }}
                                className="text-xs text-[var(--accent-primary)] hover:text-[#2563b8] mt-2 underline"
                            >
                                Remove file
                            </button>
                        </div>
                    ) : (
                        <div className="flex flex-col items-center">
                            <div className="w-12 h-12 rounded-full bg-[var(--bg-elevated)] flex items-center justify-center mb-3">
                                <Upload className="w-6 h-6 text-[var(--accent-primary)]" />
                            </div>
                            <p className="text-sm font-medium text-[var(--text-primary)]">
                                Drop your resume here or click to browse
                            </p>
                            <p className="text-xs text-[var(--text-muted)] mt-1">
                                Supports PDF, DOC, DOCX (max 10MB)
                            </p>
                        </div>
                    )}
                </div>

                {/* Error Message */}
                {error && (
                    <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg">
                        <p className="text-sm text-red-600">{error}</p>
                    </div>
                )}

                {/* Find Jobs Button */}
                <button
                    onClick={handleFindJobsClick}
                    disabled={!resumeFile || isLoading || isStreaming}
                    className={`
                        w-full mt-6 py-4 rounded-xl font-semibold text-white
                        transition-all duration-300 flex items-center justify-center gap-2
                        ${!resumeFile || isLoading || isStreaming
                            ? 'bg-[var(--btn-disabled-bg)] cursor-not-allowed'
                            : 'btn-primary'
                        }
                    `}
                >
                    {isLoading ? (
                        <>
                            <Loader2 className="w-5 h-5 animate-spin" />
                            Analyzing Resume...
                        </>
                    ) : isStreaming ? (
                        <>
                            <Loader2 className="w-5 h-5 animate-spin" />
                            Finding Jobs... {streamingCount} found
                        </>
                    ) : (
                        <>
                            <Search className="w-5 h-5" />
                            Find Jobs
                        </>
                    )}
                </button>
            </div>
            {/* Job Listings - show during streaming or after complete */}
            {hasSearched && !isLoading && (
                <div className="space-y-4">
                    {filteredJobs.length === 0 && !isStreaming ? (
                        <div className="bg-[var(--bg-elevated)] border border-[var(--border-subtle)] rounded-2xl p-8 text-center">
                            <div className="w-16 h-16 rounded-full bg-[var(--bg-elevated)] flex items-center justify-center mx-auto mb-4">
                                <Search className="w-8 h-8 text-[var(--text-muted)]" />
                            </div>
                            <h3 className="text-lg font-semibold text-[var(--text-primary)] mb-2">No jobs found</h3>
                            <p className="text-sm text-[var(--text-muted)]">
                                Try uploading a different resume or check back later for new opportunities.
                            </p>
                        </div>
                    ) : (
                        <>
                            {/* Premium AI Profile Analysis Card - Flat & Clean */}
                            {profile && (
                                <div className="bg-[var(--bg-elevated)]/50 border border-[var(--border-active)] rounded-2xl mb-8 p-6 sm:p-8">
                                    {/* Header */}
                                    <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6 mb-8 pb-6 border-b border-[var(--border-active)]/50">
                                        <div className="flex items-center gap-4">
                                            <div className="w-12 h-12 rounded-xl bg-[var(--bg-elevated)] flex items-center justify-center text-[var(--accent-primary)] border border-[var(--border-active)]">
                                                <Zap className="w-6 h-6" />
                                            </div>
                                            <div>
                                                <h3 className="text-xl font-bold text-[var(--text-primary)]">
                                                    AI Analysis of Your Resume
                                                </h3>
                                                <p className="text-[var(--text-muted)] text-sm mt-1">Profile alignment and extracted skills</p>
                                            </div>
                                        </div>

                                    </div>

                                    {/* Core Stats Grid */}
                                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
                                        {/* Target Role */}
                                        <div className="p-4 rounded-xl bg-[var(--bg-secondary)] border border-[var(--border-subtle)]">
                                            <div className="flex items-center gap-2 text-[var(--accent-primary)] mb-2">
                                                <Briefcase className="w-4 h-4" />
                                                <span className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">Target Role</span>
                                            </div>
                                            <p className="text-lg font-bold text-[var(--text-primary)] leading-tight">
                                                {profile.target_title_canonical || profile.job_title}
                                            </p>
                                            {profile.job_title && profile.job_title !== (profile.target_title_canonical || profile.job_title) && (
                                                <p className="text-xs text-[var(--text-muted)] mt-1.5 font-medium flex items-center gap-1">
                                                    Original: {profile.job_title}
                                                </p>
                                            )}
                                        </div>

                                        {/* Skill Level */}
                                        <div className="p-4 rounded-xl bg-[var(--bg-secondary)] border border-[var(--border-subtle)]">
                                            <div className="flex items-center gap-2 text-[var(--accent-primary)] mb-2">
                                                <Award className="w-4 h-4" />
                                                <span className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">Skill Level</span>
                                            </div>
                                            <div className="mt-1">
                                                <span className="inline-flex items-center px-3 py-1 rounded-lg text-sm font-medium bg-[var(--bg-elevated)] text-[var(--accent-primary)]">
                                                    {profile.skill_level}
                                                </span>
                                            </div>
                                        </div>

                                        {/* Industry */}
                                        <div className="p-4 rounded-xl bg-[var(--bg-secondary)] border border-[var(--border-subtle)]">
                                            <div className="flex items-center gap-2 text-[var(--accent-primary)] mb-2">
                                                <Building2 className="w-4 h-4" />
                                                <span className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">Industry</span>
                                            </div>
                                            <p className="text-lg font-bold text-[var(--text-primary)] leading-tight">{profile.industry}</p>
                                        </div>

                                        {/* Experience */}
                                        {targetExperience && (
                                            <div className="p-4 rounded-xl bg-[var(--bg-secondary)] border border-[var(--border-subtle)]">
                                                <div className="flex items-center gap-2 text-[var(--accent-primary)] mb-2">
                                                    <Clock className="w-4 h-4" />
                                                    <span className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">Experience Map</span>
                                                </div>
                                                <div className="mt-1">
                                                    <span className="inline-flex items-center px-3 py-1 rounded-lg text-sm font-medium bg-[var(--bg-elevated)] text-[var(--accent-primary)]">
                                                        {experienceLabels[targetExperience] || `${targetExperience} yrs`}
                                                    </span>
                                                </div>
                                            </div>
                                        )}
                                    </div>

                                    {/* Skills Area */}
                                    <div className="grid md:grid-cols-2 gap-6">
                                        {profile.specializations && profile.specializations.length > 0 && (
                                            <div>
                                                <p className="text-sm font-medium text-[var(--text-muted)] mb-3 flex items-center gap-2">
                                                    <Star className="w-4 h-4 text-[var(--accent-primary)]" />
                                                    Core Specializations
                                                </p>
                                                <div className="flex flex-wrap gap-2">
                                                    {profile.specializations.map((spec, idx) => (
                                                        <span
                                                            key={idx}
                                                            className="px-3 py-1.5 bg-[var(--bg-elevated)] text-[var(--accent-primary)] text-sm rounded-lg border border-[var(--border-active)] font-medium"
                                                        >
                                                            {spec}
                                                        </span>
                                                    ))}
                                                </div>
                                            </div>
                                        )}
                                        
                                        {profile.key_skills && profile.key_skills.length > 0 && (
                                            <div>
                                                <p className="text-sm font-medium text-[var(--text-muted)] mb-3 flex items-center gap-2">
                                                    <Cpu className="w-4 h-4 text-[var(--accent-primary)]" />
                                                    Key Skills Identified
                                                </p>
                                                <div className="flex flex-wrap gap-2">
                                                    {profile.key_skills.map((skill, idx) => (
                                                        <span
                                                            key={idx}
                                                            className="px-3 py-1.5 bg-[var(--bg-secondary)] text-[var(--text-secondary)] text-sm rounded-lg border border-[var(--border-active)]"
                                                        >
                                                            {skill}
                                                        </span>
                                                    ))}
                                                </div>
                                            </div>
                                        )}
                                    </div>
                                </div>
                            )}

                            {/* Results Summary + Sort Controls */}
                            <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-4 mb-6">
                                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                                    <h3 className="text-lg font-semibold text-[var(--text-primary)] flex items-center gap-2">
                                        {isStreaming && <Loader2 className="w-4 h-4 animate-spin text-[var(--accent-primary)]" />}
                                        {isStreaming ? (
                                            <>Finding jobs... <span className="text-[var(--accent-primary)]">{streamingCount || jobs.length}</span> found</>
                                        ) : (
                                            <>Found {filteredJobs.length} matching job{filteredJobs.length !== 1 ? 's' : ''}</>
                                        )}
                                        {!isStreaming && filteredJobs.length !== jobs.length && (
                                            <span className="text-sm font-normal text-[var(--text-muted)] ml-2">
                                                (of {jobs.length} total)
                                            </span>
                                        )}
                                    </h3>
                                    <div className="flex items-center gap-2">
                                        <span className="text-sm text-[var(--text-muted)]">Sort:</span>
                                        <button
                                            onClick={() => setSortBy('relevance')}
                                            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${sortBy === 'relevance'
                                                ? 'bg-[var(--bg-elevated)] text-[var(--accent-primary)] border border-[var(--border-active)]'
                                                : 'bg-[var(--bg-elevated)]/50 text-[var(--text-secondary)] border border-[var(--border-subtle)] hover:bg-[var(--bg-elevated)]'
                                                }`}
                                        >
                                            Best Match
                                        </button>
                                        <button
                                            onClick={() => setSortBy('latest')}
                                            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all flex items-center gap-1 ${sortBy === 'latest'
                                                ? 'bg-[var(--bg-elevated)] text-[var(--accent-primary)] border border-[var(--border-active)]'
                                                : 'bg-[var(--bg-elevated)]/50 text-[var(--text-secondary)] border border-[var(--border-subtle)] hover:bg-[var(--bg-elevated)]'
                                                }`}
                                        >
                                            <Clock className="w-3 h-3" />
                                            Latest
                                        </button>
                                    </div>
                                </div>
                            </div>

                            {/* Job Cards */}
                            {filteredJobs.map((job) => (
                                <div
                                    key={job.id}
                                    className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-6 duration-300"
                                >
                                    <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
                                        <div className="flex-1">
                                            {/* Job Header */}
                                            <div className="flex items-start gap-3 mb-3">
                                                <div className="w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0" style={{ background: 'linear-gradient(to bottom right, rgba(74,147,219,0.15), rgba(37,99,184,0.15))' }}>
                                                    <Building2 className="w-6 h-6 text-[var(--accent-primary)]" />
                                                </div>
                                                <div className="flex-1 min-w-0">
                                                    <h4 className="text-lg font-semibold text-[var(--text-primary)] line-clamp-2 leading-tight">
                                                        {job.title}
                                                    </h4>
                                                    <p className="text-sm font-medium text-[var(--text-secondary)]">{job.company}</p>
                                                </div>
                                            </div>

                                            {/* Source + Date + Location row */}
                                            <div className="flex flex-wrap items-center gap-2 mb-3">
                                                <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-semibold ${getSourceColor(job.source)}`}>
                                                    <Globe className="w-3 h-3" />
                                                    {job.source}
                                                </span>
                                                {job.postedDate && (
                                                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-amber-50 text-amber-700 border border-amber-200">
                                                        <Clock className="w-3 h-3" />
                                                        {job.postedDate}
                                                    </span>
                                                )}
                                                {isNewJob(job.postedDate) && (
                                                    <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-bold bg-green-500 text-white animate-pulse">
                                                        NEW
                                                    </span>
                                                )}
                                                {job.location && (
                                                    <span className="flex items-center gap-1 text-sm text-[var(--text-muted)]">
                                                        <MapPin className="w-3.5 h-3.5" />
                                                        {job.location}
                                                    </span>
                                                )}
                                                {job.salary && (
                                                    <span className="flex items-center gap-1 text-sm text-[var(--text-muted)]">
                                                        <DollarSign className="w-3.5 h-3.5" />
                                                        {job.salary}
                                                    </span>
                                                )}
                                            </div>


                                            {/* Description */}
                                            {job.description ? (
                                                <div className="text-sm text-[var(--text-secondary)] mb-3 line-clamp-3 prose prose-sm prose-p:my-1 prose-a:text-blue-500 max-w-none">
                                                    <ReactMarkdown>{job.description}</ReactMarkdown>
                                                </div>
                                            ) : (
                                                <p className="text-sm text-[var(--text-muted)] italic mb-3">
                                                    Click "View Job" for full description and details
                                                </p>
                                            )}
                                        </div>

                                        {/* Actions */}
                                        <div className="flex flex-col gap-2 lg:min-w-[140px]">
                                            <button
                                                onClick={() => handleTailorResume(job)}
                                                className="px-4 py-2.5 rounded-xl font-medium text-sm btn-primary transition-all duration-300"
                                            >
                                                Tailor Resume to Job
                                            </button>
                                            {job.sourceUrl && job.sourceUrl !== '#' && (
                                                <a
                                                    href={job.sourceUrl}
                                                    target="_blank"
                                                    rel="noopener noreferrer"
                                                    className="px-4 py-2.5 rounded-xl font-medium text-sm text-[var(--text-secondary)] border border-[var(--border-subtle)] hover:bg-[var(--bg-elevated)] transition-colors flex items-center justify-center gap-2"
                                                >
                                                    <ExternalLink className="w-4 h-4" />
                                                    View Job
                                                </a>
                                            )}
                                        </div>
                                    </div>
                                </div>
                            ))}

                            {isStreaming && jobs.length >= MIN_STREAMING_JOBS_TO_REVEAL && (
                                <div className="flex items-center justify-center gap-3 rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-secondary)] px-6 py-5 text-[var(--text-secondary)]">
                                    <Loader2 className="w-5 h-5 animate-spin text-[var(--accent-primary)]" />
                                    <span className="text-sm font-medium">
                                        Loading more jobs... {streamingCount || jobs.length} found so far
                                    </span>
                                </div>
                            )}


                        </>
                    )}
                </div>
            )}

            {/* Upload New Resume Button - shown after results */}
            {hasSearched && !isLoading && jobs.length > 0 && (
                <div className="mt-8 flex justify-center">
                    <button
                        onClick={handleReset}
                        className="flex items-center gap-2 px-6 py-3 bg-[var(--bg-secondary)] border-2 border-[var(--border-active)] text-[var(--accent-primary)] rounded-xl font-medium hover:bg-[var(--bg-elevated)] hover:border-[#4a93db] transition-all duration-300"
                    >
                        <RefreshCw className="w-5 h-5" />
                        Upload New Resume
                    </button>
                </div>
            )}
        </div>

        {/* Job Preferences Multi-Step Modal */}
        {showPrefsModal && (
            <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4 animate-backdrop-in">
                <div className="bg-[var(--bg-secondary)] rounded-3xl max-w-5xl w-full overflow-hidden animate-scale-in max-h-[90vh] flex flex-col border border-[var(--border-subtle)]">
                    {/* Modal Header */}
                    <div className="relative px-6 pt-5 pb-4 border-b border-[var(--border-subtle)] flex-shrink-0">
                        <button
                            onClick={() => setShowPrefsModal(false)}
                            className="absolute top-4 right-4 p-1.5 rounded-lg text-[var(--text-muted)] hover:text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)] transition-colors"
                        >
                            <X className="w-5 h-5" />
                        </button>
                        <h3 className="text-xl font-bold text-[var(--text-primary)]">Job Preferences</h3>
                        <p className="text-sm text-[var(--text-muted)] mt-0.5">
                            {prefsStep === 1 && 'Select your professional category'}
                            {prefsStep === 2 && 'Choose your specific field'}
                            {prefsStep === 3 && 'Select your experience level'}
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
                                <React.Fragment key={s.num}>
                                    <div className="flex flex-col items-center gap-1.5">
                                        <div className={`w-9 h-9 rounded-full flex items-center justify-center text-sm font-bold transition-all duration-300 ${
                                            prefsStep === s.num
                                                ? 'text-white'
                                                : prefsStep > s.num
                                                    ? 'bg-[var(--bg-elevated)] text-[var(--accent-primary)]'
                                                    : 'bg-[var(--bg-elevated)] text-[var(--text-muted)]'
                                        }`} style={prefsStep === s.num ? { background: 'linear-gradient(to bottom right, #4a93db, #2563b8)' } : undefined}>
                                            {prefsStep > s.num ? <CheckCircle className="w-5 h-5" /> : s.num}
                                        </div>
                                        <span className={`text-xs font-medium ${
                                            prefsStep === s.num ? 'text-[var(--accent-primary)]' : prefsStep > s.num ? 'text-[var(--accent-primary)]' : 'text-[var(--text-muted)]'
                                        }`}>{s.label}</span>
                                    </div>
                                    {i < 2 && (
                                        <div className={`w-20 h-0.5 mx-1 mb-5 rounded-full transition-all duration-300 ${
                                            prefsStep > s.num ? 'bg-[var(--accent-primary)]' : 'bg-[var(--border-subtle)]'
                                        }`} />
                                    )}
                                </React.Fragment>
                            ))}
                        </div>
                    </div>

                    {/* Step Content */}
                    <div className="px-6 py-4 overflow-y-auto flex-1">
                        {/* Step 1: Category */}
                        {prefsStep === 1 && (
                            <div className="grid grid-cols-2 md:grid-cols-3 gap-3 animate-step-in" key="step-1">
                                {CATEGORIES.map((cat, idx) => (
                                    <button
                                        key={cat.id}
                                        onClick={() => setPrefCategory(cat.id)}
                                        className={`animate-card-stagger flex items-center gap-3 p-4 rounded-xl border-2 transition-all duration-200 text-left ${
                                            prefCategory === cat.id
                                                ? 'border-[var(--border-active)] bg-[var(--bg-elevated)] animate-select-pulse'
                                                : 'border-[var(--border-subtle)] bg-[var(--bg-elevated)]/50 hover:border-[var(--border-active)] hover:bg-[var(--bg-elevated)]/30'
                                        }`}
                                        style={{ animationDelay: `${idx * 40}ms` }}
                                    >
                                        <div className={`w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0 ${
                                            prefCategory === cat.id ? 'bg-[var(--bg-elevated)]' : 'bg-[var(--bg-elevated)]'
                                        }`}>
                                            <cat.icon className={`w-5 h-5 ${
                                                prefCategory === cat.id ? 'text-[var(--accent-primary)]' : 'text-[var(--text-muted)]'
                                            }`} />
                                        </div>
                                        <div className="min-w-0">
                                            <p className={`text-sm font-semibold truncate ${
                                                prefCategory === cat.id ? 'text-[var(--accent-primary)]' : 'text-[var(--text-secondary)]'
                                            }`}>{cat.label}</p>
                                            <p className="text-xs text-[var(--text-muted)]">{cat.subtitle}</p>
                                        </div>
                                    </button>
                                ))}
                            </div>
                        )}

                        {/* Step 2: Field */}
                        {prefsStep === 2 && (
                            <div className="grid grid-cols-2 md:grid-cols-3 gap-3 animate-step-in" key="step-2">
                                {(CATEGORIES.find(c => c.id === prefCategory)?.fields || []).map((field, idx) => (
                                    <button
                                        key={field.value}
                                        onClick={() => setPrefField(field.value)}
                                        className={`animate-card-stagger flex items-center gap-3 p-4 rounded-xl border-2 transition-all duration-200 text-left ${
                                            prefField === field.value
                                                ? 'border-[var(--border-active)] bg-[var(--bg-elevated)] animate-select-pulse'
                                                : 'border-[var(--border-subtle)] bg-[var(--bg-elevated)]/50 hover:border-[var(--border-active)] hover:bg-[var(--bg-elevated)]/30'
                                        }`}
                                        style={{ animationDelay: `${idx * 40}ms` }}
                                    >
                                        <div className={`w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0 ${
                                            prefField === field.value ? 'bg-[var(--bg-elevated)]' : 'bg-[var(--bg-elevated)]'
                                        }`}>
                                            <field.icon className={`w-5 h-5 ${
                                                prefField === field.value ? 'text-[var(--accent-primary)]' : 'text-[var(--text-muted)]'
                                            }`} />
                                        </div>
                                        <div className="min-w-0">
                                            <p className={`text-sm font-semibold truncate ${
                                                prefField === field.value ? 'text-[var(--accent-primary)]' : 'text-[var(--text-secondary)]'
                                            }`}>{field.value}</p>
                                            <p className="text-xs text-[var(--text-muted)]">{field.sub}</p>
                                        </div>
                                    </button>
                                ))}
                            </div>
                        )}

                        {/* Step 3: Experience */}
                        {prefsStep === 3 && (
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
                                        onClick={() => setPrefExperience(exp.value)}
                                        className={`animate-card-stagger flex items-center gap-3 p-4 rounded-xl border-2 transition-all duration-200 text-left ${
                                            prefExperience === exp.value
                                                ? 'border-[var(--border-active)] bg-[var(--bg-elevated)] animate-select-pulse'
                                                : 'border-[var(--border-subtle)] bg-[var(--bg-elevated)]/50 hover:border-[var(--border-active)] hover:bg-[var(--bg-elevated)]/30'
                                        }`}
                                        style={{ animationDelay: `${idx * 40}ms` }}
                                    >
                                        <div className={`w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0 ${
                                            prefExperience === exp.value ? 'bg-[var(--bg-elevated)]' : 'bg-[var(--bg-elevated)]'
                                        }`}>
                                            <exp.icon className={`w-5 h-5 ${
                                                prefExperience === exp.value ? 'text-[var(--accent-primary)]' : 'text-[var(--text-muted)]'
                                            }`} />
                                        </div>
                                        <div className="min-w-0">
                                            <p className={`text-sm font-semibold ${
                                                prefExperience === exp.value ? 'text-[var(--accent-primary)]' : 'text-[var(--text-secondary)]'
                                            }`}>{exp.label}</p>
                                            <p className="text-xs text-[var(--text-muted)]">{exp.sub}</p>
                                        </div>
                                    </button>
                                ))}
                            </div>
                        )}
                    </div>

                    {/* Modal Footer — Back / Next / Search */}
                    <div className="px-6 py-4 border-t border-[var(--border-subtle)] flex justify-between flex-shrink-0">
                        <button
                            onClick={() => {
                                if (prefsStep === 1) {
                                    setShowPrefsModal(false);
                                } else {
                                    if (prefsStep === 2) { setPrefCategory(''); setPrefField(''); }
                                    if (prefsStep === 3) { setPrefField(''); setPrefExperience(''); }
                                    setPrefsStep(prefsStep - 1);
                                }
                            }}
                            className="flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-sm font-medium text-[var(--text-muted)] border border-[var(--border-subtle)] hover:bg-[var(--bg-elevated)] transition-colors"
                        >
                            <ArrowLeft className="w-4 h-4" />
                            {prefsStep === 1 ? 'Cancel' : 'Back'}
                        </button>

                        <span className="text-xs text-[var(--text-muted)] italic">
                            Select an option to continue
                        </span>
                    </div>
                </div>
            </div>
        )}
        </>
    );
};

export default JobsForYou;
