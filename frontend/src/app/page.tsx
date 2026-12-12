import Link from "next/link";
import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  FileSearch,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-white text-slate-900">
      {/* Header */}
      <header className="sticky top-0 z-30 border-b border-slate-100 bg-white/80 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-white font-bold text-sm">
              R
            </div>
            <span className="text-base font-semibold tracking-tight">ResumeAI</span>
          </Link>
          <nav className="hidden md:flex items-center gap-8 text-sm font-medium text-slate-600">
            <Link href="/features" className="hover:text-slate-900 transition-colors">
              Features
            </Link>
            <Link href="#roles" className="hover:text-slate-900 transition-colors">
              For Job Seekers
            </Link>
            <Link href="#roles" className="hover:text-slate-900 transition-colors">
              For Recruiters
            </Link>
          </nav>
          <div className="flex items-center gap-3">
            <Link
              href="/login"
              className="rounded-lg px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 transition-colors"
            >
              Sign in
            </Link>
            <Link
              href="/register"
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 transition-colors shadow-sm"
            >
              Get started
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden border-b border-slate-100 bg-gradient-to-b from-slate-50 to-white py-20 lg:py-28">
        <div className="mx-auto max-w-5xl px-6 text-center">
          <div className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50 px-3.5 py-1 text-xs font-medium text-indigo-700 mb-6">
            <Sparkles className="h-3.5 w-3.5" />
            Explainable ATS Scoring &amp; Semantic Candidate Ranking
          </div>
          <h1 className="text-4xl font-bold tracking-tight text-slate-900 sm:text-6xl">
            Optimize resumes with precision.{" "}
            <span className="text-indigo-600">Rank talent transparently.</span>
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-lg text-slate-600 leading-relaxed">
            A dual-sided AI SaaS platform built for Job Seekers and Recruiters. Parse PDF &amp; DOCX
            resumes, measure semantic job alignment, review non-fabricating AI edits, and rank
            candidates with full explainability.
          </p>
          <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
            <Link
              href="/register"
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-6 py-3 text-sm font-semibold text-white hover:bg-indigo-700 shadow-sm transition-colors"
            >
              Start as Job Seeker or Recruiter
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/features"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-6 py-3 text-sm font-semibold text-slate-700 hover:bg-slate-50 transition-colors"
            >
              Explore Architecture &amp; Features
            </Link>
          </div>
        </div>
      </section>

      {/* Two Roles */}
      <section id="roles" className="mx-auto max-w-7xl px-6 py-20">
        <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
          <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
            <div className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600 mb-5">
              <FileSearch className="h-5 w-5" />
            </div>
            <h2 className="text-2xl font-bold text-slate-900">For Job Seekers</h2>
            <p className="mt-2 text-slate-600">
              Turn your resume into a targeted, ATS-friendly document without ever fabricating experience.
            </p>
            <ul className="mt-6 space-y-3 text-sm text-slate-700">
              {[
                "Upload multiple PDF & DOCX resume versions with instant structured parsing",
                "Transparent 0–100 ATS score across 6+ dimensions with methodology breakdown",
                "Semantic job description matching with missing skills & keyword gap analysis",
                "Side-by-side AI suggestions with Accept / Reject control & clean PDF export",
              ].map((item) => (
                <li key={item} className="flex items-start gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-600 mt-0.5 shrink-0" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
            <div className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600 mb-5">
              <Users className="h-5 w-5" />
            </div>
            <h2 className="text-2xl font-bold text-slate-900">For Recruiters</h2>
            <p className="mt-2 text-slate-600">
              Evaluate applicants faster with an assistive, explainable hybrid ranking engine.
            </p>
            <ul className="mt-6 space-y-3 text-sm text-slate-700">
              {[
                "Create & manage job postings with required skills, experience & education",
                "Hybrid candidate ranking combining semantic embeddings, skills, experience & education",
                "Filter candidates by skills and years of experience, inspect parsed profiles & resumes",
                "Interactive Recharts analytics for application status & match score distributions",
              ].map((item) => (
                <li key={item} className="flex items-start gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-600 mt-0.5 shrink-0" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* Trust Bar */}
      <section className="border-t border-slate-100 bg-slate-50 py-14">
        <div className="mx-auto max-w-7xl px-6 grid grid-cols-1 md:grid-cols-3 gap-8">
          <div className="flex items-start gap-3">
            <ShieldCheck className="h-5 w-5 text-indigo-600 mt-0.5 shrink-0" />
            <div>
              <h3 className="text-sm font-semibold text-slate-900">No Fabricated Claims</h3>
              <p className="text-sm text-slate-600 mt-1">
                AI suggestions strictly improve phrasing and clarity of your real experience.
              </p>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <BarChart3 className="h-5 w-5 text-indigo-600 mt-0.5 shrink-0" />
            <div>
              <h3 className="text-sm font-semibold text-slate-900">Assistive, Never Autonomous</h3>
              <p className="text-sm text-slate-600 mt-1">
                Candidate ranking surfaces evidence and skill gaps; humans always make hiring decisions.
              </p>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <Sparkles className="h-5 w-5 text-indigo-600 mt-0.5 shrink-0" />
            <div>
              <h3 className="text-sm font-semibold text-slate-900">Explainable Scoring</h3>
              <p className="text-sm text-slate-600 mt-1">
                Every ATS and match score exposes its exact sub-scores, weights, and missing skills.
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
