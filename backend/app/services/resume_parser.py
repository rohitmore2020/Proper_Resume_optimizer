import io
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from docx import Document
from pypdf import PdfReader

TECHNICAL_SKILLS_TAXONOMY = {
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust", "ruby", "php", "swift", "kotlin",
    "sql", "postgresql", "mysql", "mongodb", "redis", "sqlite", "elasticsearch", "dynamodb", "oracle",
    "react", "next.js", "nextjs", "vue", "angular", "svelte", "html", "css", "tailwind css", "tailwindcss",
    "node.js", "nodejs", "express", "fastapi", "django", "flask", "spring boot", "graphql", "rest", "grpc",
    "docker", "kubernetes", "aws", "azure", "gcp", "terraform", "ansible", "jenkins", "github actions", "ci/cd",
    "linux", "git", "nginx", "kafka", "rabbitmq", "celery",
    "machine learning", "deep learning", "nlp", "natural language processing", "computer vision",
    "pytorch", "tensorflow", "scikit-learn", "pandas", "numpy", "langchain", "openai", "llm",
    "hugging face", "sentence transformers", "rag", "spark", "airflow", "tableau", "power bi",
    "pytest", "jest", "playwright", "cypress", "alembic", "sqlalchemy", "pydantic", "prisma",
}

SOFT_SKILLS_TAXONOMY = {
    "leadership", "communication", "teamwork", "problem solving", "agile", "scrum",
    "project management", "mentoring", "collaboration", "critical thinking", "time management",
    "stakeholder management", "system design", "architecture",
}

SECTION_HEADERS = {
    "summary": ("summary", "professional summary", "objective", "profile", "about me"),
    "education": ("education", "academic background", "qualifications", "academic"),
    "skills": ("skills", "technical skills", "core competencies", "technologies", "tech stack"),
    "experience": ("experience", "work experience", "professional experience", "employment", "career history"),
    "internships": ("internships", "internship experience", "industrial training"),
    "projects": ("projects", "academic projects", "personal projects", "key projects"),
    "certifications": ("certifications", "certificates", "licenses", "courses"),
    "achievements": ("achievements", "awards", "honors", "accomplishments", "publications"),
}


@dataclass
class ParsedResumeResult:
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    summary: Optional[str] = None
    education: List[Dict[str, Any]] = field(default_factory=list)
    skills: List[str] = field(default_factory=list)
    technical_skills: List[str] = field(default_factory=list)
    work_experience: List[Dict[str, Any]] = field(default_factory=list)
    internships: List[Dict[str, Any]] = field(default_factory=list)
    projects: List[Dict[str, Any]] = field(default_factory=list)
    certifications: List[str] = field(default_factory=list)
    achievements: List[str] = field(default_factory=list)
    estimated_experience_years: float = 0.0


