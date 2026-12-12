import Link from "next/link";
import { ArrowLeft, Cpu, Database, FileCheck, Layers, Lock, Sparkles } from "lucide-react";

const FEATURES = [
  {
    icon: FileCheck,
    title: "Structured PDF & DOCX Parsing",
    desc: "Extracts contact details, summary, education, technical & soft skills, work experience, internships, projects, certifications, and achievements into PostgreSQL.",
  },
  {
    icon: Cpu,
    title: "Explainable 0–100 ATS Scoring",
    desc: "Evaluates keyword coverage, technical skills, experience, education, structure, completeness, and JD alignment—with full methodology transparency.",
  },
  {
    icon: Layers,
    title: "Semantic Embeddings & Cosine Similarity",
    desc: "Generates dense semantic vectors (Sentence Transformers with deterministic fallback) to measure conceptual alignment beyond exact keyword matching.",
  },
  {
    icon: Sparkles,
    title: "Non-Fabricating AI Suggestions",
    desc: "OpenAI-powered side-by-side rewrites for summaries, bullet points, action verbs, and projects—with graceful rule-based fallback and Accept/Reject controls.",
  },
  {
    icon: Database,
    title: "Hybrid Candidate Ranking & Redis Cache",
    desc: "Configurable weighted ranking across semantic similarity, skill overlap, experience, and education, backed by Redis caching and automatic invalidation.",
  },
  {
    icon: Lock,
    title: "Role-Based Security & Ownership",
    desc: "bcrypt password hashing, JWT access & rotated refresh tokens, rate-limited auth endpoints, and strict resource ownership enforcement.",
  },
];

export default function FeaturesPage() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <div className="mx-auto max-w-6xl px-6 py-12">
        <Link
          href="/"
          className="inline-flex items-center gap-2 text-sm font-medium text-indigo-600 hover:text-indigo-700"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to home
        </Link>

        <div className="mt-8 max-w-3xl">
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
            Platform Architecture &amp; Capabilities
          </h1>
          <p className="mt-3 text-base text-slate-600">
            Built with Next.js App Router, FastAPI, PostgreSQL, Redis, and modular AI/ML services.
          </p>
        </div>

        <div className="mt-12 grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((f) => {
            const Icon = f.icon;
            return (
              <div
                key={f.title}
                className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
              >
                <div className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600 mb-4">
                  <Icon className="h-5 w-5" />
                </div>
                <h2 className="text-base font-semibold text-slate-900">{f.title}</h2>
                <p className="mt-2 text-sm text-slate-600 leading-relaxed">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
