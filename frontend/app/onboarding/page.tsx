"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Check,
  ChevronLeft,
  ChevronRight,
  Loader2,
  Plus,
  Sparkles,
  Trash2,
} from "lucide-react";
import { apiFetch, getToken } from "@/lib/api";
import type { CompletionStatus, ProficiencyLevel } from "@/types";

const STEPS = [
  "Basic Info",
  "Academics",
  "Skills",
  "Projects",
  "Certifications & Achievements",
  "Interests & Goals",
  "Review & Save",
];

const PROFICIENCY_LEVELS: ProficiencyLevel[] = [
  "Beginner",
  "Elementary",
  "Intermediate",
  "Advanced",
  "Expert",
];

export default function OnboardingPage() {
  const router = useRouter();
  const [step, setStep] = useState(0);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Step 1: Basic Info
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [profilePictureUrl, setProfilePictureUrl] = useState("");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [institution, setInstitution] = useState("");
  const [country, setCountry] = useState("");

  // Step 2: Academic Info
  const [degree, setDegree] = useState("");
  const [branch, setBranch] = useState("");
  const [currentYear, setCurrentYear] = useState(1);
  const [currentSemester, setCurrentSemester] = useState(1);
  const [graduationYear, setGraduationYear] = useState(2027);

  // Step 3: Skills
  const [skills, setSkills] = useState<
    { name: string; category: string; proficiency: ProficiencyLevel }[]
  >([]);
  const [skillName, setSkillName] = useState("");
  const [skillCategory, setSkillCategory] = useState("Programming");
  const [skillProficiency, setSkillProficiency] =
    useState<ProficiencyLevel>("Intermediate");

  // Step 4: Projects
  const [projects, setProjects] = useState<
    {
      title: string;
      description: string;
      technologies: string;
      project_url: string;
      github_url: string;
      completion_status: CompletionStatus;
    }[]
  >([]);
  const [projTitle, setProjTitle] = useState("");
  const [projDesc, setProjDesc] = useState("");
  const [projTech, setProjTech] = useState("");
  const [projUrl, setProjUrl] = useState("");
  const [projGithub, setProjGithub] = useState("");
  const [projStatus, setProjStatus] = useState<CompletionStatus>("In Progress");

  // Step 5: Certifications & Achievements
  const [certifications, setCertifications] = useState<
    { name: string; issuing_organization: string; issue_date: string; credential_url: string }[]
  >([]);
  const [certName, setCertName] = useState("");
  const [certOrg, setCertOrg] = useState("");
  const [certDate, setCertDate] = useState("");
  const [certUrl, setCertUrl] = useState("");

  const [achievements, setAchievements] = useState<
    { title: string; description: string; achieved_date: string; supporting_link: string }[]
  >([]);
  const [achTitle, setAchTitle] = useState("");
  const [achDesc, setAchDesc] = useState("");
  const [achDate, setAchDate] = useState("");
  const [achLink, setAchLink] = useState("");

  // Step 6: Interests & Goals
  const [domains, setDomains] = useState("AI/ML, Full-Stack Development");
  const [targetRoles, setTargetRoles] = useState("Software Engineer");
  const [industries, setIndustries] = useState("Technology");
  const [shortGoals, setShortGoals] = useState("");
  const [longGoals, setLongGoals] = useState("");
  const [learningPrefs, setLearningPrefs] = useState("Hands-on Projects, Documentation");

  useEffect(() => {
    if (!getToken()) {
      router.push("/login");
      return;
    }
    apiFetch<{ email: string }>("/auth/me")
      .then((u) => setEmail(u.email))
      .catch(() => router.push("/login"));
  }, [router]);

  function addSkill() {
    if (!skillName.trim()) return;
    setSkills((prev) => [
      ...prev,
      { name: skillName.trim(), category: skillCategory.trim(), proficiency: skillProficiency },
    ]);
    setSkillName("");
  }

  function addProject() {
    if (!projTitle.trim() || !projDesc.trim()) return;
    setProjects((prev) => [
      ...prev,
      {
        title: projTitle.trim(),
        description: projDesc.trim(),
        technologies: projTech,
        project_url: projUrl.trim(),
        github_url: projGithub.trim(),
        completion_status: projStatus,
      },
    ]);
    setProjTitle("");
    setProjDesc("");
    setProjTech("");
    setProjUrl("");
    setProjGithub("");
  }

  function addCertification() {
    if (!certName.trim() || !certOrg.trim() || !certDate) return;
    setCertifications((prev) => [
      ...prev,
      {
        name: certName.trim(),
        issuing_organization: certOrg.trim(),
        issue_date: certDate,
        credential_url: certUrl.trim(),
      },
    ]);
    setCertName("");
    setCertOrg("");
    setCertDate("");
    setCertUrl("");
  }

  function addAchievement() {
    if (!achTitle.trim() || !achDesc.trim() || !achDate) return;
    setAchievements((prev) => [
      ...prev,
      {
        title: achTitle.trim(),
        description: achDesc.trim(),
        achieved_date: achDate,
        supporting_link: achLink.trim(),
      },
    ]);
    setAchTitle("");
    setAchDesc("");
    setAchDate("");
    setAchLink("");
  }

  async function handleCompleteOnboarding() {
    setError(null);
    if (!fullName.trim() || !institution.trim() || !country.trim()) {
      setError("Please complete Basic Information (Name, Institution, Country).");
      setStep(0);
      return;
    }
    setSaving(true);
    try {
      await apiFetch("/profile", {
        method: "POST",
        body: JSON.stringify({
          full_name: fullName.trim(),
          email: email.trim(),
          profile_picture_url: profilePictureUrl.trim() || null,
          phone_number: phoneNumber.trim() || null,
          institution: institution.trim(),
          country: country.trim(),
          onboarding_completed: true,
        }),
      });

      if (degree.trim() && branch.trim()) {
        await apiFetch("/profile/academic", {
          method: "PUT",
          body: JSON.stringify({
            institution: institution.trim(),
            degree: degree.trim(),
            branch: branch.trim(),
            current_year: Number(currentYear),
            current_semester: Number(currentSemester),
            expected_graduation_year: Number(graduationYear),
          }),
        });
      }

      for (const s of skills) {
        await apiFetch("/skills", { method: "POST", body: JSON.stringify(s) });
      }

      for (const p of projects) {
        await apiFetch("/projects", {
          method: "POST",
          body: JSON.stringify({
            title: p.title,
            description: p.description,
            technologies: p.technologies.split(",").map((t) => t.trim()).filter(Boolean),
            project_url: p.project_url || null,
            github_url: p.github_url || null,
            completion_status: p.completion_status,
          }),
        });
      }

      for (const c of certifications) {
        await apiFetch("/certifications", {
          method: "POST",
          body: JSON.stringify({
            ...c,
            credential_url: c.credential_url || null,
          }),
        });
      }

      for (const a of achievements) {
        await apiFetch("/achievements", {
          method: "POST",
          body: JSON.stringify({
            ...a,
            supporting_link: a.supporting_link || null,
          }),
        });
      }

      await apiFetch("/career-preferences", {
        method: "PUT",
        body: JSON.stringify({
          preferred_domains: domains.split(",").map((x) => x.trim()).filter(Boolean),
          target_roles: targetRoles.split(",").map((x) => x.trim()).filter(Boolean),
          preferred_industries: industries.split(",").map((x) => x.trim()).filter(Boolean),
          short_term_goals: shortGoals.split("\n").map((x) => x.trim()).filter(Boolean),
          long_term_goals: longGoals.split("\n").map((x) => x.trim()).filter(Boolean),
          learning_preferences: learningPrefs.split(",").map((x) => x.trim()).filter(Boolean),
        }),
      });

      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save profile");
    } finally {
      setSaving(false);
    }
  }

  const progressPct = Math.round(((step + 1) / STEPS.length) * 100);

  return (
    <div className="min-h-screen bg-slate-50 py-8 px-4">
      <div className="mx-auto max-w-3xl">
        {/* Header & Progress */}
        <div className="mb-6 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-white">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-slate-900">Student Onboarding</h1>
              <p className="text-xs text-slate-500">
                Step {step + 1} of {STEPS.length}: {STEPS[step]}
              </p>
            </div>
          </div>
          <span className="text-sm font-semibold text-indigo-600">{progressPct}%</span>
        </div>

        <div className="mb-8 h-2 w-full overflow-hidden rounded-full bg-slate-200">
          <div
            className="h-full rounded-full bg-indigo-600 transition-all duration-300"
            style={{ width: `${progressPct}%` }}
          />
        </div>

        {error && (
          <div className="mb-6 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
          {/* Step 0: Basic Info */}
          {step === 0 && (
            <div className="space-y-4">
              <h2 className="text-xl font-bold text-slate-900">Basic Information</h2>
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-sm font-medium text-slate-700">Full Name *</label>
                  <input
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    placeholder="Alex Johnson"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">Email *</label>
                  <input
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">College / Institution *</label>
                  <input
                    value={institution}
                    onChange={(e) => setInstitution(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    placeholder="MIT"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">Country *</label>
                  <input
                    value={country}
                    onChange={(e) => setCountry(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    placeholder="India"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">Phone (Optional)</label>
                  <input
                    value={phoneNumber}
                    onChange={(e) => setPhoneNumber(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">Profile Picture URL (Optional)</label>
                  <input
                    value={profilePictureUrl}
                    onChange={(e) => setProfilePictureUrl(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>
            </div>
          )}

          {/* Step 1: Academic Info */}
          {step === 1 && (
            <div className="space-y-4">
              <h2 className="text-xl font-bold text-slate-900">Academic Information</h2>
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-sm font-medium text-slate-700">Degree</label>
                  <input
                    value={degree}
                    onChange={(e) => setDegree(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    placeholder="B.Tech / B.S."
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">Branch / Specialisation</label>
                  <input
                    value={branch}
                    onChange={(e) => setBranch(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    placeholder="Computer Science"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">Current Year</label>
                  <input
                    type="number"
                    min={1}
                    max={10}
                    value={currentYear}
                    onChange={(e) => setCurrentYear(Number(e.target.value))}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">Current Semester</label>
                  <input
                    type="number"
                    min={1}
                    max={20}
                    value={currentSemester}
                    onChange={(e) => setCurrentSemester(Number(e.target.value))}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">Expected Graduation Year</label>
                  <input
                    type="number"
                    min={2024}
                    max={2035}
                    value={graduationYear}
                    onChange={(e) => setGraduationYear(Number(e.target.value))}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>
            </div>
          )}

          {/* Step 2: Skills */}
          {step === 2 && (
            <div className="space-y-4">
              <h2 className="text-xl font-bold text-slate-900">Skills (Self-Reported)</h2>
              <div className="grid gap-3 sm:grid-cols-3">
                <input
                  value={skillName}
                  onChange={(e) => setSkillName(e.target.value)}
                  placeholder="Skill (e.g. Python)"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <input
                  value={skillCategory}
                  onChange={(e) => setSkillCategory(e.target.value)}
                  placeholder="Category"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <select
                  value={skillProficiency}
                  onChange={(e) => setSkillProficiency(e.target.value as ProficiencyLevel)}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  {PROFICIENCY_LEVELS.map((lvl) => (
                    <option key={lvl} value={lvl}>{lvl}</option>
                  ))}
                </select>
              </div>
              <button
                type="button"
                onClick={addSkill}
                className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800"
              >
                <Plus className="h-4 w-4" /> Add Skill
              </button>
              <div className="space-y-2 pt-2">
                {skills.map((s, idx) => (
                  <div key={idx} className="flex items-center justify-between rounded-lg border border-slate-200 px-3.5 py-2 text-sm">
                    <span>
                      <strong>{s.name}</strong> · {s.category} · <span className="text-indigo-600">{s.proficiency}</span>
                    </span>
                    <button onClick={() => setSkills(skills.filter((_, i) => i !== idx))} className="text-slate-400 hover:text-red-600">
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Step 3: Projects */}
          {step === 3 && (
            <div className="space-y-4">
              <h2 className="text-xl font-bold text-slate-900">Projects</h2>
              <div className="space-y-3">
                <input
                  value={projTitle}
                  onChange={(e) => setProjTitle(e.target.value)}
                  placeholder="Project Title"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <textarea
                  value={projDesc}
                  onChange={(e) => setProjDesc(e.target.value)}
                  placeholder="Description"
                  rows={2}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <div className="grid gap-3 sm:grid-cols-2">
                  <input
                    value={projTech}
                    onChange={(e) => setProjTech(e.target.value)}
                    placeholder="Technologies (comma-separated)"
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                  <select
                    value={projStatus}
                    onChange={(e) => setProjStatus(e.target.value as CompletionStatus)}
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    <option value="Planned">Planned</option>
                    <option value="In Progress">In Progress</option>
                    <option value="Completed">Completed</option>
                  </select>
                  <input
                    value={projUrl}
                    onChange={(e) => setProjUrl(e.target.value)}
                    placeholder="Project URL (optional)"
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                  <input
                    value={projGithub}
                    onChange={(e) => setProjGithub(e.target.value)}
                    placeholder="GitHub URL (optional)"
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <button
                  type="button"
                  onClick={addProject}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800"
                >
                  <Plus className="h-4 w-4" /> Add Project
                </button>
              </div>
              <div className="space-y-2 pt-2">
                {projects.map((p, idx) => (
                  <div key={idx} className="flex items-center justify-between rounded-lg border border-slate-200 px-3.5 py-2 text-sm">
                    <span><strong>{p.title}</strong> ({p.completion_status})</span>
                    <button onClick={() => setProjects(projects.filter((_, i) => i !== idx))} className="text-slate-400 hover:text-red-600">
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Step 4: Certifications & Achievements */}
          {step === 4 && (
            <div className="space-y-6">
              <div>
                <h2 className="text-xl font-bold text-slate-900">Certifications (Optional)</h2>
                <div className="mt-3 grid gap-3 sm:grid-cols-2">
                  <input value={certName} onChange={(e) => setCertName(e.target.value)} placeholder="Certification Name" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                  <input value={certOrg} onChange={(e) => setCertOrg(e.target.value)} placeholder="Issuing Organization" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                  <input type="date" value={certDate} onChange={(e) => setCertDate(e.target.value)} className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                  <input value={certUrl} onChange={(e) => setCertUrl(e.target.value)} placeholder="Credential URL (optional)" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
                <button type="button" onClick={addCertification} className="mt-2 inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white">
                  <Plus className="h-3.5 w-3.5" /> Add Certification
                </button>
              </div>

              <div>
                <h2 className="text-xl font-bold text-slate-900">Achievements (Optional)</h2>
                <div className="mt-3 grid gap-3 sm:grid-cols-2">
                  <input value={achTitle} onChange={(e) => setAchTitle(e.target.value)} placeholder="Achievement Title" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                  <input type="date" value={achDate} onChange={(e) => setAchDate(e.target.value)} className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                  <input value={achDesc} onChange={(e) => setAchDesc(e.target.value)} placeholder="Description" className="sm:col-span-2 rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
                <button type="button" onClick={addAchievement} className="mt-2 inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white">
                  <Plus className="h-3.5 w-3.5" /> Add Achievement
                </button>
              </div>
            </div>
          )}

          {/* Step 5: Interests & Career Goals */}
          {step === 5 && (
            <div className="space-y-4">
              <h2 className="text-xl font-bold text-slate-900">Interests & Career Goals</h2>
              <div className="space-y-3">
                <div>
                  <label className="block text-sm font-medium text-slate-700">Preferred Domains (comma-separated)</label>
                  <input value={domains} onChange={(e) => setDomains(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">Target Career Roles (comma-separated)</label>
                  <input value={targetRoles} onChange={(e) => setTargetRoles(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">Preferred Industries (comma-separated)</label>
                  <input value={industries} onChange={(e) => setIndustries(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">Short-Term Goals (one per line)</label>
                  <textarea value={shortGoals} onChange={(e) => setShortGoals(e.target.value)} rows={2} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">Long-Term Goals (one per line)</label>
                  <textarea value={longGoals} onChange={(e) => setLongGoals(e.target.value)} rows={2} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">Learning Preferences (comma-separated)</label>
                  <input value={learningPrefs} onChange={(e) => setLearningPrefs(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
              </div>
            </div>
          )}

          {/* Step 6: Review */}
          {step === 6 && (
            <div className="space-y-4">
              <h2 className="text-xl font-bold text-slate-900">Review Your Profile</h2>
              <div className="space-y-3 text-sm text-slate-700">
                <div className="rounded-lg bg-slate-50 p-4">
                  <div className="flex justify-between">
                    <strong>Basic Info</strong>
                    <button onClick={() => setStep(0)} className="text-indigo-600 hover:underline">Edit</button>
                  </div>
                  <p className="mt-1">{fullName} · {email} · {institution} ({country})</p>
                </div>
                <div className="rounded-lg bg-slate-50 p-4">
                  <div className="flex justify-between">
                    <strong>Academics</strong>
                    <button onClick={() => setStep(1)} className="text-indigo-600 hover:underline">Edit</button>
                  </div>
                  <p className="mt-1">{degree || "Not set"} {branch ? `in ${branch}` : ""} · Graduating {graduationYear}</p>
                </div>
                <div className="rounded-lg bg-slate-50 p-4">
                  <div className="flex justify-between">
                    <strong>Skills ({skills.length})</strong>
                    <button onClick={() => setStep(2)} className="text-indigo-600 hover:underline">Edit</button>
                  </div>
                  <p className="mt-1">{skills.map((s) => `${s.name} (${s.proficiency})`).join(", ") || "None added"}</p>
                </div>
                <div className="rounded-lg bg-slate-50 p-4">
                  <div className="flex justify-between">
                    <strong>Projects ({projects.length}) · Certifications ({certifications.length}) · Achievements ({achievements.length})</strong>
                    <button onClick={() => setStep(3)} className="text-indigo-600 hover:underline">Edit</button>
                  </div>
                </div>
                <div className="rounded-lg bg-slate-50 p-4">
                  <div className="flex justify-between">
                    <strong>Career Preferences</strong>
                    <button onClick={() => setStep(5)} className="text-indigo-600 hover:underline">Edit</button>
                  </div>
                  <p className="mt-1">Target Roles: {targetRoles || "None"}</p>
                </div>
              </div>
            </div>
          )}

          {/* Navigation Buttons */}
          <div className="mt-8 flex items-center justify-between border-t border-slate-200 pt-5">
            <button
              type="button"
              disabled={step === 0}
              onClick={() => setStep((s) => Math.max(0, s - 1))}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
            >
              <ChevronLeft className="h-4 w-4" /> Back
            </button>

            {step < STEPS.length - 1 ? (
              <button
                type="button"
                onClick={() => setStep((s) => Math.min(STEPS.length - 1, s + 1))}
                className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-5 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
              >
                Next <ChevronRight className="h-4 w-4" />
              </button>
            ) : (
              <button
                type="button"
                disabled={saving}
                onClick={handleCompleteOnboarding}
                className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-6 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
              >
                {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Check className="h-4 w-4" />}
                Save & Complete Onboarding
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
