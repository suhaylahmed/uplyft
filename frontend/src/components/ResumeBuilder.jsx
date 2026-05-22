import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { getSavedResume, saveResume, parseResumeText, DEFAULT_RESUME } from '../api/resumeBuilder';
import { extractResumeText } from '../lib/extractResumeText';
import { TEMPLATES, TEMPLATE_LIST } from '../templates/index.js';
import ResumePreview from './ResumePreview';
import { getOptimizedResume, clearOptimizedResume, markResumeAsConsumed, saveDraftIndicator } from '../lib/resumeTransfer';
import AIEnhanceButton from './AIEnhanceButton';
import useAppStore from '../store/useAppStore';
import TemplateSelectionModal from './TemplateSelectionModal';

// ─── Debounce Hook ───
function useDebounce(value, delay) {
    const [debouncedValue, setDebouncedValue] = useState(value);
    useEffect(() => {
        const timer = setTimeout(() => setDebouncedValue(value), delay);
        return () => clearTimeout(timer);
    }, [value, delay]);
    return debouncedValue;
}

// ─── Section Header Component ───
const SectionHeader = ({ title, icon, onAdd, addLabel }) => (
    <div className="flex items-center justify-between mb-3 mt-6 first:mt-0">
        <h3 className="text-sm font-semibold text-primary flex items-center gap-2">
            {icon}
            {title}
        </h3>
        {onAdd && (
            <button
                onClick={onAdd}
                className="text-xs font-medium text-[#2563b8] hover:text-[#C026D3] flex items-center gap-1 transition-colors"
            >
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" /></svg>
                {addLabel || 'Add'}
            </button>
        )}
    </div>
);

// ─── Input Field Component ───
const InputField = ({ label, value, onChange, placeholder, type = 'text' }) => (
    <div>
        <label className="block text-xs font-medium text-secondary mb-1">{label}</label>
        <input
            type={type}
            value={value}
            onChange={onChange}
            placeholder={placeholder}
            className="w-full px-3 py-2.5 text-sm rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-secondary)] text-primary placeholder-[var(--text-muted)] focus:border-[#4a93db] focus:ring-1 focus:ring-[#4a93db] transition-colors outline-none"
        />
    </div>
);

// ─── Textarea Field Component ───
const TextareaField = ({ label, value, onChange, placeholder, rows = 3 }) => (
    <div>
        <label className="block text-xs font-medium text-secondary mb-1">{label}</label>
        <textarea
            value={value}
            onChange={onChange}
            placeholder={placeholder}
            rows={rows}
            className="w-full px-3 py-2.5 text-sm rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-secondary)] text-primary placeholder-[var(--text-muted)] focus:border-[#4a93db] focus:ring-1 focus:ring-[#4a93db] transition-colors outline-none resize-none"
        />
    </div>
);

// ─── Bullet List Editor ───
const BulletEditor = ({ bullets, onChange, placeholder }) => {
    const addBullet = () => onChange([...bullets, '']);
    const removeBullet = (idx) => onChange(bullets.filter((_, i) => i !== idx));
    const updateBullet = (idx, val) => {
        const updated = [...bullets];
        updated[idx] = val;
        onChange(updated);
    };

    return (
        <div className="space-y-1.5 mt-1">
            {bullets.map((b, idx) => (
                <div key={idx} className="flex gap-1.5 items-start">
                    <span className="text-[#1a9e60] text-xs mt-2.5">•</span>
                    <input
                        value={b}
                        onChange={(e) => updateBullet(idx, e.target.value)}
                        placeholder={placeholder || 'Add a bullet point...'}
                        className="flex-1 px-3 py-2 text-xs rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-secondary)] text-primary placeholder-[var(--text-muted)] focus:border-[#4a93db] focus:ring-1 focus:ring-[#4a93db] transition-colors outline-none"
                    />
                    <button
                        onClick={() => removeBullet(idx)}
                        className="text-muted hover:text-red-400 transition-colors p-1 mt-0.5"
                        title="Remove bullet"
                    >
                        <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
                    </button>
                </div>
            ))}
            <button
                onClick={addBullet}
                className="text-xs text-[#1a9e60] hover:text-[#158c54] flex items-center gap-1 mt-1 transition-colors"
            >
                <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" /></svg>
                Add bullet
            </button>
        </div>
    );
};

// ─── Entry Card ───
const EntryCard = ({ children, onRemove }) => (
    <div className="bg-[var(--bg-elevated)] rounded-xl border border-[var(--border-subtle)] p-5 space-y-4 relative group">
        {onRemove && (
            <button
                onClick={onRemove}
                className="absolute top-3 right-3 text-[var(--text-muted)] hover:text-red-500 transition-colors opacity-0 group-hover:opacity-100"
                title="Remove entry"
            >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" /></svg>
            </button>
        )}
        {children}
    </div>
);

// ─── Template Card ───
const TemplateCard = ({ template, isSelected, onClick }) => (
    <button
        onClick={onClick}
        className={`relative p-3 rounded-xl border-2 transition-all duration-200 text-left w-full ${isSelected
            ? 'border-[var(--border-active)] bg-[var(--bg-elevated)]'
            : 'border-borderLight bg-[var(--bg-secondary)] hover:border-[var(--border-active)]'
            }`}
    >
        <div className="flex items-center gap-3">
            <div
                className="w-8 h-10 rounded-md flex-shrink-0"
                style={{ backgroundColor: template.preview_color || '#e5e7eb', opacity: 0.85 }}
            />
            <div className="min-w-0">
                <p className="text-sm font-semibold text-primary truncate">{template.name}</p>
                <p className="text-xs text-muted truncate">{template.recommended_for?.join(', ')}</p>
            </div>
        </div>
        {isSelected && (
            <div className="absolute top-2 right-2">
                <svg className="w-4 h-4 text-[#4a93db]" fill="currentColor" viewBox="0 0 20 20"><path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" /></svg>
            </div>
        )}
    </button>
);

