"use client";

import React, { useEffect, useState } from "react";
import { GitCompare } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { apiFetch } from "@/lib/api";
import { getScoreBadgeClass } from "@/lib/utils";
import type { ATSScore, Resume, VersionComparison } from "@/types";

export default function ResumeHistoryPage() {
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState<number | null>(null);
  const [history, setHistory] = useState<ATSScore[]>([]);
  const [verA, setVerA] = useState<number | null>(null);
  const [verB, setVerB] = useState<number | null>(null);
  const [comparison, setComparison] = useState<VersionComparison | null>(null);

  useEffect(() => {
    apiFetch<Resume[]>("/resumes")
      .then((data) => {
        setResumes(data);
        if (data[0]) {
          setSelectedResumeId(data[0].id);
          if (data[0].versions.length >= 2) {
            setVerA(data[0].versions[1].id);
            setVerB(data[0].versions[0].id);
          }
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedResumeId) return;
    apiFetch<ATSScore[]>(`/ats/history/${selectedResumeId}`)
      .then(setHistory)
      .catch(() => setHistory([]));
  }, [selectedResumeId]);

  const selectedResume = resumes.find((r) => r.id === selectedResumeId);

  const handleCompare = async () => {
    if (!verA || !verB) return;
    const res = await apiFetch<VersionComparison>(
      `/ats/compare?version_a_id=${verA}&version_b_id=${verB}`
    );
    setComparison(res);
  };

  return (
    <DashboardShell requiredRole="job_seeker">
      <div className="space-y-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Resume History &amp; Comparison</h1>
            <p className="text-sm text-slate-500 mt-1">
              Track ATS score progression and compare skills across resume versions.
            </p>
          </div>
          <select
            value={selectedResumeId || ""}
            onChange={(e) => setSelectedResumeId(Number(e.target.value))}
            className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm"
          >
            {resumes.map((r) => (
              <option key={r.id} value={r.id}>
                {r.title}
              </option>
            ))}
          </select>
        </div>

        {selectedResume && selectedResume.versions.length >= 2 && (
          <Card>
            <CardHeader>
              <CardTitle>Compare Two Versions</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex flex-wrap items-center gap-3">
                <select
                  value={verA || ""}
                  onChange={(e) => setVerA(Number(e.target.value))}
                  className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm"
                >
                  {selectedResume.versions.map((v) => (
                    <option key={v.id} value={v.id}>
                      v{v.version_number} ({v.file_name})
                    </option>
                  ))}
                </select>
                <span className="text-sm text-slate-500">vs</span>
                <select
                  value={verB || ""}
                  onChange={(e) => setVerB(Number(e.target.value))}
                  className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm"
                >
                  {selectedResume.versions.map((v) => (
                    <option key={v.id} value={v.id}>
                      v{v.version_number} ({v.file_name})
                    </option>
                  ))}
                </select>
                <Button onClick={handleCompare}>
                  <GitCompare className="h-4 w-4" />
                  Compare
                </Button>
              </div>

              {comparison && (
                <div className="grid grid-cols-1 gap-4 md:grid-cols-3 pt-2">
                  <div className="rounded-lg border border-slate-100 p-4">
                    <p className="text-xs text-slate-500">Score Delta</p>
                    <p className="mt-1 text-2xl font-bold text-slate-900">
                      {comparison.score_delta !== null && comparison.score_delta !== undefined
                        ? `${comparison.score_delta >= 0 ? "+" : ""}${comparison.score_delta}`
                        : "N/A"}
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-100 p-4">
                    <p className="text-xs text-emerald-700 font-medium mb-1">Added Skills</p>
                    <div className="flex flex-wrap gap-1">
                      {comparison.added_skills.map((s) => (
                        <Badge key={s} variant="success">{s}</Badge>
                      ))}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-100 p-4">
                    <p className="text-xs text-rose-700 font-medium mb-1">Removed Skills</p>
                    <div className="flex flex-wrap gap-1">
                      {comparison.removed_skills.map((s) => (
                        <Badge key={s} variant="danger">{s}</Badge>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        )}

        <Card>
          <CardHeader>
            <CardTitle>ATS Score History</CardTitle>
          </CardHeader>
          <CardContent>
            {history.length === 0 ? (
              <p className="text-sm text-slate-500 py-6 text-center">
                No ATS evaluations recorded for this resume yet.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="py-3 pr-4">Date</th>
                      <th className="py-3 pr-4">Overall Score</th>
                      <th className="py-3 pr-4">Skills</th>
                      <th className="py-3 pr-4">Keywords</th>
                      <th className="py-3 pr-4">Semantic Sim.</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {history.map((h) => (
                      <tr key={h.id}>
                        <td className="py-3 pr-4 text-slate-600">
                          {new Date(h.created_at).toLocaleString()}
                        </td>
                        <td className="py-3 pr-4">
                          <span
                            className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-semibold ${getScoreBadgeClass(
                              h.overall_score
                            )}`}
                          >
                            {h.overall_score}/100
                          </span>
                        </td>
                        <td className="py-3 pr-4">{h.technical_skill_score}%</td>
                        <td className="py-3 pr-4">{h.keyword_score}%</td>
                        <td className="py-3 pr-4">{h.semantic_similarity_score}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </DashboardShell>
  );
}
