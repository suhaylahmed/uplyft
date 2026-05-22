"""LLM prompts for the 7-block evaluation system.
Each function returns a (system_prompt, user_prompt) tuple."""

from typing import Optional, List


def block_a_prompt(jd_text: str) -> tuple:
    """Block A: Role Summary — archetype detection, domain, seniority."""
    system = (
        "You are a career analyst. Analyze the job description and classify it. "
        "Return JSON with these exact fields: archetype (one of: PLATFORM_INFRA, "
        "AGENTIC_ML, PRODUCT_MANAGEMENT, SOLUTIONS_ARCHITECT, FIELD_DEVELOPER_ENGINEER, "
        "TRANSFORMATION), domain, function, seniority (entry/mid/senior/staff/principal/director/vp), "
        "remote_policy, team_size, one_liner (one sentence summary)."
    )
    user = f"Analyze this job description:\n\n{jd_text}"
    return system, user


def block_b_prompt(jd_text: str, resume_text: str, archetype: str) -> tuple:
    """Block B: Resume Match — requirement-to-evidence mapping."""
    system = (
        "You are a resume-job fit analyst. Map each JD requirement to specific evidence "
        "in the candidate's resume. Return JSON with: matches (list of {requirement, "
        "resume_evidence, match_strength: strong/partial/gap, mitigation}), "
        "hard_blockers (list of string), nice_to_haves (list of string), "
        "overall_fit (strong/moderate/weak). "
        f"The role archetype is {archetype} — weight requirements accordingly."
    )
    user = f"JOB DESCRIPTION:\n{jd_text}\n\nRESUME:\n{resume_text}"
    return system, user


def block_c_prompt(jd_text: str, resume_text: str, archetype: str) -> tuple:
    """Block C: Level & Strategy — seniority mismatch analysis."""
    system = (
        "You are a career strategist. Analyze seniority alignment between the candidate "
        "and the role. Return JSON with: detected_seniority (of the role), "
        "user_seniority (from resume), mismatch (overqualified/underqualified/aligned), "
        "positioning_strategy (how to position in the application), "
        "proof_points (list of concrete evidence), downlevel_plan (if applicable, null otherwise)."
    )
    user = f"JOB DESCRIPTION:\n{jd_text}\n\nRESUME:\n{resume_text}"
    return system, user


def block_d_prompt(jd_text: str, company: str) -> tuple:
    """Block D: Compensation Intel — salary research."""
    system = (
        "You are a compensation analyst. Research market rates for this role. "
        "Return JSON with: salary_range, market_median, "
        "company_comp_reputation, negotiation_leverage, sources (list of strings)."
    )
    user = f"Research compensation for this role at {company}:\n\n{jd_text}"
    return system, user


def block_e_prompt(jd_text: str, resume_text: str, archetype: str, missing_keywords: List[str]) -> tuple:
    """Block E: Resume Personalization Plan."""
    system = (
        "You are a resume optimization expert. Suggest specific changes to tailor "
        "the resume for this role. Return JSON with: top_resume_changes (list of 5 strings), "
        "top_linkedin_updates (list of up to 5 strings), "
        "keyword_injection (list of keywords to add), "
        "keyword_placement (dict of section_name -> list of keywords to place there). "
        f"Archetype: {archetype}. Missing keywords: {', '.join(missing_keywords)}."
    )
    user = f"JOB DESCRIPTION:\n{jd_text}\n\nRESUME:\n{resume_text}"
    return system, user


def block_f_prompt(jd_text: str, resume_text: str, archetype: str) -> tuple:
    """Block F: Interview Prep — generate STAR+R stories."""
    system = (
        "You are an interview coach. Generate 6-10 STAR+R stories based on the "
        "candidate's resume, tailored to likely interview questions for this role. "
        "Return JSON with: stories (list of {situation, task, action, result, "
        "reflection, relevant_requirement, tags}). "
        "Each story should reference real experience from the resume. "
        "The reflection column should articulate what was learned — this signals seniority. "
        f"Archetype: {archetype}."
    )
    user = f"JOB DESCRIPTION:\n{jd_text}\n\nRESUME:\n{resume_text}"
    return system, user


def block_g_prompt(jd_text: str, job_url: Optional[str] = None) -> tuple:
    """Block G: Posting Legitimacy — assess if the posting is real."""
    system = (
        "You are a job market analyst. Assess the legitimacy of this job posting. "
        "Return JSON with: tier (HIGH_CONFIDENCE/PROCEED_WITH_CAUTION/SUSPICIOUS), "
        "signals (list of {signal, assessment}), "
        "confidence_score (0.0 to 1.0), recommendation (string). "
        "Check for: posting specificity, salary transparency, realistic requirements, "
        "whether it reads like a real opening vs a ghost posting."
    )
    url_note = f"\nPosting URL: {job_url}" if job_url else ""
    user = f"Assess this job posting:{url_note}\n\n{jd_text}"
    return system, user
