"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { FileText, Sparkles, Target, Upload } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { apiFetch } from "@/lib/api";
import type { Application, Resume } from "@/types";
import { formatBytes } from "@/lib/utils";

export default function SeekerDashboardPage() {
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [applications, setApplications] = useState<Application[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      apiFetch<Resume[]>("/resumes"),
      apiFetch<Application[]>("/applications/me"),
    ])
      .then(([resData, appData]) => {
        setResumes(resData);
        setApplications(appData);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const totalVersions = resumes.reduce((acc, r) => acc + r.versions.length, 0);

  return (
    <DashboardShell requiredRole="job_seeker">
      <div className="space-y-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Job Seeker Dashboard</h1>
            <p className="text-sm text-slate-500 mt-1">
              Manage your resume versions, run ATS checks, and optimize for target roles.
            </p>
          </div>
          <Link href="/seeker/upload">
            <Button>
              <Upload className="h-4 w-4" />
              Upload Resume
            </Button>
          </Link>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-3">
          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <p className="text-sm font-medium text-slate-500">Resumes</p>
                <FileText className="h-4 w-4 text-indigo-600" />
              </div>
              <p className="mt-2 text-3xl font-bold text-slate-900">
                {loading ? "—" : resumes.length}
              </p>
              <p className="text-xs text-slate-500 mt-1">{totalVersions} total versions</p>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <p className="text-sm font-medium text-slate-500">Applications Sent</p>
                <Target className="h-4 w-4 text-emerald-600" />
              </div>
              <p className="mt-2 text-3xl font-bold text-slate-900">
                {loading ? "—" : applications.length}
              </p>
              <p className="text-xs text-slate-500 mt-1">Tracked across active jobs</p>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <p className="text-sm font-medium text-slate-500">AI Optimization</p>
                <Sparkles className="h-4 w-4 text-amber-500" />
              </div>
              <p className="mt-2 text-sm font-semibold text-slate-900">Ready to Analyze</p>
              <Link
                href="/seeker/suggestions"
                className="text-xs font-medium text-indigo-600 hover:underline mt-2 inline-block"
              >
                Open AI Suggestions →
              </Link>
            </CardContent>
          </Card>
        </div>

        {/* Recent Resumes & Applications */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Your Resumes</CardTitle>
              <Link href="/seeker/upload" className="text-xs font-medium text-indigo-600 hover:underline">
                Manage all
              </Link>
            </CardHeader>
            <CardContent>
              {loading ? (
                <div className="space-y-3">
                  <Skeleton className="h-14" />
                  <Skeleton className="h-14" />
                </div>
              ) : resumes.length === 0 ? (
                <div className="text-center py-8">
                  <p className="text-sm text-slate-500">No resumes uploaded yet.</p>
                  <Link href="/seeker/upload" className="mt-3 inline-block">
                    <Button size="sm" variant="outline">Upload your first PDF or DOCX</Button>
                  </Link>
                </div>
              ) : (
                <div className="space-y-3">
                  {resumes.slice(0, 4).map((r) => {
                    const latest = r.versions[0];
                    return (
                      <div
                        key={r.id}
                        className="flex items-center justify-between rounded-lg border border-slate-100 p-3"
                      >
                        <div>
                          <p className="text-sm font-medium text-slate-900">{r.title}</p>
                          <p className="text-xs text-slate-500">
                            v{latest?.version_number ?? 1} • {latest ? formatBytes(latest.file_size) : ""}
                          </p>
                        </div>
                        <Link href="/seeker/analysis">
                          <Button size="sm" variant="secondary">Analyze</Button>
                        </Link>
                      </div>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Recent Applications</CardTitle>
              <Link href="/seeker/jobs" className="text-xs font-medium text-indigo-600 hover:underline">
                Browse jobs
              </Link>
            </CardHeader>
            <CardContent>
              {loading ? (
                <div className="space-y-3">
                  <Skeleton className="h-14" />
                  <Skeleton className="h-14" />
                </div>
              ) : applications.length === 0 ? (
                <div className="text-center py-8">
                  <p className="text-sm text-slate-500">You haven&apos;t applied to any jobs yet.</p>
                  <Link href="/seeker/jobs" className="mt-3 inline-block">
                    <Button size="sm" variant="outline">Match &amp; Apply to Jobs</Button>
                  </Link>
                </div>
              ) : (
                <div className="space-y-3">
                  {applications.slice(0, 4).map((app) => (
                    <div
                      key={app.id}
                      className="flex items-center justify-between rounded-lg border border-slate-100 p-3"
                    >
                      <div>
                        <p className="text-sm font-medium text-slate-900">{app.job_title}</p>
                        <p className="text-xs text-slate-500">{app.company}</p>
                      </div>
                      <Badge variant="indigo" className="capitalize">
                        {app.status}
                      </Badge>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </DashboardShell>
  );
}
