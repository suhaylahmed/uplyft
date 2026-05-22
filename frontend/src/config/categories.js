import {
    Code, Monitor, Server, Layers, Wrench, BarChart3, Cpu, Shield, Brain, Smartphone, Building2,
    Link, Cloud, Cog, Zap, Database, TestTube,
    Settings, CircuitBoard, HardHat, FlaskConical, Rocket, Factory, Leaf, Bot, HeartPulse,
    DollarSign, Calculator, Briefcase, TrendingUp, Target, Users, ClipboardList, Megaphone, ShoppingCart,
    Stethoscope, Pill, Activity, Accessibility, Syringe, Cross, Building, Heart,
    GraduationCap, BookOpen, PenTool, Microscope, Lightbulb, School,
    Palette, Eye, Brush, Film, Star, Sparkles, Type,
    Globe, Scale, UserCheck, Handshake, Package, FileText
} from 'lucide-react';

/**
 * Shared CATEGORIES config used across ResumeRating modal and JobsForYou preferences.
 *
 * Flow:  Step 1 → pick a Category  →  Step 2 → pick a Field within that Category
 *
 * Each category has:
 *   id        – unique key (sent as targetIndustry to backend)
 *   label     – display name on the card
 *   subtitle  – short descriptor
 *   icon      – lucide-react icon component
 *   fields    – array of field options shown in step 2
 *
 * Each field has:
 *   value     – sent as targetRole to backend
 *   icon      – lucide-react icon
 *   sub       – short subtitle
 */
