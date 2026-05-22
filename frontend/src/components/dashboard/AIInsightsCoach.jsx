import React from 'react';
import {
    Sparkles, Lightbulb, Target, TrendingUp, Users, Award, Code,
    FileText, Search, PenTool, BarChart3, Clock, Monitor, Brain, Zap, Wrench, BookOpen,
    RefreshCw, Bug, Mic, Handshake, Mail, Link2, Smartphone, Globe, Calendar, UserCircle,
    Coffee, MessageSquare, Image, TrendingUp as Trending, Trophy
} from 'lucide-react';

/**
 * AI Career Coach Widget - Dynamic Daily Tips
 * Provides 4 personalized career tips that rotate daily including technical interview tips
 */
const AIInsightsCoach = ({ insights }) => {
    // Icon mapping for tips
    const tipIcons = {
        resume: FileText,
        technical: Code,
        interview: Mic,
        search: Search,
        networking: UserCircle,
        branding: Award,
        development: Lightbulb,
    };

    // Comprehensive pool of career tips - 35+ tips for variety including technical
    const tipPool = [
        // Resume Tips
        { message: "Quantify your achievements with numbers - 'Increased sales by 35%' is more impactful than 'Increased sales'.", category: 'resume' },
        { message: "Tailor your resume for each job application. Match keywords from the job description to pass ATS filters.", category: 'resume' },
        { message: "Start bullet points with strong action verbs like 'Led', 'Developed', 'Implemented', or 'Achieved'.", category: 'resume' },
        { message: "Include a mix of hard skills (technical) and soft skills (leadership, communication) on your resume.", category: 'resume' },
        { message: "Keep your resume to 1-2 pages. Recruiters spend an average of 7 seconds on initial review.", category: 'resume' },

        // Technical Interview Tips
        { message: "Practice coding problems daily on LeetCode or HackerRank. Focus on arrays, strings, and hash maps first.", category: 'technical' },
        { message: "For system design interviews, always start by clarifying requirements and estimating scale before diving into architecture.", category: 'technical' },
        { message: "When solving coding problems, talk through your thought process. Interviewers value communication as much as the solution.", category: 'technical' },
        { message: "Master Big O notation - be ready to analyze time and space complexity of your solutions.", category: 'technical' },
        { message: "Review core data structures: arrays, linked lists, trees, graphs, stacks, queues, and hash tables.", category: 'technical' },
        { message: "For behavioral questions in tech interviews, use the STAR method with specific technical project examples.", category: 'technical' },
        { message: "Practice explaining your past projects concisely - know the tech stack, your role, challenges, and impact.", category: 'technical' },
        { message: "Understand common algorithms: BFS, DFS, binary search, sorting algorithms, and dynamic programming basics.", category: 'technical' },
        { message: "For system design: know CAP theorem, database sharding, caching strategies, and load balancing concepts.", category: 'technical' },
        { message: "Practice debugging under pressure - explain your debugging process step by step during interviews.", category: 'technical' },

        // Interview Tips
        { message: "Practice the STAR method (Situation, Task, Action, Result) for behavioral interview questions.", category: 'interview' },
        { message: "Prepare 3-5 thoughtful questions to ask your interviewer - it shows genuine interest.", category: 'interview' },
        { message: "Arrive 10-15 minutes early for in-person interviews. For virtual, test your tech 30 minutes before.", category: 'interview' },
        { message: "Send a personalized thank-you email within 24 hours of your interview.", category: 'interview' },

        // Job Search Tips
        { message: "Leverage LinkedIn: 70% of professionals are hired at companies where they have a connection.", category: 'search' },
        { message: "Set up job alerts on multiple platforms - LinkedIn, Indeed, Glassdoor, and company career pages.", category: 'search' },
        { message: "Consider remote positions to expand your job search radius and opportunities.", category: 'search' },
        { message: "Apply early in the week - applications submitted Monday-Wednesday often get more attention.", category: 'search' },

        // Networking Tips
        { message: "Reach out to alumni from your school - they're often willing to help fellow graduates.", category: 'networking' },
        { message: "Request informational interviews to learn about roles and make genuine connections.", category: 'networking' },
        { message: "Engage with industry content on LinkedIn - comment thoughtfully on posts in your field.", category: 'networking' },

        // Personal Branding Tips
        { message: "Use a professional headshot on LinkedIn - profiles with photos get 21x more views.", category: 'branding' },
        { message: "Write a compelling LinkedIn headline that showcases your value proposition, not just your title.", category: 'branding' },
        { message: "Share your professional wins and learnings on social media to build your personal brand.", category: 'branding' },
        { message: "Request recommendations on LinkedIn from colleagues who can speak to your specific skills.", category: 'branding' },

        // Career Development Tips
        { message: "Dedicate 30 minutes daily to learning new skills relevant to your target role.", category: 'development' },
        { message: "Build a portfolio or case studies showcasing your best work and problem-solving abilities.", category: 'development' },
        { message: "Contribute to open source projects to demonstrate your coding skills and collaboration ability.", category: 'development' },
    ];

    // Generate deterministic daily tips based on current date
    const getDailyTips = () => {
        const today = new Date();
        const dayOfYear = Math.floor((today - new Date(today.getFullYear(), 0, 0)) / (1000 * 60 * 60 * 24));
        const seed = today.getFullYear() * 1000 + dayOfYear;

        // Simple deterministic shuffle based on date
        const shuffled = [...tipPool].sort((a, b) => {
            const hashA = (seed * (tipPool.indexOf(a) + 1)) % 100;
            const hashB = (seed * (tipPool.indexOf(b) + 1)) % 100;
            return hashA - hashB;
        });

        // Return 4 tips for the day, ensuring at least 1 technical tip
        const technicalTips = shuffled.filter(t => t.category === 'technical');
        const otherTips = shuffled.filter(t => t.category !== 'technical');

        // Mix: 1 technical + 3 others to make 4 total
        return [...technicalTips.slice(0, 1), ...otherTips.slice(0, 3)];
    };

    const dailyTips = getDailyTips();

    // Get category icon
    const getCategoryIcon = (category) => {
        switch (category) {
            case 'resume': return <Target className="w-4 h-4" />;
            case 'interview': return <Users className="w-4 h-4" />;
            case 'search': return <TrendingUp className="w-4 h-4" />;
            case 'networking': return <Users className="w-4 h-4" />;
            case 'branding': return <Award className="w-4 h-4" />;
            case 'development': return <Lightbulb className="w-4 h-4" />;
            case 'technical': return <Code className="w-4 h-4" />;
            default: return <Sparkles className="w-4 h-4" />;
        }
    };

    const getCategoryColor = (category) => {
        switch (category) {
            case 'resume': return 'bg-[var(--accent-primary)]/12 text-[var(--accent-primary)]';
            case 'interview': return 'bg-[var(--accent-deep)]/15 text-[var(--accent-deep)]';
            case 'search': return 'bg-green-100 text-green-600';
            case 'networking': return 'bg-[var(--accent-deep)]/15 text-[var(--accent-deep)]';
            case 'branding': return 'bg-[var(--accent-deep)]/15 text-[var(--accent-deep)]';
            case 'development': return 'bg-yellow-100 text-yellow-600';
            case 'technical': return 'bg-indigo-100 text-indigo-600';
            default: return 'bg-[var(--bg-elevated)] text-[var(--text-secondary)]';
        }
    };

    const getCategoryLabel = (category) => {
        switch (category) {
            case 'resume': return 'Resume';
            case 'interview': return 'Interview';
            case 'search': return 'Job Search';
            case 'networking': return 'Networking';
            case 'branding': return 'Branding';
            case 'development': return 'Growth';
            case 'technical': return 'Technical';
            default: return 'Tip';
        }
    };

    return (
        <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-6">
            {/* Header */}
            <div className="flex items-center gap-3 mb-6">
                <div className="w-10 h-10 rounded-full flex items-center justify-center" style={{ background: 'linear-gradient(135deg, #4a93db, #2563b8)' }}>
                    <Sparkles className="h-5 w-5 text-white" />
                </div>
                <div>
                    <h2 className="text-lg font-semibold text-[var(--text-primary)]">AI Career Coach</h2>
                    <p className="text-sm text-[var(--text-secondary)]">Today's personalized tips</p>
                </div>
            </div>

            {/* Daily Tips */}
            <div className="space-y-3 mb-6">
                {dailyTips.map((tip, index) => {
                    const TipIcon = tipIcons[tip.category] || Lightbulb;
                    return (
                        <div
                            key={index}
                            className="p-4 bg-[var(--bg-elevated)] rounded-xl border border-[var(--border-subtle)] hover:bg-[var(--accent-primary)]/8 hover:border-[var(--accent-primary)]/20 transition-all"
                        >
                            <div className="flex items-start gap-3">
                                <div className="w-8 h-8 rounded-lg bg-[var(--accent-primary)]/12 flex items-center justify-center flex-shrink-0">
                                    <TipIcon className="w-4 h-4 text-[var(--accent-primary)]" />
                                </div>
                                <div className="flex-1 min-w-0">
                                    <p className="text-sm text-[var(--text-secondary)] leading-relaxed">
                                        {tip.message}
                                    </p>
                                    <div className="mt-2">
                                        <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${getCategoryColor(tip.category)}`}>
                                            {getCategoryIcon(tip.category)}
                                            {getCategoryLabel(tip.category)}
                                        </span>
                                    </div>
                                </div>
                            </div>
                        </div>
                    );
                })}
            </div>

            {/* Tips refresh indicator */}
            <div className="text-center text-xs text-[var(--text-muted)] mb-4 flex items-center justify-center gap-1">
                <Sparkles className="w-3 h-3" /> New Tips Everyday
            </div>

        </div>
    );
};

export default AIInsightsCoach;