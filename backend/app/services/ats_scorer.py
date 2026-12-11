import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.services.resume_parser import ParsedResumeResult, ResumeParserService
from app.services.semantic_similarity import SemanticSimilarityService

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "will", "have", "has",
    "you", "your", "our", "their", "about", "into", "using", "used", "work", "working", "role",
    "team", "years", "year", "experience", "required", "preferred", "skills", "ability", "strong",
    "knowledge", "including", "build", "building", "develop", "developing", "design", "must",
}

ACTION_VERBS = {
    "architected", "built", "created", "delivered", "designed", "developed", "engineered",
    "implemented", "improved", "launched", "led", "migrated", "optimized", "reduced",
    "refactored", "scaled", "streamlined", "tested", "automated", "deployed",
}


@dataclass
class ATSScoreResult:
    overall_score: float
    keyword_score: float
    technical_skill_score: float
    education_score: float
    experience_score: float
    structure_score: float
    completeness_score: float
    jd_alignment_score: float
    semantic_similarity_score: float
    matching_skills: List[str] = field(default_factory=list)
    missing_skills: List[str] = field(default_factory=list)
    important_keywords: List[str] = field(default_factory=list)
    improvement_areas: List[str] = field(default_factory=list)
    explanation: Dict[str, Any] = field(default_factory=dict)


