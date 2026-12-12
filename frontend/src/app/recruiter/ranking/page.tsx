"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Download, Info, RefreshCw } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useToast } from "@/components/ui/toast";
import { apiDownload, apiFetch } from "@/lib/api";
import { getScoreBadgeClass } from "@/lib/utils";
import type { CandidateRanking, Job } from "@/types";

export default function CandidateRankingPage() {
  const { showToast } = useToast();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<number | null>(null);
  const [rankings, setRankings] = useState<CandidateRanking[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const qJob = params.get("jobId");
    apiFetch<Job[]>("/jobs?mine=true")
      .then((data) => {
        setJobs(data);
        if (qJob && data.some((j) => j.id === Number(qJob))) {
          setSelectedJobId(Number(qJob));
        } else if (data[0]) {
          setSelectedJobId(data[0].id);
        }
      })
      .catch(() => {});
  }, []);

  const fetchRankings = useCallback(async (jobId: number) => {
    setLoading(true);
    try {
      const list = await apiFetch<CandidateRanking[]>(`/ranking/jobs/${jobId}`);
      setRankings(list);
    } catch {
      setRankings([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (selectedJobId) fetchRankings(selectedJobId);
  }, [selectedJobId, fetchRankings]);

  const recomputeRankings = async () => {
    if (!selectedJobId) return;
    setLoading(true);
    try {
      const list = await apiFetch<CandidateRanking[]>(`/ranking/jobs/${selectedJobId}/rank`, {
        method: "POST",
      });
      setRankings(list);
      showToast("Candidate rankings refreshed!");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Ranking failed", "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardShell requiredRole="recruiter">
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Candidate Ranking Engine</h1>
            <p className="text-sm text-slate-500 mt-1">
              Hybrid ranking combining semantic similarity, skill overlap, experience, and education.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <select
              value={selectedJobId || ""}
              onChange={(e) => setSelectedJobId(Number(e.target.value))}
              className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm"
            >
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.title}
                </option>
              ))}
            </select>
            <Button onClick={recomputeRankings} disabled={!selectedJobId || loading}>
              <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
              Re-rank Candidates
            </Button>
          </div>
        </div>

        <div className="flex items-start gap-2.5 rounded-xl border border-indigo-100 bg-indigo-50/70 p-4 text-xs text-indigo-900">
          <Info className="h-4 w-4 text-indigo-600 shrink-0 mt-0.5" />
          <span>
            <strong>Assistive Decision Support:</strong> Rankings are generated to help surface
            relevant skills and semantic alignment. Candidates are never automatically rejected by AI.
          </span>
        </div>

        {rankings.length === 0 ? (
          <Card>
            <CardContent className="py-12 text-center text-sm text-slate-500">
              {loading ? "Computing rankings..." : "No candidates have applied to this job yet."}
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            {rankings.map((r) => (
              <Card key={r.application_id}>
                <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <div className="flex h-9 w-9 items-center justify-center rounded-full bg-indigo-50 text-indigo-700 font-bold text-sm">
                      #{r.rank_position}
                    </div>
                    <div>
                      <CardTitle>{r.candidate_name}</CardTitle>
                      <CardDescription>
                        {r.candidate_email} • {r.relevant_experience_years} yr(s) exp
                      </CardDescription>
                    </div>
                  </div>
                  <div className="flex items-center gap-2.5">
                    <span
                      className={`rounded-full border px-3 py-1 text-sm font-bold ${getScoreBadgeClass(
                        r.overall_score
                      )}`}
                    >
                      {r.overall_score}% Match
                    </span>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() =>
                        apiDownload(
                          `/candidates/${r.application_id}/resume`,
                          `${r.candidate_name.replace(/\s+/g, "_")}_resume.pdf`
                        )
                      }
                    >
                      <Download className="h-3.5 w-3.5" />
                      Resume
                    </Button>
                    <Link href={`/recruiter/candidates/${r.application_id}`}>
                      <Button size="sm" variant="secondary">Inspect</Button>
                    </Link>
                  </div>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 text-xs">
                    <div className="rounded-lg bg-slate-50 p-2.5">
                      <span className="text-slate-500">Semantic Sim.</span>
                      <p className="font-semibold text-slate-900 mt-0.5">
                        {r.semantic_similarity_score}%
                      </p>
                    </div>
                    <div className="rounded-lg bg-slate-50 p-2.5">
                      <span className="text-slate-500">Skill Overlap</span>
                      <p className="font-semibold text-slate-900 mt-0.5">{r.skill_match_score}%</p>
                    </div>
                    <div className="rounded-lg bg-slate-50 p-2.5">
                      <span className="text-slate-500">Experience</span>
                      <p className="font-semibold text-slate-900 mt-0.5">{r.experience_score}%</p>
                    </div>
                    <div className="rounded-lg bg-slate-50 p-2.5">
                      <span className="text-slate-500">Education</span>
                      <p className="font-semibold text-slate-900 mt-0.5">{r.education_score}%</p>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                    <div>
                      <p className="text-xs font-medium text-emerald-700 mb-1.5">Matching Skills</p>
                      <div className="flex flex-wrap gap-1.5">
                        {r.matching_skills.map((s) => (
                          <Badge key={s} variant="success">{s}</Badge>
                        ))}
                      </div>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-rose-700 mb-1.5">Missing Skills</p>
                      <div className="flex flex-wrap gap-1.5">
                        {r.missing_skills.length > 0 ? (
                          r.missing_skills.map((s) => (
                            <Badge key={s} variant="danger">{s}</Badge>
                          ))
                        ) : (
                          <span className="text-xs text-emerald-600">All target skills matched</span>
                        )}
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </DashboardShell>
  );
}
