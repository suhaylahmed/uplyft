export const ADDITIONAL_RESUME_SECTIONS = [
    { key: 'awards', title: 'Awards' },
    { key: 'publications', title: 'Publications' },
    { key: 'volunteer', title: 'Volunteer Work' },
];

export const CERTIFICATION_FIELDS = {
    name: 'Certification Name',
    issuer: 'Issuing Organization',
    date: 'Date',
    credential_id: 'Credential ID',
};

export const EMPTY_CERTIFICATION = { name: '', issuer: '', date: '', credential_id: '' };

export const DEFAULT_RESUME = {
    contact: { name: '', email: '', phone: '', website: '', location: '', linkedin: '' },
    summary: '',
    experience: [],
    education: [],
    projects: [],
    skills: [],
    certifications: [],
    awards: '',
    publications: '',
    volunteer: '',
};

export function normalizeBuilderResume(data) {
    const resume = { ...DEFAULT_RESUME, ...data, contact: { ...DEFAULT_RESUME.contact, ...data.contact } };
    resume.summary ??= '';
    resume.experience = (resume.experience ?? []).map((entry) => ({ ...entry, bullets: entry.bullets ?? [] }));
    resume.education = (resume.education ?? []).map((entry) => ({ ...entry, details: entry.details ?? [] }));
    resume.projects = (resume.projects ?? []).map((entry) => ({
        description: '', ...entry, bullets: entry.bullets ?? [],
    }));
    const plainSkills = (resume.skills ?? []).filter((skill) => typeof skill === 'string');
    resume.skills = (resume.skills ?? []).filter((skill) => skill && typeof skill === 'object').map((skill) => ({
        category: skill.category ?? '',
        items: skill.items ?? [],
    }));
    if (plainSkills.length) resume.skills.unshift({ category: 'Skills', items: plainSkills });

    resume.certifications = (resume.certifications ?? []).filter(Boolean).map((certification) => ({
        ...EMPTY_CERTIFICATION,
        ...(typeof certification === 'string' ? { name: certification } : certification),
    }));
    for (const { key } of ADDITIONAL_RESUME_SECTIONS) {
        if (typeof resume[key] !== 'string') resume[key] = '';
    }
    return resume;
}

export function countResumeSections(resume) {
    return Object.keys(DEFAULT_RESUME).filter((key) => key !== 'contact' && resume[key]?.length > 0).length;
}

export function visibleCertifications(resume) {
    return (resume.certifications ?? []).filter((entry) => (
        Object.keys(CERTIFICATION_FIELDS).some((field) => entry?.[field]?.trim())
    ));
}
