"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Award,
  BookOpen,
  Compass,
  Database,
  ExternalLink,
  FolderGit2,
  LayoutDashboard,
  LogOut,
  Menu,
  Plus,
  Sparkles,
  Trash2,
  User,
  Wrench,
  X,
} from "lucide-react";
import {
  Bar,
  BarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiFetch, clearToken, getToken } from "@/lib/api";
import { CircularProgressRing } from "@/components/CircularProgressRing";
import type {
  AcademicDetail,
  Achievement,
  CareerPreferences,
  Certification,
  EvidenceRecord,
  ProficiencyLevel,
  Project,
  StudentProfile,
  StudentSkill,
} from "@/types";

type Tab =
  | "overview"
  | "profile"
  | "skills"
  | "projects"
  | "credentials"
  | "preferences"
  | "evidence";

export default function DashboardPage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<Tab>("overview");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  // Profile & Academic Edit States
  const [editingProfile, setEditingProfile] = useState(false);
  const [editFullName, setEditFullName] = useState("");
  const [editInstitution, setEditInstitution] = useState("");
  const [editCountry, setEditCountry] = useState("");

  const [editingAcademic, setEditingAcademic] = useState(false);
  const [editDegree, setEditDegree] = useState("");
  const [editBranch, setEditBranch] = useState("");
  const [editYear, setEditYear] = useState(1);
  const [editSemester, setEditSemester] = useState(1);
  const [editGradYear, setEditGradYear] = useState(2027);
  const [editCgpa, setEditCgpa] = useState("");

  // Certification CRUD States
  const [showCertModal, setShowCertModal] = useState(false);
  const [editingCertId, setEditingCertId] = useState<string | null>(null);
  const [certName, setCertName] = useState("");
  const [certIssuer, setCertIssuer] = useState("");
  const [certIssueDate, setCertIssueDate] = useState("");
  const [certExpDate, setCertExpDate] = useState("");
  const [certCredId, setCertCredId] = useState("");
  const [certCredUrl, setCertCredUrl] = useState("");

  // Achievement CRUD States
  const [showAchModal, setShowAchModal] = useState(false);
  const [editingAchId, setEditingAchId] = useState<string | null>(null);
  const [achTitle, setAchTitle] = useState("");
  const [achDesc, setAchDesc] = useState("");
  const [achCategory, setAchCategory] = useState("Academic");
  const [achDate, setAchDate] = useState("");
  const [achUrl, setAchUrl] = useState("");

  const [savingCrud, setSavingCrud] = useState(false);
  const [crudSuccess, setCrudSuccess] = useState<string | null>(null);
  const [roadmapProgress, setRoadmapProgress] = useState<{
    completed_tasks: number;
    total_tasks: number;
    percentage: number;
  }>({ completed_tasks: 0, total_tasks: 0, percentage: 0 });

  // Career Preferences Edit States
  const [editingPreferences, setEditingPreferences] = useState(false);
  const [editTargetRoles, setEditTargetRoles] = useState("");
  const [editDomains, setEditDomains] = useState("");
  const [editIndustries, setEditIndustries] = useState("");
  const [editLearningPrefs, setEditLearningPrefs] = useState("");
  const [editShortGoals, setEditShortGoals] = useState("");
  const [editLongGoals, setEditLongGoals] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [academic, setAcademic] = useState<AcademicDetail | null>(null);
  const [skills, setSkills] = useState<StudentSkill[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [certifications, setCertifications] = useState<Certification[]>([]);
  const [achievements, setAchievements] = useState<Achievement[]>([]);
  const [preferences, setPreferences] = useState<CareerPreferences | null>(null);
  const [evidence, setEvidence] = useState<EvidenceRecord[]>([]);

  // Quick-add states
  const [newSkillName, setNewSkillName] = useState("");
  const [newSkillCat, setNewSkillCat] = useState("Programming");
  const [newSkillProf, setNewSkillProf] = useState<ProficiencyLevel>("Intermediate");

  const [newProjTitle, setNewProjTitle] = useState("");
  const [newProjDesc, setNewProjDesc] = useState("");
  const [newProjTech, setNewProjTech] = useState("");

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const prof = await apiFetch<StudentProfile>("/profile");
      setProfile(prof);
      const [acad, sk, pr, ce, ac, pref, ev, rmProg] = await Promise.all([
        apiFetch<AcademicDetail>("/profile/academic").catch(() => null),
        apiFetch<StudentSkill[]>("/skills"),
        apiFetch<Project[]>("/projects"),
        apiFetch<Certification[]>("/certifications"),
        apiFetch<Achievement[]>("/achievements"),
        apiFetch<CareerPreferences>("/career-preferences"),
        apiFetch<EvidenceRecord[]>("/evidence"),
        apiFetch<{ completed_tasks: number; total_tasks: number; percentage: number }>(
          "/roadmap/progress"
        ).catch(() => null),
      ]);
      setAcademic(acad);
      setSkills(sk);
      setProjects(pr);
      setCertifications(ce);
      setAchievements(ac);
      setPreferences(pref);
      setEvidence(ev);
      if (rmProg) {
        setRoadmapProgress({
          completed_tasks: rmProg.completed_tasks ?? 0,
          total_tasks: rmProg.total_tasks ?? 0,
          percentage: rmProg.percentage ?? 0,
        });
      }
    } catch (err) {
      if (err instanceof Error && err.message.includes("not found")) {
        router.push("/onboarding");
        return;
      }
      setError(err instanceof Error ? err.message : "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  }, [router]);

  useEffect(() => {
    if (!getToken()) {
      router.push("/login");
      return;
    }
    loadDashboard();
  }, [loadDashboard, router]);

  function handleLogout() {
    clearToken();
    router.push("/login");
  }

  async function handleAddSkill(e: React.FormEvent) {
    e.preventDefault();
    if (!newSkillName.trim()) return;
    await apiFetch("/skills", {
      method: "POST",
      body: JSON.stringify({
        name: newSkillName.trim(),
        category: newSkillCat.trim(),
        proficiency: newSkillProf,
      }),
    });
    setNewSkillName("");
    loadDashboard();
  }

  async function handleDeleteSkill(id: string) {
    await apiFetch(`/skills/${id}`, { method: "DELETE" });
    loadDashboard();
  }

  async function handleAddProject(e: React.FormEvent) {
    e.preventDefault();
    if (!newProjTitle.trim() || !newProjDesc.trim()) return;
    await apiFetch("/projects", {
      method: "POST",
      body: JSON.stringify({
        title: newProjTitle.trim(),
        description: newProjDesc.trim(),
        technologies: newProjTech.split(",").map((t) => t.trim()).filter(Boolean),
        completion_status: "In Progress",
      }),
    });
    setNewProjTitle("");
    setNewProjDesc("");
    setNewProjTech("");
    loadDashboard();
  }

  async function handleDeleteProject(id: string) {
    await apiFetch(`/projects/${id}`, { method: "DELETE" });
    loadDashboard();
  }

  async function handleSaveProfile(e: React.FormEvent) {
    e.preventDefault();
    setSavingCrud(true);
    setError("");
    setCrudSuccess(null);
    try {
      await apiFetch("/profile", {
        method: "PUT",
        body: JSON.stringify({
          full_name: editFullName,
          institution: editInstitution,
          country: editCountry,
        }),
      });
      setEditingProfile(false);
      setCrudSuccess("Personal information updated.");
      await loadDashboard();
    } catch (err: any) {
      setError(err?.message || "Failed to update profile");
    } finally {
      setSavingCrud(false);
    }
  }

  async function handleSaveAcademic(e: React.FormEvent) {
    e.preventDefault();
    setSavingCrud(true);
    setError("");
    setCrudSuccess(null);
    try {
      await apiFetch("/profile/academic", {
        method: "PUT",
        body: JSON.stringify({
          institution: academic?.institution || profile?.institution || "",
          degree: editDegree.trim(),
          branch: editBranch.trim(),
          current_year: Number(editYear),
          current_semester: Number(editSemester),
          expected_graduation_year: Number(editGradYear),
        }),
      });
      setEditingAcademic(false);
      setCrudSuccess("Academic details updated.");
      await loadDashboard();
    } catch (err: any) {
      setError(err?.message || "Failed to update academic details");
    } finally {
      setSavingCrud(false);
    }
  }

  async function handleSaveCertification(e: React.FormEvent) {
    e.preventDefault();
    setSavingCrud(true);
    setError("");
    setCrudSuccess(null);
    try {
      const payload = {
        name: certName,
        issuing_organization: certIssuer,
        issue_date: certIssueDate,
        expiration_date: certExpDate || null,
        credential_id: certCredId || null,
        credential_url: certCredUrl || null,
      };
      if (editingCertId) {
        await apiFetch(`/certifications/${editingCertId}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        setCrudSuccess("Certification updated.");
      } else {
        await apiFetch("/certifications", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        setCrudSuccess("Certification added.");
      }
      setShowCertModal(false);
      setEditingCertId(null);
      await loadDashboard();
    } catch (err: any) {
      setError(err?.message || "Failed to save certification");
    } finally {
      setSavingCrud(false);
    }
  }

  async function handleDeleteCertification(id: string) {
    if (!window.confirm("Delete this certification?")) return;
    await apiFetch(`/certifications/${id}`, { method: "DELETE" });
    setCrudSuccess("Certification deleted.");
    await loadDashboard();
  }

  async function handleSaveAchievement(e: React.FormEvent) {
    e.preventDefault();
    setSavingCrud(true);
    setError("");
    setCrudSuccess(null);
    try {
      const payload = {
        title: achTitle,
        description: achDesc,
        category: achCategory,
        achieved_date: achDate || null,
        evidence_url: achUrl || null,
      };
      if (editingAchId) {
        await apiFetch(`/achievements/${editingAchId}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        setCrudSuccess("Achievement updated.");
      } else {
        await apiFetch("/achievements", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        setCrudSuccess("Achievement added.");
      }
      setShowAchModal(false);
      setEditingAchId(null);
      await loadDashboard();
    } catch (err: any) {
      setError(err?.message || "Failed to save achievement");
    } finally {
      setSavingCrud(false);
    }
  }

  async function handleDeleteAchievement(id: string) {
    if (!window.confirm("Delete this achievement?")) return;
    await apiFetch(`/achievements/${id}`, { method: "DELETE" });
    setCrudSuccess("Achievement deleted.");
    await loadDashboard();
  }

  async function handleSaveCareerPreferences(e: React.FormEvent) {
    e.preventDefault();
    setSavingCrud(true);
    setError("");
    setCrudSuccess(null);
    try {
      await apiFetch("/career-preferences", {
        method: "PUT",
        body: JSON.stringify({
          target_roles: editTargetRoles.split(",").map((s) => s.trim()).filter(Boolean),
          preferred_domains: editDomains.split(",").map((s) => s.trim()).filter(Boolean),
          preferred_industries: editIndustries.split(",").map((s) => s.trim()).filter(Boolean),
          learning_preferences: editLearningPrefs.split(",").map((s) => s.trim()).filter(Boolean),
          short_term_goals: editShortGoals.split("\n").map((s) => s.trim()).filter(Boolean),
          long_term_goals: editLongGoals.split("\n").map((s) => s.trim()).filter(Boolean),
        }),
      });
      setEditingPreferences(false);
      setCrudSuccess("Career preferences updated.");
      await loadDashboard();
    } catch (err: any) {
      setError(err?.message || "Failed to update career preferences");
    } finally {
      setSavingCrud(false);
    }
  }

  async function handleDeleteProfile() {
    if (!confirm("Are you sure you want to permanently delete your profile?")) return;
    await apiFetch("/profile", { method: "DELETE" });
    clearToken();
    router.push("/");
  }

  const navItems: { id: Tab; label: string; icon: React.ReactNode }[] = [
    { id: "overview", label: "Overview", icon: <LayoutDashboard className="h-4 w-4" /> },
    { id: "profile", label: "My Profile", icon: <User className="h-4 w-4" /> },
    { id: "skills", label: "My Skills", icon: <Wrench className="h-4 w-4" /> },
    { id: "projects", label: "My Projects", icon: <FolderGit2 className="h-4 w-4" /> },
    { id: "credentials", label: "Certifications", icon: <Award className="h-4 w-4" /> },
    { id: "preferences", label: "Career Preferences", icon: <Compass className="h-4 w-4" /> },
    { id: "evidence", label: "Evidence Store", icon: <Database className="h-4 w-4" /> },
  ];

  const proficiencyChartData = [
    "Beginner",
    "Elementary",
    "Intermediate",
    "Advanced",
    "Expert",
  ].map((lvl) => ({
    level: lvl,
    count: skills.filter((s) => s.proficiency === lvl).length,
  }));

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-500">
        Loading your Student Intelligence Profile...
      </div>
    );
  }

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-slate-200 bg-white lg:flex">
        <div className="flex items-center gap-2.5 border-b border-slate-200 px-6 py-4">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-white">
            <Sparkles className="h-4 w-4" />
          </div>
          <span className="font-bold text-slate-900">AetherCareer</span>
        </div>
        <nav className="flex-1 space-y-1 p-4">
          {navItems.map((item) => (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`flex w-full items-center gap-3 rounded-lg px-3.5 py-2.5 text-sm font-medium transition ${
                activeTab === item.id
                  ? "bg-indigo-50 text-indigo-700"
                  : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              {item.icon}
              {item.label}
            </button>
          ))}
          <a
            href="/dashboard/skill-gap-analysis"
            className="flex w-full items-center gap-3 rounded-lg px-3.5 py-2.5 text-sm font-medium text-indigo-600 hover:bg-indigo-50"
          >
            <Sparkles className="h-4 w-4" />
            Skill Gap Analyzer
          </a>
          <a
            href="/dashboard/roadmap"
            className="flex w-full items-center gap-3 rounded-lg px-3.5 py-2.5 text-sm font-medium text-emerald-600 hover:bg-emerald-50"
          >
            <Sparkles className="h-4 w-4" />
            Career Roadmap
          </a>
          <a
            href="/dashboard/projects"
            className="flex w-full items-center gap-3 rounded-lg px-3.5 py-2.5 text-sm font-medium text-blue-600 hover:bg-blue-50"
          >
            <Sparkles className="h-4 w-4" />
            Project Intelligence
          </a>
        </nav>
        <div className="border-t border-slate-200 p-4">
          <button
            onClick={handleLogout}
            className="flex w-full items-center gap-3 rounded-lg px-3.5 py-2.5 text-sm font-medium text-slate-600 hover:bg-red-50 hover:text-red-600"
          >
            <LogOut className="h-4 w-4" />
            Log out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex flex-1 flex-col">
        {/* Top Bar */}
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
            >
              {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <h1 className="text-lg font-semibold text-slate-900">
              {navItems.find((n) => n.id === activeTab)?.label}
            </h1>
          </div>
          <div className="flex items-center gap-3 text-sm text-slate-600">
            <span className="hidden sm:inline">{profile?.full_name}</span>
            <span className="rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700">
              {profile?.completion?.percentage ?? 0}% Complete
            </span>
          </div>
        </header>

        {/* Mobile Drawer */}
        {mobileMenuOpen && (
          <div className="border-b border-slate-200 bg-white p-4 lg:hidden">
            <nav className="space-y-1">
              {navItems.map((item) => (
                <button
                  key={item.id}
                  onClick={() => {
                    setActiveTab(item.id);
                    setMobileMenuOpen(false);
                  }}
                  className={`flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium ${
                    activeTab === item.id ? "bg-indigo-50 text-indigo-700" : "text-slate-600"
                  }`}
                >
                  {item.icon}
                  {item.label}
                </button>
              ))}
              <button
                onClick={handleLogout}
                className="flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-red-600"
              >
                <LogOut className="h-4 w-4" /> Log out
              </button>
            </nav>
          </div>
        )}

        <main className="flex-1 p-4 sm:p-6 lg:p-8">
          {error && (
            <div className="mb-6 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </div>
          )}

          {/* OVERVIEW TAB */}
          {activeTab === "overview" && profile && (
            <div className="space-y-6">
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <h2 className="text-xl font-bold text-slate-900">
                  Welcome back, {profile.full_name}
                </h2>
                <p className="mt-1 text-sm text-slate-600">
                  {academic
                    ? `${academic.degree} in ${academic.branch} · ${academic.institution}`
                    : profile.institution}{" "}
                  · Target Role:{" "}
                  <strong className="text-indigo-600">
                    {preferences?.target_roles[0] || "Not set"}
                  </strong>
                </p>
                <div className="mt-4">
                  <div className="flex justify-between text-xs font-medium text-slate-600">
                    <span>Profile Completion</span>
                    <span>{profile.completion?.percentage ?? 0}%</span>
                  </div>
                  <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-slate-200">
                    <div
                      className="h-full rounded-full bg-indigo-600"
                      style={{ width: `${profile.completion?.percentage ?? 0}%` }}
                    />
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <CircularProgressRing
                  label="Profile Completion"
                  subtitle="Phase 1 Student Profile"
                  numerator={profile.completion?.percentage ?? 0}
                  denominator={100}
                  percentage={profile.completion?.percentage ?? 0}
                />
                <CircularProgressRing
                  label="Skill Readiness"
                  subtitle="Verified & Demonstrated Skills"
                  numerator={skills.length}
                  denominator={Math.max(skills.length, 8)}
                />
                <CircularProgressRing
                  label="Career Roadmap Progress"
                  subtitle="Phase 3 Learning Tasks"
                  numerator={roadmapProgress.completed_tasks}
                  denominator={roadmapProgress.total_tasks}
                  percentage={roadmapProgress.percentage}
                />
                <CircularProgressRing
                  label="Project Portfolio Progress"
                  subtitle="Completed Career Projects"
                  numerator={projects.filter((p) => p.completion_status === "Completed").length}
                  denominator={projects.length}
                />
              </div>

              <div className="grid gap-4 sm:grid-cols-3">
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <p className="text-xs font-medium uppercase text-slate-500">Skills</p>
                  <p className="mt-2 text-3xl font-bold text-slate-900">{skills.length}</p>
                </div>
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <p className="text-xs font-medium uppercase text-slate-500">Projects</p>
                  <p className="mt-2 text-3xl font-bold text-slate-900">{projects.length}</p>
                </div>
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <p className="text-xs font-medium uppercase text-slate-500">Certifications</p>
                  <p className="mt-2 text-3xl font-bold text-slate-900">{certifications.length}</p>
                </div>
              </div>

              <div className="grid gap-6 lg:grid-cols-2">
                <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                  <h3 className="text-base font-semibold text-slate-900">
                    Skill Proficiency Distribution
                  </h3>
                  <div className="mt-4 h-56 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={proficiencyChartData} barCategoryGap="20%">
                        <XAxis
                          dataKey="level"
                          interval={0}
                          tick={{ fontSize: 11, fill: "#A1AEC8" }}
                          axisLine={{ stroke: "#29334B" }}
                          tickLine={false}
                        />
                        <YAxis
                          allowDecimals={false}
                          tick={{ fontSize: 11, fill: "#A1AEC8" }}
                          axisLine={false}
                          tickLine={false}
                        />
                        <Tooltip
                          cursor={{ fill: "rgba(118, 87, 246, 0.1)" }}
                          contentStyle={{
                            backgroundColor: "#18223A",
                            borderColor: "#29334B",
                            color: "#F5F7FC",
                            borderRadius: "0.75rem",
                            fontSize: "12px",
                          }}
                        />
                        <Bar dataKey="count" fill="#7657F6" radius={[6, 6, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                  <h3 className="text-base font-semibold text-slate-900">
                    Actionable Suggestions
                  </h3>
                  <ul className="mt-4 space-y-2.5 text-sm text-slate-600">
                    {profile.completion?.suggestions.length ? (
                      profile.completion.suggestions.map((s, i) => (
                        <li key={i} className="rounded-lg bg-slate-50 px-3.5 py-2.5">
                          {s}
                        </li>
                      ))
                    ) : (
                      <li className="rounded-lg bg-emerald-50 px-3.5 py-2.5 text-emerald-700">
                        All profile sections are complete!
                      </li>
                    )}
                  </ul>
                </div>
              </div>
            </div>
          )}

          {/* PROFILE TAB */}
          {activeTab === "profile" && profile && (
            <div className="space-y-6">
              {crudSuccess && (
                <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
                  {crudSuccess}
                </div>
              )}
              <div className="rounded-2xl border border-[#29334B] bg-[#18223A] p-6 shadow-sm">
                <div className="flex items-center justify-between">
                  <h2 className="text-lg font-bold text-[#F5F7FC]">Personal Information</h2>
                  {!editingProfile && (
                    <button
                      onClick={() => {
                        setEditFullName(profile.full_name);
                        setEditInstitution(profile.institution);
                        setEditCountry(profile.country);
                        setEditingProfile(true);
                      }}
                      className="rounded-lg bg-[#7657F6] px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-[#6545e5]"
                    >
                      Edit Profile
                    </button>
                  )}
                </div>

                {editingProfile ? (
                  <form onSubmit={handleSaveProfile} className="mt-4 grid gap-4 text-sm sm:grid-cols-2">
                    <div>
                      <label className="block text-xs text-[#A1AEC8]">Full Name *</label>
                      <input
                        required
                        value={editFullName}
                        onChange={(e) => setEditFullName(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-sm text-[#F5F7FC]"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-[#A1AEC8]">Email (read-only)</label>
                      <input
                        disabled
                        value={profile.email}
                        className="mt-1 w-full rounded-lg border border-[#29334B] bg-[#101426] px-3 py-2 text-sm text-[#71809D]"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-[#A1AEC8]">Institution *</label>
                      <input
                        required
                        value={editInstitution}
                        onChange={(e) => setEditInstitution(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-sm text-[#F5F7FC]"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-[#A1AEC8]">Country *</label>
                      <input
                        required
                        value={editCountry}
                        onChange={(e) => setEditCountry(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-sm text-[#F5F7FC]"
                      />
                    </div>
                    <div className="flex gap-2 sm:col-span-2">
                      <button
                        type="submit"
                        disabled={savingCrud}
                        className="rounded-lg bg-[#7657F6] px-4 py-2 text-xs font-semibold text-white hover:bg-[#6545e5]"
                      >
                        {savingCrud ? "Saving..." : "Save Changes"}
                      </button>
                      <button
                        type="button"
                        onClick={() => setEditingProfile(false)}
                        className="rounded-lg border border-[#35415B] px-4 py-2 text-xs font-semibold text-[#A1AEC8]"
                      >
                        Cancel
                      </button>
                    </div>
                  </form>
                ) : (
                  <dl className="mt-4 grid gap-4 text-sm sm:grid-cols-2">
                    <div><dt className="text-[#71809D]">Full Name</dt><dd className="font-medium text-[#F5F7FC]">{profile.full_name}</dd></div>
                    <div><dt className="text-[#71809D]">Email</dt><dd className="font-medium text-[#F5F7FC]">{profile.email}</dd></div>
                    <div><dt className="text-[#71809D]">Institution</dt><dd className="font-medium text-[#F5F7FC]">{profile.institution}</dd></div>
                    <div><dt className="text-[#71809D]">Country</dt><dd className="font-medium text-[#F5F7FC]">{profile.country}</dd></div>
                  </dl>
                )}
              </div>

              {academic && (
                <div className="rounded-2xl border border-[#29334B] bg-[#18223A] p-6 shadow-sm">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <BookOpen className="h-5 w-5 text-[#65D6E8]" />
                      <h2 className="text-lg font-bold text-[#F5F7FC]">Academic Details</h2>
                    </div>
                    {!editingAcademic && (
                      <button
                        onClick={() => {
                          setEditDegree(academic.degree);
                          setEditBranch(academic.branch);
                          setEditYear(academic.current_year || 1);
                          setEditSemester(academic.current_semester || 1);
                          setEditGradYear(academic.expected_graduation_year);
                          setEditCgpa((academic as any).cgpa ? String((academic as any).cgpa) : "");
                          setEditingAcademic(true);
                        }}
                        className="rounded-lg bg-[#7657F6] px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-[#6545e5]"
                      >
                        Edit Academic Details
                      </button>
                    )}
                  </div>

                  {editingAcademic ? (
                    <form onSubmit={handleSaveAcademic} className="mt-4 grid gap-4 text-sm sm:grid-cols-3">
                      <div>
                        <label className="block text-xs text-[#A1AEC8]">Degree *</label>
                        <input
                          required
                          value={editDegree}
                          onChange={(e) => setEditDegree(e.target.value)}
                          className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-sm text-[#F5F7FC]"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-[#A1AEC8]">Branch *</label>
                        <input
                          required
                          value={editBranch}
                          onChange={(e) => setEditBranch(e.target.value)}
                          className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-sm text-[#F5F7FC]"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-[#A1AEC8]">Graduation Year *</label>
                        <input
                          type="number"
                          required
                          value={editGradYear}
                          onChange={(e) => setEditGradYear(Number(e.target.value))}
                          className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-sm text-[#F5F7FC]"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-[#A1AEC8]">Current Year</label>
                        <input
                          type="number"
                          min={1}
                          max={6}
                          value={editYear}
                          onChange={(e) => setEditYear(Number(e.target.value))}
                          className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-sm text-[#F5F7FC]"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-[#A1AEC8]">Current Semester</label>
                        <input
                          type="number"
                          min={1}
                          max={12}
                          value={editSemester}
                          onChange={(e) => setEditSemester(Number(e.target.value))}
                          className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-sm text-[#F5F7FC]"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-[#A1AEC8]">CGPA (optional)</label>
                        <input
                          type="number"
                          step="0.01"
                          value={editCgpa}
                          onChange={(e) => setEditCgpa(e.target.value)}
                          className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-sm text-[#F5F7FC]"
                        />
                      </div>
                      <div className="flex gap-2 sm:col-span-3">
                        <button
                          type="submit"
                          disabled={savingCrud}
                          className="rounded-lg bg-[#7657F6] px-4 py-2 text-xs font-semibold text-white hover:bg-[#6545e5]"
                        >
                          {savingCrud ? "Saving..." : "Save Academic Details"}
                        </button>
                        <button
                          type="button"
                          onClick={() => setEditingAcademic(false)}
                          className="rounded-lg border border-[#35415B] px-4 py-2 text-xs font-semibold text-[#A1AEC8]"
                        >
                          Cancel
                        </button>
                      </div>
                    </form>
                  ) : (
                    <dl className="mt-4 grid gap-4 text-sm sm:grid-cols-3">
                      <div><dt className="text-[#71809D]">Degree</dt><dd className="font-medium text-[#F5F7FC]">{academic.degree}</dd></div>
                      <div><dt className="text-[#71809D]">Branch</dt><dd className="font-medium text-[#F5F7FC]">{academic.branch}</dd></div>
                      <div><dt className="text-[#71809D]">Graduation</dt><dd className="font-medium text-[#F5F7FC]">{academic.expected_graduation_year}</dd></div>
                    </dl>
                  )}
                </div>
              )}
              <div className="rounded-2xl border border-red-200 bg-red-50 p-6">
                <h3 className="text-sm font-bold text-red-800">Danger Zone</h3>
                <p className="mt-1 text-xs text-red-700">
                  Permanently delete your student profile and all associated records.
                </p>
                <button
                  onClick={handleDeleteProfile}
                  className="mt-3 rounded-lg bg-red-600 px-4 py-2 text-xs font-semibold text-white hover:bg-red-700"
                >
                  Delete Profile
                </button>
              </div>
            </div>
          )}

          {/* SKILLS TAB */}
          {activeTab === "skills" && (
            <div className="space-y-6">
              <form onSubmit={handleAddSkill} className="flex flex-wrap gap-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <input
                  value={newSkillName}
                  onChange={(e) => setNewSkillName(e.target.value)}
                  placeholder="Skill name"
                  className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <input
                  value={newSkillCat}
                  onChange={(e) => setNewSkillCat(e.target.value)}
                  placeholder="Category"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <select
                  value={newSkillProf}
                  onChange={(e) => setNewSkillProf(e.target.value as ProficiencyLevel)}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  {(["Beginner", "Elementary", "Intermediate", "Advanced", "Expert"] as ProficiencyLevel[]).map((l) => (
                    <option key={l} value={l}>{l}</option>
                  ))}
                </select>
                <button type="submit" className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white">
                  <Plus className="h-4 w-4" /> Add Skill
                </button>
              </form>

              <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-sm">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="px-4 py-3">Skill</th>
                      <th className="px-4 py-3">Category</th>
                      <th className="px-4 py-3">Proficiency</th>
                      <th className="px-4 py-3">Evidence Source</th>
                      <th className="px-4 py-3">Last Updated</th>
                      <th className="px-4 py-3"></th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {skills.map((s) => (
                      <tr key={s.id}>
                        <td className="px-4 py-3 font-medium text-slate-900">{s.name}</td>
                        <td className="px-4 py-3 text-slate-600">{s.category}</td>
                        <td className="px-4 py-3">{s.proficiency}</td>
                        <td className="px-4 py-3">
                          <span className="rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-700">
                            {s.primary_evidence_source}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-xs text-slate-500">
                          {new Date(s.updated_at).toLocaleDateString()}
                        </td>
                        <td className="px-4 py-3 text-right">
                          <button onClick={() => handleDeleteSkill(s.id)} className="text-slate-400 hover:text-red-600">
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* PROJECTS TAB */}
          {activeTab === "projects" && (
            <div className="space-y-6">
              <form onSubmit={handleAddProject} className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <h3 className="text-sm font-semibold text-slate-900">Add Project</h3>
                <div className="grid gap-3 sm:grid-cols-2">
                  <input value={newProjTitle} onChange={(e) => setNewProjTitle(e.target.value)} placeholder="Project Title" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                  <input value={newProjTech} onChange={(e) => setNewProjTech(e.target.value)} placeholder="Technologies (comma-separated)" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                </div>
                <textarea value={newProjDesc} onChange={(e) => setNewProjDesc(e.target.value)} placeholder="Description" rows={2} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                <button type="submit" className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white">
                  <Plus className="h-4 w-4" /> Save Project
                </button>
              </form>

              <div className="grid gap-4 md:grid-cols-2">
                {projects.map((p) => (
                  <div key={p.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                    <div className="flex items-start justify-between">
                      <h3 className="font-semibold text-slate-900">{p.title}</h3>
                      <button onClick={() => handleDeleteProject(p.id)} className="text-slate-400 hover:text-red-600">
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                    <p className="mt-2 text-sm text-slate-600">{p.description}</p>
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {p.technologies.map((t) => (
                        <span key={t} className="rounded-md bg-slate-100 px-2 py-0.5 text-xs text-slate-700">{t}</span>
                      ))}
                    </div>
                    <div className="mt-4 flex items-center justify-between text-xs text-slate-500">
                      <span>Updated {new Date(p.updated_at).toLocaleDateString()}</span>
                      <div className="flex gap-3">
                        {p.project_url && <a href={p.project_url} target="_blank" className="inline-flex items-center gap-1 text-indigo-600 hover:underline">Live <ExternalLink className="h-3 w-3" /></a>}
                        {p.github_url && <a href={p.github_url} target="_blank" className="inline-flex items-center gap-1 text-indigo-600 hover:underline">GitHub <ExternalLink className="h-3 w-3" /></a>}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* CREDENTIALS TAB */}
          {activeTab === "credentials" && (
            <div className="space-y-6">
              {crudSuccess && (
                <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
                  {crudSuccess}
                </div>
              )}
              <div className="grid gap-6 md:grid-cols-2">
                <div className="rounded-2xl border border-[#29334B] bg-[#18223A] p-6 shadow-sm">
                  <div className="flex items-center justify-between">
                    <h2 className="text-lg font-bold text-[#F5F7FC]">Certifications ({certifications.length})</h2>
                    <button
                      onClick={() => {
                        setEditingCertId(null);
                        setCertName("");
                        setCertIssuer("");
                        setCertIssueDate("");
                        setCertExpDate("");
                        setCertCredId("");
                        setCertCredUrl("");
                        setShowCertModal(true);
                      }}
                      className="flex items-center gap-1 rounded-lg bg-[#7657F6] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#6545e5]"
                    >
                      <Plus className="h-3.5 w-3.5" /> Add Certification
                    </button>
                  </div>
                  <div className="mt-4 space-y-3">
                    {certifications.map((c: any) => (
                      <div key={c.id} className="rounded-xl border border-[#29334B] bg-[#202C46] p-4 text-sm">
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className="font-semibold text-[#F5F7FC]">{c.name}</p>
                            <p className="text-xs text-[#A1AEC8]">{c.issuing_organization} · {c.issue_date}</p>
                            {c.credential_url && (
                              <a
                                href={c.credential_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="mt-1 inline-flex items-center gap-1 text-xs text-[#65D6E8] hover:underline"
                              >
                                Verify Credential <ExternalLink className="h-3 w-3" />
                              </a>
                            )}
                          </div>
                          <div className="flex gap-2">
                            <button
                              onClick={() => {
                                setEditingCertId(c.id);
                                setCertName(c.name);
                                setCertIssuer(c.issuing_organization);
                                setCertIssueDate(c.issue_date);
                                setCertExpDate(c.expiration_date || "");
                                setCertCredId(c.credential_id || "");
                                setCertCredUrl(c.credential_url || "");
                                setShowCertModal(true);
                              }}
                              className="text-xs text-[#A78BFA] hover:underline"
                            >
                              Edit
                            </button>
                            <button
                              onClick={() => handleDeleteCertification(c.id)}
                              className="text-xs text-[#F87171] hover:underline"
                            >
                              Delete
                            </button>
                          </div>
                        </div>
                      </div>
                    ))}
                    {certifications.length === 0 && (
                      <p className="text-sm text-[#71809D]">No certifications added yet.</p>
                    )}
                  </div>
                </div>

                <div className="rounded-2xl border border-[#29334B] bg-[#18223A] p-6 shadow-sm">
                  <div className="flex items-center justify-between">
                    <h2 className="text-lg font-bold text-[#F5F7FC]">Achievements ({achievements.length})</h2>
                    <button
                      onClick={() => {
                        setEditingAchId(null);
                        setAchTitle("");
                        setAchDesc("");
                        setAchCategory("Academic");
                        setAchDate("");
                        setAchUrl("");
                        setShowAchModal(true);
                      }}
                      className="flex items-center gap-1 rounded-lg bg-[#7657F6] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#6545e5]"
                    >
                      <Plus className="h-3.5 w-3.5" /> Add Achievement
                    </button>
                  </div>
                  <div className="mt-4 space-y-3">
                    {achievements.map((a: any) => (
                      <div key={a.id} className="rounded-xl border border-[#29334B] bg-[#202C46] p-4 text-sm">
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className="font-semibold text-[#F5F7FC]">{a.title}</p>
                            <p className="mt-1 text-xs text-[#A1AEC8]">{a.description}</p>
                            {a.category && (
                              <span className="mt-1.5 inline-block rounded-full bg-[#101426] px-2 py-0.5 text-[11px] text-[#65D6E8]">
                                {a.category}
                              </span>
                            )}
                          </div>
                          <div className="flex gap-2">
                            <button
                              onClick={() => {
                                setEditingAchId(a.id);
                                setAchTitle(a.title);
                                setAchDesc(a.description || "");
                                setAchCategory(a.category || "Academic");
                                setAchDate(a.achieved_date || "");
                                setAchUrl(a.evidence_url || "");
                                setShowAchModal(true);
                              }}
                              className="text-xs text-[#A78BFA] hover:underline"
                            >
                              Edit
                            </button>
                            <button
                              onClick={() => handleDeleteAchievement(a.id)}
                              className="text-xs text-[#F87171] hover:underline"
                            >
                              Delete
                            </button>
                          </div>
                        </div>
                      </div>
                    ))}
                    {achievements.length === 0 && (
                      <p className="text-sm text-[#71809D]">No achievements added yet.</p>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* CERTIFICATION MODAL */}
          {showCertModal && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
              <div className="w-full max-w-md rounded-2xl border border-[#29334B] bg-[#18223A] p-6 shadow-xl">
                <div className="flex items-center justify-between">
                  <h3 className="text-lg font-bold text-[#F5F7FC]">
                    {editingCertId ? "Edit Certification" : "Add Certification"}
                  </h3>
                  <button onClick={() => setShowCertModal(false)}>
                    <X className="h-5 w-5 text-[#A1AEC8]" />
                  </button>
                </div>
                <form onSubmit={handleSaveCertification} className="mt-4 space-y-3 text-sm">
                  <input
                    required
                    placeholder="Certification Name *"
                    value={certName}
                    onChange={(e) => setCertName(e.target.value)}
                    className="w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-[#F5F7FC]"
                  />
                  <input
                    required
                    placeholder="Issuing Organization *"
                    value={certIssuer}
                    onChange={(e) => setCertIssuer(e.target.value)}
                    className="w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-[#F5F7FC]"
                  />
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="text-xs text-[#A1AEC8]">Issue Date *</label>
                      <input
                        type="date"
                        required
                        value={certIssueDate}
                        onChange={(e) => setCertIssueDate(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-[#F5F7FC]"
                      />
                    </div>
                    <div>
                      <label className="text-xs text-[#A1AEC8]">Expiration Date</label>
                      <input
                        type="date"
                        value={certExpDate}
                        onChange={(e) => setCertExpDate(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-[#F5F7FC]"
                      />
                    </div>
                  </div>
                  <input
                    placeholder="Credential ID (optional)"
                    value={certCredId}
                    onChange={(e) => setCertCredId(e.target.value)}
                    className="w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-[#F5F7FC]"
                  />
                  <input
                    placeholder="Credential URL (optional)"
                    value={certCredUrl}
                    onChange={(e) => setCertCredUrl(e.target.value)}
                    className="w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-[#F5F7FC]"
                  />
                  <button
                    type="submit"
                    disabled={savingCrud}
                    className="w-full rounded-lg bg-[#7657F6] py-2.5 font-semibold text-white hover:bg-[#6545e5]"
                  >
                    {savingCrud ? "Saving..." : "Save Certification"}
                  </button>
                </form>
              </div>
            </div>
          )}

          {/* ACHIEVEMENT MODAL */}
          {showAchModal && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
              <div className="w-full max-w-md rounded-2xl border border-[#29334B] bg-[#18223A] p-6 shadow-xl">
                <div className="flex items-center justify-between">
                  <h3 className="text-lg font-bold text-[#F5F7FC]">
                    {editingAchId ? "Edit Achievement" : "Add Achievement"}
                  </h3>
                  <button onClick={() => setShowAchModal(false)}>
                    <X className="h-5 w-5 text-[#A1AEC8]" />
                  </button>
                </div>
                <form onSubmit={handleSaveAchievement} className="mt-4 space-y-3 text-sm">
                  <input
                    required
                    placeholder="Achievement Title *"
                    value={achTitle}
                    onChange={(e) => setAchTitle(e.target.value)}
                    className="w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-[#F5F7FC]"
                  />
                  <textarea
                    placeholder="Description"
                    value={achDesc}
                    onChange={(e) => setAchDesc(e.target.value)}
                    rows={3}
                    className="w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-[#F5F7FC]"
                  />
                  <input
                    placeholder="Category (e.g. Hackathon, Academic)"
                    value={achCategory}
                    onChange={(e) => setAchCategory(e.target.value)}
                    className="w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-[#F5F7FC]"
                  />
                  <input
                    type="date"
                    value={achDate}
                    onChange={(e) => setAchDate(e.target.value)}
                    className="w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-[#F5F7FC]"
                  />
                  <input
                    placeholder="Evidence URL (optional)"
                    value={achUrl}
                    onChange={(e) => setAchUrl(e.target.value)}
                    className="w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-[#F5F7FC]"
                  />
                  <button
                    type="submit"
                    disabled={savingCrud}
                    className="w-full rounded-lg bg-[#7657F6] py-2.5 font-semibold text-white hover:bg-[#6545e5]"
                  >
                    {savingCrud ? "Saving..." : "Save Achievement"}
                  </button>
                </form>
              </div>
            </div>
          )}

          {/* CAREER PREFERENCES TAB */}
          {activeTab === "preferences" && preferences && (
            <div className="space-y-4">
              {crudSuccess && (
                <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
                  {crudSuccess}
                </div>
              )}
              <div className="rounded-2xl border border-[#29334B] bg-[#18223A] p-6 shadow-sm space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-lg font-bold text-[#F5F7FC]">Career Preferences</h2>
                  {!editingPreferences && (
                    <button
                      onClick={() => {
                        setEditTargetRoles(preferences.target_roles.join(", "));
                        setEditDomains(preferences.preferred_domains.join(", "));
                        setEditIndustries(preferences.preferred_industries.join(", "));
                        setEditLearningPrefs(preferences.learning_preferences.join(", "));
                        setEditShortGoals(preferences.short_term_goals.join("\n"));
                        setEditLongGoals(preferences.long_term_goals.join("\n"));
                        setEditingPreferences(true);
                      }}
                      className="rounded-lg bg-[#7657F6] px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-[#6545e5]"
                    >
                      Edit Preferences
                    </button>
                  )}
                </div>

                {editingPreferences ? (
                  <form onSubmit={handleSaveCareerPreferences} className="grid gap-4 text-sm sm:grid-cols-2">
                    <div>
                      <label className="block text-xs text-[#A1AEC8]">Target Career Roles (comma-separated)</label>
                      <input
                        value={editTargetRoles}
                        onChange={(e) => setEditTargetRoles(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-sm text-[#F5F7FC]"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-[#A1AEC8]">Preferred Domains (comma-separated)</label>
                      <input
                        value={editDomains}
                        onChange={(e) => setEditDomains(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-sm text-[#F5F7FC]"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-[#A1AEC8]">Preferred Industries (comma-separated)</label>
                      <input
                        value={editIndustries}
                        onChange={(e) => setEditIndustries(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-sm text-[#F5F7FC]"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-[#A1AEC8]">Learning Preferences (comma-separated)</label>
                      <input
                        value={editLearningPrefs}
                        onChange={(e) => setEditLearningPrefs(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-sm text-[#F5F7FC]"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-[#A1AEC8]">Short-Term Goals (one per line)</label>
                      <textarea
                        rows={3}
                        value={editShortGoals}
                        onChange={(e) => setEditShortGoals(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-sm text-[#F5F7FC]"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-[#A1AEC8]">Long-Term Goals (one per line)</label>
                      <textarea
                        rows={3}
                        value={editLongGoals}
                        onChange={(e) => setEditLongGoals(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-[#35415B] bg-[#141E33] px-3 py-2 text-sm text-[#F5F7FC]"
                      />
                    </div>
                    <div className="flex gap-2 sm:col-span-2">
                      <button
                        type="submit"
                        disabled={savingCrud}
                        className="rounded-lg bg-[#7657F6] px-4 py-2 text-xs font-semibold text-white hover:bg-[#6545e5]"
                      >
                        {savingCrud ? "Saving..." : "Save Changes"}
                      </button>
                      <button
                        type="button"
                        onClick={() => setEditingPreferences(false)}
                        className="rounded-lg border border-[#35415B] px-4 py-2 text-xs font-semibold text-[#A1AEC8]"
                      >
                        Cancel
                      </button>
                    </div>
                  </form>
                ) : (
                  <div className="grid gap-4 text-sm sm:grid-cols-2">
                    <div><strong className="text-[#A1AEC8]">Target Roles:</strong> <p className="mt-1 text-[#F5F7FC]">{preferences.target_roles.join(", ") || "None"}</p></div>
                    <div><strong className="text-[#A1AEC8]">Preferred Domains:</strong> <p className="mt-1 text-[#F5F7FC]">{preferences.preferred_domains.join(", ") || "None"}</p></div>
                    <div><strong className="text-[#A1AEC8]">Preferred Industries:</strong> <p className="mt-1 text-[#F5F7FC]">{preferences.preferred_industries.join(", ") || "None"}</p></div>
                    <div><strong className="text-[#A1AEC8]">Learning Preferences:</strong> <p className="mt-1 text-[#F5F7FC]">{preferences.learning_preferences.join(", ") || "None"}</p></div>
                    <div><strong className="text-[#A1AEC8]">Short-Term Goals:</strong> <p className="mt-1 text-[#F5F7FC]">{preferences.short_term_goals.join("; ") || "None"}</p></div>
                    <div><strong className="text-[#A1AEC8]">Long-Term Goals:</strong> <p className="mt-1 text-[#F5F7FC]">{preferences.long_term_goals.join("; ") || "None"}</p></div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* EVIDENCE STORE TAB */}
          {activeTab === "evidence" && (
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-bold text-slate-900">Evidence Store</h2>
              <p className="mt-1 text-xs text-slate-500">
                Immutable evidence records distinguishing self-reported claims from future assessed or project-backed evidence.
              </p>
              <div className="mt-4 space-y-3">
                {evidence.map((ev) => (
                  <div key={ev.id} className="flex items-center justify-between rounded-lg border border-slate-200 p-3.5 text-sm">
                    <div>
                      <p className="font-semibold text-slate-900">{ev.skill_name}</p>
                      <p className="text-xs text-slate-600">{ev.description}</p>
                    </div>
                    <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700">
                      {ev.evidence_source}
                    </span>
                  </div>
                ))}
                {evidence.length === 0 && <p className="text-sm text-slate-500">No evidence records yet.</p>}
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
