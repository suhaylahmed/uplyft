import React, { useState, useEffect, useRef, useCallback } from 'react';
import UploadStep from '../components/design-transfer/UploadStep';
import ProcessingStep from '../components/design-transfer/ProcessingStep';
import EditorStep from '../components/design-transfer/EditorStep';
import {
    startDesignTransfer,
    getDesignTransferStatus,
    getResumeJson,
} from '../api/designTransfer';

/**
 * DesignTransferPage — 3-step state machine: upload → processing → editor
 */
const DesignTransferPage = () => {
    const [step, setStep] = useState('upload'); // 'upload' | 'processing' | 'editor'
    const [jobId, setJobId] = useState(null);
    const [status, setStatus] = useState(null);
    const [resumeJson, setResumeJson] = useState(null);
    const pollRef = useRef(null);

    // Start job
    const handleStart = async (sourceFile, designFile) => {
        const res = await startDesignTransfer(sourceFile, designFile);
        setJobId(res.job_id);
        setStep('processing');
    };

    // Poll status when in processing step
    useEffect(() => {
        if (step !== 'processing' || !jobId) return;

        const poll = async () => {
            try {
                const statusRes = await getDesignTransferStatus(jobId);
                setStatus(statusRes);

                if (statusRes.status === 'completed') {
                    // Fetch resume JSON and switch to editor
                    const jsonRes = await getResumeJson(jobId);
                    setResumeJson(jsonRes.resume_json);
                    setStep('editor');
                } else if (statusRes.status === 'failed') {
                    // Stop polling on failure
                    return;
                }
            } catch (err) {
                console.error('Polling error:', err);
            }
        };

        // Poll immediately
        poll();

        // Then every 2 seconds
        pollRef.current = setInterval(poll, 2000);

        return () => {
            if (pollRef.current) clearInterval(pollRef.current);
        };
    }, [step, jobId]);

    return (
        <div className={`min-h-screen bg-surface relative ${step !== 'editor' ? 'overflow-hidden' : ''}`}>
            {/* Background orbs — hide in editor for cleaner look */}
            {step !== 'editor' && (
                <>
                    <div className="orb-warm w-[400px] h-[400px] top-[-5%] right-[-5%] opacity-20 fixed" />
                    <div className="orb-blue w-[300px] h-[300px] bottom-[20%] left-[-5%] opacity-15 fixed" />
                </>
            )}

            {/* Step content */}
            <div className={`relative z-10 ${step === 'editor' ? '' : ''}`}>
                {step === 'upload' && (
                    <UploadStep onStart={handleStart} />
                )}

                {step === 'processing' && (
                    <ProcessingStep status={status} />
                )}

                {step === 'editor' && jobId && resumeJson && (
                    <EditorStep jobId={jobId} initialResumeJson={resumeJson} />
                )}
            </div>
        </div>
    );
};

export default DesignTransferPage;
