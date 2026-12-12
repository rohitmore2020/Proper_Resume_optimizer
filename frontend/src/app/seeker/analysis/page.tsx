"use client";

import React, { useEffect, useState } from "react";
import { Info, Sparkles } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useToast } from "@/components/ui/toast";
import { apiFetch } from "@/lib/api";
import { getScoreColor } from "@/lib/utils";
import type { ATSScore, ParsedResumeData, Resume } from "@/types";

export default function ResumeAnalysisPage() {
  const { showToast } = useToast();
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [selectedVersionId, setSelectedVersionId] = useState<number | null>(null);
  const [parsed, setParsed] = useState<ParsedResumeData | null>(null);
  const [score, setScore] = useState<ATSScore | null>(null);
  const [evaluating, setEvaluating] = useState(false);

  useEffect(() => {
    apiFetch<Resume[]>("/resumes")
      .then((data) => {
        setResumes(data);
        const firstVer = data[0]?.current_version_id || data[0]?.versions[0]?.id;
        if (firstVer) setSelectedVersionId(firstVer);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedVersionId) return;
    apiFetch<ParsedResumeData>(`/resume-analysis/versions/${selectedVersionId}/parsed`)
      .then(setParsed)
      .catch(() => setParsed(null));
  }, [selectedVersionId]);

  const runATS = async () => {
    if (!selectedVersionId) return;
    setEvaluating(true);
    try {
      const res = await apiFetch<ATSScore>("/ats/score", {
        method: "POST",
        body: JSON.stringify({ resume_version_id: selectedVersionId }),
      });
      setScore(res);
      showToast("ATS evaluation complete!");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Failed to score resume", "error");
    } finally {
      setEvaluating(false);
    }
  };

  return (
    <DashboardShell requiredRole="job_seeker">
      <div className="space-y-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Resume Analysis &amp; ATS Score</h1>
            <p className="text-sm text-slate-500 mt-1">
              Inspect parsed sections and evaluate ATS readiness with transparent scoring.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <select
              value={selectedVersionId || ""}
              onChange={(e) => setSelectedVersionId(Number(e.target.value))}
              className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm"
            >
              {resumes.map((r) =>
                r.versions.map((v) => (
                  <option key={v.id} value={v.id}>
                    {r.title} (v{v.version_number})
                  </option>
                ))
              )}
            </select>
            <Button onClick={runATS} disabled={!selectedVersionId || evaluating}>
              <Sparkles className="h-4 w-4" />
              {evaluating ? "Evaluating..." : "Run ATS Evaluation"}
            </Button>
          </div>
        </div>

        {score && (
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>ATS Score Breakdown</CardTitle>
                  <CardDescription>Explainable internal heuristic &amp; NLP benchmark</CardDescription>
                </div>
                <span className={`text-4xl font-bold ${getScoreColor(score.overall_score)}`}>
                  {score.overall_score}/100
                </span>
              </div>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
                {[
                  ["Keywords", score.keyword_score],
                  ["Tech Skills", score.technical_skill_score],
                  ["Experience", score.experience_score],
                  ["Education", score.education_score],
                  ["Structure", score.structure_score],
                  ["Completeness", score.completeness_score],
                ].map(([label, val]) => (
                  <div key={String(label)} className="rounded-lg border border-slate-100 p-3 text-center">
                    <p className="text-xs text-slate-500">{label}</p>
                    <p className="mt-1 text-lg font-bold text-slate-900">{val}%</p>
                  </div>
                ))}
              </div>

              {score.improvement_areas.length > 0 && (
                <div>
                  <h4 className="text-sm font-semibold text-slate-900 mb-2">Recommended Focus Areas</h4>
                  <ul className="list-disc pl-5 space-y-1 text-sm text-slate-600">
                    {score.improvement_areas.map((area) => (
                      <li key={area}>{area}</li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="flex items-start gap-2.5 rounded-lg bg-slate-50 p-3.5 text-xs text-slate-600">
                <Info className="h-4 w-4 text-indigo-600 shrink-0 mt-0.5" />
                <span>{String(score.explanation?.methodology || "")}</span>
              </div>
            </CardContent>
          </Card>
        )}

        {parsed ? (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Parsed Identity &amp; Skills</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4 text-sm">
                <div>
                  <p className="text-slate-500 text-xs">Name / Contact</p>
                  <p className="font-medium text-slate-900">
                    {parsed.full_name || "Not detected"} • {parsed.email || "No email"} •{" "}
                    {parsed.phone || "No phone"}
                  </p>
                  <p className="text-xs text-slate-500 mt-1">
                    Estimated Experience: {parsed.estimated_experience_years} yr(s)
                  </p>
                </div>

                <div>
                  <p className="text-slate-500 text-xs mb-2">Technical Skills</p>
                  <div className="flex flex-wrap gap-1.5">
                    {parsed.technical_skills.length > 0 ? (
                      parsed.technical_skills.map((s) => (
                        <Badge key={s} variant="indigo">{s}</Badge>
                      ))
                    ) : (
                      <span className="text-slate-400">None detected</span>
                    )}
                  </div>
                </div>

                <div>
                  <p className="text-slate-500 text-xs mb-1">Education</p>
                  {parsed.education.map((e, i) => (
                    <p key={i} className="text-slate-700">{e.raw}</p>
                  ))}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Experience, Projects &amp; Achievements</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4 text-sm">
                {parsed.work_experience.length > 0 && (
                  <div>
                    <p className="text-xs font-semibold uppercase text-slate-500 mb-1">Work Experience</p>
                    {parsed.work_experience.map((w, i) => (
                      <div key={i} className="mb-2">
                        <p className="font-medium text-slate-900">{w.title}</p>
                        <ul className="list-disc pl-5 text-slate-600">
                          {w.bullets.map((b, j) => <li key={j}>{b}</li>)}
                        </ul>
                      </div>
                    ))}
                  </div>
                )}

                {parsed.projects.length > 0 && (
                  <div>
                    <p className="text-xs font-semibold uppercase text-slate-500 mb-1">Projects</p>
                    {parsed.projects.map((p, i) => (
                      <div key={i} className="mb-2">
                        <p className="font-medium text-slate-900">{p.title}</p>
                        <ul className="list-disc pl-5 text-slate-600">
                          {p.bullets.map((b, j) => <li key={j}>{b}</li>)}
                        </ul>
                      </div>
                    ))}
                  </div>
                )}

                {parsed.certifications.length > 0 && (
                  <div>
                    <p className="text-xs font-semibold uppercase text-slate-500 mb-1">Certifications</p>
                    <p className="text-slate-700">{parsed.certifications.join(", ")}</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        ) : (
          <Card>
            <CardContent className="py-10 text-center text-sm text-slate-500">
              Upload a resume first to view parsed sections and ATS scores.
            </CardContent>
          </Card>
        )}
      </div>
    </DashboardShell>
  );
}