class ATSScorerService:
    """Transparent, rule-based + NLP ATS scoring engine (0-100).

    Explicitly documents its scoring methodology and does not claim to replicate
    any specific third-party proprietary ATS vendor algorithm.
    """

    METHODOLOGY_NOTE = (
        "This score is computed by an explainable internal heuristic and NLP engine "
        "evaluating keyword coverage, technical skill overlap, experience & education relevance, "
        "resume structure, and section completeness. It is an assistive benchmark, not an official "
        "score from an external ATS vendor."
    )

    def __init__(
        self,
        parser: Optional[ResumeParserService] = None,
        similarity: Optional[SemanticSimilarityService] = None,
    ) -> None:
        self.parser = parser or ResumeParserService()
        self.similarity = similarity or SemanticSimilarityService()

    def score_resume(
        self,
        raw_text: str,
        parsed: ParsedResumeResult,
        job_description: Optional[str] = None,
        required_skills: Optional[List[str]] = None,
        required_experience_years: int = 0,
        required_education: Optional[str] = None,
        resume_embedding: Optional[List[float]] = None,
        job_embedding: Optional[List[float]] = None,
    ) -> ATSScoreResult:
        if not raw_text or not raw_text.strip():
            return ATSScoreResult(
                overall_score=0.0,
                keyword_score=0.0,
                technical_skill_score=0.0,
                education_score=0.0,
                experience_score=0.0,
                structure_score=0.0,
                completeness_score=0.0,
                jd_alignment_score=0.0,
                semantic_similarity_score=0.0,
                improvement_areas=["Resume text is empty. Upload a readable PDF or DOCX file."],
                explanation={"methodology": self.METHODOLOGY_NOTE, "weights": self._weights(False)},
            )

        lower_text = raw_text.lower()
        improvement_areas: List[str] = []

        structure_score = self._evaluate_structure(raw_text, lower_text, improvement_areas)
        completeness_score = self._evaluate_completeness(parsed, improvement_areas)
        education_score = self._evaluate_education(parsed, required_education, improvement_areas)
        experience_score = self._evaluate_experience(
            parsed, lower_text, required_experience_years, improvement_areas
        )

        has_jd = bool(job_description and job_description.strip())
        matching_skills: List[str] = []
        missing_skills: List[str] = []
        important_keywords: List[str] = []
        semantic_sim_score = 0.0
        jd_alignment_score = 0.0

        if has_jd:
            jd_tech, jd_all = self.parser.extract_skills_from_text(job_description or "")
            target_skills = list(dict.fromkeys((required_skills or []) + jd_tech))
            if not target_skills:
                target_skills = jd_all

            resume_skill_set = {s.lower() for s in (parsed.technical_skills + parsed.skills)}
            for skill in target_skills:
                if skill.lower() in resume_skill_set or skill.lower() in lower_text:
                    matching_skills.append(skill)
                else:
                    missing_skills.append(skill)

            if target_skills:
                technical_skill_score = round((len(matching_skills) / len(target_skills)) * 100, 1)
            else:
                technical_skill_score = min(100.0, len(parsed.technical_skills) * 10.0)

            important_keywords = self._extract_important_keywords(job_description or "")
            matched_kw = [kw for kw in important_keywords if kw in lower_text]
            keyword_score = (
                round((len(matched_kw) / len(important_keywords)) * 100, 1)
                if important_keywords
                else 70.0
            )

            if resume_embedding and job_embedding:
                sim = self.similarity.cosine_similarity(resume_embedding, job_embedding)
            else:
                sim = self.similarity.compute_text_similarity(raw_text, job_description or "")
            semantic_sim_score = round(sim * 100, 1)
            jd_alignment_score = round(
                0.45 * technical_skill_score + 0.30 * keyword_score + 0.25 * semantic_sim_score,
                1,
            )

            if missing_skills:
                improvement_areas.append(
                    f"Consider highlighting or learning missing target skills: {', '.join(missing_skills[:6])}."
                )
        else:
            tech_count = len(parsed.technical_skills)
            technical_skill_score = min(100.0, round(tech_count * 10.0, 1))
            action_hits = sum(1 for v in ACTION_VERBS if v in lower_text)
            keyword_score = min(100.0, round(40.0 + action_hits * 7.5, 1))
            matching_skills = parsed.technical_skills[:12]
            important_keywords = parsed.skills[:12]
            if tech_count < 5:
                improvement_areas.append("Add a dedicated Technical Skills section with relevant tools and frameworks.")

        weights = self._weights(has_jd)
        if has_jd:
            overall = (
                weights["keyword"] * keyword_score
                + weights["technical_skill"] * technical_skill_score
                + weights["experience"] * experience_score
                + weights["education"] * education_score
                + weights["structure"] * structure_score
                + weights["completeness"] * completeness_score
                + weights["jd_alignment"] * jd_alignment_score
            )
        else:
            overall = (
                weights["keyword"] * keyword_score
                + weights["technical_skill"] * technical_skill_score
                + weights["experience"] * experience_score
                + weights["education"] * education_score
                + weights["structure"] * structure_score
                + weights["completeness"] * completeness_score
            )

        overall_score = round(max(0.0, min(100.0, overall)), 1)

        return ATSScoreResult(
            overall_score=overall_score,
            keyword_score=round(keyword_score, 1),
            technical_skill_score=round(technical_skill_score, 1),
            education_score=round(education_score, 1),
            experience_score=round(experience_score, 1),
            structure_score=round(structure_score, 1),
            completeness_score=round(completeness_score, 1),
            jd_alignment_score=round(jd_alignment_score, 1),
            semantic_similarity_score=round(semantic_sim_score, 1),
            matching_skills=matching_skills,
            missing_skills=missing_skills,
            important_keywords=important_keywords,
            improvement_areas=list(dict.fromkeys(improvement_areas)),
            explanation={
                "methodology": self.METHODOLOGY_NOTE,
                "weights": weights,
                "has_job_description": has_jd,
                "estimated_experience_years": parsed.estimated_experience_years,
            },
        )

    @staticmethod
    def _weights(has_jd: bool) -> Dict[str, float]:
        if has_jd:
            return {
                "keyword": 0.15,
                "technical_skill": 0.25,
                "experience": 0.15,
                "education": 0.10,
                "structure": 0.10,
                "completeness": 0.10,
                "jd_alignment": 0.15,
            }
        return {
            "keyword": 0.20,
            "technical_skill": 0.25,
            "experience": 0.20,
            "education": 0.10,
            "structure": 0.15,
            "completeness": 0.10,
        }

    def _evaluate_structure(
        self, raw_text: str, lower_text: str, improvements: List[str]
    ) -> float:
        score = 30.0
        word_count = len(raw_text.split())
        if 200 <= word_count <= 1200:
            score += 25.0
        elif word_count >= 100:
            score += 15.0
        else:
            improvements.append("Resume is too brief; expand on projects, impact, and responsibilities.")

        bullet_count = len(re.findall(r"(?m)^\s*[-•*–]", raw_text))
        if bullet_count >= 5:
            score += 25.0
        elif bullet_count >= 2:
            score += 12.0
        else:
            improvements.append("Use concise bullet points in Experience and Projects for ATS readability.")

        metrics_count = len(re.findall(r"\b\d+(?:\.\d+)?%|\$\d+|\b\d+\+?\s*(?:users|ms|x|requests|projects)", lower_text))
        if metrics_count >= 2:
            score += 20.0
        elif metrics_count == 1:
            score += 10.0
        else:
            improvements.append("Quantify achievements with metrics (e.g., latency reduced by 30%, 500+ users).")

        return min(100.0, score)

    def _evaluate_completeness(
        self, parsed: ParsedResumeResult, improvements: List[str]
    ) -> float:
        checks = [
            (bool(parsed.full_name), "full name"),
            (bool(parsed.email), "email address"),
            (bool(parsed.phone), "phone number"),
            (bool(parsed.education), "education section"),
            (bool(parsed.skills or parsed.technical_skills), "skills section"),
            (bool(parsed.work_experience or parsed.internships or parsed.projects), "experience or projects section"),
        ]
        present = sum(1 for ok, _ in checks if ok)
        missing = [label for ok, label in checks if not ok]
        if missing:
            improvements.append(f"Missing or unrecognized sections: {', '.join(missing)}.")
        return round((present / len(checks)) * 100.0, 1)

    def _evaluate_education(
        self,
        parsed: ParsedResumeResult,
        required_education: Optional[str],
        improvements: List[str],
    ) -> float:
        if not parsed.education:
            improvements.append("Include your degree, institution, and graduation year under Education.")
            return 30.0 if not required_education else 20.0

        if not required_education:
            return 90.0

        edu_text = " ".join(e.get("raw", "") for e in parsed.education).lower()
        req = required_education.lower()
        if any(token in edu_text for token in req.split() if len(token) > 2):
            return 100.0
        return 65.0

    def _evaluate_experience(
        self,
        parsed: ParsedResumeResult,
        lower_text: str,
        required_years: int,
        improvements: List[str],
    ) -> float:
        exp_years = parsed.estimated_experience_years
        has_entries = bool(parsed.work_experience or parsed.internships or parsed.projects)
        if not has_entries:
            improvements.append("Add work experience, internships, or technical projects with clear outcomes.")
            return 25.0

        if required_years <= 0:
            base = 70.0 + min(30.0, len(parsed.work_experience) * 10.0 + len(parsed.projects) * 5.0)
            return min(100.0, base)

        if exp_years >= required_years:
            return 100.0
        if exp_years > 0:
            return round(max(40.0, (exp_years / required_years) * 100.0), 1)
        return 45.0

    def _extract_important_keywords(self, jd_text: str, limit: int = 15) -> List[str]:
        tokens = re.findall(r"\b[a-zA-Z][a-zA-Z0-9+#.-]{2,24}\b", jd_text.lower())
        freq: Dict[str, int] = {}
        for tok in tokens:
            if tok in STOPWORDS:
                continue
            freq[tok] = freq.get(tok, 0) + 1
        ranked = sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))
        return [kw for kw, _ in ranked[:limit]]
