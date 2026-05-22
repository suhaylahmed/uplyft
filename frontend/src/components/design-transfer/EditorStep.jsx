import React, { useState, useCallback, useEffect, useRef } from 'react';
import { Save, RotateCcw, Download, FileText, Shield, Loader2 } from 'lucide-react';
import ResumeForm from './ResumeForm';
import ResumePreview from './ResumePreview';
import {
    updateResumeJson,
    getPreviewUrl,
    exportPdf,
    resetResume,
    downloadBlob,
    getResumeJson,
} from '../../api/designTransfer';

/**
 * EditorStep — Split panel: editable form (left) + live preview (right)
 */
const EditorStep = ({ jobId, initialResumeJson }) => {
    const [resumeJson, setResumeJson] = useState(initialResumeJson);
    const [refreshKey, setRefreshKey] = useState(Date.now());
    const [saving, setSaving] = useState(false);
    const [exportingDesign, setExportingDesign] = useState(false);
    const [exportingAts, setExportingAts] = useState(false);
    const [resetting, setResetting] = useState(false);
    const [saveStatus, setSaveStatus] = useState('');
    const debounceRef = useRef(null);
    const previewUrl = getPreviewUrl(jobId);

    // Debounced save + preview refresh
    const handleChange = useCallback((updatedJson) => {
        setResumeJson(updatedJson);

        // Debounce 700ms
        if (debounceRef.current) clearTimeout(debounceRef.current);
        debounceRef.current = setTimeout(async () => {
            try {
                setSaving(true);
                setSaveStatus('Saving...');
                await updateResumeJson(jobId, updatedJson);
                setRefreshKey(Date.now());
                setSaveStatus('Saved');
                setTimeout(() => setSaveStatus(''), 2000);
            } catch (err) {
                setSaveStatus('Save failed');
            } finally {
                setSaving(false);
            }
        }, 700);
    }, [jobId]);

    // Manual save
    const handleSave = async () => {
        setSaving(true);
        setSaveStatus('Saving...');
        try {
            await updateResumeJson(jobId, resumeJson);
            setRefreshKey(Date.now());
            setSaveStatus('Saved');
            setTimeout(() => setSaveStatus(''), 2000);
        } catch (err) {
            setSaveStatus('Save failed');
        } finally {
            setSaving(false);
        }
    };

    // Reset
    const handleReset = async () => {
        setResetting(true);
        try {
            await resetResume(jobId);
            const res = await getResumeJson(jobId);
            setResumeJson(res.resume_json);
            setRefreshKey(Date.now());
        } catch (err) {
            console.error('Reset failed:', err);
        } finally {
            setResetting(false);
        }
    };

    // Export Design PDF
    const handleExportDesign = async () => {
        setExportingDesign(true);
        try {
            const blob = await exportPdf(jobId, 'design');
            downloadBlob(blob, `resume_design_${jobId.slice(0, 8)}.pdf`);
        } catch (err) {
            console.error('Export failed:', err);
            alert('Design PDF export failed. Make sure Playwright is installed on the backend.');
        } finally {
            setExportingDesign(false);
        }
    };

    // Export ATS PDF
    const handleExportAts = async () => {
        setExportingAts(true);
        try {
            const blob = await exportPdf(jobId, 'ats');
            downloadBlob(blob, `resume_ats_${jobId.slice(0, 8)}.pdf`);
        } catch (err) {
            console.error('ATS export failed:', err);
            alert('ATS PDF export failed. Make sure Playwright is installed on the backend.');
        } finally {
            setExportingAts(false);
        }
    };

    return (
        <div className="flex flex-col h-[calc(100vh-64px)]">
            {/* Toolbar */}
            <div className="flex items-center justify-between px-4 py-2.5 bg-[var(--bg-secondary)] border-b border-[var(--border-subtle)] z-10">
                <div className="flex items-center gap-3">
                    <button
                        onClick={handleSave}
                        disabled={saving}
                        className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-sm font-medium bg-[var(--bg-elevated)] border border-[var(--border-subtle)] hover:bg-[var(--bg-elevated)] text-primary transition-all disabled:opacity-50"
                    >
                        {saving ? <Loader2 size={14} className="animate-spin" /> : <Save size={14} />}
                        Save
                    </button>
                    <button
                        onClick={handleReset}
                        disabled={resetting}
                        className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-sm font-medium bg-[var(--bg-elevated)] border border-[var(--border-subtle)] hover:bg-[var(--bg-elevated)] text-secondary transition-all disabled:opacity-50"
                    >
                        {resetting ? <Loader2 size={14} className="animate-spin" /> : <RotateCcw size={14} />}
                        Reset
                    </button>
                    {saveStatus && (
                        <span className={`text-xs font-medium ${saveStatus === 'Saved' ? 'text-green-500' : saveStatus === 'Save failed' ? 'text-red-500' : 'text-[var(--text-muted)]'}`}>
                            {saveStatus}
                        </span>
                    )}
                </div>
                <div className="flex items-center gap-2">
                    <button
                        onClick={handleExportDesign}
                        disabled={exportingDesign}
                        className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg text-sm font-semibold text-white btn-primary disabled:opacity-50"
                    >
                        {exportingDesign ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />}
                        Design PDF
                    </button>
                    <button
                        onClick={handleExportAts}
                        disabled={exportingAts}
                        className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg text-sm font-semibold bg-[#1e293b] hover:bg-[#0B0613] text-white transition-all disabled:opacity-50"
                    >
                        {exportingAts ? <Loader2 size={14} className="animate-spin" /> : <Shield size={14} />}
                        ATS PDF
                    </button>
                </div>
            </div>

            {/* Split panels */}
            <div className="flex-1 flex overflow-hidden">
                {/* Left: Editor form */}
                <div className="w-[40%] border-r border-[var(--border-subtle)] bg-[var(--bg-secondary)] overflow-hidden">
                    <ResumeForm resumeJson={resumeJson} onChange={handleChange} />
                </div>

                {/* Right: Preview */}
                <div className="w-[60%] overflow-hidden">
                    <ResumePreview previewUrl={previewUrl} refreshKey={refreshKey} />
                </div>
            </div>
        </div>
    );
};

export default EditorStep;
