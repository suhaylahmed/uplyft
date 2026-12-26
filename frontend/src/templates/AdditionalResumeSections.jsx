import React from 'react';
import { ADDITIONAL_RESUME_SECTIONS } from '../lib/resumeBuilderData.js';

export default function AdditionalResumeSections({ resume, Section, accentColor }) {
    return ADDITIONAL_RESUME_SECTIONS.map(({ key, title }) => {
        const content = resume[key]?.trim();
        if (!content) return null;

        return (
            <Section key={key} title={title} accentColor={accentColor}>
                <p style={{ margin: 0, whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{content}</p>
            </Section>
        );
    });
}
