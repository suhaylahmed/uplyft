import { useState, useEffect } from 'react';
import {
  TrendingUp,
  AlertTriangle,
  CheckCircle,
  Target,
  Award,
  Clock,
  Zap,
  Briefcase,
  Globe,
  MapPin,
  ChevronRight,
  Lightbulb,
  BookOpen,
  Code
} from 'lucide-react';
import axios from 'axios';
import { API_BASE_URL } from '../api/client';

// Type definitions
interface ExperienceItem {
  title: string;
  company: string;
  start_date?: string;
  end_date?: string;
  responsibilities: string[];
}

interface EducationItem {
  degree: string;
  institution: string;
}

interface ProjectItem {
  name: string;
  description: string;
  technologies: string[];
}

interface ResumeData {
  name?: string;
  email?: string;
  skills: string[];
  experience: ExperienceItem[];
  education: EducationItem[];
  projects: ProjectItem[];
  certifications: string[];
  raw_text?: string;
}

interface InferredRole {
  primary_role: string;
  secondary_roles: string[];
  confidence: number;
}

interface MarketSnapshot {
  india_demand_score: number;
  global_demand_score: number;
  hiring_outlook: 'Strong' | 'Moderate' | 'Weak';
  summary: string;
}

interface Trends {
  hot_skills: string[];
  hot_tools: string[];
  declining_skills: string[];
  emerging_skills: string[];
  trend_notes: string;
}

interface AIImpact {
  ai_takeover_probability: number;
  risk_level: 'Low' | 'Medium' | 'High';
  explanation: string;
  time_horizon: string;
}

interface RecommendedPivot {
  target_role: string;
  why_this_role: string;
  bridge_skills_to_learn: string[];
  first_project_to_build: string;
}

interface PivotGuidance {
  pivot_needed: boolean;
  reason: string;
  recommended_pivots: RecommendedPivot[];
}

interface PortfolioProject {
  name: string;
  description: string;
  skills_proven: string[];
  difficulty: 'Easy' | 'Medium' | 'Hard';
  why_recruiters_like_it: string;
}

interface StayRelevantPlan {
  skills_to_learn_next: string[];
  certifications_to_consider: string[];
  portfolio_projects: PortfolioProject[];
  next_30_days: string[];
  next_90_days: string[];
}

interface CareerOutlookData {
  inferred_role: InferredRole;
  market_snapshot: MarketSnapshot;
  trends: Trends;
  ai_impact: AIImpact;
  pivot_guidance: PivotGuidance;
  stay_relevant_plan: StayRelevantPlan;
}

interface CareerOutlookSectionProps {
  resumeData: ResumeData;
  isVisible: boolean;
}

