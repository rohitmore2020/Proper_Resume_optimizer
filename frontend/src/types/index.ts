export type UserRole = "job_seeker" | "recruiter";

export interface UserProfile {
  id: number;
  user_id: number;
  full_name: string;
  phone?: string | null;
  location?: string | null;
  headline?: string | null;
  bio?: string | null;
  linkedin_url?: string | null;
  github_url?: string | null;
  company_name?: string | null;
  years_of_experience: number;
  created_at: string;
  updated_at: string;
}

export interface User {
  id: number;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  profile?: UserProfile | null;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface ParsedResumeData {
  id: number;
  resume_version_id: number;
  full_name?: string | null;
  email?: string | null;
  phone?: string | null;
  summary?: string | null;
  education: Array<{ raw: string; degree?: string; year?: string | null }>;
  skills: string[];
  technical_skills: string[];
  work_experience: Array<{ title: string; bullets: string[] }>;
  internships: Array<{ title: string; bullets: string[] }>;
  projects: Array<{ title: string; bullets: string[] }>;
  certifications: string[];
  achievements: string[];
  estimated_experience_years: number;
  created_at: string;
}

export interface ResumeVersion {
  id: number;
  resume_id: number;
  version_number: number;
  file_name: string;
  file_size: number;
  mime_type: string;
  is_active: boolean;
  created_at: string;
  parsed_data?: ParsedResumeData | null;
}

export interface Resume {
  id: number;
  user_id: number;
  title: string;
  current_version_id?: number | null;
  created_at: string;
  updated_at: string;
  versions: ResumeVersion[];
}

export interface ATSScore {
  id: number;
  resume_version_id: number;
  job_id?: number | null;
  overall_score: number;
  keyword_score: number;
  technical_skill_score: number;
  education_score: number;
  experience_score: number;
  structure_score: number;
  completeness_score: number;
  jd_alignment_score: number;
  semantic_similarity_score: number;
  matching_skills: string[];
  missing_skills: string[];
  important_keywords: string[];
  improvement_areas: string[];
  explanation: Record<string, unknown>;
  created_at: string;
}

export interface AISuggestion {
  id: number;
  resume_version_id: number;
  job_id?: number | null;
  category: string;
  section_name: string;
  original_text: string;
  suggested_text: string;
  rationale: string;
  status: "pending" | "accepted" | "rejected";
  source: string;
  created_at: string;
}

export interface VersionComparison {
  version_a_id: number;
  version_b_id: number;
  version_a_number: number;
  version_b_number: number;
  score_a?: number | null;
  score_b?: number | null;
  score_delta?: number | null;
  added_skills: string[];
  removed_skills: string[];
  common_skills: string[];
}

export interface JobSkill {
  id?: number;
  skill_name: string;
  is_required: boolean;
}

export interface Job {
  id: number;
  recruiter_id: number;
  title: string;
  company: string;
  location: string;
  employment_type: string;
  description: string;
  experience_required_years: number;
  education_required?: string | null;
  is_active: boolean;
  skills: JobSkill[];
  application_count: number;
  created_at: string;
  updated_at: string;
}

export type ApplicationStatus =
  | "submitted"
  | "reviewed"
  | "shortlisted"
  | "interview"
  | "rejected";

export interface Application {
  id: number;
  job_id: number;
  candidate_id: number;
  resume_version_id: number;
  status: ApplicationStatus;
  cover_note?: string | null;
  job_title?: string | null;
  company?: string | null;
  candidate_name?: string | null;
  candidate_email?: string | null;
  overall_score?: number | null;
  created_at: string;
  updated_at: string;
}

export interface CandidateSummary {
  application_id: number;
  candidate_id: number;
  job_id: number;
  job_title: string;
  full_name: string;
  email: string;
  status: ApplicationStatus;
  experience_years: number;
  skills: string[];
  education: Array<{ raw: string }>;
  overall_score?: number | null;
  applied_at: string;
}

export interface CandidateRanking {
  id: number;
  job_id: number;
  application_id: number;
  candidate_id: number;
  candidate_name: string;
  candidate_email: string;
  status: ApplicationStatus;
  rank_position: number;
  overall_score: number;
  semantic_similarity_score: number;
  skill_match_score: number;
  experience_score: number;
  education_score: number;
  matching_skills: string[];
  missing_skills: string[];
  relevant_experience_years: number;
  education: Array<{ raw: string }>;
  resume_download_url: string;
  explanation: Record<string, unknown>;
}

export interface CandidateDetail {
  application_id: number;
  candidate_id: number;
  job_id: number;
  job_title: string;
  status: ApplicationStatus;
  cover_note?: string | null;
  resume_version_id: number;
  resume_file_name: string;
  parsed_data?: ParsedResumeData | null;
  ranking?: CandidateRanking | null;
  applied_at: string;
}

export interface RecruiterAnalytics {
  total_jobs: number;
  active_jobs: number;
  total_applications: number;
  total_candidates: number;
  average_match_score: number;
  application_status_distribution: Array<{ label: string; count: number }>;
  ranking_score_distribution: Array<{ label: string; count: number }>;
}
