export type ProficiencyLevel = "Beginner" | "Elementary" | "Intermediate" | "Advanced" | "Expert";
export type EvidenceSource = "SELF_REPORTED" | "ASSESSED" | "PROJECT" | "RESUME" | "CERTIFICATION";
export type CompletionStatus = "Planned" | "In Progress" | "Completed";

export interface CompletionBreakdown {
  percentage: number;
  required_completed: string[];
  required_missing: string[];
  optional_completed: string[];
  optional_missing: string[];
  suggestions: string[];
}

export interface StudentProfile {
  id: string;
  user_id: string;
  full_name: string;
  email: string;
  profile_picture_url?: string | null;
  phone_number?: string | null;
  institution: string;
  country: string;
  onboarding_completed: boolean;
  created_at: string;
  updated_at: string;
  completion?: CompletionBreakdown | null;
}

export interface AcademicDetail {
  id: string;
  student_id: string;
  institution: string;
  degree: string;
  branch: string;
  current_year: number;
  current_semester: number;
  expected_graduation_year: number;
  created_at: string;
  updated_at: string;
}

export interface StudentSkill {
  id: string;
  skill_id: string;
  name: string;
  category: string;
  proficiency: ProficiencyLevel;
  primary_evidence_source: EvidenceSource;
  created_at: string;
  updated_at: string;
}

export interface Project {
  id: string;
  student_id: string;
  title: string;
  description: string;
  technologies: string[];
  project_url?: string | null;
  github_url?: string | null;
  completion_status: CompletionStatus;
  created_at: string;
  updated_at: string;
}

export interface Certification {
  id: string;
  student_id: string;
  name: string;
  issuing_organization: string;
  issue_date: string;
  credential_url?: string | null;
}

export interface Achievement {
  id: string;
  student_id: string;
  title: string;
  description: string;
  achieved_date: string;
  supporting_link?: string | null;
}

export interface CareerPreferences {
  preferred_domains: string[];
  target_roles: string[];
  preferred_industries: string[];
  short_term_goals: string[];
  long_term_goals: string[];
  learning_preferences: string[];
}

export interface EvidenceRecord {
  id: string;
  student_id: string;
  skill_id: string;
  skill_name: string;
  evidence_source: EvidenceSource;
  description: string;
  related_project_id?: string | null;
  created_at: string;
  updated_at: string;
}