export default function CareerOutlookSection({ resumeData, isVisible }: CareerOutlookSectionProps) {
  const [careerData, setCareerData] = useState < CareerOutlookData | null > (null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState < string | null > (null);

  useEffect(() => {
    if (isVisible && resumeData && !careerData) {
      fetchCareerOutlook();
    }
  }, [isVisible, resumeData]);

  const fetchCareerOutlook = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await axios.post(`${API_BASE_URL}/api/v1/career-outlook`, resumeData);
      setCareerData(response.data);
    } catch (err) {
      console.error('Error fetching career outlook:', err);
      setError('Unable to generate career outlook. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  if (!isVisible) return null;

  if (loading) {
    return (
      <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-8">
        <div className="flex flex-col items-center justify-center py-12">
          <div className="w-12 h-12 rounded-full flex items-center justify-center animate-pulse" style={{ background: 'linear-gradient(135deg, #4a93db, #2563b8)' }}>
            <TrendingUp className="w-6 h-6 text-white" />
          </div>
          <p className="mt-4 text-muted">Analyzing market trends...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-8">
        <div className="text-center py-8">
          <AlertTriangle className="w-12 h-12 text-[#D97706] mx-auto mb-4" />
          <p className="text-secondary">{error}</p>
          <button
            onClick={fetchCareerOutlook}
            className="mt-4 px-4 py-2 text-white rounded-lg hover:opacity-90 transition-colors" style={{ background: 'linear-gradient(135deg, #4a93db, #2563b8)' }}
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  if (!careerData) return null;

  const { inferred_role, market_snapshot, trends, ai_impact, pivot_guidance, stay_relevant_plan } = careerData;

  return (
    <div className="bg-[var(--bg-secondary)] rounded-2xl border border-borderLight p-6">
      {/* Header */}
      <div className="flex items-center gap-3 mb-6">
        <div className="w-12 h-12 rounded-xl flex items-center justify-center" style={{ background: 'linear-gradient(135deg, #4a93db, #2563b8)' }}>
          <TrendingUp className="w-6 h-6 text-white" />
        </div>
        <div>
          <h3 className="text-xl font-semibold text-primary">Market Trends & Career Outlook</h3>
          <p className="text-sm text-muted">AI-powered career analysis and guidance</p>
        </div>
      </div>

      <div className="space-y-6">
        {/* Inferred Role */}
        <div className="rounded-xl p-5 border border-[#4a93db]/30" style={{ background: 'linear-gradient(135deg, rgba(74,147,219,0.08), rgba(37,99,184,0.08))' }}>
          <div className="flex items-center gap-2 mb-3">
            <Briefcase className="w-5 h-5 text-[#4a93db]" />
            <h4 className="font-semibold text-primary">Your Career Profile</h4>
          </div>
          <div className="flex flex-wrap items-center gap-3 mb-3">
            <span className="px-4 py-2 text-white rounded-full font-semibold" style={{ background: 'linear-gradient(135deg, #4a93db, #2563b8)' }}>
              {inferred_role.primary_role}
            </span>
            <span className="text-sm text-muted">
              Confidence: {inferred_role.confidence}%
            </span>
          </div>
          <div className="flex flex-wrap gap-2">
            <span className="text-sm text-muted">Also consider:</span>
            {inferred_role.secondary_roles.map((role, idx) => (
              <span key={idx} className="px-3 py-1 bg-[var(--bg-secondary)] border border-[#2563b8]/30 text-[#2563b8] text-sm rounded-full">
                {role}
              </span>
            ))}
          </div>
        </div>

        {/* Market Snapshot */}
        <div className="bg-[var(--bg-secondary)] rounded-xl p-5 border border-borderLight">
          <div className="flex items-center gap-2 mb-4">
            <Globe className="w-5 h-5 text-[#1a9e60]" />
            <h4 className="font-semibold text-primary">Market Demand</h4>
          </div>

          <div className="grid grid-cols-2 gap-4 mb-4">
            <div className="bg-[#2563b8]/10 rounded-lg p-4">
              <div className="flex items-center gap-2 mb-2">
                <MapPin className="w-4 h-4 text-[#2563b8]" />
                <span className="text-sm font-medium text-secondary">India Demand</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="flex-1 bg-[#2563b8]/20 rounded-full h-2">
                  <div
                    className="bg-[#2563b8] h-2 rounded-full transition-all duration-1000"
                    style={{ width: `${market_snapshot.india_demand_score}%` }}
                  />
                </div>
                <span className="text-lg font-bold text-[#2563b8]">{market_snapshot.india_demand_score}</span>
              </div>
            </div>

            <div className="bg-green-50 rounded-lg p-4">
              <div className="flex items-center gap-2 mb-2">
                <Globe className="w-4 h-4 text-green-600" />
                <span className="text-sm font-medium text-secondary">Global Demand</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="flex-1 bg-green-200 rounded-full h-2">
                  <div
                    className="bg-green-500 h-2 rounded-full transition-all duration-1000"
                    style={{ width: `${market_snapshot.global_demand_score}%` }}
                  />
                </div>
                <span className="text-lg font-bold text-green-600">{market_snapshot.global_demand_score}</span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2 mb-2">
            <span className="text-sm text-muted">Hiring Outlook:</span>
            <span className={`px-3 py-1 rounded-full text-sm font-medium ${market_snapshot.hiring_outlook === 'Strong' ? 'bg-green-100 text-green-700' :
              market_snapshot.hiring_outlook === 'Moderate' ? 'bg-yellow-100 text-yellow-700' :
                'bg-red-100 text-red-700'
              }`}>
              {market_snapshot.hiring_outlook}
            </span>
          </div>
          <p className="text-sm text-secondary">{market_snapshot.summary}</p>
        </div>

        {/* Trends */}
        <div className="bg-[var(--bg-secondary)] rounded-xl p-5 border border-borderLight">
          <div className="flex items-center gap-2 mb-4">
            <Zap className="w-5 h-5 text-yellow-600" />
            <h4 className="font-semibold text-primary">Industry Trends</h4>
          </div>

          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <p className="text-sm font-medium text-green-700 mb-2 flex items-center gap-1">
                <TrendingUp className="w-4 h-4" /> Hot Skills
              </p>
              <div className="flex flex-wrap gap-2">
                {trends.hot_skills.map((skill, idx) => (
                  <span key={idx} className="px-2 py-1 bg-green-100 text-green-700 text-xs rounded-md">
                    {skill}
                  </span>
                ))}
              </div>
            </div>

            <div>
              <p className="text-sm font-medium text-[#2563b8] mb-2 flex items-center gap-1">
                <Code className="w-4 h-4" /> Hot Tools
              </p>
              <div className="flex flex-wrap gap-2">
                {trends.hot_tools.map((tool, idx) => (
                  <span key={idx} className="px-2 py-1 bg-[#2563b8]/15 text-[#2563b8] text-xs rounded-md">
                    {tool}
                  </span>
                ))}
              </div>
            </div>

            <div>
              <p className="text-sm font-medium text-red-700 mb-2 flex items-center gap-1">
                <AlertTriangle className="w-4 h-4" /> Declining
              </p>
              <div className="flex flex-wrap gap-2">
                {trends.declining_skills.map((skill, idx) => (
                  <span key={idx} className="px-2 py-1 bg-red-100 text-red-700 text-xs rounded-md">
                    {skill}
                  </span>
                ))}
              </div>
            </div>

            <div>
              <p className="text-sm font-medium text-[#2563b8] mb-2 flex items-center gap-1">
                <Lightbulb className="w-4 h-4" /> Emerging
              </p>
              <div className="flex flex-wrap gap-2">
                {trends.emerging_skills.map((skill, idx) => (
                  <span key={idx} className="px-2 py-1 bg-[#2563b8]/15 text-[#2563b8] text-xs rounded-md">
                    {skill}
                  </span>
                ))}
              </div>
            </div>
          </div>

          <p className="mt-4 text-sm text-muted bg-[var(--bg-elevated)] p-3 rounded-lg">
            {trends.trend_notes}
          </p>
        </div>

        {/* AI Impact */}
        <div className={`rounded-xl p-5 border-2 ${ai_impact.ai_takeover_probability >= 50 ? 'bg-red-50 border-red-200' :
          ai_impact.ai_takeover_probability >= 40 ? 'bg-yellow-50 border-yellow-200' :
            'bg-green-50 border-green-200'
          }`}>
          <div className="flex items-center gap-2 mb-4">
            <div className={`w-10 h-10 rounded-full flex items-center justify-center ${ai_impact.ai_takeover_probability >= 50 ? 'bg-red-500' :
              ai_impact.ai_takeover_probability >= 40 ? 'bg-yellow-500' :
                'bg-green-500'
              }`}>
              <Zap className="w-5 h-5 text-white" />
            </div>
            <div>
              <h4 className="font-semibold text-primary">AI Impact Analysis</h4>
              <p className="text-sm text-muted">Automation Risk Assessment</p>
            </div>
          </div>

          <div className="mb-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-medium text-secondary">AI Takeover Probability</span>
              <span className={`text-2xl font-bold ${ai_impact.ai_takeover_probability >= 50 ? 'text-red-600' :
                ai_impact.ai_takeover_probability >= 40 ? 'text-yellow-600' :
                  'text-green-600'
                }`}>
                {ai_impact.ai_takeover_probability}%
              </span>
            </div>
            <div className={`h-3 rounded-full ${ai_impact.ai_takeover_probability >= 50 ? 'bg-red-200' :
              ai_impact.ai_takeover_probability >= 40 ? 'bg-yellow-200' :
                'bg-green-200'
              }`}>
              <div
                className={`h-3 rounded-full transition-all duration-1000 ${ai_impact.ai_takeover_probability >= 50 ? 'bg-red-500' :
                  ai_impact.ai_takeover_probability >= 40 ? 'bg-yellow-500' :
                    'bg-green-500'
                  }`}
                style={{ width: `${ai_impact.ai_takeover_probability}%` }}
              />
            </div>
          </div>

          <div className="flex items-center gap-4 mb-3">
            <span className="text-sm text-muted">Risk Level:</span>
            <span className={`px-3 py-1 rounded-full text-sm font-bold ${ai_impact.risk_level === 'High' ? 'bg-red-500 text-white' :
              ai_impact.risk_level === 'Medium' ? 'bg-yellow-500 text-white' :
                'bg-green-500 text-white'
              }`}>
              {ai_impact.risk_level}
            </span>
            <span className="text-sm text-muted">Time Horizon: {ai_impact.time_horizon}</span>
          </div>

          <p className="text-sm text-secondary">{ai_impact.explanation}</p>
        </div>

        {/* Pivot Guidance */}
        {pivot_guidance.pivot_needed && pivot_guidance.recommended_pivots.length > 0 && (
          <div className="rounded-xl p-5 border-2 border-[#D97706]/40" style={{ background: 'linear-gradient(135deg, rgba(74,147,219,0.08), rgba(37,99,184,0.08))' }}>
            <div className="flex items-start gap-3 mb-4">
              <div className="w-10 h-10 rounded-full text-white flex items-center justify-center flex-shrink-0" style={{ background: '#D97706' }}>
                <AlertTriangle className="w-5 h-5" />
              </div>
              <div>
                <h4 className="font-semibold text-[#B45309]">Career Pivot Recommended</h4>
                <p className="text-sm text-[#B45309]">{pivot_guidance.reason}</p>
              </div>
            </div>

            <div className="space-y-4">
              {pivot_guidance.recommended_pivots.map((pivot, idx) => (
                <div key={idx} className="bg-[var(--bg-secondary)] rounded-xl border border-[#D97706]/30 p-4">
                  <h5 className="font-bold text-lg text-primary mb-2">{pivot.target_role}</h5>
                  <p className="text-sm text-secondary mb-3">{pivot.why_this_role}</p>

                  <div className="mb-3">
                    <p className="text-xs font-medium text-muted mb-2">Bridge Skills to Learn:</p>
                    <div className="flex flex-wrap gap-2">
                      {pivot.bridge_skills_to_learn.map((skill, sIdx) => (
                        <span key={sIdx} className="px-2 py-1 bg-[#2563b8]/15 text-[#2563b8] text-xs rounded-md">
                          {skill}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="bg-[#D97706]/10 rounded-lg p-3">
                    <p className="text-xs font-medium text-[#B45309] mb-1">First Project to Build:</p>
                    <p className="text-sm text-[#B45309]">{pivot.first_project_to_build}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Stay Relevant Plan */}
        <div className="bg-[var(--bg-secondary)] rounded-xl p-5 border border-borderLight">
          <div className="flex items-center gap-2 mb-4">
            <Target className="w-5 h-5 text-[#D97706]" />
            <h4 className="font-semibold text-primary">Your Action Plan</h4>
          </div>

          {/* Skills to Learn */}
          <div className="mb-5">
            <p className="text-sm font-medium text-secondary mb-2 flex items-center gap-2">
              <BookOpen className="w-4 h-4" /> Skills to Learn Next
            </p>
            <div className="flex flex-wrap gap-2">
              {stay_relevant_plan.skills_to_learn_next.map((skill, idx) => (
                <span key={idx} className="px-3 py-1.5 bg-[#2563b8]/15 text-[#2563b8] text-sm rounded-lg font-medium">
                  {skill}
                </span>
              ))}
            </div>
          </div>

          {/* Certifications */}
          <div className="mb-5">
            <p className="text-sm font-medium text-secondary mb-2 flex items-center gap-2">
              <Award className="w-4 h-4" /> Certifications to Consider
            </p>
            <div className="flex flex-wrap gap-2">
              {stay_relevant_plan.certifications_to_consider.map((cert, idx) => (
                <span key={idx} className="px-3 py-1.5 bg-yellow-100 text-yellow-700 text-sm rounded-lg font-medium">
                  {cert}
                </span>
              ))}
            </div>
          </div>

          {/* Portfolio Projects */}
          <div className="mb-5">
            <p className="text-sm font-medium text-secondary mb-3 flex items-center gap-2">
              <Code className="w-4 h-4" /> High-Signal Portfolio Projects
            </p>
            <div className="space-y-3">
              {stay_relevant_plan.portfolio_projects.map((project, idx) => (
                <div key={idx} className="bg-[var(--bg-elevated)] rounded-lg p-4 border border-[var(--border-subtle)]">
                  <div className="flex items-start justify-between mb-2">
                    <h5 className="font-semibold text-primary">{project.name}</h5>
                    <span className={`px-2 py-1 text-xs rounded-full ${project.difficulty === 'Hard' ? 'bg-red-100 text-red-700' :
                      project.difficulty === 'Medium' ? 'bg-yellow-100 text-yellow-700' :
                        'bg-green-100 text-green-700'
                      }`}>
                      {project.difficulty}
                    </span>
                  </div>
                  <p className="text-sm text-secondary mb-2">{project.description}</p>
                  <div className="flex flex-wrap gap-2 mb-2">
                    {project.skills_proven.map((skill, sIdx) => (
                      <span key={sIdx} className="px-2 py-0.5 bg-[#1a9e60]/15 text-[#1a9e60] text-xs rounded">
                        {skill}
                      </span>
                    ))}
                  </div>
                  <p className="text-xs text-green-600 flex items-center gap-1">
                    <CheckCircle className="w-3 h-3" /> {project.why_recruiters_like_it}
                  </p>
                </div>
              ))}
            </div>
          </div>

          {/* Action Timelines */}
          <div className="grid md:grid-cols-2 gap-4">
            <div className="bg-[#D97706]/10 rounded-lg p-4">
              <div className="flex items-center gap-2 mb-3">
                <Clock className="w-4 h-4 text-[#B45309]" />
                <p className="text-sm font-bold text-[var(--text-primary)]">Next 30 Days</p>
              </div>
              <ul className="space-y-2">
                {stay_relevant_plan.next_30_days.map((action, idx) => (
                  <li key={idx} className="flex items-start gap-2 text-sm text-[#B45309]">
                    <ChevronRight className="w-4 h-4 flex-shrink-0 mt-0.5" />
                    <span>{action}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="bg-[#2563b8]/10 rounded-lg p-4">
              <div className="flex items-center gap-2 mb-3">
                <Target className="w-4 h-4 text-[#2563b8]" />
                <p className="text-sm font-bold text-[#2563b8]">Next 90 Days</p>
              </div>
              <ul className="space-y-2">
                {stay_relevant_plan.next_90_days.map((action, idx) => (
                  <li key={idx} className="flex items-start gap-2 text-sm text-[#2563b8]">
                    <ChevronRight className="w-4 h-4 flex-shrink-0 mt-0.5" />
                    <span>{action}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
