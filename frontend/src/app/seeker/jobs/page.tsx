"use client";

import React, { useEffect, useState } from "react";
import { Send, Target } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/input";
import { useToast } from "@/components/ui/toast";
import { apiFetch } from "@/lib/api";
import { getScoreColor } from "@/lib/utils";
import type { ATSScore, Job, Resume } from "@/types";

export default function JobMatchingPage() {
  const { showToast } = useToast();
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [versionId, setVersionId] = useState<number | null>(null);
  const [selectedJobId, setSelectedJobId] = useState<string>("");
  const [customJD, setCustomJD] = useState("");
  const [matchResult, setMatchResult] = useState<ATSScore | null>(null);
  const [matching, setMatching] = useState(false);

  useEffect(() => {
    Promise.all([apiFetch<Resume[]>("/resumes"), apiFetch<Job[]>("/jobs")])
      .then(([resData, jobData]) => {
        setResumes(resData);
        setJobs(jobData);
        const firstVer = resData[0]?.current_version_id || resData[0]?.versions[0]?.id;
        if (firstVer) setVersionId(firstVer);
      })
      .catch(() => {});
  }, []);

  const handleMatch = async () => {
    if (!versionId) {
      showToast("Please upload a resume first.", "error");
      return;
    }
    setMatching(true);
    try {
      const payload = selectedJobId
        ? { resume_version_id: versionId, job_id: Number(selectedJobId) }
        : { resume_version_id: versionId, job_description: customJD };
      const res = await apiFetch<ATSScore>("/resume-analysis/match", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setMatchResult(res);
      showToast("Job match analysis complete!");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Matching failed", "error");
    } finally {
      setMatching(false);
    }
  };

  const handleApply = async (jobId: number) => {
    if (!versionId) {
      showToast("Please select or upload a resume first.", "error");
      return;
    }
    try {
      await apiFetch("/applications", {
        method: "POST",
        body: JSON.stringify({ job_id: jobId, resume_version_id: versionId }),
      });
      showToast("Application submitted!");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Application failed", "error");
    }
  };

  return (
    <DashboardShell requiredRole="job_seeker">
      <div className="space-y-8">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Job Description Matching &amp; Apply</h1>
          <p className="text-sm text-slate-500 mt-1">
            Compare your resume against posted jobs or paste any job description for semantic &amp; skill matching.
          </p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Run Semantic &amp; Skill Match</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Resume Version</label>
                <select
                  value={versionId || ""}
                  onChange={(e) => setVersionId(Number(e.target.value))}
                  className="h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm"
                >
                  {resumes.map((r) =>
                    r.versions.map((v) => (
                      <option key={v.id} value={v.id}>
                        {r.title} (v{v.version_number})
                      </option>
                    ))
                  )}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Select Posted Job (Optional)
                </label>
                <select
                  value={selectedJobId}
                  onChange={(e) => setSelectedJobId(e.target.value)}
                  className="h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm"
                >
                  <option value="">Use custom job description below</option>
                  {jobs.map((j) => (
                    <option key={j.id} value={j.id}>
                      {j.title} — {j.company}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {!selectedJobId && (
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Paste Job Description
                </label>
                <Textarea
                  placeholder="Paste target job description here..."
                  value={customJD}
                  onChange={(e) => setCustomJD(e.target.value)}
                />
              </div>
            )}

            <Button onClick={handleMatch} disabled={matching || !versionId}>
              <Target className="h-4 w-4" />
              {matching ? "Analyzing Match..." : "Compare Resume & Job"}
            </Button>
          </CardContent>
        </Card>

        {matchResult && (
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Match Results</CardTitle>
                <CardDescription>
                  Semantic Similarity: {matchResult.semantic_similarity_score}% | JD Alignment:{" "}
                  {matchResult.jd_alignment_score}%
                </CardDescription>
              </div>
              <span className={`text-3xl font-bold ${getScoreColor(matchResult.overall_score)}`}>
                {matchResult.overall_score}%
              </span>
            </CardHeader>
            <CardContent className="grid grid-cols-1 gap-6 md:grid-cols-2">
              <div>
                <p className="text-xs font-semibold uppercase text-emerald-700 mb-2">Matching Skills</p>
                <div className="flex flex-wrap gap-1.5">
                  {matchResult.matching_skills.map((s) => (
                    <Badge key={s} variant="success">{s}</Badge>
                  ))}
                </div>
              </div>
              <div>
                <p className="text-xs font-semibold uppercase text-rose-700 mb-2">Missing Skills</p>
                <div className="flex flex-wrap gap-1.5">
                  {matchResult.missing_skills.length > 0 ? (
                    matchResult.missing_skills.map((s) => (
                      <Badge key={s} variant="danger">{s}</Badge>
                    ))
                  ) : (
                    <span className="text-sm text-emerald-600">No missing skills detected!</span>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        <div className="space-y-4">
          <h2 className="text-lg font-semibold text-slate-900">Open Job Postings</h2>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {jobs.map((job) => (
              <Card key={job.id}>
                <CardHeader>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <CardTitle>{job.title}</CardTitle>
                      <CardDescription>
                        {job.company} • {job.location} • {job.employment_type}
                      </CardDescription>
                    </div>
                    <Button size="sm" onClick={() => handleApply(job.id)}>
                      <Send className="h-3.5 w-3.5" />
                      Apply
                    </Button>
                  </div>
                </CardHeader>
                <CardContent className="space-y-3">
                  <p className="text-sm text-slate-600 line-clamp-3">{job.description}</p>
                  <div className="flex flex-wrap gap-1.5">
                    {job.skills.slice(0, 6).map((s) => (
                      <Badge key={s.skill_name} variant="outline">{s.skill_name}</Badge>
                    ))}
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </div>
    </DashboardShell>
  );
}
