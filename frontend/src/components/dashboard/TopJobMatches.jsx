import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAppStore } from '../../store/useAppStore';
import { getSuitableJobs } from '../../api/dashboard';
import { Building2, ExternalLink } from 'lucide-react';

const TopJobMatches = () => {
    const navigate = useNavigate();
    const storeJobs = useAppStore((state) => state.jobsForYou?.jobs ?? []);
    const [backendJobs, setBackendJobs] = useState([]);
    const [loading, setLoading] = useState(true);

    // Fetch persisted jobs from backend on mount
    useEffect(() => {
        const fetchJobs = async () => {
            try {
                const data = await getSuitableJobs();
                if (data.jobs && data.jobs.length > 0) {
                    setBackendJobs(data.jobs);
                }
            } catch {
                // silently fail — fall back to store jobs
            } finally {
                setLoading(false);
            }
        };
        fetchJobs();
    }, []);

    // Prefer store jobs (current session) → backend jobs (persisted from last session)
    const jobs = storeJobs.length > 0 ? storeJobs : backendJobs;

    if (loading && storeJobs.length === 0) {
        return (
            <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-5 h-full flex flex-col justify-center overflow-hidden relative">
                <h2 className="text-[13px] font-semibold text-[#1e293b] mb-3">Top Job Matches</h2>
                <div className="animate-pulse space-y-2">
                    <div className="h-8 bg-[#f1f5f9] rounded-lg" />
                    <div className="h-8 bg-[#f1f5f9] rounded-lg" />
                    <div className="h-8 bg-[#f1f5f9] rounded-lg" />
                </div>
            </div>
        );
    }

    if (jobs.length === 0) {
        return (
            <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-5 h-full flex flex-col justify-center overflow-hidden relative">
                <h2 className="text-[13px] font-semibold text-[#1e293b] mb-3">Top Job Matches</h2>
                <p className="text-[10px] text-[#94a3b8] mb-3">Search for jobs to see your latest matches</p>
                <button
                    onClick={() => navigate('/jobs-for-you')}
                    className="text-[10px] font-medium text-[#4a93db] hover:text-[#3a7fc0] transition-colors"
                >
                    Find Jobs →
                </button>
            </div>
        );
    }

    return (
        <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-5 h-full flex flex-col overflow-hidden relative">
            <div className="flex justify-between items-center mb-4">
                <h2 className="text-[13px] font-semibold text-[#1e293b]">Top Job Matches</h2>
                <button
                    onClick={() => navigate('/jobs-for-you')}
                    className="text-[9px] text-[#4a93db] hover:text-[#3a7fc0] transition-colors"
                >
                    View All →
                </button>
            </div>
            <div className="flex flex-col gap-2.5 flex-1 overflow-y-auto pr-1" style={{ scrollbarWidth: 'thin', scrollbarColor: '#cbd5e1 transparent' }}>
                {jobs.map((job, i) => (
                    <a
                        key={job.id || i}
                        href={job.sourceUrl || job.applyUrl || '#'}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center gap-2.5 p-2 rounded-lg hover:bg-[#f8fafc] transition-colors group cursor-pointer"
                    >
                        <Building2 className="w-3.5 h-3.5 shrink-0 text-[#94a3b8] group-hover:text-[#4a93db] transition-colors" />
                        <div className="min-w-0 flex-1">
                            <div className="text-[10px] font-semibold text-[#1e293b] truncate">{job.title}</div>
                            <div className="text-[9px] text-[#94a3b8] truncate">{job.company}{job.location ? ` · ${job.location}` : ''}</div>
                        </div>
                        {job.interviewProbability != null && (
                            <span className="text-[8px] font-semibold text-[#059669] bg-[rgba(16,185,129,0.1)] px-1.5 py-0.5 rounded-full shrink-0">
                                {job.interviewProbability}%
                            </span>
                        )}
                        <ExternalLink className="w-3 h-3 shrink-0 text-[#94a3b8] opacity-0 group-hover:opacity-100 transition-opacity" />
                    </a>
                ))}
            </div>
        </div>
    );
};

export default TopJobMatches;
