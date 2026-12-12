"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Download, FileText, Trash2, Upload } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { useToast } from "@/components/ui/toast";
import { apiDownload, apiFetch } from "@/lib/api";
import { formatBytes } from "@/lib/utils";
import type { Resume } from "@/types";

export default function ResumeUploadPage() {
  const { showToast } = useToast();
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [title, setTitle] = useState("");
  const [targetResumeId, setTargetResumeId] = useState<string>("");
  const [file, setFile] = useState<File | null>(null);

  const loadResumes = useCallback(async () => {
    try {
      const data = await apiFetch<Resume[]>("/resumes");
      setResumes(data);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Failed to load resumes", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadResumes();
  }, [loadResumes]);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      showToast("Please select a PDF or DOCX file.", "error");
      return;
    }
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      if (title.trim()) formData.append("title", title.trim());
      if (targetResumeId) formData.append("resume_id", targetResumeId);

      await apiFetch<Resume>("/resumes/upload", {
        method: "POST",
        body: formData,
      });
      showToast("Resume uploaded and parsed successfully!");
      setFile(null);
      setTitle("");
      setTargetResumeId("");
      await loadResumes();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Upload failed", "error");
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await apiFetch(`/resumes/${id}`, { method: "DELETE" });
      showToast("Resume deleted.");
      await loadResumes();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Delete failed", "error");
    }
  };

  return (
    <DashboardShell requiredRole="job_seeker">
      <div className="space-y-8">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Resume Upload &amp; Versions</h1>
          <p className="text-sm text-slate-500 mt-1">
            Upload PDF or DOCX resumes (max 5 MB). Maintain multiple versions and track improvements.
          </p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Upload New Resume or Version</CardTitle>
            <CardDescription>
              Automatically extracts text, structured fields, skills, and semantic embeddings.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleUpload} className="grid grid-cols-1 gap-4 md:grid-cols-3">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Resume Title
                </label>
                <Input
                  placeholder="e.g. Backend Engineer Resume"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  disabled={Boolean(targetResumeId)}
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Add as New Version Of (Optional)
                </label>
                <select
                  value={targetResumeId}
                  onChange={(e) => setTargetResumeId(e.target.value)}
                  className="h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm"
                >
                  <option value="">Create new resume</option>
                  {resumes.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.title}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  PDF or DOCX File
                </label>
                <Input
                  type="file"
                  accept=".pdf,.docx"
                  onChange={(e) => setFile(e.target.files?.[0] || null)}
                />
              </div>

              <div className="md:col-span-3">
                <Button type="submit" disabled={uploading}>
                  <Upload className="h-4 w-4" />
                  {uploading ? "Uploading & Parsing..." : "Upload & Parse Resume"}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>

        <div className="space-y-4">
          <h2 className="text-lg font-semibold text-slate-900">Saved Resumes</h2>
          {loading ? (
            <p className="text-sm text-slate-500">Loading resumes...</p>
          ) : resumes.length === 0 ? (
            <Card>
              <CardContent className="py-10 text-center text-sm text-slate-500">
                No resumes uploaded yet. Upload your first PDF or DOCX above.
              </CardContent>
            </Card>
          ) : (
            resumes.map((r) => (
              <Card key={r.id}>
                <CardHeader className="flex flex-row items-center justify-between">
                  <div className="flex items-center gap-3">
                    <FileText className="h-5 w-5 text-indigo-600" />
                    <div>
                      <CardTitle>{r.title}</CardTitle>
                      <CardDescription>{r.versions.length} version(s)</CardDescription>
                    </div>
                  </div>
                  <Button variant="danger" size="sm" onClick={() => handleDelete(r.id)}>
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete
                  </Button>
                </CardHeader>
                <CardContent className="space-y-2">
                  {r.versions.map((v) => (
                    <div
                      key={v.id}
                      className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-100 px-4 py-2.5 text-sm"
                    >
                      <div className="flex items-center gap-2.5">
                        <Badge variant={v.is_active ? "indigo" : "default"}>
                          v{v.version_number}
                        </Badge>
                        <span className="font-medium text-slate-800">{v.file_name}</span>
                        <span className="text-xs text-slate-500">{formatBytes(v.file_size)}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => apiDownload(`/resumes/versions/${v.id}/download`, v.file_name)}
                        >
                          <Download className="h-3.5 w-3.5" />
                          Original
                        </Button>
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() =>
                            apiDownload(
                              `/resumes/versions/${v.id}/export-pdf`,
                              `optimized_v${v.version_number}.pdf`
                            )
                          }
                        >
                          <Download className="h-3.5 w-3.5" />
                          Export PDF
                        </Button>
                      </div>
                    </div>
                  ))}
                </CardContent>
              </Card>
            ))
          )}
        </div>
      </div>
    </DashboardShell>
  );
}