export const CATEGORIES = [
    {
        id: 'software_engineering',
        label: 'Software Engineering',
        subtitle: 'Build & ship software',
        icon: Code,
        fields: [
            { value: 'Software Engineer', icon: Code, sub: 'General software development' },
            { value: 'Frontend Engineer', icon: Monitor, sub: 'UI & web interfaces' },
            { value: 'Backend Engineer', icon: Server, sub: 'APIs & server-side' },
            { value: 'Full Stack Developer', icon: Layers, sub: 'End-to-end development' },
            { value: 'DevOps Engineer', icon: Wrench, sub: 'CI/CD & infrastructure' },
            { value: 'Data Analyst', icon: BarChart3, sub: 'Data insights & reporting' },
            { value: 'AI Engineer', icon: Brain, sub: 'AI systems & LLMs' },
            { value: 'Data Scientist', icon: Cpu, sub: 'ML models & analytics' },
            { value: 'AI&ML Engineer', icon: Zap, sub: 'AI/ML pipelines & deployment' },
            { value: 'Cybersecurity Analyst', icon: Shield, sub: 'Security & threat defense' },
            { value: 'MLOps Engineer', icon: Settings, sub: 'ML infrastructure & ops' },
            { value: 'Android Developer', icon: Smartphone, sub: 'Android apps' },
            { value: 'iOS Developer', icon: Smartphone, sub: 'iOS & Swift apps' },
            { value: 'Software Architect', icon: Building2, sub: 'System design & architecture' },
            { value: 'QA Engineer', icon: TestTube, sub: 'Testing & quality' },
            { value: 'Data Engineer', icon: Database, sub: 'Data pipelines & warehousing' },
            { value: 'Cloud Engineer', icon: Cloud, sub: 'Cloud infra & services' },
            { value: 'Blockchain Developer', icon: Link, sub: 'Web3 & smart contracts' },
        ],
    },
    {
        id: 'engineering',
        label: 'Engineering',
        subtitle: 'Physical & systems engineering',
        icon: Cog,
        fields: [
            { value: 'Mechanical Engineer', icon: Cog, sub: 'Design & manufacturing' },
            { value: 'Electrical Engineer', icon: CircuitBoard, sub: 'Circuits & power systems' },
            { value: 'Civil Engineer', icon: HardHat, sub: 'Infrastructure & construction' },
            { value: 'Chemical Engineer', icon: FlaskConical, sub: 'Process & materials' },
            { value: 'Aerospace Engineer', icon: Rocket, sub: 'Aviation & space systems' },
            { value: 'Industrial Engineer', icon: Factory, sub: 'Efficiency & operations' },
            { value: 'Environmental Engineer', icon: Leaf, sub: 'Sustainability & compliance' },
            { value: 'Robotics Engineer', icon: Bot, sub: 'Automation & control' },
            { value: 'Biomedical Engineer', icon: HeartPulse, sub: 'Medical devices & biotech' },
        ],
    },
    {
        id: 'business_finance',
        label: 'Business & Finance',
        subtitle: 'Strategy, finance & management',
        icon: DollarSign,
        fields: [
            { value: 'Financial Analyst', icon: TrendingUp, sub: 'Financial modeling & analysis' },
            { value: 'Accountant', icon: Calculator, sub: 'Accounting & compliance' },
            { value: 'Management Consultant', icon: Briefcase, sub: 'Strategy & advisory' },
            { value: 'Business Analyst', icon: BarChart3, sub: 'Requirements & insights' },
            { value: 'Operations Manager', icon: Settings, sub: 'Ops & process improvement' },
            { value: 'Project Manager', icon: ClipboardList, sub: 'Delivery & planning' },
            { value: 'Product Manager', icon: Target, sub: 'Product strategy & roadmap' },
            { value: 'Sales Manager', icon: ShoppingCart, sub: 'Revenue & pipeline' },
            { value: 'Marketing Manager', icon: Megaphone, sub: 'Campaigns & growth' },
            { value: 'Investment Banker', icon: DollarSign, sub: 'M&A & capital markets' },
        ],
    },
    {
        id: 'healthcare',
        label: 'Healthcare',
        subtitle: 'Medical & health professions',
        icon: Stethoscope,
        fields: [
            { value: 'Registered Nurse', icon: Cross, sub: 'Patient care & clinical' },
            { value: 'Physician', icon: Stethoscope, sub: 'Diagnosis & treatment' },
            { value: 'Pharmacist', icon: Pill, sub: 'Medication & therapy' },
            { value: 'Physical Therapist', icon: Activity, sub: 'Rehabilitation & recovery' },
            { value: 'Medical Assistant', icon: Syringe, sub: 'Clinical support' },
            { value: 'Dentist', icon: Heart, sub: 'Oral health & surgery' },
            { value: 'Healthcare Administrator', icon: Building, sub: 'Health systems management' },
            { value: 'Public Health Specialist', icon: Globe, sub: 'Population health & policy' },
        ],
    },
    {
        id: 'education_research',
        label: 'Education & Research',
        subtitle: 'Teaching, academia & research',
        icon: GraduationCap,
        fields: [
            { value: 'Teacher', icon: School, sub: 'K-12 & classroom instruction' },
            { value: 'Professor', icon: GraduationCap, sub: 'Higher education & tenure' },
            { value: 'Research Scientist', icon: Microscope, sub: 'Scientific research' },
            { value: 'Curriculum Designer', icon: BookOpen, sub: 'Course & program design' },
            { value: 'EdTech Specialist', icon: Lightbulb, sub: 'Education technology' },
            { value: 'Academic Administrator', icon: Building, sub: 'University management' },
        ],
    },
    {
        id: 'design_creative',
        label: 'Design & Creative',
        subtitle: 'Visual, UX & creative arts',
        icon: Palette,
        fields: [
            { value: 'UX/UI Designer', icon: Eye, sub: 'User experience & interfaces' },
            { value: 'Graphic Designer', icon: Brush, sub: 'Visual & brand design' },
            { value: 'Product Designer', icon: Palette, sub: 'End-to-end product design' },
            { value: 'Motion Designer', icon: Film, sub: 'Animation & motion graphics' },
            { value: 'Art Director', icon: Star, sub: 'Creative vision & direction' },
            { value: 'Creative Director', icon: Sparkles, sub: 'Brand & campaign strategy' },
            { value: 'Technical Writer', icon: Type, sub: 'Documentation & content' },
        ],
    },
    {
        id: 'general_professional',
        label: 'General Professional',
        subtitle: 'Cross-industry roles',
        icon: Globe,
        fields: [
            { value: 'HR Manager', icon: Users, sub: 'People & talent' },
            { value: 'Lawyer', icon: Scale, sub: 'Legal & compliance' },
            { value: 'Developer Relations', icon: UserCheck, sub: 'DevRel & advocacy' },
            { value: 'Customer Success Manager', icon: Handshake, sub: 'Client success & retention' },
            { value: 'Supply Chain Manager', icon: Package, sub: 'Logistics & procurement' },
            { value: 'Administrative Professional', icon: FileText, sub: 'Admin & office management' },
        ],
    },
];

/**
 * Maps category id → backend overlay key for ROLE_INDUSTRY_KEYWORDS lookup.
 */
export const CATEGORY_TO_INDUSTRY_KEY = {
    software_engineering: 'technology',
    engineering: 'engineering',
    business_finance: 'finance',
    healthcare: 'healthcare',
    education_research: 'education',
    design_creative: 'design_creative',
    general_professional: 'general',
};
