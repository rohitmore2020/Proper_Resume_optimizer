"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Briefcase, PlusCircle, TrendingUp, Users } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { apiFetch } from "@/lib/api";
import type { Job, RecruiterAnalytics } from "@/types";

export default function RecruiterDashboardPage() {
  const [analytics, setAnalytics] = useState<RecruiterAnalytics | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      apiFetch<RecruiterAnalytics>("/analytics/recruiter"),
      apiFetch<Job[]>("/jobs?mine=true"),
    ])
      .then(([aData, jData]) => {
        setAnalytics(aData);
        setJobs(jData);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <DashboardShell requiredRole="recruiter">
      <div className="space-y-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Recruiter Dashboard</h1>
            <p className="text-sm text-slate-500 mt-1">
              Manage job postings, rank applicants transparently, and track hiring metrics.
            </p>
          </div>
          <Link href="/recruiter/jobs/new">
            <Button>
              <PlusCircle className="h-4 w-4" />
              Create Job Posting
            </Button>
          </Link>
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <p className="text-sm font-medium text-slate-500">Total Jobs</p>
                <Briefcase className="h-4 w-4 text-indigo-600" />
              </div>
              <p className="mt-2 text-3xl font-bold text-slate-900">
                {loading ? "—" : analytics?.total_jobs ?? 0}
              </p>
              <p className="text-xs text-slate-500 mt-1">
                {analytics?.active_jobs ?? 0} active
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <p className="text-sm font-medium text-slate-500">Applications</p>
                <Users className="h-4 w-4 text-emerald-600" />
              </div>
              <p className="mt-2 text-3xl font-bold text-slate-900">
                {loading ? "—" : analytics?.total_applications ?? 0}
              </p>
              <p className="text-xs text-slate-500 mt-1">
                {analytics?.total_candidates ?? 0} unique candidates
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <p className="text-sm font-medium text-slate-500">Avg. Match Score</p>
                <TrendingUp className="h-4 w-4 text-amber-500" />
              </div>
              <p className="mt-2 text-3xl font-bold text-slate-900">
                {loading ? "—" : `${analytics?.average_match_score ?? 0}%`}
              </p>
              <p className="text-xs text-slate-500 mt-1">Hybrid ranking average</p>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="pt-6 flex flex-col justify-between h-full">
              <p className="text-sm font-medium text-slate-500">Quick Links</p>
              <div className="mt-3 space-y-1.5">
                <Link
                  href="/recruiter/ranking"
                  className="block text-sm font-medium text-indigo-600 hover:underline"
                >
                  Open Candidate Ranking →
                </Link>
                <Link
                  href="/recruiter/analytics"
                  className="block text-sm font-medium text-indigo-600 hover:underline"
                >
                  View Analytics Charts →
                </Link>
              </div>
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Recent Job Postings</CardTitle>
            <Link href="/recruiter/jobs" className="text-xs font-medium text-indigo-600 hover:underline">
              Manage all
            </Link>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="space-y-3">
                <Skeleton className="h-14" />
                <Skeleton className="h-14" />
              </div>
            ) : jobs.length === 0 ? (
              <div className="text-center py-8">
                <p className="text-sm text-slate-500">No job postings yet.</p>
                <Link href="/recruiter/jobs/new" className="mt-3 inline-block">
                  <Button size="sm" variant="outline">Post your first job</Button>
                </Link>
              </div>
            ) : (
              <div className="space-y-3">
                {jobs.slice(0, 5).map((j) => (
                  <div
                    key={j.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-100 p-3.5"
                  >
                    <div>
                      <p className="text-sm font-semibold text-slate-900">{j.title}</p>
                      <p className="text-xs text-slate-500">
                        {j.company} • {j.location} • {j.application_count} applicant(s)
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge variant={j.is_active ? "success" : "default"}>
                        {j.is_active ? "Active" : "Paused"}
                      </Badge>
                      <Link href={`/recruiter/ranking?jobId=${j.id}`}>
                        <Button size="sm" variant="secondary">Rank Candidates</Button>
                      </Link>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </DashboardShell>
  );
}
