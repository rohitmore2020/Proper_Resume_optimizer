import io
from typing import List, Optional

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.models.resume import AISuggestion, ParsedResumeData, ResumeVersion, SuggestionStatus


class PDFExporterService:
    """Generates a clean, single-column, ATS-friendly PDF resume."""

    def export_resume_pdf(
        self,
        version: ResumeVersion,
        parsed: Optional[ParsedResumeData],
        accepted_suggestions: List[AISuggestion],
    ) -> bytes:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=LETTER,
            rightMargin=0.65 * inch,
            leftMargin=0.65 * inch,
            topMargin=0.6 * inch,
            bottomMargin=0.6 * inch,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "ResumeTitle",
            parent=styles["Heading1"],
            fontSize=18,
            leading=22,
            spaceAfter=4,
        )
        subtitle_style = ParagraphStyle(
            "ResumeSubtitle",
            parent=styles["Normal"],
            fontSize=10,
            leading=13,
            spaceAfter=10,
        )
        section_style = ParagraphStyle(
            "SectionHeader",
            parent=styles["Heading2"],
            fontSize=12,
            leading=15,
            spaceBefore=10,
            spaceAfter=4,
        )
        body_style = ParagraphStyle(
            "ResumeBody",
            parent=styles["Normal"],
            fontSize=10,
            leading=14,
            spaceAfter=4,
        )

        story = []
        full_name = parsed.full_name if parsed and parsed.full_name else "Candidate Resume"
        contact_parts = []
        if parsed and parsed.email:
            contact_parts.append(parsed.email)
        if parsed and parsed.phone:
            contact_parts.append(parsed.phone)

        story.append(Paragraph(self._escape(full_name), title_style))
        if contact_parts:
            story.append(Paragraph(self._escape(" | ".join(contact_parts)), subtitle_style))

        summary_text = parsed.summary if parsed else None
        for s in accepted_suggestions:
            if s.status == SuggestionStatus.ACCEPTED and s.category == "summary":
                summary_text = s.suggested_text
                break

        if summary_text:
            story.append(Paragraph("PROFESSIONAL SUMMARY", section_style))
            story.append(Paragraph(self._escape(summary_text), body_style))

        if parsed and (parsed.technical_skills or parsed.skills):
            skills_list = parsed.technical_skills or parsed.skills
            story.append(Paragraph("TECHNICAL SKILLS", section_style))
            story.append(Paragraph(self._escape(", ".join(skills_list)), body_style))

        if parsed and parsed.work_experience:
            story.append(Paragraph("WORK EXPERIENCE", section_style))
            for exp in parsed.work_experience:
                story.append(Paragraph(f"<b>{self._escape(exp.get('title', ''))}</b>", body_style))
                for b in exp.get("bullets", []):
                    text = self._apply_bullet_override(b, accepted_suggestions)
                    story.append(Paragraph(f"• {self._escape(text)}", body_style))

        if parsed and parsed.internships:
            story.append(Paragraph("INTERNSHIPS", section_style))
            for intern in parsed.internships:
                story.append(Paragraph(f"<b>{self._escape(intern.get('title', ''))}</b>", body_style))
                for b in intern.get("bullets", []):
                    story.append(Paragraph(f"• {self._escape(b)}", body_style))

        if parsed and parsed.projects:
            story.append(Paragraph("PROJECTS", section_style))
            for proj in parsed.projects:
                story.append(Paragraph(f"<b>{self._escape(proj.get('title', ''))}</b>", body_style))
                for b in proj.get("bullets", []):
                    text = self._apply_bullet_override(b, accepted_suggestions)
                    story.append(Paragraph(f"• {self._escape(text)}", body_style))

        if parsed and parsed.education:
            story.append(Paragraph("EDUCATION", section_style))
            for edu in parsed.education:
                story.append(Paragraph(self._escape(edu.get("raw", "")), body_style))

        if parsed and parsed.certifications:
            story.append(Paragraph("CERTIFICATIONS", section_style))
            for cert in parsed.certifications:
                story.append(Paragraph(f"• {self._escape(cert)}", body_style))

        if parsed and parsed.achievements:
            story.append(Paragraph("ACHIEVEMENTS", section_style))
            for ach in parsed.achievements:
                story.append(Paragraph(f"• {self._escape(ach)}", body_style))

        if len(story) <= 2 and version.raw_text:
            story.append(Paragraph("RESUME CONTENT", section_style))
            for line in version.raw_text.splitlines():
                if line.strip():
                    story.append(Paragraph(self._escape(line.strip()), body_style))
                    story.append(Spacer(1, 2))

        doc.build(story)
        return buffer.getvalue()

    @staticmethod
    def _apply_bullet_override(original: str, accepted: List[AISuggestion]) -> str:
        for s in accepted:
            if s.status == SuggestionStatus.ACCEPTED and s.original_text.strip() == original.strip():
                return s.suggested_text
        return original

    @staticmethod
    def _escape(text: str) -> str:
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
