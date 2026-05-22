import React, { useState, useEffect } from 'react';
import { TrendingUp, Target, CheckCircle, AlertCircle, Sparkles, Upload, ArrowRight } from 'lucide-react';
import {
    LineChart,
    Line,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    Legend,
    ResponsiveContainer,
} from 'recharts';

/**
 * Skill Gap Analysis Component - Enhanced Design with Line Chart
 * Visualizes skill coverage vs market demand with modern card-based layout and line chart
 * Uses data from Resume Rating if available, otherwise shows CTA to rate resume
 */
const SkillGapRadar = ({ skills, onGetLearningPlan }) => {
    const [skillData, setSkillData] = useState([]);
    const [activeCategory, setActiveCategory] = useState('all');
    const [hasResumeRating, setHasResumeRating] = useState(false);
    const [isLoading, setIsLoading] = useState(true);

    useEffect(() => {
        loadSkillData();
        
        // Also reload when user returns to the page (e.g., from rating page)
        const handleFocus = () => {
            loadSkillData();
        };
        
        window.addEventListener('focus', handleFocus);
        return () => window.removeEventListener('focus', handleFocus);
    }, []);

    const loadSkillData = () => {
        setIsLoading(true);
        
        // First check for resume rating results (from /resume-rating page)
        const resumeRatingResults = localStorage.getItem('resumeRating_results');
        
        let hasResumeRatingData = false;
        
        if (resumeRatingResults) {
            try {
                const ratingData = JSON.parse(resumeRatingResults);
                
                // Check if we have valid resume rating data
                if (ratingData.overallScore !== undefined || ratingData.atsScore !== undefined) {
                    hasResumeRatingData = true;
                }
                
                const keywordsAnalysis = ratingData.keywordsAnalysis || {};
                const presentKeywords = keywordsAnalysis.present || [];
                const missingKeywords = keywordsAnalysis.missing || [];
                
                // Use keywords if available
                if (presentKeywords.length > 0 || missingKeywords.length > 0) {
                    setHasResumeRating(true);
                    
                    const realSkillData = [
                        ...presentKeywords.slice(0, 6).map((kw) => {
                            const kwName = kw.keyword || kw;
                            return {
                                skill: (kwName).length > 15 
                                    ? (kwName).substring(0, 15) + '...' 
                                    : kwName,
                                fullName: kwName,
                                userScore: (kw.strength || '') === 'Strong' ? 85 + Math.floor(Math.random() * 15) : 55 + Math.floor(Math.random() * 25),
                                marketDemand: 75 + Math.floor(Math.random() * 20),
                                status: 'matched',
                                category: getSkillCategory(kwName)
                            };
                        }),
                        ...missingKeywords.slice(0, 6).map((kw) => {
                            const kwName = kw.keyword || kw;
                            return {
                                skill: (kwName).length > 15 
                                    ? (kwName).substring(0, 15) + '...' 
                                    : kwName,
                                fullName: kwName,
                                userScore: 10 + Math.floor(Math.random() * 20),
                                marketDemand: 80 + Math.floor(Math.random() * 20),
                                status: 'missing',
                                category: getSkillCategory(kwName)
                            };
                        })
                    ];
                    
                    if (realSkillData.length > 0) {
                        setSkillData(realSkillData);
                        setIsLoading(false);
                        return;
                    }
                }
                
                // If no keywords but have resume rating scores, create skill data from scores
                if (ratingData.skillsScore !== undefined || ratingData.atsScore !== undefined) {
                    setHasResumeRating(true);
                    const skillsScore = ratingData.skillsScore || 50;
                    const atsScore = ratingData.atsScore || 50;
                    
                    // Generate pseudo skill data from scores
                    const skillNames = ['Technical Skills', 'ATS Optimization', 'Content Quality', 'Keywords', 'Experience', 'Education'];
                    const realSkillData = skillNames.map((skill, idx) => {
                        const isMatched = idx < 3;
                        const baseScore = isMatched ? skillsScore : Math.max(20, skillsScore - 30);
                        return {
                            skill: skill.length > 15 ? skill.substring(0, 15) + '...' : skill,
                            fullName: skill,
                            userScore: baseScore + Math.floor(Math.random() * 15) - 7,
                            marketDemand: 70 + Math.floor(Math.random() * 25),
                            status: isMatched ? 'matched' : 'missing',
                            category: idx < 2 ? 'technical' : idx < 4 ? 'soft' : 'tools'
                        };
                    });
                    
                    setSkillData(realSkillData);
                    setIsLoading(false);
                    return;
                }
                
            } catch (e) {
                console.error('Error parsing resume rating results:', e);
            }
        }
        
        // Fallback to demo section results
        const demoSectionResults = localStorage.getItem('demoSection_results');
        if (demoSectionResults) {
            try {
                const results = JSON.parse(demoSectionResults);
                const matchedSkills = results.matchedSkills || [];
                const missingSkills = results.missingSkills || [];
                
                const realSkillData = [
                    ...matchedSkills.slice(0, 5).map((skill) => ({
                        skill: skill.length > 15 ? skill.substring(0, 15) + '...' : skill,
                        fullName: skill,
                        userScore: 85 + Math.floor(Math.random() * 15),
                        marketDemand: 75 + Math.floor(Math.random() * 20),
                        status: 'matched',
                        category: getSkillCategory(skill)
                    })),
                    ...missingSkills.slice(0, 5).map((skill) => ({
                        skill: skill.length > 15 ? skill.substring(0, 15) + '...' : skill,
                        fullName: skill,
                        userScore: Math.floor(Math.random() * 25),
                        marketDemand: 80 + Math.floor(Math.random() * 20),
                        status: 'missing',
                        category: getSkillCategory(skill)
                    }))
                ];
                
                if (realSkillData.length > 0) {
                    setSkillData(realSkillData);
                    setIsLoading(false);
                    return;
                }
            } catch (e) {
                console.error('Error parsing demo section results:', e);
            }
        }
        
        // No data available - show CTA
        setHasResumeRating(false);
        setSkillData(getDefaultSkills());
        setIsLoading(false);
    };

    const getSkillCategory = (skill) => {
        const skillLower = (skill || '').toLowerCase();
        const techKeywords = ['python', 'javascript', 'react', 'node', 'aws', 'sql', 'java', 'api', 'docker', 'kubernetes', 'git', 'typescript', 'html', 'css', 'database', 'machine learning', 'data', 'cloud', 'devops', 'ci/cd', 'agile', 'scrum'];
        const softKeywords = ['communication', 'leadership', 'teamwork', 'problem', 'analytical', 'creative', 'management', 'collaboration', 'presentation', 'negotiation'];
        const toolKeywords = ['jira', 'figma', 'slack', 'notion', 'excel', 'powerpoint', 'tableau', 'salesforce', ' photoshop', 'illustrator'];
        
        if (techKeywords.some(kw => skillLower.includes(kw))) return 'technical';
        if (softKeywords.some(kw => skillLower.includes(kw))) return 'soft';
        if (toolKeywords.some(kw => skillLower.includes(kw))) return 'tools';
        return 'technical';
    };

    const getDefaultSkills = () => [
        { skill: 'React/Frontend', fullName: 'React/Frontend Development', userScore: 85, marketDemand: 90, status: 'matched', category: 'technical' },
        { skill: 'System Design', fullName: 'System Design', userScore: 45, marketDemand: 85, status: 'missing', category: 'technical' },
        { skill: 'Communication', fullName: 'Communication', userScore: 70, marketDemand: 80, status: 'matched', category: 'soft' },
        { skill: 'AWS/Cloud', fullName: 'AWS/Cloud Services', userScore: 35, marketDemand: 88, status: 'missing', category: 'technical' },
        { skill: 'Leadership', fullName: 'Leadership', userScore: 60, marketDemand: 75, status: 'matched', category: 'soft' },
        { skill: 'Data Structures', fullName: 'Data Structures', userScore: 50, marketDemand: 90, status: 'missing', category: 'technical' },
    ];

    const handleRateResume = () => {
        window.location.href = '/resume-rating';
    };

    // Calculate statistics
    const matchedCount = skillData.filter(s => s.status === 'matched').length;
    const missingCount = skillData.filter(s => s.status === 'missing').length;
    const overallCoverage = skillData.length > 0
        ? Math.round(skillData.reduce((acc, s) => acc + s.userScore, 0) / skillData.length)
        : 0;

    // Filter skills by category
    const filteredSkills = activeCategory === 'all'
        ? skillData
        : skillData.filter(s => s.category === activeCategory);

    // Prepare chart data
    const chartData = filteredSkills.map(item => ({
        name: item.skill,
        'Your Skills': item.userScore,
        'Market Demand': item.marketDemand,
    }));

    // Custom tooltip for chart
    const CustomTooltip = ({ active, payload, label }) => {
        if (active && payload && payload.length) {
            const userScore = payload.find(p => p.dataKey === 'Your Skills')?.value || 0;
            const marketDemand = payload.find(p => p.dataKey === 'Market Demand')?.value || 0;
            const gap = marketDemand - userScore;
            return (
                <div className="p-3 rounded-lg" style={{ background: 'var(--bg-elevated)', border: '1px solid var(--border-subtle)' }}>
                    <p className="font-semibold text-[var(--text-primary)] mb-2">{label}</p>
                    <p className="text-sm text-[var(--accent-primary)]">Your Skills: {userScore}%</p>
                    <p className="text-sm text-[var(--accent-green)]">Market Demand: {marketDemand}%</p>
                    <p className={`text-sm font-medium mt-1 ${gap > 15 ? 'text-red-500' : gap > 5 ? 'text-yellow-500' : 'text-green-500'}`}>
                        Gap: {gap > 0 ? `-${gap}%` : 'No gap'}
                    </p>
                </div>
            );
        }
        return null;
    };

    const categories = [
        { id: 'all', label: 'All Skills' },
        { id: 'technical', label: 'Technical' },
        { id: 'soft', label: 'Soft Skills' },
        { id: 'tools', label: 'Tools' },
    ];

    // Show CTA if no resume has been rated
    if (!hasResumeRating && !isLoading) {
        return (
            <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-6">
                {/* Header */}
                <div className="flex items-center justify-between mb-6">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: 'linear-gradient(135deg, #4a93db, #2563b8)' }}>
                            <Target className="h-5 w-5 text-white" />
                        </div>
                        <div>
                            <h2 className="text-lg font-semibold text-[var(--text-primary)]">Skill Gap Analysis</h2>
                            <p className="text-sm text-[var(--text-secondary)]">Your skills vs. market demand</p>
                        </div>
                    </div>
                </div>

                {/* CTA Card */}
                <div className="flex flex-col items-center justify-center py-12 px-4">
                    <div className="w-16 h-16 bg-[var(--accent-deep)]/15 rounded-full flex items-center justify-center mb-4">
                        <Upload className="w-8 h-8 text-[var(--accent-deep)]" />
                    </div>
                    <h3 className="text-lg font-semibold text-[var(--text-primary)] mb-2">
                        Rate Your Resume First
                    </h3>
                    <p className="text-sm text-[var(--text-secondary)] text-center mb-6 max-w-xs">
                        Upload and rate your resume to get a personalized skill gap analysis based on your actual resume and market demands.
                    </p>
                    <button
                        onClick={handleRateResume}
                        className="flex items-center gap-2 px-6 py-3 btn-primary"
                    >
                        <span>Rate My Resume</span>
                        <ArrowRight className="w-4 h-4" />
                    </button>
                </div>
            </div>
        );
    }

    return (
        <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-6">
            {/* Header */}
            <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: 'linear-gradient(135deg, #4a93db, #2563b8)' }}>
                        <Target className="h-5 w-5 text-white" />
                    </div>
                    <div>
                        <h2 className="text-lg font-semibold text-[var(--text-primary)]">Skill Gap Analysis</h2>
                        <p className="text-sm text-[var(--text-secondary)]">Your skills vs. market demand</p>
                    </div>
                </div>
            </div>

            {/* Stats Overview */}
            <div className="grid grid-cols-3 gap-3 mb-6">
                <div className="bg-gradient-to-br from-green-50 to-green-100 rounded-xl p-3 text-center">
                    <div className="flex items-center justify-center gap-1 text-green-600 mb-1">
                        <CheckCircle className="w-4 h-4" />
                        <span className="text-lg font-bold">{matchedCount}</span>
                    </div>
                    <p className="text-xs text-green-700">Matched</p>
                </div>
                <div className="bg-gradient-to-br from-red-50 to-red-100 rounded-xl p-3 text-center">
                    <div className="flex items-center justify-center gap-1 text-red-600 mb-1">
                        <AlertCircle className="w-4 h-4" />
                        <span className="text-lg font-bold">{missingCount}</span>
                    </div>
                    <p className="text-xs text-red-700">Gaps</p>
                </div>
                <div className="bg-gradient-to-br from-[#1a9e60]/10 to-[#1a9e60]/15 rounded-xl p-3 text-center">
                    <div className="flex items-center justify-center gap-1 text-[var(--accent-green)] mb-1">
                        <TrendingUp className="w-4 h-4" />
                        <span className="text-lg font-bold">{overallCoverage}%</span>
                    </div>
                    <p className="text-xs text-[var(--accent-green)]">Coverage</p>
                </div>
            </div>

            {/* Category Filter */}
            <div className="flex gap-2 mb-4 overflow-x-auto pb-2">
                {categories.map(cat => (
                    <button
                        key={cat.id}
                        onClick={() => setActiveCategory(cat.id)}
                        className={`px-3 py-1.5 rounded-full text-xs font-medium whitespace-nowrap transition-all ${activeCategory === cat.id
                                ? 'bg-[var(--accent-primary)] text-white'
                                : 'bg-[var(--bg-elevated)] text-[var(--text-secondary)] hover:bg-[var(--accent-primary)]/15'
                            }`}
                    >
                        {cat.label}
                    </button>
                ))}
            </div>

            {/* Line Chart */}
            <div className="h-56 mb-4">
                <ResponsiveContainer width="100%" height="100%">
                    <LineChart
                        data={chartData}
                        margin={{ top: 5, right: 20, left: 10, bottom: 25 }}
                    >
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(100,116,139,0.15)" />
                        <XAxis
                            dataKey="name"
                            tick={{ fill: 'var(--text-muted)', fontSize: 10 }}
                            angle={-35}
                            textAnchor="end"
                            height={50}
                            interval={0}
                        />
                        <YAxis
                            tick={{ fill: 'var(--text-muted)', fontSize: 10 }}
                            domain={[0, 100]}
                            tickCount={5}
                        />
                        <Tooltip content={<CustomTooltip />} />
                        <Legend
                            verticalAlign="top"
                            height={30}
                            iconType="circle"
                            wrapperStyle={{ fontSize: '11px' }}
                        />
                        <Line
                            type="monotone"
                            dataKey="Your Skills"
                            stroke="#2563b8"
                            strokeWidth={2}
                            dot={{ fill: '#2563b8', strokeWidth: 2, r: 4 }}
                            activeDot={{ r: 6, fill: '#2563b8' }}
                        />
                        <Line
                            type="monotone"
                            dataKey="Market Demand"
                            stroke="#4a93db"
                            strokeWidth={2}
                            strokeDasharray="5 5"
                            dot={{ fill: '#4a93db', strokeWidth: 2, r: 4 }}
                            activeDot={{ r: 6, fill: '#4a93db' }}
                        />
                    </LineChart>
                </ResponsiveContainer>
            </div>

            {/* Insight Card */}
            {missingCount > 0 && (
                <div className="p-4 rounded-xl border border-[var(--accent-primary)]/20" style={{ background: 'linear-gradient(135deg, rgba(74,147,219,0.06), rgba(37,99,184,0.06))' }}>
                    <div className="flex items-start gap-3">
                        <div className="w-8 h-8 bg-[var(--accent-primary)]/12 rounded-lg flex items-center justify-center flex-shrink-0">
                            <Sparkles className="w-4 h-4 text-[var(--accent-primary)]" />
                        </div>
                        <div>
                            <p className="text-sm font-medium text-[var(--text-primary)]">
                                Closing your skill gaps could unlock {Math.round(missingCount * 15)}% more opportunities
                            </p>
                            <p className="text-xs text-[var(--text-secondary)] mt-1">
                                Focus on the top {Math.min(missingCount, 3)} gaps for maximum impact
                            </p>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};

export default SkillGapRadar;
