import { Cpu, Landmark, Stethoscope, BarChart3, GraduationCap, Globe, PenTool } from 'lucide-react';

/**
 * Shared industry options used across ResumeRating modal and JobsForYou preferences.
 * Maintained in one place to keep both pages in sync.
 *
 * Each entry has:
 *   id       – sent to the backend as target_industry
 *   label    – display name shown on the card
 *   subtitle – short descriptor below the label
 *   icon     – lucide-react icon component
 *   isCustomInput – (optional) true for the free-text "Other" card
 */
export const INDUSTRIES = [
    {
        id: 'technology',
        label: 'Technology',
        subtitle: 'Software, SaaS & IT',
        icon: Cpu,
    },
    {
        id: 'finance',
        label: 'Finance & Banking',
        subtitle: 'Fintech, banking & investment',
        icon: Landmark,
    },
    {
        id: 'healthcare',
        label: 'Healthcare',
        subtitle: 'Medical, pharma & biotech',
        icon: Stethoscope,
    },
    {
        id: 'consulting',
        label: 'Consulting & Strategy',
        subtitle: 'Advisory & management',
        icon: BarChart3,
    },
    {
        id: 'education',
        label: 'Education & Edtech',
        subtitle: 'Teaching & learning platforms',
        icon: GraduationCap,
    },
    {
        id: 'general',
        label: 'General / Any Sector',
        subtitle: 'Open to all industries',
        icon: Globe,
    },
    {
        id: 'other',
        label: 'Other — type your industry',
        subtitle: '',
        icon: PenTool,
        isCustomInput: true,
    },
];
