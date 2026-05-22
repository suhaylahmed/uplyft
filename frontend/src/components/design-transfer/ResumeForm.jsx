import React, { useState, useCallback } from 'react';
import { ChevronDown, ChevronUp, Plus, Trash2, GripVertical } from 'lucide-react';

/**
 * ResumeForm — Left panel editor with collapsible sections
 */
const ResumeForm = ({ resumeJson, onChange }) => {
    const [collapsed, setCollapsed] = useState({});

    const toggle = (section) => setCollapsed(prev => ({ ...prev, [section]: !prev[section] }));

    const updateField = (path, value) => {
        const updated = JSON.parse(JSON.stringify(resumeJson));
        const keys = path.split('.');
        let obj = updated;
        for (let i = 0; i < keys.length - 1; i++) {
            const key = isNaN(keys[i]) ? keys[i] : parseInt(keys[i]);
            obj = obj[key];
        }
        const lastKey = isNaN(keys[keys.length - 1]) ? keys[keys.length - 1] : parseInt(keys[keys.length - 1]);
        obj[lastKey] = value;
        onChange(updated);
    };

    const addArrayItem = (path, template) => {
        const updated = JSON.parse(JSON.stringify(resumeJson));
        const keys = path.split('.');
        let arr = updated;
        for (const key of keys) {
            arr = arr[isNaN(key) ? key : parseInt(key)];
        }
        arr.push(template);
        onChange(updated);
    };

    const removeArrayItem = (path, index) => {
        const updated = JSON.parse(JSON.stringify(resumeJson));
        const keys = path.split('.');
        let arr = updated;
        for (const key of keys) {
            arr = arr[isNaN(key) ? key : parseInt(key)];
        }
        arr.splice(index, 1);
        onChange(updated);
    };

    const contact = resumeJson?.contact || {};
    const experience = resumeJson?.experience || [];
    const education = resumeJson?.education || [];
    const projects = resumeJson?.projects || [];
    const skills = resumeJson?.skills || [];
    const summary = resumeJson?.summary || '';

    const SectionHeader = ({ title, section, count }) => (
        <button
            onClick={() => toggle(section)}
            className="w-full flex items-center justify-between py-3 px-1 text-left group"
        >
            <div className="flex items-center gap-2">
                <span className="font-semibold text-primary">{title}</span>
                {count !== undefined && (
                    <span className="text-xs bg-[var(--bg-elevated)] text-[var(--accent-primary)] px-2 py-0.5 rounded-full font-medium">
                        {count}
                    </span>
                )}
            </div>
            {collapsed[section] ? <ChevronDown size={18} className="text-[var(--text-muted)]" /> : <ChevronUp size={18} className="text-[var(--text-muted)]" />}
        </button>
    );

    const Input = ({ label, value, path, placeholder, multiline }) => (
        <div className="mb-3">
            <label className="block text-xs font-medium text-secondary mb-1">{label}</label>
            {multiline ? (
                <textarea
                    value={value || ''}
                    onChange={(e) => updateField(path, e.target.value)}
                    placeholder={placeholder}
                    rows={3}
                    className="w-full px-3 py-2 text-sm bg-[var(--bg-elevated)] border border-[var(--border-subtle)] rounded-lg focus:border-[#4a93db] focus:bg-[var(--bg-secondary)] focus:ring-1 focus:ring-[#4a93db]/30 transition-all resize-none"
                />
            ) : (
                <input
                    type="text"
                    value={value || ''}
                    onChange={(e) => updateField(path, e.target.value)}
                    placeholder={placeholder}
                    className="w-full px-3 py-2 text-sm bg-[var(--bg-elevated)] border border-[var(--border-subtle)] rounded-lg focus:border-[#4a93db] focus:bg-[var(--bg-secondary)] focus:ring-1 focus:ring-[#4a93db]/30 transition-all"
                />
            )}
        </div>
    );

    const BulletList = ({ bullets, basePath }) => (
        <div className="space-y-2 ml-1">
            <label className="block text-xs font-medium text-secondary">Bullet Points</label>
            {bullets.map((bullet, i) => (
                <div key={i} className="flex items-start gap-1.5 group">
                    <span className="text-[var(--text-muted)] mt-2.5 text-xs">•</span>
                    <textarea
                        value={bullet}
                        onChange={(e) => updateField(`${basePath}.${i}`, e.target.value)}
                        rows={2}
                        className="flex-1 px-2 py-1.5 text-sm bg-[var(--bg-elevated)] border border-[var(--border-subtle)] rounded-lg focus:border-[#4a93db] focus:bg-[var(--bg-secondary)] focus:ring-1 focus:ring-[#4a93db]/30 transition-all resize-none"
                    />
                    <button
                        onClick={() => removeArrayItem(basePath, i)}
                        className="mt-1.5 p-1 rounded text-[var(--text-muted)] hover:text-red-500 hover:bg-red-50 transition-colors opacity-0 group-hover:opacity-100"
                        title="Remove bullet"
                    >
                        <Trash2 size={14} />
                    </button>
                </div>
            ))}
            <button
                onClick={() => {
                    const updated = JSON.parse(JSON.stringify(resumeJson));
                    const keys = basePath.split('.');
                    let arr = updated;
                    for (const key of keys) {
                        arr = arr[isNaN(key) ? key : parseInt(key)];
                    }
                    arr.push('');
                    onChange(updated);
                }}
                className="text-xs text-[var(--accent-primary)] hover:text-[#6B2FD4] font-medium flex items-center gap-1 py-1"
            >
                <Plus size={12} /> Add bullet
            </button>
        </div>
    );

    return (
        <div className="h-full overflow-y-auto px-5 py-4 space-y-1" style={{ scrollbarWidth: 'thin' }}>
            {/* Contact */}
            <SectionHeader title="Contact" section="contact" />
            {!collapsed.contact && (
                <div className="pb-4 border-b border-[var(--border-subtle)]">
                    <Input label="Full Name" value={contact.name} path="contact.name" placeholder="John Doe" />
                    <div className="grid grid-cols-2 gap-3">
                        <Input label="Email" value={contact.email} path="contact.email" placeholder="john@example.com" />
                        <Input label="Phone" value={contact.phone} path="contact.phone" placeholder="+1-234-567-8900" />
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                        <Input label="Location" value={contact.location} path="contact.location" placeholder="New York, NY" />
                        <Input label="Website" value={contact.website} path="contact.website" placeholder="example.com" />
                    </div>
                    <Input label="LinkedIn" value={contact.linkedin} path="contact.linkedin" placeholder="linkedin.com/in/..." />
                </div>
            )}

            {/* Summary */}
            <SectionHeader title="Summary" section="summary" />
            {!collapsed.summary && (
                <div className="pb-4 border-b border-[var(--border-subtle)]">
                    <Input label="Professional Summary" value={summary} path="summary" multiline placeholder="A brief professional summary..." />
                </div>
            )}

            {/* Experience */}
            <SectionHeader title="Experience" section="experience" count={experience.length} />
            {!collapsed.experience && (
                <div className="pb-4 border-b border-[var(--border-subtle)] space-y-4">
                    {experience.map((exp, i) => (
                        <div key={i} className="bg-[var(--bg-elevated)]/50 rounded-xl p-3 border border-[var(--border-subtle)] relative group">
                            <button
                                onClick={() => removeArrayItem('experience', i)}
                                className="absolute top-2 right-2 p-1 rounded text-[var(--text-muted)] hover:text-red-500 hover:bg-red-50 transition-colors opacity-0 group-hover:opacity-100"
                            >
                                <Trash2 size={14} />
                            </button>
                            <div className="grid grid-cols-2 gap-3">
                                <Input label="Company" value={exp.company} path={`experience.${i}.company`} placeholder="Company" />
                                <Input label="Role" value={exp.role} path={`experience.${i}.role`} placeholder="Job Title" />
                            </div>
                            <div className="grid grid-cols-2 gap-3">
                                <Input label="Dates" value={exp.dates} path={`experience.${i}.dates`} placeholder="Jan 2020 – Present" />
                                <Input label="Location" value={exp.location} path={`experience.${i}.location`} placeholder="City, State" />
                            </div>
                            <BulletList bullets={exp.bullets || []} basePath={`experience.${i}.bullets`} />
                        </div>
                    ))}
                    <button
                        onClick={() => addArrayItem('experience', { company: '', role: '', dates: '', location: '', bullets: [''] })}
                        className="w-full py-2 border border-dashed border-[var(--border-subtle)] rounded-xl text-sm text-secondary hover:border-[var(--border-active)] hover:text-[var(--accent-primary)] hover:bg-[var(--bg-elevated)]/30 transition-all flex items-center justify-center gap-1"
                    >
                        <Plus size={14} /> Add Experience
                    </button>
                </div>
            )}

            {/* Education */}
            <SectionHeader title="Education" section="education" count={education.length} />
            {!collapsed.education && (
                <div className="pb-4 border-b border-[var(--border-subtle)] space-y-4">
                    {education.map((edu, i) => (
                        <div key={i} className="bg-[var(--bg-elevated)]/50 rounded-xl p-3 border border-[var(--border-subtle)] relative group">
                            <button
                                onClick={() => removeArrayItem('education', i)}
                                className="absolute top-2 right-2 p-1 rounded text-[var(--text-muted)] hover:text-red-500 hover:bg-red-50 transition-colors opacity-0 group-hover:opacity-100"
                            >
                                <Trash2 size={14} />
                            </button>
                            <Input label="Institution" value={edu.institution} path={`education.${i}.institution`} placeholder="University" />
                            <div className="grid grid-cols-2 gap-3">
                                <Input label="Degree" value={edu.degree} path={`education.${i}.degree`} placeholder="B.S. Computer Science" />
                                <Input label="Dates" value={edu.dates} path={`education.${i}.dates`} placeholder="2016 – 2020" />
                            </div>
                            <Input label="GPA" value={edu.gpa} path={`education.${i}.gpa`} placeholder="3.8/4.0" />
                            <BulletList bullets={edu.details || []} basePath={`education.${i}.details`} />
                        </div>
                    ))}
                    <button
                        onClick={() => addArrayItem('education', { institution: '', degree: '', dates: '', gpa: '', details: [] })}
                        className="w-full py-2 border border-dashed border-[var(--border-subtle)] rounded-xl text-sm text-secondary hover:border-[var(--border-active)] hover:text-[var(--accent-primary)] hover:bg-[var(--bg-elevated)]/30 transition-all flex items-center justify-center gap-1"
                    >
                        <Plus size={14} /> Add Education
                    </button>
                </div>
            )}

            {/* Projects */}
            <SectionHeader title="Projects" section="projects" count={projects.length} />
            {!collapsed.projects && (
                <div className="pb-4 border-b border-[var(--border-subtle)] space-y-4">
                    {projects.map((proj, i) => (
                        <div key={i} className="bg-[var(--bg-elevated)]/50 rounded-xl p-3 border border-[var(--border-subtle)] relative group">
                            <button
                                onClick={() => removeArrayItem('projects', i)}
                                className="absolute top-2 right-2 p-1 rounded text-[var(--text-muted)] hover:text-red-500 hover:bg-red-50 transition-colors opacity-0 group-hover:opacity-100"
                            >
                                <Trash2 size={14} />
                            </button>
                            <Input label="Project Name" value={proj.name} path={`projects.${i}.name`} placeholder="Project" />
                            <Input label="Technologies" value={proj.technologies} path={`projects.${i}.technologies`} placeholder="Python, React" />
                            <Input label="Description" value={proj.description} path={`projects.${i}.description`} placeholder="Brief description" multiline />
                            <BulletList bullets={proj.bullets || []} basePath={`projects.${i}.bullets`} />
                        </div>
                    ))}
                    <button
                        onClick={() => addArrayItem('projects', { name: '', description: '', technologies: '', bullets: [''] })}
                        className="w-full py-2 border border-dashed border-[var(--border-subtle)] rounded-xl text-sm text-secondary hover:border-[var(--border-active)] hover:text-[var(--accent-primary)] hover:bg-[var(--bg-elevated)]/30 transition-all flex items-center justify-center gap-1"
                    >
                        <Plus size={14} /> Add Project
                    </button>
                </div>
            )}

            {/* Skills */}
            <SectionHeader title="Skills" section="skills" count={skills.length} />
            {!collapsed.skills && (
                <div className="pb-4 space-y-4">
                    {skills.map((cat, i) => (
                        <div key={i} className="bg-[var(--bg-elevated)]/50 rounded-xl p-3 border border-[var(--border-subtle)] relative group">
                            <button
                                onClick={() => removeArrayItem('skills', i)}
                                className="absolute top-2 right-2 p-1 rounded text-[var(--text-muted)] hover:text-red-500 hover:bg-red-50 transition-colors opacity-0 group-hover:opacity-100"
                            >
                                <Trash2 size={14} />
                            </button>
                            <Input label="Category" value={cat.category} path={`skills.${i}.category`} placeholder="Programming Languages" />
                            <div className="mb-2">
                                <label className="block text-xs font-medium text-secondary mb-1">Skills (comma-separated)</label>
                                <input
                                    type="text"
                                    value={(cat.items || []).join(', ')}
                                    onChange={(e) => updateField(`skills.${i}.items`, e.target.value.split(',').map(s => s.trim()).filter(Boolean))}
                                    placeholder="Python, JavaScript, Go"
                                    className="w-full px-3 py-2 text-sm bg-[var(--bg-elevated)] border border-[var(--border-subtle)] rounded-lg focus:border-[#4a93db] focus:bg-[var(--bg-secondary)] focus:ring-1 focus:ring-[#4a93db]/30 transition-all"
                                />
                            </div>
                        </div>
                    ))}
                    <button
                        onClick={() => addArrayItem('skills', { category: '', items: [] })}
                        className="w-full py-2 border border-dashed border-[var(--border-subtle)] rounded-xl text-sm text-secondary hover:border-[var(--border-active)] hover:text-[var(--accent-primary)] hover:bg-[var(--bg-elevated)]/30 transition-all flex items-center justify-center gap-1"
                    >
                        <Plus size={14} /> Add Skill Category
                    </button>
                </div>
            )}
        </div>
    );
};

export default ResumeForm;
