import React, { useState, useEffect, useRef } from 'react';
import UploadStep from './UploadStep';
import ProcessingStep from './ProcessingStep';
import EditorStep from './EditorStep';
import {
    startDesignTransfer,
    getDesignTransferStatus,
    getResumeJson,
} from '../../api/designTransfer';

/**
 * DesignTransferFlow — Reusable 3-step state machine: upload → processing → editor
 * Embedded inside the Edit Resume "Custom Template Mimic" tab.
 */
const DesignTransferFlow = () => {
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
                    const jsonRes = await getResumeJson(jobId);
                    setResumeJson(jsonRes.resume_json);
                    setStep('editor');
                } else if (statusRes.status === 'failed') {
                    return;
                }
            } catch (err) {
                console.error('Polling error:', err);
            }
        };

        poll();
        pollRef.current = setInterval(poll, 2000);

        return () => {
            if (pollRef.current) clearInterval(pollRef.current);
        };
    }, [step, jobId]);

    return (
        <div className="relative">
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
    );
};

export default DesignTransferFlow;
