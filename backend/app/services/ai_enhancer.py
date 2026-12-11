import json
import logging
from typing import Dict, List, Optional

from openai import OpenAI

from app.core.config import get_settings
from app.services.resume_parser import ParsedResumeResult

logger = logging.getLogger(__name__)
settings = get_settings()


class AIEnhancerService:
    """Generates non-fabricating resume improvement suggestions using OpenAI API,
    with deterministic rule-based fallback when the API key is absent or fails.
    """

    SYSTEM_PROMPT = (
        "You are an expert technical career coach and resume editor. "
        "Analyze the candidate's resume and optional target job description. "
        "CRITICAL RULE: NEVER invent experience, companies, job titles, certifications, degrees, "
        "metrics, or achievements that are not supported by the original resume. "
        "Only rewrite, clarify, strengthen action verbs, and optimize phrasing of existing content. "
        "Return valid JSON with a top-level key 'suggestions' containing a list of objects with keys: "
        "category (one of: summary, bullet_points, action_verbs, keywords, skills, projects, clarity), "
        "section_name, original_text, suggested_text, rationale."
    )

    def generate_suggestions(
        self,
        raw_text: str,
        parsed: ParsedResumeResult,
        job_description: Optional[str] = None,
        missing_skills: Optional[List[str]] = None,
    ) -> List[Dict[str, str]]:
        if settings.OPENAI_API_KEY:
            try:
                return self._generate_with_openai(raw_text, job_description, missing_skills)
            except Exception as exc:
                logger.warning("OpenAI suggestion generation failed (%s); using fallback.", exc)

        return self._generate_fallback(raw_text, parsed, job_description, missing_skills)

    def _generate_with_openai(
        self,
        raw_text: str,
        job_description: Optional[str],
        missing_skills: Optional[List[str]],
    ) -> List[Dict[str, str]]:
        client = OpenAI(api_key=settings.OPENAI_API_KEY, timeout=20.0)
        user_prompt = f"RESUME TEXT:\n{raw_text[:6000]}\n"
        if job_description:
            user_prompt += f"\nTARGET JOB DESCRIPTION:\n{job_description[:3000]}\n"
        if missing_skills:
            user_prompt += (
                "\nMISSING SKILLS DETECTED (only suggest mentioning if candidate already has them): "
                f"{', '.join(missing_skills[:10])}\n"
            )
        user_prompt += "\nProvide 4 to 6 high-impact, strictly truthful suggestions."

        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
        )
        content = response.choices[0].message.content or "{}"
        data = json.loads(content)
        items = data.get("suggestions", [])
        results: List[Dict[str, str]] = []
        for item in items:
            if all(k in item for k in ("category", "section_name", "original_text", "suggested_text", "rationale")):
                results.append(
                    {
                        "category": str(item["category"])[:64],
                        "section_name": str(item["section_name"])[:128],
                        "original_text": str(item["original_text"]),
                        "suggested_text": str(item["suggested_text"]),
                        "rationale": str(item["rationale"]),
                        "source": "openai",
                    }
                )
        if not results:
            raise ValueError("OpenAI returned empty suggestions list.")
        return results

    def _generate_fallback(
        self,
        raw_text: str,
        parsed: ParsedResumeResult,
        job_description: Optional[str],
        missing_skills: Optional[List[str]],
    ) -> List[Dict[str, str]]:
        suggestions: List[Dict[str, str]] = []

        if parsed.summary:
            suggestions.append(
                {
                    "category": "summary",
                    "section_name": "Professional Summary",
                    "original_text": parsed.summary,
                    "suggested_text": (
                        f"Results-oriented engineer with experience in "
                        f"{', '.join(parsed.technical_skills[:5]) or 'software development'}. "
                        f"{parsed.summary}"
                    ),
                    "rationale": "Front-loads core technical competencies for faster recruiter and ATS scanning.",
                    "source": "rule_fallback",
                }
            )
        else:
            skills_preview = ", ".join(parsed.technical_skills[:5]) or "full-stack engineering"
            suggestions.append(
                {
                    "category": "summary",
                    "section_name": "Professional Summary",
                    "original_text": "(No dedicated summary section detected)",
                    "suggested_text": (
                        f"Software engineer with hands-on experience in {skills_preview}, "
                        "focused on building reliable, maintainable applications."
                    ),
                    "rationale": "Adding a concise 2-line summary anchors your target role and top skills.",
                    "source": "rule_fallback",
                }
            )

        weak_prefixes = ("worked on", "helped with", "responsible for", "made", "did")
        for exp in parsed.work_experience + parsed.projects:
            for bullet in exp.get("bullets", []):
                lower_b = bullet.lower()
                if any(lower_b.startswith(w) for w in weak_prefixes):
                    upgraded = bullet
                    for w in weak_prefixes:
                        if lower_b.startswith(w):
                            upgraded = "Engineered and delivered " + bullet[len(w):].strip()
                            break
                    suggestions.append(
                        {
                            "category": "action_verbs",
                            "section_name": exp.get("title", "Experience / Projects"),
                            "original_text": bullet,
                            "suggested_text": upgraded,
                            "rationale": "Replaces passive phrasing with a strong engineering action verb.",
                            "source": "rule_fallback",
                        }
                    )
                    break
            if len(suggestions) >= 3:
                break

        if parsed.projects:
            proj = parsed.projects[0]
            orig = proj.get("title", "Project")
            if proj.get("bullets"):
                orig = f"{orig}: {proj['bullets'][0]}"
            suggestions.append(
                {
                    "category": "projects",
                    "section_name": "Projects",
                    "original_text": orig,
                    "suggested_text": f"{orig} (Clarify architecture, tech stack used, and measurable outcome if known.)",
                    "rationale": "Technical interviewers look for architecture decisions and measurable impact.",
                    "source": "rule_fallback",
                }
            )

        if parsed.technical_skills:
            suggestions.append(
                {
                    "category": "skills",
                    "section_name": "Technical Skills",
                    "original_text": ", ".join(parsed.technical_skills),
                    "suggested_text": f"Core Stack: {', '.join(parsed.technical_skills[:8])}"
                    + (
                        f" | Additional: {', '.join(parsed.technical_skills[8:15])}"
                        if len(parsed.technical_skills) > 8
                        else ""
                    ),
                    "rationale": "Grouping skills by proficiency improves visual hierarchy and ATS keyword matching.",
                    "source": "rule_fallback",
                }
            )

        if missing_skills:
            suggestions.append(
                {
                    "category": "keywords",
                    "section_name": "Job Alignment",
                    "original_text": f"Current matched skills: {', '.join(parsed.technical_skills[:6]) or 'None detected'}",
                    "suggested_text": (
                        "If you have hands-on experience with these JD skills, add them explicitly: "
                        + ", ".join(missing_skills[:6])
                    ),
                    "rationale": "Only include skills you genuinely possess; never fabricate unfamiliar tools.",
                    "source": "rule_fallback",
                }
            )

        return suggestions[:6]
