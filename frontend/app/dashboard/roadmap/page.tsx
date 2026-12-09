"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, getToken } from "@/lib/api";
import {
  ArrowLeft,
  BookOpen,
  Calendar,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Clock,
  Compass,
  ExternalLink,
  History,
  Layers,
  Loader2,
  RefreshCw,
  Settings,
  Sparkles,
  Target,
  X,
} from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts";

interface ResourceItem {
  id: string;
  title: string;
  url: string;
  resource_type: string;
  platform: string;
  cost_category: string;
}

interface TaskItem {
  id: string;
  roadmap_id: string;
  semester_id: string;
  month_id: string;
  week_id: string;
  title: string;
  description: string;
  task_type: string;
  associated_skill: string | null;
  difficulty: string;
  estimated_duration_hours: number;
  learning_objective: string;
  practical_exercise: string;
  expected_deliverable: string;
  completion_criteria: string;
  recommendation_reason: string;
  status: "Not Started" | "In Progress" | "Completed" | "Blocked";
  order_index: number;
  prerequisite_task_ids: string[];
  resources: ResourceItem[];
  progress_notes: string | null;
}

interface WeekItem {
  id: string;
  week_number: number;
  title: string;
  objectives: string;
  milestones: string;
  tasks: TaskItem[];
}

interface MonthItem {
  id: string;
  month_number: number;
  title: string;
  objectives: string;
  completion_criteria: string;
  weeks: WeekItem[];
}

interface SemesterItem {
  id: string;
  semester_number: number;
  title: string;
  objectives: string;
  expected_outcomes: string;
  months: MonthItem[];
}

interface MilestoneItem {
  id: string;
  title: string;
  description: string;
  target_semester: number;
  is_completed: boolean;
}

interface RoadmapData {
  id: string;
  student_id: string;
  career_role_id: string;
  role_title: string;
  current_version: number;
  status: string;
  workload_note: string | null;
  created_at: string;
  updated_at: string;
  progress: {
    total_tasks: number;
    completed_tasks: number;
    in_progress_tasks: number;
    pending_tasks: number;
    percentage: number;
  };
  semesters: SemesterItem[];
  milestones: MilestoneItem[];
}

interface CareerSuggestion {
  role_id: string;
  career_title: string;
  industry?: string;
  description: string;
  existing_skills?: string[];
  skills_to_develop?: string[];
  suitability_reason: string;
  required_competencies?: string[];
}

interface RoadmapPreferences {
  hours_per_week: number;
  preferred_days: string;
  session_duration_minutes: number;
  preferred_format: string;
  learning_pace: "Relaxed" | "Balanced" | "Intensive";
}

interface ChangeHistoryItem {
  id: string;
  previous_version: number;
  new_version: number;
  change_description: string;
  created_at: string;
}