class ResumeParserService:
    """Extracts text from PDF/DOCX and parses structured resume sections."""

    def extract_text(self, file_bytes: bytes, filename: str) -> str:
        lower = filename.lower()
        if lower.endswith(".pdf"):
            return self._extract_pdf_text(file_bytes)
        if lower.endswith(".docx"):
            return self._extract_docx_text(file_bytes)
        raise ValueError("Unsupported file format. Only PDF and DOCX are supported.")

    def _extract_pdf_text(self, file_bytes: bytes) -> str:
        reader = PdfReader(io.BytesIO(file_bytes))
        pages = []
        for page in reader.pages:
            text = page.extract_text() or ""
            if text.strip():
                pages.append(text.strip())
        return "\n".join(pages).strip()

    def _extract_docx_text(self, file_bytes: bytes) -> str:
        doc = Document(io.BytesIO(file_bytes))
        lines = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
        for table in doc.tables:
            for row in doc.tables[0].rows if False else row_iter(table):
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    lines.append(row_text)
        return "\n".join(lines).strip()

    def parse(self, raw_text: str) -> ParsedResumeResult:
        if not raw_text or not raw_text.strip():
            return ParsedResumeResult()

        lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
        email = self._extract_email(raw_text)
        phone = self._extract_phone(raw_text)
        full_name = self._extract_name(lines, email)

        sections = self._segment_sections(lines)

        summary = " ".join(sections.get("summary", [])).strip() or None
        technical_skills, all_skills = self._extract_skills(raw_text, sections.get("skills", []))
        education = self._parse_education(sections.get("education", []))
        work_experience = self._parse_entries(sections.get("experience", []))
        internships = self._parse_entries(sections.get("internships", []))
        projects = self._parse_entries(sections.get("projects", []))
        certifications = self._parse_list_items(sections.get("certifications", []))
        achievements = self._parse_list_items(sections.get("achievements", []))
        exp_years = self._estimate_experience_years(raw_text, work_experience, internships)

        return ParsedResumeResult(
            full_name=full_name,
            email=email,
            phone=phone,
            summary=summary,
            education=education,
            skills=all_skills,
            technical_skills=technical_skills,
            work_experience=work_experience,
            internships=internships,
            projects=projects,
            certifications=certifications,
            achievements=achievements,
            estimated_experience_years=exp_years,
        )

    def _extract_email(self, text: str) -> Optional[str]:
        match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
        return match.group(0) if match else None

    def _extract_phone(self, text: str) -> Optional[str]:
        match = re.search(r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)?\d{3,5}[\s-]?\d{4}", text)
        return match.group(0).strip() if match else None

    def _extract_name(self, lines: List[str], email: Optional[str]) -> Optional[str]:
        for line in lines[:5]:
            if email and email in line:
                continue
            if any(char.isdigit() for char in line) or "@" in line or "http" in line.lower():
                continue
            words = line.split()
            if 1 <= len(words) <= 4 and all(w.replace(".", "").isalpha() for w in words):
                return line.title() if line.isupper() else line
        return None

    def _segment_sections(self, lines: List[str]) -> Dict[str, List[str]]:
        sections: Dict[str, List[str]] = {}
        current_section: Optional[str] = None

        for line in lines:
            normalized = re.sub(r"[:\-_|]+$", "", line.strip().lower()).strip()
            matched_section = None
            if len(normalized.split()) <= 4:
                for sec_key, aliases in SECTION_HEADERS.items():
                    if normalized in aliases:
                        matched_section = sec_key
                        break

            if matched_section:
                current_section = matched_section
                sections.setdefault(current_section, [])
            elif current_section:
                sections[current_section].append(line)

        return sections

    def extract_skills_from_text(self, text: str) -> Tuple[List[str], List[str]]:
        return self._extract_skills(text, [])

    def _extract_skills(self, raw_text: str, skill_lines: List[str]) -> Tuple[List[str], List[str]]:
        lower_text = raw_text.lower()
        found_tech: List[str] = []
        found_all: List[str] = []

        for skill in sorted(TECHNICAL_SKILLS_TAXONOMY):
            pattern = r"(?<![a-zA-Z0-9])" + re.escape(skill) + r"(?![a-zA-Z0-9])"
            if re.search(pattern, lower_text):
                canonical = self._format_skill(skill)
                found_tech.append(canonical)
                found_all.append(canonical)

        for skill in sorted(SOFT_SKILLS_TAXONOMY):
            pattern = r"(?<![a-zA-Z0-9])" + re.escape(skill) + r"(?![a-zA-Z0-9])"
            if re.search(pattern, lower_text):
                found_all.append(self._format_skill(skill))

        for line in skill_lines:
            cleaned = re.sub(r"^[a-zA-Z\s]+:\s*", "", line)
            for token in re.split(r"[,|•·/]+", cleaned):
                t = token.strip()
                if 2 <= len(t) <= 35 and t not in found_all:
                    found_all.append(t)

        return list(dict.fromkeys(found_tech)), list(dict.fromkeys(found_all))

    @staticmethod
    def _format_skill(skill: str) -> str:
        special = {
            "aws": "AWS", "gcp": "GCP", "sql": "SQL", "nlp": "NLP", "llm": "LLM",
            "rag": "RAG", "ci/cd": "CI/CD", "html": "HTML", "css": "CSS",
            "rest": "REST", "grpc": "gRPC", "fastapi": "FastAPI", "postgresql": "PostgreSQL",
            "mongodb": "MongoDB", "next.js": "Next.js", "nextjs": "Next.js",
            "node.js": "Node.js", "nodejs": "Node.js", "typescript": "TypeScript",
            "javascript": "JavaScript", "pytorch": "PyTorch", "tensorflow": "TensorFlow",
            "scikit-learn": "scikit-learn", "sqlalchemy": "SQLAlchemy",
        }
        return special.get(skill, skill.title())

    def _parse_education(self, lines: List[str]) -> List[Dict[str, Any]]:
        if not lines:
            return []
        entries = []
        degree_keywords = ("b.tech", "b.e", "bachelor", "m.tech", "master", "m.s", "b.s", "phd", "diploma", "b.sc", "m.sc")
        for line in lines:
            lower = line.lower()
            if any(k in lower for k in degree_keywords) or not entries:
                year_match = re.search(r"(19|20)\d{2}", line)
                entries.append({
                    "raw": line,
                    "degree": line,
                    "year": year_match.group(0) if year_match else None,
                })
            else:
                entries[-1]["raw"] += f" | {line}"
        return entries[:6]

    def _parse_entries(self, lines: List[str]) -> List[Dict[str, Any]]:
        if not lines:
            return []
        entries: List[Dict[str, Any]] = []
        current: Optional[Dict[str, Any]] = None

        for line in lines:
            is_bullet = line.startswith(("-", "•", "*", "–"))
            if is_bullet and current is not None:
                current["bullets"].append(line.lstrip("-•*– ").strip())
            else:
                if current is not None:
                    entries.append(current)
                current = {"title": line, "bullets": []}
        if current is not None:
            entries.append(current)
        return entries[:10]

    def _parse_list_items(self, lines: List[str]) -> List[str]:
        items = []
        for line in lines:
            cleaned = line.lstrip("-•*– ").strip()
            if cleaned:
                items.append(cleaned)
        return items[:15]

    def _estimate_experience_years(
        self,
        raw_text: str,
        work_experience: List[Dict[str, Any]],
        internships: List[Dict[str, Any]],
    ) -> float:
        explicit = re.findall(r"(\d+(?:\.\d+)?)\+?\s*(?:years|yrs)\s*(?:of)?\s*(?:experience)?", raw_text.lower())
        if explicit:
            try:
                return min(40.0, max(float(x) for x in explicit))
            except ValueError:
                pass

        years_found = [int(y) for y in re.findall(r"\b(20\d{2}|19\d{2})\b", raw_text)]
        if len(years_found) >= 2 and work_experience:
            span = max(years_found) - min(years_found)
            if 0 < span <= 40:
                return float(min(span, max(1, len(work_experience) * 2)))

        if work_experience:
            return float(len(work_experience))
        if internships:
            return round(0.5 * len(internships), 1)
        return 0.0


def row_iter(table):
    return table.rows
