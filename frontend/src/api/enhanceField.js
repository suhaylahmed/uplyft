import client from './client';

/**
 * Enhance a single resume field with AI-powered suggestions.
 *
 * @param {Object} params
 * @param {string} params.fieldText - Current text of the field
 * @param {string} params.section - Section name (summary, experience, project, education, skills)
 * @param {string} [params.fieldLabel] - Field label (bullet, description, detail)
 * @param {Object} [params.context] - Optional context (role, company, project, institution, degree)
 * @returns {Promise<{success: boolean, suggestions: string[], error?: string}>}
 */
export async function enhanceField({ fieldText, section, fieldLabel = '', context = {}, inferredRole = '' }) {
    if (!fieldText || !fieldText.trim()) {
        return { success: false, suggestions: [], error: 'Field text is empty.' };
    }

    try {
        const response = await client.post('/enhance/field', {
            field_text: fieldText.trim(),
            section,
            field_label: fieldLabel,
            context,
            inferred_role: inferredRole,
        });

        return response.data;
    } catch (err) {
        const message =
            err.response?.data?.detail ||
            err.message ||
            'Failed to enhance field. Please try again.';
        return { success: false, suggestions: [], error: message };
    }
}
