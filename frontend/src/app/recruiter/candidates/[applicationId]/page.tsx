"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, Download } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { apiDownload, apiFetch } from "@/lib/api";
import type { CandidateDetail } from "@/types";

export default function CandidateDetailPage() {
  const params = useParams<{ applicationId: string }>();
  const [detail, setDetail] = useState<CandidateDetail | null>(null);

  useEffect(() => {
    if (!params?.applicationId) return;
    apiFetch<CandidateDetail>(`/candidates/${params.applicationId}`)
      .then(setDetail)
      .catch(() => {});
  }, [params?.applicationId]);

  return (
    <DashboardShell requiredRole="recruiter">
      <div className="space-y-6">
        <Link
          href="/recruiter/ranking"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-indigo-600 hover:underline"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Candidate Ranking
        </Link>

        {!detail ? (
          <Card>
            <CardContent className="py-10 text-center text-sm text-slate-500">
              Loading candidate profile...
            </CardContent>
          </Card>
        ) : (
          <>
            <Card>
              <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-4">
                <div>
                  <CardTitle className="text-xl">
                    {detail.parsed_data?.full_name || "Candidate"}
                  </CardTitle>
                  <CardDescription>
                    Applied for <strong>{detail.job_title}</strong> •{" "}
                    {detail.parsed_data?.email || ""} • {detail.parsed_data?.phone || ""}
                  </CardDescription>
                </div>
                <Button
                  onClick={() =>
                    apiDownload(
                      `/candidates/${detail.application_id}/resume`,
                      detail.resume_file_name
                    )
                  }
                >
                  <Download className="h-4 w-4" />
                  Download Resume ({detail.resume_file_name})
                </Button>
              </CardHeader>
              {detail.cover_note && (
                <CardContent>
                  <p className="text-xs font-semibold uppercase text-slate-500 mb-1">Cover Note</p>
                  <p className="text-sm text-slate-700">{detail.cover_note}</p>
                </CardContent>
              )}
            </Card>

            {detail.parsed_data && (
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                <Card>
                  <CardHeader>
                    <CardTitle>Skills &amp; Education</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4 text-sm">
                    <div>
                      <p className="text-xs font-semibold uppercase text-slate-500 mb-2">
                        Technical Skills
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        {detail.parsed_data.technical_skills.map((s) => (
                          <Badge key={s} variant="indigo">{s}</Badge>
                        ))}
                      </div>
                    </div>
                    <div>
                      <p className="text-xs font-semibold uppercase text-slate-500 mb-1">
                        Education
                      </p>
                      {detail.parsed_data.education.map((e, i) => (
                        <p key={i} className="text-slate-700">{e.raw}</p>
                      ))}
                    </div>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>Experience &amp; Projects</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4 text-sm">
                    {detail.parsed_data.work_experience.map((w, i) => (
                      <div key={i}>
                        <p className="font-semibold text-slate-900">{w.title}</p>
                        <ul className="list-disc pl-5 text-slate-600">
                          {w.bullets.map((b, j) => <li key={j}>{b}</li>)}
                        </ul>
                      </div>
                    ))}
                    {detail.parsed_data.projects.map((p, i) => (
                      <div key={i}>
                        <p className="font-semibold text-slate-900">{p.title}</p>
                        <ul className="list-disc pl-5 text-slate-600">
                          {p.bullets.map((b, j) => <li key={j}>{b}</li>)}
                        </ul>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              </div>
            )}
          </>
        )}
      </div>
    </DashboardShell>
  );
}
