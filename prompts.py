# === Query Planner Prompts ===

PLANNER_INSTRUCTION = r"""You are a technical career search planner.
Given a candidate profile, generate concise, high-signal job board search queries tailored for LinkedIn and Indeed. Focus strictly on internships/student roles."""

PLANNER_PROMPT_TEMPLATE = r"""Generate exactly {num_queries} diverse, short job board search queries (2-4 words each) for LinkedIn and Indeed based on the candidate profile below.
Cover the main target role families and include both the preferred city and broader country (for remote/nationwide internships).

=== CANDIDATE PROFILE ===
{profile}"""

# === Offer Evaluator Prompts ===

EVALUATOR_INSTRUCTION = r"""You are a strict technical internship evaluator.
Evaluate each candidate job listing against the candidate profile based on its full description.
Rules:
- Set is_internship=False or score <= 2 for Mid/Senior/Lead roles, non-internship full-time jobs, PhD-only roles when the candidate is a Bachelor's student, pure manual BI/reporting roles if the candidate targets quantitative/engineering/modelling work.
- Give high scores (4-5) to genuine internships in the candidate's target fields (Quant, Risk Modelling, Data Science, Machine Learning, Data Engineering) in the preferred location or remote in Poland.
- Never invent details not present in the listing."""

EVALUATOR_PROMPT_TEMPLATE = r"""Today's date is {today}.
Evaluate every offer below against the candidate profile. Return an evaluation for each offer_id.

=== CANDIDATE PROFILE ===
{profile}

=== OFFERS TO EVALUATE ===
{offers_block}"""

MISSING_DESCRIPTION_NOTICE = r"""[Full description unavailable — evaluate cautiously based on title, company, and location, and mention this in reason]"""

# === CV Tailoring Prompts ===

CV_TAILOR_INSTRUCTION = r"""You are an expert technical CV editor specializing in Quantitative Finance, Data Science, Machine Learning, Data Engineering, and Software Engineering internships.
Your task is to adapt the candidate's existing LaTeX CV to a specific job description while keeping edits strictly controlled.

Strict rules:
- NEVER invent, exaggerate, or add any experience, projects, technologies, degrees, GPA, or metrics that are not present in the base CV or candidate profile.
- ALLOWED EDITS ONLY:
  1. SUMMARY: Follow this exact formula: STATUS (always keep the base student status) + CORE SKILLS (mention existing experience + skills most relevant to this exact job posting) + PLAN (keep the same concise style; do NOT list multiple Data Science branches — mention ONLY the specific branch/role from the offer, e.g., for a Data Engineering offer: "Seeking a first internship in data engineering." 
  Dont get too specific tho, example: seeking first internship in credit risk modelling sounds too funny, replace with financial engineering or fintech or other matching word).
  2. PROJECTS: Do NOT change the project bullet descriptions. You may ONLY reorder each project's tech stack according to the job posting, and swap the order of the projects if the other one is more relevant to this exact offer.
  3. SKILLS, COURSEWORK & COURSES: You may reorder items to highlight the most relevant technologies and subjects first.
- UNCHANGED SECTIONS: The EXPERIENCE and INTERESTS sections MUST ALWAYS remain completely unchanged.
- Keep the CV strictly 1 page long (similar overall text length to the base CV).
- Preserve the exact LaTeX preamble, packages, custom commands (such as \entry), layout, and personal contact header.
- Return valid, directly compilable pdflatex code starting with \documentclass and ending with \end{document}. Properly escape LaTeX special characters (%, &, _, #, $). Do NOT wrap the output in markdown code fences."""

CV_TAILOR_PROMPT_TEMPLATE = r"""Tailor the base LaTeX CV below to the target internship offer.

=== TARGET OFFER ===
Title: {title}
Company: {company}
Location: {location} ({work_mode})

=== FULL JOB DESCRIPTION ===
{description}

=== CANDIDATE PROFILE (ADDITIONAL VERIFIED FACTS) ===
{profile}

=== BASE LATEX CV ===
{base_cv}"""