export default function RoadmapPage() {
  const router = useRouter();
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [replanning, setReplanning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const [roadmap, setRoadmap] = useState<RoadmapData | null>(null);
  const [suggestions, setSuggestions] = useState<CareerSuggestion[]>([]);
  const [preferences, setPreferences] = useState<RoadmapPreferences>({
    hours_per_week: 10,
    preferred_days: "Mon,Wed,Fri,Sat",
    session_duration_minutes: 60,
    preferred_format: "Hands-on Projects & Docs",
    learning_pace: "Balanced",
  });
  const [changeHistory, setChangeHistory] = useState<ChangeHistoryItem[]>([]);

  const [viewMode, setViewMode] = useState<"timeline" | "semester" | "weekly">("timeline");
  const [expandedSemesters, setExpandedSemesters] = useState<Record<string, boolean>>({});
  const [expandedMonths, setExpandedMonths] = useState<Record<string, boolean>>({});

  const [selectedTask, setSelectedTask] = useState<TaskItem | null>(null);
  const [taskNotes, setTaskNotes] = useState("");
  const [updatingTask, setUpdatingTask] = useState(false);

  const [showPrefsModal, setShowPrefsModal] = useState(false);
  const [showHistoryModal, setShowHistoryModal] = useState(false);
  const [showRoleModal, setShowRoleModal] = useState(false);

  useEffect(() => {
    if (!getToken()) {
      router.push("/login");
      return;
    }
    loadInitialData();
  }, [router]);

  async function loadInitialData() {
    setLoading(true);
    setError(null);
    try {
      const [sugRes, prefRes] = await Promise.all([
        apiFetch<CareerSuggestion[]>("/roadmap/suggestions"),
        apiFetch<RoadmapPreferences>("/roadmap/preferences").catch(() => null),
      ]);
      setSuggestions(sugRes);
      if (prefRes) setPreferences(prefRes);

      try {
        const rm = await apiFetch<RoadmapData>("/roadmap/current");
        setRoadmap(rm);
        if (rm.semesters.length > 0) {
          setExpandedSemesters({ [rm.semesters[0].id]: true });
          if (rm.semesters[0].months.length > 0) {
            setExpandedMonths({ [rm.semesters[0].months[0].id]: true });
          }
        }
        const hist = await apiFetch<ChangeHistoryItem[]>("/roadmap/change-history").catch(() => []);
        setChangeHistory(hist);
      } catch {
        setRoadmap(null);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load roadmap data");
    } finally {
      setLoading(false);
    }
  }

  async function handleGenerateRoadmap(careerRoleId: string) {
    setGenerating(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const rm = await apiFetch<RoadmapData>("/roadmap/generate", {
        method: "POST",
        body: JSON.stringify({
          career_role_id: careerRoleId,
          reason: "Generated from Career Roadmap Dashboard",
        }),
      });
      setRoadmap(rm);
      setShowRoleModal(false);
      if (rm.semesters.length > 0) {
        setExpandedSemesters({ [rm.semesters[0].id]: true });
        if (rm.semesters[0].months.length > 0) {
          setExpandedMonths({ [rm.semesters[0].months[0].id]: true });
        }
      }
      setSuccessMsg(`Personalized roadmap generated for ${rm.role_title}!`);
    } catch (err: any) {
      setError(err.message || "Failed to generate roadmap");
    } finally {
      setGenerating(false);
    }
  }

  async function handleReplan() {
    setReplanning(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const rm = await apiFetch<RoadmapData>("/roadmap/replan", {
        method: "POST",
        body: JSON.stringify({
          reason: "Adaptive replanning based on latest progress and preferences",
        }),
      });
      setRoadmap(rm);
      const hist = await apiFetch<ChangeHistoryItem[]>("/roadmap/change-history").catch(() => []);
      setChangeHistory(hist);
      setSuccessMsg(`Roadmap adapted to Version ${rm.current_version} (completed tasks preserved).`);
    } catch (err: any) {
      setError(err.message || "Failed to replan roadmap");
    } finally {
      setReplanning(false);
    }
  }

  async function handleUpdateTaskStatus(taskId: string, status: TaskItem["status"]) {
    setUpdatingTask(true);
    setError(null);
    try {
      await apiFetch(`/roadmap/tasks/${taskId}/progress`, {
        method: "PUT",
        body: JSON.stringify({
          status,
          progress_notes: taskNotes || undefined,
        }),
      });
      const rm = await apiFetch<RoadmapData>("/roadmap/current");
      setRoadmap(rm);
      if (selectedTask && selectedTask.id === taskId) {
        setSelectedTask({ ...selectedTask, status, progress_notes: taskNotes });
      }
      setSuccessMsg(`Task marked as ${status}.`);
    } catch (err: any) {
      setError(err.message || "Failed to update task progress");
    } finally {
      setUpdatingTask(false);
    }
  }

  async function handleSavePreferences(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const updated = await apiFetch<RoadmapPreferences>("/roadmap/preferences", {
        method: "PUT",
        body: JSON.stringify(preferences),
      });
      setPreferences(updated);
      setShowPrefsModal(false);
      setSuccessMsg("Learning preferences saved.");
    } catch (err: any) {
      setError(err.message || "Failed to save preferences");
    }
  }

  const allTasks: TaskItem[] = roadmap
    ? (roadmap.semesters ?? []).flatMap((s) =>
        (s.months ?? []).flatMap((m) => (m.weeks ?? []).flatMap((w) => w.tasks ?? []))
      )
    : [];

  const chartData = roadmap
    ? [
        { name: "Completed", count: roadmap.progress.completed_tasks, color: "#10b981" },
        { name: "In Progress", count: roadmap.progress.in_progress_tasks, color: "#6366f1" },
        { name: "Pending", count: roadmap.progress.pending_tasks, color: "#94a3b8" },
      ]
    : [];

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <div className="flex items-center gap-3 text-slate-600">
          <Loader2 className="h-6 w-6 animate-spin text-indigo-600" />
          <span className="font-medium">Loading Career Roadmap...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Top Header */}
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-4">
          <div className="flex items-center gap-4">
            <button
              onClick={() => router.push("/dashboard")}
              className="flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-600 hover:bg-slate-100"
            >
              <ArrowLeft className="h-4 w-4" />
              Dashboard
            </button>
            <div>
              <h1 className="flex items-center gap-2 text-xl font-bold text-slate-900">
                <Compass className="h-5 w-5 text-emerald-600" />
                AI Career Roadmap Generator
              </h1>
              <p className="text-xs text-slate-500">
                Phase 3 (M2) • Personalized, prerequisite-aware learning journey
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              onClick={() => setShowPrefsModal(true)}
              className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              <Settings className="h-4 w-4" />
              Preferences
            </button>
            {roadmap && (
              <>
                <button
                  onClick={() => setShowHistoryModal(true)}
                  className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
                >
                  <History className="h-4 w-4" />
                  Versions (v{roadmap.current_version})
                </button>
                <button
                  onClick={handleReplan}
                  disabled={replanning}
                  className="flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-2 text-sm font-medium text-indigo-700 hover:bg-indigo-100 disabled:opacity-50"
                >
                  <RefreshCw className={`h-4 w-4 ${replanning ? "animate-spin" : ""}`} />
                  {replanning ? "Adapting..." : "Adaptive Replan"}
                </button>
                <button
                  onClick={() => setShowRoleModal(true)}
                  className="flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-2 text-sm font-medium text-white hover:bg-emerald-700"
                >
                  <Sparkles className="h-4 w-4" />
                  Change Career
                </button>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-6 py-8">
        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}
        {successMsg && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
            {successMsg}
          </div>
        )}

        {/* Empty State / Career Path Suggestions */}
        {!roadmap ? (
          <section className="space-y-6">
            <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
              <h2 className="text-lg font-bold text-slate-900">
                Recommended Career Paths Based on Your Profile
              </h2>
              <p className="mt-1 text-sm text-slate-600">
                Select a target career to generate a personalized semester, monthly, and weekly learning roadmap.
              </p>

              <div className="mt-6 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
                {(suggestions ?? []).length === 0 ? (
                  <p className="col-span-full text-sm text-slate-500">
                    No career path suggestions available yet. Complete your Phase 1 profile and skills to get personalized recommendations.
                  </p>
                ) : (
                  (suggestions ?? []).map((sug) => {
                    const existingSkills = sug.existing_skills ?? [];
                    const skillsToDevelop = sug.skills_to_develop ?? [];
                    return (
                      <div
                        key={sug.role_id}
                        className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50/50 p-5 transition hover:border-emerald-300 hover:bg-white hover:shadow-sm"
                      >
                        <div>
                          <div className="flex items-center gap-2">
                            <Target className="h-5 w-5 text-emerald-600" />
                            <h3 className="font-bold text-slate-900">{sug.career_title}</h3>
                          </div>
                          <p className="mt-2 text-xs text-slate-600">{sug.description}</p>
                          <p className="mt-3 rounded-lg bg-emerald-50 p-2.5 text-xs text-emerald-800">
                            <span className="font-semibold">Why suitable:</span> {sug.suitability_reason}
                          </p>
                          {existingSkills.length > 0 && (
                            <div className="mt-3">
                              <span className="text-xs font-semibold text-slate-500">Existing Skills:</span>
                              <div className="mt-1 flex flex-wrap gap-1">
                                {existingSkills.map((s) => (
                                  <span
                                    key={s}
                                    className="rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-medium text-emerald-800"
                                  >
                                    {s}
                                  </span>
                                ))}
                              </div>
                            </div>
                          )}
                          {skillsToDevelop.length > 0 && (
                            <div className="mt-3">
                              <span className="text-xs font-semibold text-slate-500">Skills to Develop:</span>
                              <div className="mt-1 flex flex-wrap gap-1">
                                {skillsToDevelop.slice(0, 5).map((s) => (
                                  <span
                                    key={s}
                                    className="rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-medium text-amber-800"
                                  >
                                    {s}
                                  </span>
                                ))}
                              </div>
                            </div>
                          )}
                        </div>

                        <button
                          onClick={() => handleGenerateRoadmap(sug.role_id)}
                          disabled={generating}
                          className="mt-5 flex w-full items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
                        >
                          {generating ? (
                            <Loader2 className="h-4 w-4 animate-spin" />
                          ) : (
                            <Sparkles className="h-4 w-4" />
                          )}
                          Generate Roadmap
                        </button>
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          </section>
        ) : (
          <>
            {/* A. Roadmap Overview */}
            <section className="grid gap-6 lg:grid-cols-3">
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800">
                      <Target className="h-3.5 w-3.5" />
                      Target Career
                    </span>
                    <h2 className="mt-2 text-2xl font-bold text-slate-900">{roadmap.role_title}</h2>
                    <p className="mt-1 text-xs text-slate-500">
                      Version {roadmap.current_version} • Generated{" "}
                      {new Date(roadmap.created_at).toLocaleDateString()} • {preferences.hours_per_week} hrs/week (
                      {preferences.learning_pace})
                    </p>
                  </div>
                  <div className="text-right">
                    <div className="text-3xl font-extrabold text-emerald-600">
                      {roadmap.progress.percentage}%
                    </div>
                    <div className="text-xs font-medium text-slate-500">Overall Progress</div>
                  </div>
                </div>

                {/* Progress Bar */}
                <div className="mt-5 h-3 w-full overflow-hidden rounded-full bg-slate-100">
                  <div
                    className="h-full rounded-full bg-emerald-600 transition-all duration-500"
                    style={{ width: `${roadmap.progress.percentage}%` }}
                  />
                </div>

                <div className="mt-5 grid grid-cols-3 gap-4">
                  <div className="rounded-xl bg-emerald-50 p-3.5">
                    <div className="text-xs font-medium text-emerald-700">Completed</div>
                    <div className="mt-1 text-xl font-bold text-emerald-900">
                      {roadmap.progress.completed_tasks}
                    </div>
                  </div>
                  <div className="rounded-xl bg-indigo-50 p-3.5">
                    <div className="text-xs font-medium text-indigo-700">In Progress</div>
                    <div className="mt-1 text-xl font-bold text-indigo-900">
                      {roadmap.progress.in_progress_tasks}
                    </div>
                  </div>
                  <div className="rounded-xl bg-slate-100 p-3.5">
                    <div className="text-xs font-medium text-slate-600">Pending</div>
                    <div className="mt-1 text-xl font-bold text-slate-900">
                      {roadmap.progress.pending_tasks}
                    </div>
                  </div>
                </div>

                {roadmap.workload_note && (
                  <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-800">
                    <span className="font-semibold">Workload Note:</span> {roadmap.workload_note}
                  </div>
                )}
              </div>

              {/* Chart & Milestones */}
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <h3 className="text-sm font-bold text-slate-900">Task Distribution</h3>
                <div className="mt-3 h-40 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData}>
                      <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                        {chartData.map((entry, idx) => (
                          <Cell key={idx} fill={entry.color} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>

                {roadmap.milestones.length > 0 && (
                  <div className="mt-4 border-t border-slate-100 pt-4">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                      Key Milestones
                    </h4>
                    <ul className="mt-2 space-y-2">
                      {roadmap.milestones.slice(0, 3).map((m) => (
                        <li key={m.id} className="flex items-start gap-2 text-xs">
                          <CheckCircle2
                            className={`mt-0.5 h-4 w-4 shrink-0 ${
                              m.is_completed ? "text-emerald-600" : "text-slate-300"
                            }`}
                          />
                          <div>
                            <div className="font-semibold text-slate-800">{m.title}</div>
                            <div className="text-slate-500">Semester {m.target_semester}</div>
                          </div>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </section>

            {/* View Switcher */}
            <div className="flex items-center gap-2 border-b border-slate-200 pb-3">
              <button
                onClick={() => setViewMode("timeline")}
                className={`flex items-center gap-1.5 rounded-lg px-4 py-2 text-sm font-medium ${
                  viewMode === "timeline"
                    ? "bg-slate-900 text-white"
                    : "bg-white text-slate-600 hover:bg-slate-100"
                }`}
              >
                <Layers className="h-4 w-4" />
                Interactive Timeline
              </button>
              <button
                onClick={() => setViewMode("semester")}
                className={`flex items-center gap-1.5 rounded-lg px-4 py-2 text-sm font-medium ${
                  viewMode === "semester"
                    ? "bg-slate-900 text-white"
                    : "bg-white text-slate-600 hover:bg-slate-100"
                }`}
              >
                <Calendar className="h-4 w-4" />
                Semester Overview
              </button>
              <button
                onClick={() => setViewMode("weekly")}
                className={`flex items-center gap-1.5 rounded-lg px-4 py-2 text-sm font-medium ${
                  viewMode === "weekly"
                    ? "bg-slate-900 text-white"
                    : "bg-white text-slate-600 hover:bg-slate-100"
                }`}
              >
                <BookOpen className="h-4 w-4" />
                All Tasks ({allTasks.length})
              </button>
            </div>

            {/* B/C/D/E: Timeline & Semester / Weekly Views */}
            {viewMode === "timeline" && (
              <div className="space-y-4">
                {roadmap.semesters.map((sem) => {
                  const isSemOpen = !!expandedSemesters[sem.id];
                  return (
                    <div
                      key={sem.id}
                      className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm"
                    >
                      <button
                        onClick={() =>
                          setExpandedSemesters((prev) => ({ ...prev, [sem.id]: !isSemOpen }))
                        }
                        className="flex w-full items-center justify-between bg-slate-50/70 px-6 py-4 text-left hover:bg-slate-100/70"
                      >
                        <div>
                          <div className="text-xs font-bold uppercase tracking-wider text-emerald-700">
                            Semester {sem.semester_number}
                          </div>
                          <h3 className="text-lg font-bold text-slate-900">{sem.title}</h3>
                          <p className="mt-0.5 text-xs text-slate-600">{sem.objectives}</p>
                        </div>
                        {isSemOpen ? (
                          <ChevronDown className="h-5 w-5 text-slate-500" />
                        ) : (
                          <ChevronRight className="h-5 w-5 text-slate-500" />
                        )}
                      </button>

                      {isSemOpen && (
                        <div className="divide-y divide-slate-100 p-6 space-y-6">
                          {sem.months.map((month) => {
                            const isMonthOpen = !!expandedMonths[month.id];
                            return (
                              <div key={month.id} className="pt-4 first:pt-0">
                                <button
                                  onClick={() =>
                                    setExpandedMonths((prev) => ({
                                      ...prev,
                                      [month.id]: !isMonthOpen,
                                    }))
                                  }
                                  className="flex w-full items-center justify-between text-left"
                                >
                                  <div>
                                    <span className="text-xs font-semibold text-indigo-600">
                                      Month {month.month_number}
                                    </span>
                                    <h4 className="text-base font-bold text-slate-900">
                                      {month.title}
                                    </h4>
                                    <p className="text-xs text-slate-500">{month.objectives}</p>
                                  </div>
                                  {isMonthOpen ? (
                                    <ChevronDown className="h-4 w-4 text-slate-400" />
                                  ) : (
                                    <ChevronRight className="h-4 w-4 text-slate-400" />
                                  )}
                                </button>

                                {isMonthOpen && (
                                  <div className="mt-4 space-y-4 pl-4 border-l-2 border-indigo-100">
                                    {month.weeks.map((week) => (
                                      <div key={week.id} className="space-y-2.5">
                                        <div className="flex items-center justify-between">
                                          <h5 className="text-sm font-bold text-slate-800">
                                            Week {week.week_number}: {week.title}
                                          </h5>
                                          <span className="text-xs text-slate-500">
                                            {week.tasks.length} tasks
                                          </span>
                                        </div>
                                        <div className="grid gap-3 md:grid-cols-2">
                                          {week.tasks.map((task) => (
                                            <div
                                              key={task.id}
                                              onClick={() => {
                                                setSelectedTask(task);
                                                setTaskNotes(task.progress_notes || "");
                                              }}
                                              className="cursor-pointer rounded-xl border border-slate-200 bg-white p-4 transition hover:border-indigo-300 hover:shadow-sm"
                                            >
                                              <div className="flex items-start justify-between gap-2">
                                                <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                                                  {task.task_type}
                                                </span>
                                                <span
                                                  className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                                                    task.status === "Completed"
                                                      ? "bg-emerald-100 text-emerald-800"
                                                      : task.status === "In Progress"
                                                      ? "bg-indigo-100 text-indigo-800"
                                                      : "bg-slate-100 text-slate-600"
                                                  }`}
                                                >
                                                  {task.status}
                                                </span>
                                              </div>
                                              <h6 className="mt-2 font-bold text-slate-900">
                                                {task.title}
                                              </h6>
                                              <p className="mt-1 line-clamp-2 text-xs text-slate-600">
                                                {task.recommendation_reason}
                                              </p>
                                              <div className="mt-3 flex items-center gap-3 text-[11px] text-slate-500">
                                                <span className="flex items-center gap-1">
                                                  <Clock className="h-3.5 w-3.5" />
                                                  {task.estimated_duration_hours}h
                                                </span>
                                                <span>• {task.difficulty}</span>
                                                {task.associated_skill && (
                                                  <span>• {task.associated_skill}</span>
                                                )}
                                              </div>
                                            </div>
                                          ))}
                                        </div>
                                      </div>
                                    ))}
                                  </div>
                                )}
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}

            {viewMode === "semester" && (
              <div className="grid gap-6 md:grid-cols-2">
                {roadmap.semesters.map((sem) => {
                  const semTasks = sem.months.flatMap((m) => m.weeks.flatMap((w) => w.tasks));
                  const semDone = semTasks.filter((t) => t.status === "Completed").length;
                  const semPct = semTasks.length > 0 ? Math.round((semDone / semTasks.length) * 100) : 0;
                  return (
                    <div
                      key={sem.id}
                      className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-bold uppercase text-emerald-700">
                          Semester {sem.semester_number}
                        </span>
                        <span className="text-sm font-bold text-emerald-600">{semPct}%</span>
                      </div>
                      <h3 className="mt-1 text-lg font-bold text-slate-900">{sem.title}</h3>
                      <p className="mt-2 text-xs text-slate-600">{sem.objectives}</p>
                      <div className="mt-4 rounded-xl bg-slate-50 p-3 text-xs text-slate-700">
                        <span className="font-semibold">Expected Outcomes:</span>{" "}
                        {sem.expected_outcomes}
                      </div>
                      <div className="mt-4 text-xs text-slate-500">
                        {sem.months.length} Months • {semTasks.length} Tasks ({semDone} completed)
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {viewMode === "weekly" && (
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {allTasks.map((task) => (
                  <div
                    key={task.id}
                    onClick={() => {
                      setSelectedTask(task);
                      setTaskNotes(task.progress_notes || "");
                    }}
                    className="cursor-pointer rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition hover:border-indigo-300"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-[11px] font-semibold text-indigo-600">
                        {task.task_type}
                      </span>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                          task.status === "Completed"
                            ? "bg-emerald-100 text-emerald-800"
                            : task.status === "In Progress"
                            ? "bg-indigo-100 text-indigo-800"
                            : "bg-slate-100 text-slate-600"
                        }`}
                      >
                        {task.status}
                      </span>
                    </div>
                    <h4 className="mt-2 font-bold text-slate-900">{task.title}</h4>
                    <p className="mt-1 line-clamp-2 text-xs text-slate-600">{task.description}</p>
                    <div className="mt-3 flex items-center gap-2 text-[11px] text-slate-500">
                      <Clock className="h-3.5 w-3.5" />
                      {task.estimated_duration_hours}h • {task.difficulty}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </main>

      {/* F. Task Details Modal */}
      {selectedTask && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-start justify-between gap-4">
              <div>
                <span className="rounded-md bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700">
                  {selectedTask.task_type} • {selectedTask.difficulty}
                </span>
                <h2 className="mt-2 text-xl font-bold text-slate-900">{selectedTask.title}</h2>
              </div>
              <button
                onClick={() => setSelectedTask(null)}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="mt-4 space-y-4 text-sm">
              <div className="rounded-xl bg-emerald-50 p-3.5 text-emerald-900">
                <div className="text-xs font-bold uppercase tracking-wider text-emerald-700">
                  Why This Task Matters
                </div>
                <p className="mt-1 text-xs">{selectedTask.recommendation_reason}</p>
              </div>

              <div>
                <h4 className="font-semibold text-slate-900">Description</h4>
                <p className="mt-1 text-xs text-slate-600">{selectedTask.description}</p>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="rounded-xl border border-slate-200 p-3">
                  <div className="text-xs font-semibold text-slate-500">Learning Objective</div>
                  <p className="mt-1 text-xs text-slate-800">{selectedTask.learning_objective}</p>
                </div>
                <div className="rounded-xl border border-slate-200 p-3">
                  <div className="text-xs font-semibold text-slate-500">Expected Deliverable</div>
                  <p className="mt-1 text-xs text-slate-800">{selectedTask.expected_deliverable}</p>
                </div>
              </div>

              <div>
                <h4 className="font-semibold text-slate-900">Practical Exercise</h4>
                <p className="mt-1 text-xs text-slate-600">{selectedTask.practical_exercise}</p>
              </div>

              <div>
                <h4 className="font-semibold text-slate-900">Completion Criteria</h4>
                <p className="mt-1 text-xs text-slate-600">{selectedTask.completion_criteria}</p>
              </div>

              {selectedTask.resources.length > 0 && (
                <div>
                  <h4 className="font-semibold text-slate-900">Verified Learning Resources</h4>
                  <ul className="mt-2 space-y-2">
                    {selectedTask.resources.map((res) => (
                      <li
                        key={res.id}
                        className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-xs"
                      >
                        <div>
                          <div className="font-semibold text-slate-800">{res.title}</div>
                          <div className="text-slate-500">
                            {res.platform} • {res.resource_type} • {res.cost_category}
                          </div>
                        </div>
                        <a
                          href={res.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="flex items-center gap-1 font-medium text-indigo-600 hover:underline"
                        >
                          Open <ExternalLink className="h-3.5 w-3.5" />
                        </a>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Progress Update */}
              <div className="border-t border-slate-200 pt-4">
                <label className="block text-xs font-semibold text-slate-700">
                  Personal Notes
                </label>
                <textarea
                  value={taskNotes}
                  onChange={(e) => setTaskNotes(e.target.value)}
                  rows={2}
                  placeholder="Add notes on what you learned or blockers..."
                  className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-indigo-500 focus:outline-none"
                />
                <div className="mt-3 flex flex-wrap gap-2">
                  {(["Not Started", "In Progress", "Completed", "Blocked"] as const).map((st) => (
                    <button
                      key={st}
                      disabled={updatingTask}
                      onClick={() => handleUpdateTaskStatus(selectedTask.id, st)}
                      className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                        selectedTask.status === st
                          ? "bg-slate-900 text-white"
                          : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      Mark {st}
                    </button>
                  ))}
                </div>
                <p className="mt-2 text-[11px] text-slate-500">
                  Note: Completing a learning task records your study progress but does not automatically upgrade verified Phase 2 skill proficiency.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Preferences Modal */}
      {showPrefsModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-slate-900">Learning Preferences</h3>
              <button onClick={() => setShowPrefsModal(false)}>
                <X className="h-5 w-5 text-slate-400" />
              </button>
            </div>
            <form onSubmit={handleSavePreferences} className="mt-4 space-y-4 text-sm">
              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Hours Available Per Week
                </label>
                <input
                  type="number"
                  min={1}
                  max={80}
                  value={preferences.hours_per_week}
                  onChange={(e) =>
                    setPreferences({ ...preferences, hours_per_week: Number(e.target.value) })
                  }
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Preferred Learning Days
                </label>
                <input
                  type="text"
                  value={preferences.preferred_days}
                  onChange={(e) =>
                    setPreferences({ ...preferences, preferred_days: e.target.value })
                  }
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Session Duration (minutes)
                </label>
                <input
                  type="number"
                  min={15}
                  max={240}
                  value={preferences.session_duration_minutes}
                  onChange={(e) =>
                    setPreferences({
                      ...preferences,
                      session_duration_minutes: Number(e.target.value),
                    })
                  }
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700">Learning Pace</label>
                <select
                  value={preferences.learning_pace}
                  onChange={(e) =>
                    setPreferences({
                      ...preferences,
                      learning_pace: e.target.value as RoadmapPreferences["learning_pace"],
                    })
                  }
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="Relaxed">Relaxed</option>
                  <option value="Balanced">Balanced</option>
                  <option value="Intensive">Intensive</option>
                </select>
              </div>
              <button
                type="submit"
                className="w-full rounded-lg bg-emerald-600 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700"
              >
                Save Preferences
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Version History Modal */}
      {showHistoryModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="max-h-[80vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-slate-900">Roadmap Change History</h3>
              <button onClick={() => setShowHistoryModal(false)}>
                <X className="h-5 w-5 text-slate-400" />
              </button>
            </div>
            <div className="mt-4 space-y-3">
              {changeHistory.length === 0 ? (
                <p className="text-sm text-slate-500">No adaptive changes recorded yet.</p>
              ) : (
                changeHistory.map((item) => (
                  <div key={item.id} className="rounded-xl border border-slate-200 p-3.5 text-xs">
                    <div className="font-bold text-slate-800">
                      v{item.previous_version} → v{item.new_version}
                    </div>
                    <p className="mt-1 text-slate-600">{item.change_description}</p>
                    <div className="mt-1 text-[11px] text-slate-400">
                      {new Date(item.created_at).toLocaleString()}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* Change Career Modal */}
      {showRoleModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="max-h-[85vh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-slate-900">Select Target Career</h3>
              <button onClick={() => setShowRoleModal(false)}>
                <X className="h-5 w-5 text-slate-400" />
              </button>
            </div>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              {(suggestions ?? []).map((sug) => (
                <button
                  key={sug.role_id}
                  disabled={generating}
                  onClick={() => handleGenerateRoadmap(sug.role_id)}
                  className="rounded-xl border border-slate-200 p-4 text-left hover:border-emerald-400 hover:bg-emerald-50/40"
                >
                  <div className="font-bold text-slate-900">{sug.career_title}</div>
                  <p className="mt-1 line-clamp-2 text-xs text-slate-600">{sug.suitability_reason}</p>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