// ═══════════════════════════════════════
// ─── MAIN RESUME BUILDER COMPONENT ───
// ═══════════════════════════════════════
const ResumeBuilder = () => {
    const [resume, setResume] = useState(structuredClone(DEFAULT_RESUME));
    const [templates] = useState(TEMPLATE_LIST);
    const [selectedTemplate, setSelectedTemplate] = useState('ats_classic');
    const [isSaving, setIsSaving] = useState(false);
    const [isExporting, setIsExporting] = useState(false);
    const [lastSaved, setLastSaved] = useState(null);
    const [saveStatus, setSaveStatus] = useState('idle'); // idle | saving | saved | error
    const [loadError, setLoadError] = useState(null);
    const [isLoading, setIsLoading] = useState(true);
    const [isBuilderActive, setIsBuilderActive] = useState(false);
    const [isUploading, setIsUploading] = useState(false);
    const [uploadError, setUploadError] = useState(null);
    const [uploadSuccess, setUploadSuccess] = useState(null);
    const [toast, setToast] = useState(null); // Toast notification state
    const persistedInferredRole = useAppStore((state) => state.enhanceResume?.inferredRole || '');
    const isInitialMount = useRef(true);
    const isLoadingOptimizedResume = useRef(false); // Flag to prevent autosave during optimized resume load
    const hasLoadedOptimizedResume = useRef(false); // Track if we loaded an optimized resume
    const optimizedResumeLoadPromise = useRef(null); // Promise to track loading state
    const [isParsingResume, setIsParsingResume] = useState(false); // For loading skeleton
    const [pendingEnhancedResume, setPendingEnhancedResume] = useState(null); // Enhanced resume waiting for build
    const [uploadedFileName, setUploadedFileName] = useState(null); // Filename to show user
    const [pastedText, setPastedText] = useState('');
    const [resumeInput, setResumeInput] = useState(null); // { text, source, meta }
    const [showTemplateModal, setShowTemplateModal] = useState(false);
    const [templateConfirmed, setTemplateConfirmed] = useState(false);

    // Debug: Log resume state changes
    useEffect(() => {
        console.log('[ResumeBuilder] Resume state updated:', resume);
    }, [resume]);
    const location = useLocation();
    const navigate = useNavigate();

    const debouncedResume = useDebounce(resume, 600);
    const debouncedForSave = useDebounce(resume, 1200);

    // ─── Transform parsed resume to builder schema ───
    const transformParsedResume = (parsedData) => {
        console.log('[ResumeBuilder] Transforming parsed data:', parsedData);

        // Ensure contact object has all required fields
        const contact = {
            name: '',
            email: '',
            phone: '',
            website: '',
            location: '',
            linkedin: '',
            ...parsedData.contact,
        };

        // Transform experience - ensure bullets array exists
        const experience = (parsedData.experience || []).map(exp => ({
            company: exp.company || '',
            role: exp.role || '',
            dates: exp.dates || '',
            location: exp.location || '',
            bullets: Array.isArray(exp.bullets) ? exp.bullets : [],
        }));

        // Transform education - ensure details array exists
        const education = (parsedData.education || []).map(edu => ({
            institution: edu.institution || '',
            degree: edu.degree || '',
            dates: edu.dates || '',
            gpa: edu.gpa || '',
            details: Array.isArray(edu.details) ? edu.details : [],
        }));

        // Transform projects - ensure bullets array exists
        const projects = (parsedData.projects || []).map(proj => ({
            name: proj.name || '',
            description: proj.description || '',
            technologies: proj.technologies || '',
            bullets: Array.isArray(proj.bullets) ? proj.bullets : [],
        }));

        // Transform skills - backend returns [{category, items}], frontend expects [{category, items}]
        // or simple array. We'll normalize to the category/items format.
        let skills = parsedData.skills || [];
        if (skills.length > 0 && typeof skills[0] === 'string') {
            // Convert simple string array to category format
            skills = [{ category: 'Skills', items: skills }];
        } else if (skills.length === 0) {
            skills = [];
        }
        // Ensure each skill has proper structure
        skills = skills.map(skill => {
            if (typeof skill === 'string') {
                return { category: 'Skills', items: [skill] };
            }
            return {
                category: skill.category || 'Skills',
                items: Array.isArray(skill.items) ? skill.items : [],
            };
        });

        const transformed = {
            contact,
            summary: parsedData.summary || '',
            experience,
            education,
            projects,
            skills,
            certifications: (parsedData.certifications || []).map(cert => ({
                name: cert.name || '',
                issuer: cert.issuer || '',
                date: cert.date || '',
                credential_id: cert.credential_id || '',
            })),
        };

        console.log('[ResumeBuilder] Transformed resume:', transformed);
        return transformed;
    };

    // ─── Load saved resume on mount ───
    useEffect(() => {
        const init = async () => {
            setIsLoading(true);
            try {
                // Check for optimized resume from localStorage (from tailor-resume page)
                const optimizedResume = getOptimizedResume();
                console.log('[ResumeBuilder] Optimized resume from localStorage:', optimizedResume);

                if (optimizedResume && !optimizedResume.metadata.consumed) {
                    console.log('[ResumeBuilder] Loading optimized resume, text length:', optimizedResume.resumeText?.length);
                    isLoadingOptimizedResume.current = true;
                    hasLoadedOptimizedResume.current = false;
                    setIsParsingResume(true);
                    setIsUploading(true);
                    setUploadSuccess('Loading optimized resume...');

                    // Create a promise that resolves when loading is complete
                    optimizedResumeLoadPromise.current = (async () => {
                        try {
                            const result = await parseResumeText({
                                raw_text: optimizedResume.resumeText,
                                source: 'enhanced', // Backend only accepts 'pdf', 'docx', or 'enhanced'
                                meta: {
                                    jobTitle: optimizedResume.metadata.jobTitle,
                                    company: optimizedResume.metadata.company,
                                    matchScore: optimizedResume.metadata.matchScore,
                                }
                            });
                            console.log('[ResumeBuilder] Parse result:', result);

                            const parsed = result.resume;
                            console.log('[ResumeBuilder] Parsed resume from API:', parsed);

                            // Transform to ensure schema alignment
                            const transformedResume = transformParsedResume(parsed);
                            console.log('[ResumeBuilder] Setting resume state:', transformedResume);

                            setResume(transformedResume);
                            setSelectedTemplate('ats_classic');
                            setIsBuilderActive(true);
                            setUploadSuccess(null);

                            // Show success toast
                            const jobInfo = optimizedResume.metadata.jobTitle
                                ? ` for ${optimizedResume.metadata.jobTitle}`
                                : '';
                            setToast({
                                type: 'success',
                                message: `Optimized resume${jobInfo} loaded successfully!`,
                            });

                            // Mark as consumed so it doesn't reload on refresh
                            markResumeAsConsumed();
                            hasLoadedOptimizedResume.current = true;
                            console.log('[ResumeBuilder] Resume loaded and marked as consumed');
                        } catch (err) {
                            console.error('[ResumeBuilder] Failed to parse optimized resume:', err);
                            setUploadError('Failed to load optimized resume. Please try again.');
                            clearOptimizedResume();
                            // Fallback: show error but don't block the builder
                            setIsBuilderActive(true);
                            throw err;
                        } finally {
                            setIsUploading(false);
                            setIsParsingResume(false);
                            isLoadingOptimizedResume.current = false;
                            optimizedResumeLoadPromise.current = null;
                        }
                    })();

                    // Wait for the loading to complete before finishing init
                    try {
                        await optimizedResumeLoadPromise.current;
                    } catch (err) {
                        // Error already handled above
                        console.log('[ResumeBuilder] Optimized resume loading failed, continuing with default');
                    }
                } else if (location.state?.enhancedResume) {
                    // Auto-parse the enhanced resume text immediately via backend
                    // Backend will use LLM fallback (gpt-4o-mini) since CONFIDENCE_THRESHOLD=1.0
                    const enhancedText = location.state.enhancedResume;
                    setUploadedFileName('enhanced_resume.pdf');
                    setIsParsingResume(true);
                    setIsUploading(true);
                    setUploadSuccess('Parsing enhanced resume with AI...');
                    // Clean up navigation state so refresh doesn't trigger it again
                    navigate('/resume-builder', { replace: true, state: {} });

                    try {
                        const result = await parseResumeText({
                            raw_text: enhancedText,
                            source: 'enhanced',
                            meta: {},
                        });
                        const parsed = result.resume;
                        const transformedResume = transformParsedResume(parsed);
                        setResume(transformedResume);
                        setSelectedTemplate('ats_classic');
                        setIsBuilderActive(true);

                        const sectionCount = [
                            parsed.experience?.length > 0,
                            parsed.education?.length > 0,
                            parsed.skills?.length > 0,
                            parsed.projects?.length > 0,
                            parsed.summary?.length > 0,
                        ].filter(Boolean).length;

                        setUploadSuccess(
                            `Enhanced resume parsed! ${sectionCount} section${sectionCount !== 1 ? 's' : ''} detected. Select a template below.`
                        );
                        setToast({
                            type: 'success',
                            message: 'Enhanced resume parsed and loaded successfully!',
                        });
                    } catch (err) {
                        console.error('[ResumeBuilder] Enhanced resume parse error:', err);
                        // Fallback: store as pending so user can retry with Build Resume
                        setPendingEnhancedResume(enhancedText);
                        setUploadError('Auto-parse failed. Select a template and click Build Resume to retry.');
                    } finally {
                        setIsUploading(false);
                        setIsParsingResume(false);
                    }
                } else {
                    const resumeRes = await getSavedResume();
                    if (resumeRes.resume_json) {
                        const loaded = resumeRes.resume_json;
                        setResume({
                            contact: { ...DEFAULT_RESUME.contact, ...loaded.contact },
                            summary: loaded.summary || '',
                            experience: loaded.experience || [],
                            education: loaded.education || [],
                            projects: loaded.projects || [],
                            skills: loaded.skills || [],
                            certifications: loaded.certifications || [],
                        });
                        setSelectedTemplate(resumeRes.selected_template_id || 'ats_classic');
                    }
                }
            } catch (err) {
                console.error('Init error:', err);
                setLoadError('Failed to load data. You can still use the builder.');
            } finally {
                setIsLoading(false);
            }
        };
        init();
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, []);

    // ─── Auto-hide toast after 4 seconds ───
    useEffect(() => {
        if (toast) {
            const timer = setTimeout(() => setToast(null), 4000);
            return () => clearTimeout(timer);
        }
    }, [toast]);

    // ─── Autosave (skip initial mount and optimized resume loading) ───
    useEffect(() => {
        if (isLoading) return;
        if (isLoadingOptimizedResume.current) {
            console.log('[ResumeBuilder] Skipping autosave - optimized resume loading in progress');
            return;
        }
        if (!hasLoadedOptimizedResume.current && isInitialMount.current) {
            isInitialMount.current = false;
            console.log('[ResumeBuilder] Initial mount - skipping first autosave');
            return;
        }
        // If we just loaded an optimized resume, mark it and skip first autosave
        if (hasLoadedOptimizedResume.current) {
            hasLoadedOptimizedResume.current = false; // Reset for future edits
            isInitialMount.current = false;
            console.log('[ResumeBuilder] Optimized resume just loaded - skipping autosave');
            return;
        }
        const autoSave = async () => {
            setSaveStatus('saving');
            try {
                await saveResume(debouncedForSave, selectedTemplate);
                // Save draft indicator for overwrite detection
                saveDraftIndicator(debouncedForSave);
                setSaveStatus('saved');
                setLastSaved(new Date());
                setTimeout(() => setSaveStatus('idle'), 2000);
            } catch (err) {
                console.error('Autosave error:', err);
                setSaveStatus('error');
                setTimeout(() => setSaveStatus('idle'), 3000);
            }
        };
        autoSave();
    }, [debouncedForSave, selectedTemplate]);

    // ─── Update helpers ───
    const updateContact = (field, value) => {
        setResume(prev => ({
            ...prev,
            contact: { ...prev.contact, [field]: value },
        }));
    };

    // ─── Upload handler (extract text locally, defer parsing to Build Resume) ───
    const handleFileUpload = async (event) => {
        const file = event.target.files?.[0];
        if (!file) return;

        const validTypes = ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];
        const validExtensions = ['.pdf', '.docx'];
        const fileExt = file.name.toLowerCase().slice(file.name.lastIndexOf('.'));

        if (!validTypes.includes(file.type) && !validExtensions.includes(fileExt)) {
            setUploadError('Please upload a PDF or DOCX file.');
            return;
        }

        if (file.size > 10 * 1024 * 1024) {
            setUploadError('File too large. Maximum size is 10MB.');
            return;
        }

        setUploadError(null);
        setUploadSuccess(null);
        setIsUploading(true);

        try {
            const extracted = await extractResumeText(file);

            if (!extracted.raw_text || extracted.raw_text.trim().length < 30) {
                throw new Error('Could not extract meaningful text from the file. It may be image-based or corrupted.');
            }

            setResumeInput({
                text: extracted.raw_text,
                source: extracted.source,
                meta: extracted.meta,
            });
            setUploadedFileName(file.name);
            setUploadSuccess(`Text extracted from ${file.name}`);
            setShowTemplateModal(true);
            event.target.value = '';
        } catch (err) {
            console.error('Upload error:', err);
            setUploadError(err.message || 'Failed to extract text. Please try again.');
        } finally {
            setIsUploading(false);
        }
    };

    // ─── Paste text continue handler ───
    const handlePasteContinue = () => {
        if (!pastedText.trim() || pastedText.trim().length < 30) {
            setUploadError('Please paste at least 30 characters of resume content.');
            return;
        }
        setUploadError(null);
        setResumeInput({
            text: pastedText.trim(),
            source: 'enhanced',
            meta: { extraction_method: 'paste' },
        });
        setShowTemplateModal(true);
    };

    // ─── Handle Build Resume ───
    const handleBuildResume = async () => {
        // Parse raw resume input (from upload or paste)
        if (resumeInput) {
            setIsUploading(true);
            setIsParsingResume(true);
            try {
                const result = await parseResumeText({
                    raw_text: resumeInput.text,
                    source: resumeInput.source,
                    meta: resumeInput.meta || {},
                });

                const parsed = result.resume;
                const transformedResume = transformParsedResume(parsed);
                setResume(transformedResume);
                setResumeInput(null);

                const sectionCount = [
                    parsed.experience?.length > 0,
                    parsed.education?.length > 0,
                    parsed.skills?.length > 0,
                    parsed.projects?.length > 0,
                    parsed.summary?.length > 0,
                ].filter(Boolean).length;

                setToast({
                    type: 'success',
                    message: `Resume parsed! ${sectionCount} section${sectionCount !== 1 ? 's' : ''} detected.`,
                });
            } catch (err) {
                console.error('Parse error:', err);
                setUploadError('Failed to parse resume. Please try again.');
                setIsUploading(false);
                setIsParsingResume(false);
                return;
            } finally {
                setIsUploading(false);
                setIsParsingResume(false);
            }
        }
        // Fallback: pending enhanced resume (existing flow)
        else if (pendingEnhancedResume) {
            setIsUploading(true);
            setUploadSuccess('Parsing enhanced resume...');
            try {
                const result = await parseResumeText({
                    raw_text: pendingEnhancedResume,
                    source: 'enhanced',
                    meta: {}
                });
                const parsed = result.resume;
                setResume({
                    contact: { ...DEFAULT_RESUME.contact, ...parsed.contact },
                    summary: parsed.summary || '',
                    experience: parsed.experience || [],
                    education: parsed.education || [],
                    projects: parsed.projects || [],
                    skills: parsed.skills || [],
                    certifications: parsed.certifications || [],
                });
                setSelectedTemplate('ats_classic');
                setPendingEnhancedResume(null);
                setUploadedFileName(null);
                setUploadSuccess('Enhanced resume parsed successfully!');
            } catch (err) {
                console.error('Enhanced resume parse error:', err);
                setUploadError('Failed to parse enhanced resume. Please try again or upload a new file.');
            } finally {
                setIsUploading(false);
            }
        }
        setIsBuilderActive(true);
    };

    const updateExperience = (idx, field, value) => {
        setResume(prev => {
            const updated = [...prev.experience];
            updated[idx] = { ...updated[idx], [field]: value };
            return { ...prev, experience: updated };
        });
    };

    const addExperience = () => {
        setResume(prev => ({
            ...prev,
            experience: [...prev.experience, { company: '', role: '', dates: '', location: '', bullets: [] }],
        }));
    };

    const removeExperience = (idx) => {
        setResume(prev => ({
            ...prev,
            experience: prev.experience.filter((_, i) => i !== idx),
        }));
    };

    const updateEducation = (idx, field, value) => {
        setResume(prev => {
            const updated = [...prev.education];
            updated[idx] = { ...updated[idx], [field]: value };
            return { ...prev, education: updated };
        });
    };

    const addEducation = () => {
        setResume(prev => ({
            ...prev,
            education: [...prev.education, { institution: '', degree: '', dates: '', gpa: '', details: [] }],
        }));
    };

    const removeEducation = (idx) => {
        setResume(prev => ({
            ...prev,
            education: prev.education.filter((_, i) => i !== idx),
        }));
    };

    const updateProject = (idx, field, value) => {
        setResume(prev => {
            const updated = [...prev.projects];
            updated[idx] = { ...updated[idx], [field]: value };
            return { ...prev, projects: updated };
        });
    };

    const addProject = () => {
        setResume(prev => ({
            ...prev,
            projects: [...prev.projects, { name: '', description: '', technologies: '', bullets: [] }],
        }));
    };

    const removeProject = (idx) => {
        setResume(prev => ({
            ...prev,
            projects: prev.projects.filter((_, i) => i !== idx),
        }));
    };

    const updateSkill = (idx, field, value) => {
        setResume(prev => {
            const updated = [...prev.skills];
            updated[idx] = { ...updated[idx], [field]: value };
            return { ...prev, skills: updated };
        });
    };

    const addSkill = () => {
        setResume(prev => ({
            ...prev,
            skills: [...prev.skills, { category: '', items: [] }],
        }));
    };

    const removeSkill = (idx) => {
        setResume(prev => ({
            ...prev,
            skills: prev.skills.filter((_, i) => i !== idx),
        }));
    };

    // ─── PDF Export (client-side — captures rendered React preview) ───
    const handleExportPdf = async () => {
        setIsExporting(true);
        try {
            // Find the rendered resume preview element in the DOM
            const previewContainer = document.querySelector('[data-resume-preview]');
            if (!previewContainer) {
                alert('Resume preview not found. Please make sure the preview is visible.');
                return;
            }

            // Clone the preview HTML content
            const resumeHtml = previewContainer.innerHTML;

            // Open a new window with the resume content and print-optimized CSS
            const printWindow = window.open('', '_blank', 'width=850,height=1100');
            if (!printWindow) {
                alert('Popup blocked. Please allow popups for this site to download PDF.');
                return;
            }

            printWindow.document.write(`<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8" />
    <title>Resume - ${resume?.contact?.name || 'Download'}</title>
    <style>
        /* Reset */
        *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
        
        html, body {
            width: 100%;
            margin: 0;
            padding: 0;
            background: #fff;
            -webkit-print-color-adjust: exact !important;
            print-color-adjust: exact !important;
            color-adjust: exact !important;
        }

        body {
            display: flex;
            justify-content: center;
        }

        /* Remove the outer preview wrapper styles, keep only the resume content */
        body > div {
            width: 100%;
            max-width: 850px;
        }

        @media print {
            html, body { 
                margin: 0; 
                padding: 0;
                background: #fff;
            }
            @page { 
                size: letter; 
                margin: 0.3in; 
            }
        }
    </style>
</head>
<body>
    <div>${resumeHtml}</div>
</body>
</html>`);

            printWindow.document.close();

            // Wait for content to render, then trigger print
            setTimeout(() => {
                printWindow.focus();
                printWindow.print();
            }, 400);
        } catch (err) {
            console.error('PDF export error:', err);
            alert('Failed to generate PDF. Please try again.');
        } finally {
            setIsExporting(false);
        }
    };

    // ─── Render Helpers ───
    const renderTemplatePicker = () => (
        <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6">
            <h3 className="text-sm font-semibold text-primary mb-3 flex items-center gap-2">
                <svg className="w-4 h-4 text-[#2563b8]" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 5a1 1 0 011-1h14a1 1 0 011 1v2a1 1 0 01-1 1H5a1 1 0 01-1-1V5zM4 13a1 1 0 011-1h6a1 1 0 011 1v6a1 1 0 01-1 1H5a1 1 0 01-1-1v-6zM16 13a1 1 0 011-1h2a1 1 0 011 1v6a1 1 0 01-1 1h-2a1 1 0 01-1-1v-6z" /></svg>
                Template
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-1 xl:grid-cols-2 gap-2">
                {templates.map((t) => (
                    <TemplateCard
                        key={t.id}
                        template={t}
                        isSelected={selectedTemplate === t.id}
                        onClick={() => setSelectedTemplate(t.id)}
                    />
                ))}
            </div>
        </div>
    );

    // ─── Loading State ───
    if (isLoading || isParsingResume) {
        return (
            <div className="flex items-center justify-center py-32">
                <div className="text-center space-y-4">
                    <div className="w-10 h-10 border-3 border-[#4a93db] border-t-transparent rounded-full animate-spin mx-auto" />
                    <p className="text-secondary text-sm">
                        {isParsingResume ? 'Parsing optimized resume...' : 'Loading Resume Builder...'}
                    </p>
                    {isParsingResume && (
                        <p className="text-xs text-[var(--text-muted)]">This may take a few seconds</p>
                    )}
                </div>
            </div>
        );
    }

    return (
        <div className="max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 py-6 flex flex-col min-h-[calc(100vh-48px)]">
            {/* Toast Notification */}
            {toast && (
                <div className={`fixed top-20 right-4 z-50 px-4 py-3 rounded-lg flex items-center gap-2 animate-in slide-in-from-top-2 ${toast.type === 'success'
                    ? 'bg-green-500 text-white'
                    : 'bg-red-500 text-white'
                    }`}>
                    {toast.type === 'success' ? (
                        <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                        </svg>
                    ) : (
                        <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                        </svg>
                    )}
                    <span className="text-sm font-medium">{toast.message}</span>
                    <button
                        onClick={() => setToast(null)}
                        className="ml-2 p-1 hover:bg-white/20 rounded-full transition-colors"
                    >
                        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                        </svg>
                    </button>
                </div>
            )}

            {/* Top Bar */}
            <div className={`flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6 ${!isBuilderActive ? 'hidden' : ''}`}>
                <div>
                    <h1 className="text-2xl font-bold text-[var(--text-primary)]">Resume Builder</h1>
                    <p className="text-sm text-secondary mt-1">Create and customize your professional resume</p>
                </div>
                <div className="flex items-center gap-3">
                    {/* Save Status */}
                    <div className="flex items-center gap-1.5 text-xs">
                        {saveStatus === 'saving' && (
                            <><div className="w-2 h-2 bg-[#4a93db] rounded-full animate-pulse" /><span className="text-muted">Saving...</span></>
                        )}
                        {saveStatus === 'saved' && (
                            <><svg className="w-3.5 h-3.5 text-green-500" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" /></svg><span className="text-green-600">Saved</span></>
                        )}
                        {saveStatus === 'error' && (
                            <><svg className="w-3.5 h-3.5 text-red-400" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg><span className="text-red-500">Save failed</span></>
                        )}
                    </div>

                    {/* Export PDF */}
                    {isBuilderActive && (
                        <button
                            onClick={handleExportPdf}
                            disabled={isExporting}
                            className="btn-primary px-5 py-2.5 text-sm font-medium flex items-center gap-2 disabled:opacity-50"
                        >
                            {isExporting ? (
                                <><div className="w-4 h-4 border-2 border-white/40 border-t-white rounded-full animate-spin" />Exporting...</>
                            ) : (
                                <><svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" /></svg>Download PDF</>
                            )}
                        </button>
                    )}
                </div>
            </div>

            {loadError && (
                <div className="mb-4 p-3 bg-[var(--bg-elevated)] border border-[var(--border-active)] rounded-xl text-sm text-[#4a93db]">{loadError}</div>
            )}

            {!isBuilderActive ? (
                <div className="max-w-4xl mx-auto w-full mt-8 md:mt-12 flex-1">
                    <div className="text-center mb-10">
                        <h2 className="text-3xl font-bold text-[var(--text-primary)] mb-3">Let's build your resume</h2>
                        <p className="text-secondary text-base">Upload a resume, paste your content, or start from scratch</p>
                    </div>

                    {/* Input Options */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
                        {/* Upload Card */}
                        <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6 flex flex-col">
                            <div className="flex items-center gap-2 mb-2">
                                <svg className="w-5 h-5 text-[#D97706]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                                </svg>
                                <h3 className="text-base font-semibold text-primary">Upload Resume</h3>
                            </div>
                            <p className="text-xs text-muted mb-4">Upload a PDF or DOCX to auto-fill the builder</p>
                            <label className="cursor-pointer flex-1 flex flex-col justify-center">
                                <input
                                    type="file"
                                    accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                                    onChange={handleFileUpload}
                                    disabled={isUploading}
                                    className="hidden"
                                />
                                <div className={`w-full px-4 py-8 text-sm rounded-xl border-2 border-dashed border-[var(--border-active)] bg-[var(--bg-elevated)] text-center transition-all ${
                                    isUploading ? 'opacity-50 cursor-wait' : 'hover:border-[#4a93db] hover:bg-[var(--bg-elevated)] cursor-pointer'
                                }`}>
                                    {isUploading ? (
                                        <span className="flex flex-col items-center gap-2 text-[#4a93db]">
                                            <svg className="w-6 h-6 animate-spin" fill="none" viewBox="0 0 24 24">
                                                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                                                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                                            </svg>
                                            Extracting text...
                                        </span>
                                    ) : (
                                        <span className="flex flex-col items-center gap-2 text-secondary">
                                            <svg className="w-8 h-8 text-[#4a93db]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
                                            </svg>
                                            <span className="font-medium text-primary">Choose PDF or DOCX</span>
                                            <span className="text-xs text-muted">or drag and drop</span>
                                        </span>
                                    )}
                                </div>
                            </label>
                            {uploadedFileName && !isUploading && (
                                <div className="flex items-center gap-2 text-xs text-green-600 bg-green-50 px-3 py-2 rounded-lg mt-3">
                                    <svg className="w-4 h-4 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                                    </svg>
                                    {uploadedFileName}
                                </div>
                            )}
                        </div>

                        {/* Paste Card */}
                        <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6 flex flex-col">
                            <div className="flex items-center gap-2 mb-2">
                                <svg className="w-5 h-5 text-[#D97706]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
                                </svg>
                                <h3 className="text-base font-semibold text-primary">Paste Resume Text</h3>
                            </div>
                            <p className="text-xs text-muted mb-4">Copy and paste your resume content below</p>
                            <textarea
                                value={pastedText}
                                onChange={(e) => setPastedText(e.target.value)}
                                placeholder={'Paste your resume text here...\n\nInclude your name, experience, education, skills, and any other relevant information.'}
                                rows={6}
                                className="flex-1 w-full px-4 py-3 text-sm rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-secondary)] text-primary placeholder-[var(--text-muted)] focus:border-[#4a93db] focus:ring-1 focus:ring-[#4a93db] transition-colors outline-none resize-none min-h-[140px]"
                            />
                            <button
                                onClick={handlePasteContinue}
                                disabled={!pastedText.trim() || pastedText.trim().length < 30}
                                className="mt-3 w-full px-4 py-2.5 text-sm font-medium rounded-xl bg-gradient-to-r from-[var(--bg-elevated)] to-[var(--bg-elevated)] text-[#D97706] border border-[var(--border-active)] hover:from-[var(--bg-elevated)] hover:to-[var(--bg-elevated)] disabled:opacity-40 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-2"
                            >
                                Continue
                                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7l5 5m0 0l-5 5m5-5H6" />
                                </svg>
                            </button>
                        </div>
                    </div>

                    {/* Error message */}
                    {uploadError && (
                        <div className="flex items-center gap-2 text-sm text-red-500 bg-red-50 px-4 py-3 rounded-xl mb-6">
                            <svg className="w-5 h-5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                            </svg>
                            {uploadError}
                        </div>
                    )}

                    {/* OR divider */}
                    <div className="flex items-center gap-4 my-6">
                        <div className="flex-1 h-px bg-gradient-to-r from-transparent via-[var(--border-subtle)] to-transparent" />
                        <span className="text-sm text-muted font-medium px-2">or</span>
                        <div className="flex-1 h-px bg-gradient-to-r from-transparent via-[var(--border-subtle)] to-transparent" />
                    </div>

                    {/* Start from Scratch */}
                    <div className="text-center mb-8">
                        <button
                            onClick={() => setShowTemplateModal(true)}
                            className="inline-flex items-center gap-2 text-sm font-medium text-[#2563b8] hover:text-[#C026D3] transition-colors group"
                        >
                            <svg className="w-4 h-4 transition-transform group-hover:rotate-45" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                            </svg>
                            Start from scratch with a blank template
                        </button>
                    </div>

                    {/* Template Selection Status */}
                    {templateConfirmed && (
                        <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-active)] p-4 flex items-center justify-between mb-6">
                            <div className="flex items-center gap-3">
                                <div
                                    className="w-7 h-9 rounded-md"
                                    style={{ backgroundColor: TEMPLATES[selectedTemplate]?.preview_color || '#e5e7eb' }}
                                />
                                <div>
                                    <p className="text-sm font-semibold text-primary flex items-center gap-2">
                                        <svg className="w-4 h-4 text-green-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                                        </svg>
                                        {TEMPLATES[selectedTemplate]?.name}
                                    </p>
                                    <p className="text-xs text-muted mt-0.5">
                                        {TEMPLATES[selectedTemplate]?.recommended_for?.join(' · ')}
                                    </p>
                                </div>
                            </div>
                            <button
                                onClick={() => setShowTemplateModal(true)}
                                className="text-xs font-medium text-[#2563b8] hover:text-[#4F46E5] px-3 py-1.5 rounded-lg hover:bg-[var(--bg-elevated)] transition-all"
                            >
                                Change
                            </button>
                        </div>
                    )}

                    {/* Build Resume Button */}
                    <div className="flex justify-center pt-4 pb-12">
                        <button
                            onClick={handleBuildResume}
                            disabled={isUploading || isParsingResume}
                            className="btn-primary px-10 py-3.5 text-lg font-medium w-full sm:w-auto min-w-[240px] disabled:opacity-50"
                        >
                            {isUploading || isParsingResume ? (
                                <span className="flex items-center justify-center gap-2">
                                    <div className="w-5 h-5 border-2 border-white/40 border-t-white rounded-full animate-spin" />
                                    Parsing Resume...
                                </span>
                            ) : (
                                'Build Resume'
                            )}
                        </button>
                    </div>

                    {/* Template Selection Modal */}
                    <TemplateSelectionModal
                        isOpen={showTemplateModal}
                        onClose={() => setShowTemplateModal(false)}
                        initialTemplate={selectedTemplate}
                        onApplyTemplate={(templateId) => {
                            setSelectedTemplate(templateId);
                            setTemplateConfirmed(true);
                        }}
                    />
                </div>
            ) : (
                /* Main Two-Column Layout */
                <div className="flex flex-col lg:flex-row gap-6 flex-1" style={{ minHeight: 'calc(100vh - 200px)' }}>
                    {/* LEFT: Editor Panel */}
                    <div className="w-full lg:w-[42%] xl:w-[38%] space-y-4 overflow-y-auto lg:max-h-[calc(100vh-200px)] pr-1 pb-8"
                        style={{ scrollbarWidth: 'thin', scrollbarColor: '#4a93db80 transparent' }}>

                        {/* Keep Template Picker in Editor Sidebar */}
                        {renderTemplatePicker()}

                        {/* Contact Info */}
                        <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6">
                            <SectionHeader
                                title="Contact Information"
                                icon={<svg className="w-4 h-4 text-[#4a93db]" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" /></svg>}
                            />
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                                <InputField label="Full Name" value={resume.contact.name} onChange={(e) => updateContact('name', e.target.value)} placeholder="John Doe" />
                                <InputField label="Email" value={resume.contact.email} onChange={(e) => updateContact('email', e.target.value)} placeholder="john@example.com" type="email" />
                                <InputField label="Phone" value={resume.contact.phone} onChange={(e) => updateContact('phone', e.target.value)} placeholder="(555) 123-4567" />
                                <InputField label="Location" value={resume.contact.location} onChange={(e) => updateContact('location', e.target.value)} placeholder="San Francisco, CA" />
                                <InputField label="LinkedIn" value={resume.contact.linkedin} onChange={(e) => updateContact('linkedin', e.target.value)} placeholder="linkedin.com/in/johndoe" />
                                <InputField label="Website" value={resume.contact.website} onChange={(e) => updateContact('website', e.target.value)} placeholder="johndoe.com" />
                            </div>
                        </div>

                        {/* Summary */}
                        <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6">
                            <SectionHeader
                                title="Professional Summary"
                                icon={<svg className="w-4 h-4 text-[#2563b8]" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h7" /></svg>}
                            />
                            <div className="flex justify-end mb-1">
                                <AIEnhanceButton
                                    fieldText={resume.summary}
                                    section="summary"
                                    fieldLabel="summary"
                                    inferredRole={persistedInferredRole}
                                    onApply={(text) => setResume(prev => ({ ...prev, summary: text }))}
                                />
                            </div>
                            <TextareaField
                                value={resume.summary}
                                onChange={(e) => setResume(prev => ({ ...prev, summary: e.target.value }))}
                                placeholder="Write a brief professional summary highlighting your key skills and career goals..."
                                rows={4}
                            />
                        </div>

                        {/* Experience */}
                        <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6">
                            <SectionHeader
                                title="Experience"
                                icon={<svg className="w-4 h-4 text-[#D97706]" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" /></svg>}
                                onAdd={addExperience}
                                addLabel="Add Experience"
                            />
                            <div className="space-y-3">
                                {resume.experience.map((exp, idx) => (
                                    <EntryCard key={idx} onRemove={() => removeExperience(idx)}>
                                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                                            <InputField label="Company" value={exp.company} onChange={(e) => updateExperience(idx, 'company', e.target.value)} placeholder="Company Name" />
                                            <InputField label="Role" value={exp.role} onChange={(e) => updateExperience(idx, 'role', e.target.value)} placeholder="Software Engineer" />
                                            <InputField label="Dates" value={exp.dates} onChange={(e) => updateExperience(idx, 'dates', e.target.value)} placeholder="Jan 2023 – Present" />
                                            <InputField label="Location" value={exp.location} onChange={(e) => updateExperience(idx, 'location', e.target.value)} placeholder="San Francisco, CA" />
                                        </div>
                                        <div>
                                            <div className="flex items-center justify-between mb-1">
                                                <label className="block text-xs font-medium text-secondary">Key Achievements</label>
                                                <AIEnhanceButton
                                                    fieldText={exp.bullets.filter(b => b.trim()).join('\n')}
                                                    section="experience"
                                                    fieldLabel="bullet"
                                                    context={{ role: exp.role, company: exp.company }}
                                                    inferredRole={persistedInferredRole}
                                                    onApply={(text) => {
                                                        // AI returns a single improved bullet; replace the first non-empty or append
                                                        const newBullets = [...exp.bullets];
                                                        const emptyIdx = newBullets.findIndex(b => !b.trim());
                                                        if (emptyIdx >= 0) {
                                                            newBullets[emptyIdx] = text;
                                                        } else {
                                                            newBullets.push(text);
                                                        }
                                                        updateExperience(idx, 'bullets', newBullets);
                                                    }}
                                                />
                                            </div>
                                            <BulletEditor
                                                bullets={exp.bullets}
                                                onChange={(newBullets) => updateExperience(idx, 'bullets', newBullets)}
                                                placeholder="Describe an achievement or responsibility..."
                                            />
                                        </div>
                                    </EntryCard>
                                ))}
                                {resume.experience.length === 0 && (
                                    <p className="text-center text-xs text-muted py-4">No experience entries yet. Click "Add Experience" to start.</p>
                                )}
                            </div>
                        </div>

                        {/* Education */}
                        <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6">
                            <SectionHeader
                                title="Education"
                                icon={<svg className="w-4 h-4 text-[#2563b8]" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path d="M12 14l9-5-9-5-9 5 9 5z" /><path d="M12 14l6.16-3.422a12.083 12.083 0 01.665 6.479A11.952 11.952 0 0012 20.055a11.952 11.952 0 00-6.824-2.998 12.078 12.078 0 01.665-6.479L12 14z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 14l9-5-9-5-9 5 9 5zm0 0l6.16-3.422a12.083 12.083 0 01.665 6.479A11.952 11.952 0 0012 20.055a11.952 11.952 0 00-6.824-2.998 12.078 12.078 0 01.665-6.479L12 14zm-4 6v-7.5l4-2.222" /></svg>}
                                onAdd={addEducation}
                                addLabel="Add Education"
                            />
                            <div className="space-y-3">
                                {resume.education.map((edu, idx) => (
                                    <EntryCard key={idx} onRemove={() => removeEducation(idx)}>
                                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                                            <InputField label="Institution" value={edu.institution} onChange={(e) => updateEducation(idx, 'institution', e.target.value)} placeholder="Massachusetts Institute of Technology" />
                                            <InputField label="Degree" value={edu.degree} onChange={(e) => updateEducation(idx, 'degree', e.target.value)} placeholder="B.S. Computer Science" />
                                            <InputField label="Dates" value={edu.dates} onChange={(e) => updateEducation(idx, 'dates', e.target.value)} placeholder="Sep 2019 – May 2023" />
                                            <InputField label="GPA" value={edu.gpa} onChange={(e) => updateEducation(idx, 'gpa', e.target.value)} placeholder="3.8/4.0" />
                                        </div>
                                        <div>
                                            <div className="flex items-center justify-between mb-1">
                                                <label className="block text-xs font-medium text-secondary">Notable Details</label>
                                                <AIEnhanceButton
                                                    fieldText={edu.details.filter(d => d.trim()).join('\n')}
                                                    section="education"
                                                    fieldLabel="detail"
                                                    context={{ institution: edu.institution, degree: edu.degree }}
                                                    inferredRole={persistedInferredRole}
                                                    onApply={(text) => {
                                                        const newDetails = [...edu.details];
                                                        const emptyIdx = newDetails.findIndex(d => !d.trim());
                                                        if (emptyIdx >= 0) {
                                                            newDetails[emptyIdx] = text;
                                                        } else {
                                                            newDetails.push(text);
                                                        }
                                                        updateEducation(idx, 'details', newDetails);
                                                    }}
                                                />
                                            </div>
                                            <BulletEditor
                                                bullets={edu.details}
                                                onChange={(newDetails) => updateEducation(idx, 'details', newDetails)}
                                                placeholder="Coursework, honors, activities..."
                                            />
                                        </div>
                                    </EntryCard>
                                ))}
                                {resume.education.length === 0 && (
                                    <p className="text-center text-xs text-muted py-4">No education entries yet. Click "Add Education" to start.</p>
                                )}
                            </div>
                        </div>

                        {/* Projects */}
                        <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6">
                            <SectionHeader
                                title="Projects"
                                icon={<svg className="w-4 h-4 text-[#1a9e60]" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" /></svg>}
                                onAdd={addProject}
                                addLabel="Add Project"
                            />
                            <div className="space-y-3">
                                {resume.projects.map((proj, idx) => (
                                    <EntryCard key={idx} onRemove={() => removeProject(idx)}>
                                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                                            <InputField label="Project Name" value={proj.name} onChange={(e) => updateProject(idx, 'name', e.target.value)} placeholder="My Awesome Project" />
                                            <InputField label="Technologies" value={proj.technologies} onChange={(e) => updateProject(idx, 'technologies', e.target.value)} placeholder="React, Node.js, PostgreSQL" />
                                        </div>
                                        <div>
                                            <div className="flex items-center justify-between mb-1">
                                                <label className="block text-xs font-medium text-secondary">Description</label>
                                                <AIEnhanceButton
                                                    fieldText={proj.description}
                                                    section="project"
                                                    fieldLabel="description"
                                                    context={{ project: proj.name }}
                                                    inferredRole={persistedInferredRole}
                                                    onApply={(text) => updateProject(idx, 'description', text)}
                                                />
                                            </div>
                                            <textarea
                                                value={proj.description}
                                                onChange={(e) => updateProject(idx, 'description', e.target.value)}
                                                placeholder="Brief description of the project..."
                                                rows={2}
                                                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-secondary)] text-primary placeholder-[var(--text-muted)] focus:border-[#4a93db] focus:ring-1 focus:ring-[#4a93db] transition-colors outline-none resize-none"
                                            />
                                        </div>
                                        <div>
                                            <div className="flex items-center justify-between mb-1">
                                                <label className="block text-xs font-medium text-secondary">Key Points</label>
                                                <AIEnhanceButton
                                                    fieldText={proj.bullets.filter(b => b.trim()).join('\n')}
                                                    section="project"
                                                    fieldLabel="bullet"
                                                    context={{ project: proj.name }}
                                                    inferredRole={persistedInferredRole}
                                                    onApply={(text) => {
                                                        const newBullets = [...proj.bullets];
                                                        const emptyIdx = newBullets.findIndex(b => !b.trim());
                                                        if (emptyIdx >= 0) {
                                                            newBullets[emptyIdx] = text;
                                                        } else {
                                                            newBullets.push(text);
                                                        }
                                                        updateProject(idx, 'bullets', newBullets);
                                                    }}
                                                />
                                            </div>
                                            <BulletEditor
                                                bullets={proj.bullets}
                                                onChange={(newBullets) => updateProject(idx, 'bullets', newBullets)}
                                                placeholder="Contribution or feature highlight..."
                                            />
                                        </div>
                                    </EntryCard>
                                ))}
                                {resume.projects.length === 0 && (
                                    <p className="text-center text-xs text-muted py-4">No projects yet. Click "Add Project" to start.</p>
                                )}
                            </div>
                        </div>

                        {/* Skills */}
                        <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] p-6">
                            <SectionHeader
                                title="Skills"
                                icon={<svg className="w-4 h-4 text-[#D97706]" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" /></svg>}
                                onAdd={addSkill}
                                addLabel="Add Category"
                            />
                            <div className="space-y-3">
                                {resume.skills.map((skill, idx) => (
                                    <EntryCard key={idx} onRemove={() => removeSkill(idx)}>
                                        <InputField
                                            label="Category"
                                            value={skill.category}
                                            onChange={(e) => updateSkill(idx, 'category', e.target.value)}
                                            placeholder="Languages, Frameworks, Tools..."
                                        />
                                        <div>
                                            <label className="block text-xs font-medium text-secondary mb-1">Skills (comma-separated)</label>
                                            <input
                                                value={skill.items.join(', ')}
                                                onChange={(e) => updateSkill(idx, 'items', e.target.value.split(',').map(s => s.trim()).filter(Boolean))}
                                                placeholder="Python, JavaScript, TypeScript, Go..."
                                                className="w-full px-3 py-2.5 text-sm rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-secondary)] text-primary placeholder-[var(--text-muted)] focus:border-[#4a93db] focus:ring-1 focus:ring-[#4a93db] transition-colors outline-none"
                                            />
                                        </div>
                                    </EntryCard>
                                ))}
                                {resume.skills.length === 0 && (
                                    <p className="text-center text-xs text-muted py-4">No skills yet. Click "Add Category" to start.</p>
                                )}
                            </div>
                        </div>
                    </div>

                    {/* RIGHT: Preview Panel */}
                    <div className="w-full lg:flex-1 lg:sticky lg:top-20 lg:self-start">
                        <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] flex flex-col overflow-hidden" style={{ height: 'calc(100vh - 200px)' }}>
                            {/* Preview Header */}
                            <div className="flex items-center justify-between px-4 py-3 border-b border-borderLight bg-surface/50">
                                <div className="flex items-center gap-2">
                                    <div className="flex gap-1.5">
                                        <div className="w-2.5 h-2.5 rounded-full bg-red-300" />
                                        <div className="w-2.5 h-2.5 rounded-full bg-yellow-300" />
                                        <div className="w-2.5 h-2.5 rounded-full bg-green-300" />
                                    </div>
                                    <span className="text-xs text-muted font-medium ml-2">Live Preview</span>
                                </div>
                            </div>

                            {/* Resume Preview */}
                            <ResumePreview
                                resume={resume}
                                templateId={selectedTemplate}
                            />
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};

export default ResumeBuilder;
