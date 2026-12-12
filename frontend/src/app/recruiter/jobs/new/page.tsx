"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Textarea } from "@/components/ui/input";
import { useToast } from "@/components/ui/toast";
import { useAuth } from "@/context/AuthContext";
import { apiFetch } from "@/lib/api";

export default function CreateJobPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const router = useRouter();
  const [submitting, setSubmitting] = useState(false);

  const [form, setForm] = useState({
    title: "",
    company: user?.profile?.company_name || "",
    location: "Remote",
    employment_type: "Full-time",
    experience_required_years: 1,
    education_required: "B.Tech / Bachelor's",
    required_skills: "",
    description: "",
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const skills = form.required_skills
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      await apiFetch("/jobs", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          required_skills: skills,
        }),
      });
      showToast("Job posting created!");
      router.push("/recruiter/jobs");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Failed to create job", "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <DashboardShell requiredRole="recruiter">
      <div className="max-w-3xl space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Create Job Posting</h1>
          <p className="text-sm text-slate-500 mt-1">
            Define required skills, experience, and education for semantic candidate ranking.
          </p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Job Details</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">Job Title</label>
                  <Input
                    required
                    placeholder="e.g. Senior Backend Engineer"
                    value={form.title}
                    onChange={(e) => setForm({ ...form, title: e.target.value })}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">Company</label>
                  <Input
                    required
                    placeholder="e.g. Acme Cloud"
                    value={form.company}
                    onChange={(e) => setForm({ ...form, company: e.target.value })}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">Location</label>
                  <Input
                    value={form.location}
                    onChange={(e) => setForm({ ...form, location: e.target.value })}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">
                    Employment Type
                  </label>
                  <Input
                    value={form.employment_type}
                    onChange={(e) => setForm({ ...form, employment_type: e.target.value })}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">
                    Min. Experience (Years)
                  </label>
                  <Input
                    type="number"
                    min={0}
                    max={40}
                    value={form.experience_required_years}
                    onChange={(e) =>
                      setForm({ ...form, experience_required_years: Number(e.target.value) })
                    }
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">
                    Education Requirement
                  </label>
                  <Input
                    value={form.education_required}
                    onChange={(e) => setForm({ ...form, education_required: e.target.value })}
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Required Skills (comma-separated)
                </label>
                <Input
                  placeholder="Python, FastAPI, PostgreSQL, Redis, Docker"
                  value={form.required_skills}
                  onChange={(e) => setForm({ ...form, required_skills: e.target.value })}
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Job Description
                </label>
                <Textarea
                  required
                  className="min-h-[160px]"
                  placeholder="Describe responsibilities, stack, and qualifications (min 20 chars)..."
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                />
              </div>

              <Button type="submit" disabled={submitting}>
                {submitting ? "Publishing..." : "Publish Job Posting"}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </DashboardShell>
  );
}
