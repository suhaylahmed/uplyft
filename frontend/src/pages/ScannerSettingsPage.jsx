import React, { useState, useEffect } from 'react';
import { Plus, X, Loader2, Play, Search } from 'lucide-react';
import { listCompanies, listWatchedCompanies, watchCompany, unwatchCompany, triggerScan, getScanHistory } from '../api/scanner';

const ScannerSettingsPage = () => {
    const [allCompanies, setAllCompanies] = useState([]);
    const [watched, setWatched] = useState([]);
    const [scanResults, setScanResults] = useState([]);
    const [loading, setLoading] = useState(true);
    const [scanning, setScanning] = useState(false);
    const [error, setError] = useState(null);
    const [companySearch, setCompanySearch] = useState('');
    const [positiveKeywords, setPositiveKeywords] = useState('');
    const [negativeKeywords, setNegativeKeywords] = useState('');

    const fetchData = async () => {
        try {
            setLoading(true);
            const [companies, watchedData, history] = await Promise.all([
                listCompanies().catch(() => []),
                listWatchedCompanies().catch(() => []),
                getScanHistory().catch(() => []),
            ]);
            setAllCompanies(Array.isArray(companies) ? companies : companies?.companies || []);
            setWatched(Array.isArray(watchedData) ? watchedData : watchedData?.companies || []);
            setScanResults(Array.isArray(history) ? history : history?.results || []);
        } catch (err) {
            setError(err.message || 'Failed to load scanner settings');
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => { fetchData(); }, []);

    const handleWatch = async (companyId) => {
        try {
            await watchCompany(companyId);
            await fetchData();
            setCompanySearch('');
        } catch (err) {
            setError(err.message || 'Failed to watch company');
        }
    };

    const handleUnwatch = async (companyId) => {
        try {
            await unwatchCompany(companyId);
            await fetchData();
        } catch (err) {
            setError(err.message || 'Failed to unwatch company');
        }
    };

    const handleScan = async () => {
        try {
            setScanning(true);
            const results = await triggerScan();
            setScanResults(Array.isArray(results) ? results : results?.results || []);
        } catch (err) {
            setError(err.message || 'Scan failed');
        } finally {
            setScanning(false);
        }
    };

    const watchedIds = new Set(watched.map((w) => w.id || w.company_id));
    const filteredCompanies = allCompanies.filter(
        (c) => !watchedIds.has(c.id) && (c.name || '').toLowerCase().includes(companySearch.toLowerCase())
    );

    if (loading) {
        return (
            <div className="flex items-center justify-center min-h-[60vh]">
                <Loader2 className="h-8 w-8 animate-spin" style={{ color: 'var(--text-muted)' }} />
            </div>
        );
    }

    return (
        <div className="max-w-4xl mx-auto px-6 py-8">
            <h1 className="text-2xl font-bold mb-6" style={{ color: 'var(--text-primary)' }}>Scanner Settings</h1>

            {error && (
                <div className="mb-4 p-3 rounded-lg text-sm text-red-700 bg-red-50 border border-red-200">{error}</div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
                {/* Company Watchlist */}
                <div className="rounded-xl border p-5" style={{ borderColor: 'var(--border-subtle)' }}>
                    <h2 className="text-sm font-semibold mb-4" style={{ color: 'var(--text-primary)' }}>Company Watchlist</h2>

                    {/* Add Company */}
                    <div className="relative mb-4">
                        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4" style={{ color: 'var(--text-muted)' }} />
                        <input
                            value={companySearch}
                            onChange={(e) => setCompanySearch(e.target.value)}
                            placeholder="Search companies to add..."
                            className="w-full pl-9 pr-3 py-2 rounded-lg border text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/30"
                            style={{ borderColor: 'var(--border-subtle)', color: 'var(--text-primary)' }}
                        />
                        {companySearch && filteredCompanies.length > 0 && (
                            <div className="absolute top-full left-0 right-0 mt-1 rounded-lg border bg-white shadow-lg max-h-40 overflow-y-auto z-10" style={{ borderColor: 'var(--border-subtle)' }}>
                                {filteredCompanies.slice(0, 8).map((c) => (
                                    <button
                                        key={c.id}
                                        onClick={() => handleWatch(c.id)}
                                        className="w-full flex items-center gap-2 px-3 py-2 text-sm text-left hover:bg-gray-50 transition-colors"
                                        style={{ color: 'var(--text-primary)' }}
                                    >
                                        <Plus className="h-3.5 w-3.5" style={{ color: '#4a93db' }} />
                                        {c.name}
                                    </button>
                                ))}
                            </div>
                        )}
                    </div>

                    {/* Watched Companies */}
                    {watched.length === 0 ? (
                        <p className="text-sm" style={{ color: 'var(--text-muted)' }}>No companies watched yet.</p>
                    ) : (
                        <div className="space-y-2">
                            {watched.map((c) => (
                                <div key={c.id || c.company_id} className="flex items-center justify-between rounded-lg border px-3 py-2" style={{ borderColor: 'var(--border-subtle)' }}>
                                    <span className="text-sm font-medium" style={{ color: 'var(--text-primary)' }}>{c.name || c.company_name}</span>
                                    <button onClick={() => handleUnwatch(c.id || c.company_id)} className="p-1 rounded hover:bg-red-50 transition-colors">
                                        <X className="h-4 w-4 text-red-500" />
                                    </button>
                                </div>
                            ))}
                        </div>
                    )}
                </div>

                {/* Title Filters */}
                <div className="rounded-xl border p-5" style={{ borderColor: 'var(--border-subtle)' }}>
                    <h2 className="text-sm font-semibold mb-4" style={{ color: 'var(--text-primary)' }}>Title Filters</h2>
                    <div className="space-y-4">
                        <div>
                            <label className="block text-xs font-medium mb-1" style={{ color: 'var(--text-muted)' }}>Positive Keywords</label>
                            <input
                                value={positiveKeywords}
                                onChange={(e) => setPositiveKeywords(e.target.value)}
                                placeholder="engineer, developer, full-stack"
                                className="w-full rounded-lg border p-3 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/30"
                                style={{ borderColor: 'var(--border-subtle)', color: 'var(--text-primary)' }}
                            />
                            <p className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>Comma-separated — matches any</p>
                        </div>
                        <div>
                            <label className="block text-xs font-medium mb-1" style={{ color: 'var(--text-muted)' }}>Negative Keywords</label>
                            <input
                                value={negativeKeywords}
                                onChange={(e) => setNegativeKeywords(e.target.value)}
                                placeholder="senior, staff, principal"
                                className="w-full rounded-lg border p-3 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/30"
                                style={{ borderColor: 'var(--border-subtle)', color: 'var(--text-primary)' }}
                            />
                            <p className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>Comma-separated — excludes any</p>
                        </div>
                    </div>
                </div>
            </div>

            {/* Run Scan */}
            <div className="rounded-xl border p-5 mb-6" style={{ borderColor: 'var(--border-subtle)' }}>
                <div className="flex items-center justify-between mb-4">
                    <h2 className="text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>Scan Jobs</h2>
                    <button
                        onClick={handleScan}
                        disabled={scanning}
                        className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-white transition-colors disabled:opacity-50"
                        style={{ backgroundColor: '#4a93db' }}
                    >
                        {scanning ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
                        Run Scan Now
                    </button>
                </div>
                {scanResults.length > 0 ? (
                    <div className="space-y-2 max-h-64 overflow-y-auto">
                        {scanResults.slice(0, 10).map((result, i) => (
                            <div key={result.id || i} className="flex items-center justify-between rounded-lg border px-3 py-2" style={{ borderColor: 'var(--border-subtle)' }}>
                                <div className="min-w-0">
                                    <p className="text-sm font-medium truncate" style={{ color: 'var(--text-primary)' }}>{result.title || result.job_title || 'Job'}</p>
                                    <p className="text-xs truncate" style={{ color: 'var(--text-muted)' }}>{result.company || ''}</p>
                                </div>
                                {result.url && (
                                    <a href={result.url} target="_blank" rel="noopener noreferrer" className="text-xs font-medium flex-shrink-0 ml-2" style={{ color: '#4a93db' }}>
                                        View
                                    </a>
                                )}
                            </div>
                        ))}
                    </div>
                ) : (
                    <p className="text-sm" style={{ color: 'var(--text-muted)' }}>No scan results yet. Run a scan to find matching jobs.</p>
                )}
            </div>
        </div>
    );
};

export default ScannerSettingsPage;
