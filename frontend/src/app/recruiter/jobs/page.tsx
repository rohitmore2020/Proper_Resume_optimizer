"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { PlusCircle, Power, Trash2 } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useToast } from "@/components/ui/toast";
import { apiFetch } from "@/lib/api";
import type { Job } from "@/types";

export default function RecruiterJobsPage() {
  const { showToast } = useToast();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);

  const loadJobs = useCallback(async () => {
    try {
      const data = await apiFetch<Job[]>("/jobs?mine=true");
      setJobs(data);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Failed to load jobs", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadJobs();
  }, [loadJobs]);

  const toggleActive = async (jobId: number) => {
    try {
      await apiFetch(`/jobs/${jobId}/toggle-active`, { method: "PATCH" });
      showToast("Job status updated.");
      await loadJobs();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Update failed", "error");
    }
  };

  const deleteJob = async (jobId: number) => {
    try {
      await apiFetch(`/jobs/${jobId}`, { method: "DELETE" });
      showToast("Job deleted.");
      await loadJobs();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Delete failed", "error");
    }
  };

  return (
    <DashboardShell requiredRole="recruiter">
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Job Management</h1>
            <p className="text-sm text-slate-500 mt-1">
              Activate, pause, or remove your open job postings.
            </p>
          </div>
          <Link href="/recruiter/jobs/new">
            <Button>
              <PlusCircle className="h-4 w-4" />
              Create Job
            </Button>
          </Link>
        </div>

        {loading ? (
          <p className="text-sm text-slate-500">Loading jobs...</p>
        ) : jobs.length === 0 ? (
          <Card>
            <CardContent className="py-12 text-center text-sm text-slate-500">
              No job postings created yet.
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            {jobs.map((job) => (
              <Card key={job.id}>
                <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2.5">
                      <CardTitle>{job.title}</CardTitle>
                      <Badge variant={job.is_active ? "success" : "default"}>
                        {job.is_active ? "Active" : "Inactive"}
                      </Badge>
                    </div>
                    <CardDescription>
                      {job.company} • {job.location} • {job.experience_required_years}+ yrs •{" "}
                      {job.application_count} applicant(s)
                    </CardDescription>
                  </div>
                  <div className="flex items-center gap-2">
                    <Link href={`/recruiter/ranking?jobId=${job.id}`}>
                      <Button size="sm" variant="secondary">Rank</Button>
                    </Link>
                    <Button size="sm" variant="outline" onClick={() => toggleActive(job.id)}>
                      <Power className="h-3.5 w-3.5" />
                      {job.is_active ? "Pause" : "Activate"}
                    </Button>
                    <Button size="sm" variant="danger" onClick={() => deleteJob(job.id)}>
                      <Trash2 className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-slate-600 line-clamp-2 mb-3">{job.description}</p>
                  <div className="flex flex-wrap gap-1.5">
                    {job.skills.map((s) => (
                      <Badge key={s.skill_name} variant="indigo">{s.skill_name}</Badge>
                    ))}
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
