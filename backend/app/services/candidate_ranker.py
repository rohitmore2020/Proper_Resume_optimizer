from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.core.config import get_settings
from app.models.job import Job
from app.models.resume import ParsedResumeData, ResumeVersion
from app.services.resume_parser import ResumeParserService
from app.services.semantic_similarity import SemanticSimilarityService

settings = get_settings()


@dataclass
class RankingBreakdown:
    overall_score: float
    semantic_similarity_score: float
    skill_match_score: float
    experience_score: float
    education_score: float
    matching_skills: List[str] = field(default_factory=list)
    missing_skills: List[str] = field(default_factory=list)
    explanation: Dict[str, Any] = field(default_factory=dict)


class CandidateRankingService:
    """Hybrid candidate ranking engine combining semantic similarity, skill overlap,
    experience relevance, and education relevance with configurable weights.

    Ranking is strictly an assistive decision-support tool and never auto-rejects candidates.
    """

    ASSISTIVE_NOTE = (
        "Candidate ranking is an assistive decision-support score combining semantic similarity, "
        "skill overlap, experience, and education relevance. Final hiring decisions must always "
        "be made by human reviewers."
    )

    def __init__(
        self,
        parser: Optional[ResumeParserService] = None,
        similarity: Optional[SemanticSimilarityService] = None,
    ) -> None:
        self.parser = parser or ResumeParserService()
        self.similarity = similarity or SemanticSimilarityService()

    def score_candidate(
        self,
        job: Job,
        version: ResumeVersion,
        parsed: Optional[ParsedResumeData],
    ) -> RankingBreakdown:
        # Normalize configurable weights so they always sum to 1.0
        w_sem = settings.RANKING_WEIGHT_SEMANTIC
        w_sk = settings.RANKING_WEIGHT_SKILLS
        w_exp = settings.RANKING_WEIGHT_EXPERIENCE
        w_edu = settings.RANKING_WEIGHT_EDUCATION
        total_w = w_sem + w_sk + w_exp + w_edu
        if total_w <= 0:
            w_sem, w_sk, w_exp, w_edu = 0.35, 0.35, 0.20, 0.10
            total_w = 1.0
        w_sem, w_sk, w_exp, w_edu = w_sem / total_w, w_sk / total_w, w_exp / total_w, w_edu / total_w

        # 1. Semantic Similarity (0-100)
        job_emb = job.embedding or self.similarity.generate_embedding(job.description)
        res_emb = (
            parsed.embedding
            if parsed and parsed.embedding
            else self.similarity.generate_embedding(version.raw_text)
        )
        sim = self.similarity.cosine_similarity(res_emb, job_emb)
        semantic_score = round(sim * 100.0, 1)

        # 2. Skill Overlap (0-100)
        jd_tech, _ = self.parser.extract_skills_from_text(job.description)
        explicit_skills = [s.skill_name for s in job.skills]
        target_skills = list(dict.fromkeys(explicit_skills + jd_tech))

        candidate_skills = set(
            s.lower() for s in ((parsed.technical_skills + parsed.skills) if parsed else [])
        )
        raw_lower = (version.raw_text or "").lower()

        matching_skills: List[str] = []
        missing_skills: List[str] = []
        for sk in target_skills:
            if sk.lower() in candidate_skills or sk.lower() in raw_lower:
                matching_skills.append(sk)
            else:
                missing_skills.append(sk)

        if target_skills:
            skill_score = round((len(matching_skills) / len(target_skills)) * 100.0, 1)
        else:
            skill_score = min(100.0, float(len(candidate_skills) * 10))

        # 3. Experience Relevance (0-100)
        cand_exp = parsed.estimated_experience_years if parsed else 0.0
        req_exp = job.experience_required_years or 0
        if req_exp <= 0:
            experience_score = min(100.0, 70.0 + cand_exp * 5.0)
        elif cand_exp >= req_exp:
            experience_score = 100.0
        elif cand_exp > 0:
            experience_score = round(max(35.0, (cand_exp / req_exp) * 100.0), 1)
        else:
            experience_score = 25.0

        # 4. Education Relevance (0-100)
        education_list = parsed.education if parsed else []
        if not education_list:
            education_score = 30.0 if job.education_required else 50.0
        elif not job.education_required:
            education_score = 90.0
        else:
            edu_text = " ".join(e.get("raw", "") for e in education_list).lower()
            req_tokens = [t for t in job.education_required.lower().split() if len(t) > 2]
            if req_tokens and any(tok in edu_text for tok in req_tokens):
                education_score = 100.0
            else:
                education_score = 65.0

        overall = round(
            max(
                0.0,
                min(
                    100.0,
                    w_sem * semantic_score
                    + w_sk * skill_score
                    + w_exp * experience_score
                    + w_edu * education_score,
                ),
            ),
            1,
        )

        return RankingBreakdown(
            overall_score=overall,
            semantic_similarity_score=semantic_score,
            skill_match_score=skill_score,
            experience_score=round(experience_score, 1),
            education_score=round(education_score, 1),
            matching_skills=matching_skills,
            missing_skills=missing_skills,
            explanation={
                "note": self.ASSISTIVE_NOTE,
                "weights": {
                    "semantic": round(w_sem, 2),
                    "skills": round(w_sk, 2),
                    "experience": round(w_exp, 2),
                    "education": round(w_edu, 2),
                },
                "candidate_experience_years": cand_exp,
                "required_experience_years": req_exp,
            },
        )
