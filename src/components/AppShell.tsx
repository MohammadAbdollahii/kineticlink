"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import Image from "next/image";
import {
  Dumbbell,
  MessageSquare,
  Users,
  Library,
  User as UserIcon,
  ClipboardList,
  LogOut,
  Trophy,
} from "lucide-react";
import { Onboarding } from "./Onboarding";
import { ChatWorkspace } from "./ChatWorkspace";
import { RosterPanel } from "./RosterPanel";
import { ProgramLibrary } from "./ProgramLibrary";
import { AthleteProgram } from "./AthleteProgram";
import { CoachesPanel } from "./CoachesPanel";
import {
  Avatar,
  Button,
  Field,
  Panel,
  Pill,
  SectionHeader,
  inputClass,
} from "./ui";
import {
  api,
  type Assignment,
  type LibraryExercise,
  type Message,
  type NewLibraryExercise,
  type ProgramTemplate,
  type ProgramTemplateDraft,
  type Role,
  type User,
  type WorkspaceData,
} from "@/lib/types";

const STORAGE_KEY = "kineticlink-user-id";

type CoachTab = "chat" | "roster" | "library" | "profile";
type AthleteTab = "program" | "chat" | "coaches" | "profile";

export function AppShell() {
  const [data, setData] = useState<WorkspaceData | null>(null);
  const [currentUserId, setCurrentUserId] = useState<number | null>(() => {
    if (typeof window === "undefined") return null;
    const stored = window.localStorage.getItem(STORAGE_KEY);
    const id = Number(stored);
    return stored && Number.isSafeInteger(id) && id > 0 ? id : null;
  });
  const [coachTab, setCoachTab] = useState<CoachTab>("chat");
  const [athleteTab, setAthleteTab] = useState<AthleteTab>("program");
  const [toast, setToast] = useState<string>("");

  const refresh = useCallback(async () => {
    const res = await api<WorkspaceData>("/api/bootstrap", "GET");
    setData(res);
    return res;
  }, []);

  useEffect(() => {
    let cancelled = false;

    const loadInitialWorkspace = async () => {
      try {
        const initialData = await api<WorkspaceData>("/api/bootstrap", "GET");
        if (!cancelled) setData(initialData);
      } catch (error) {
        console.error("Failed to load workspace:", error);
      }
    };

    void loadInitialWorkspace();
    return () => {
      cancelled = true;
    };
  }, []);

  const notify = (msg: string) => {
    setToast(msg);
    window.setTimeout(() => setToast(""), 2600);
  };

  const viewer = useMemo(
    () => data?.users.find((u) => u.id === currentUserId) || null,
    [data, currentUserId]
  );

  // ── ورود / ثبت‌نام ──────────────────────────────────────────────────────
  const handleLogin = (user: User, selectedRole: Role): boolean => {
    if (user.role !== selectedRole) return false;

    window.localStorage.setItem(STORAGE_KEY, String(user.id));
    setCurrentUserId(user.id);
    setCoachTab("chat");
    setAthleteTab("program");
    notify(`خوش آمدی ${user.name}`);
    return true;
  };

  const handleAuthenticate = async (payload: {
    handle: string;
    password: string;
    role: Role;
  }) => {
    const result = await api<{ user: User }>("/api/auth/login", "POST", payload);
    if (!handleLogin(result.user, payload.role)) {
      throw new Error("نوع حساب با نقش انتخاب‌شده مطابقت ندارد.");
    }
  };

  const handleLogout = () => {
    window.localStorage.removeItem(STORAGE_KEY);
    setCurrentUserId(null);
  };

  const handleRegister = async (payload: {
    name: string;
    handle: string;
    password: string;
    role: Role;
    phone: string;
    specialty: string;
    gymName: string;
  }) => {
    const res = await api<{ user: User }>("/api/users", "POST", {
      ...payload,
      bio: null,
    });
    await refresh();
    if (!handleLogin(res.user, payload.role)) {
      throw new Error("نوع حساب ایجادشده با نقش انتخاب‌شده مطابقت ندارد.");
    }
  };

  // ── پیام‌ها ─────────────────────────────────────────────────────────────
  const handleSendMessage = async (payload: {
    coachId: number;
    athleteId: number;
    senderRole: Role;
    body: string;
    attachmentType?: string;
    attachmentTitle?: string;
    attachmentId?: number;
    fileId?: number;
    fileName?: string;
    fileSize?: number;
    fileMime?: string;
  }) => {
    await api<Message>("/api/messages", "POST", payload);
    await refresh();
  };

  const handleMarkRead = async (coachId: number, athleteId: number) => {
    if (!viewer) return;
    await api("/api/messages", "PATCH", {
      coachId,
      athleteId,
      viewerRole: viewer.role,
    });
    await refresh();
  };

  // ── ارتباط‌ها ───────────────────────────────────────────────────────────
  const handleAccept = async (connectionId: number) => {
    await api("/api/connections", "PATCH", { id: connectionId, status: "active" });
    await refresh();
    notify("همکاری فعال شد");
  };

  const handleDecline = async (connectionId: number) => {
    await api(`/api/connections?id=${connectionId}`, "DELETE");
    await refresh();
    notify("ارتباط حذف شد");
  };

  const handleRequestFromCoach = async (athleteId: number, note: string) => {
    if (!viewer) return;
    await api("/api/connections", "POST", {
      coachId: viewer.id,
      athleteId,
      requestedBy: "coach",
      note,
    });
    await refresh();
    notify("درخواست همکاری ارسال شد");
  };

  const handleRequestFromAthlete = async (coachId: number, note: string) => {
    if (!viewer) return;
    await api("/api/connections", "POST", {
      coachId,
      athleteId: viewer.id,
      requestedBy: "athlete",
      note,
    });
    await refresh();
    notify("درخواست برای مربی ارسال شد");
  };

  // ── کتابخانه برنامه‌ها ──────────────────────────────────────────────────
  const handleCreateTemplate = async (payload: ProgramTemplateDraft) => {
    if (!viewer) return;
    await api("/api/templates", "POST", { coachId: viewer.id, ...payload });
    await refresh();
    notify("برنامه در پروفایل مربی ذخیره شد");
  };

  const handleUpdateTemplate = async (
    templateId: number,
    payload: ProgramTemplateDraft
  ) => {
    await api("/api/templates", "PATCH", { id: templateId, ...payload });
    await refresh();
    notify("برنامه با همهٔ روزها و حرکات به‌روزرسانی شد");
  };

  const handleCreateExercise = async (
    payload: NewLibraryExercise
  ): Promise<LibraryExercise> => {
    if (!viewer || viewer.role !== "coach") {
      throw new Error("فقط حساب مربی می‌تواند حرکت جدید اضافه کند.");
    }
    const result = await api<{ exercise: LibraryExercise }>(
      "/api/exercises",
      "POST",
      { ...payload, coachId: viewer.id }
    );
    await refresh();
    notify("حرکت به کتابخانهٔ شخصی اضافه شد");
    return result.exercise;
  };

  const handleDuplicate = async (templateId: number) => {
    if (!viewer) return;
    await api("/api/templates", "POST", {
      coachId: viewer.id,
      duplicateFromId: templateId,
    });
    await refresh();
    notify("یک کپی از برنامه ساخته شد");
  };

  const handleDeleteTemplate = async (templateId: number) => {
    await api(`/api/templates?id=${templateId}`, "DELETE");
    await refresh();
    notify("برنامه حذف شد");
  };

  const handleToggleArchive = async (template: ProgramTemplate) => {
    await api("/api/templates", "PATCH", {
      id: template.id,
      isArchived: !template.isArchived,
    });
    await refresh();
  };

  // ── اختصاص برنامه به ورزشکار ───────────────────────────────────────────
  const handleAssign = async (
    athleteId: number,
    templateId: number,
    message?: string
  ) => {
    if (!viewer) return;
    const coachId = viewer.role === "coach" ? viewer.id : undefined;
    if (!coachId) return;
    await api<Assignment>("/api/assignments", "POST", {
      coachId,
      athleteId,
      templateId,
      coachMessage: message || null,
    });
    await refresh();
    notify("برنامه فعال و در چت ارسال شد");
  };

  // ── ثبت تمرین ورزشکار ──────────────────────────────────────────────────
  const handleLog = async (payload: {
    dayNumber: number;
    exerciseName: string;
    setIndex: number;
    weightKg: number;
    reps: number;
    rpe: number;
    done: boolean;
  }) => {
    if (!viewer) return;
    const assignment = data?.assignments.find(
      (a) => a.athleteId === viewer.id && a.status !== "done"
    );
    if (!assignment) return;
    await api("/api/logs", "POST", {
      assignmentId: assignment.id,
      athleteId: viewer.id,
      ...payload,
    });
    await refresh();
  };

  // ── پروفایل ─────────────────────────────────────────────────────────────
  const handleSaveProfile = async (patch: Record<string, unknown>) => {
    if (!viewer) return;
    await api("/api/users", "PATCH", { id: viewer.id, ...patch });
    await refresh();
    notify("پروفایل بروزرسانی شد");
  };

  if (!data) {
    return (
      <div className="min-h-screen bg-[#0B0E14] flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="w-12 h-12 rounded-2xl bg-[#D7FF3E] flex items-center justify-center text-[#0B0E14] animate-pulse">
            <Dumbbell className="w-6 h-6" />
          </div>
          <span className="text-xs font-mono text-[#6B7688]">
            LOADING KINETICLINK...
          </span>
        </div>
      </div>
    );
  }

  if (!viewer) {
    return (
      <Onboarding onLogin={handleAuthenticate} onRegister={handleRegister} />
    );
  }

  const isCoach = viewer.role === "coach";

  const unreadMessages = data.messages.filter(
    (m) => m.senderRole !== viewer.role && !m.isRead
  ).filter((m) =>
    isCoach ? m.coachId === viewer.id : m.athleteId === viewer.id
  ).length;

  const pendingCount = data.connections.filter(
    (c) =>
      c.status === "pending" &&
      (isCoach ? c.coachId === viewer.id : c.athleteId === viewer.id)
  ).length;

  const myAssignment = data.assignments.find(
    (a) => a.athleteId === viewer.id && a.status !== "done"
  );
  const myTemplate = myAssignment
    ? data.templates.find((t) => t.id === myAssignment.templateId) || null
    : null;
  const myCoach = myAssignment
    ? data.users.find((u) => u.id === myAssignment.coachId) || null
    : null;

  const openChatWith = (athleteId: number) => {
    setCoachTab("chat");
    notify("گفتگو باز شد");
    void athleteId;
  };

  const navItems = isCoach
    ? [
        {
          key: "chat" as CoachTab,
          label: "پیام‌ها",
          icon: <MessageSquare className="w-4 h-4" />,
          badge: unreadMessages,
        },
        {
          key: "roster" as CoachTab,
          label: "ورزشکاران من",
          icon: <Users className="w-4 h-4" />,
          badge: pendingCount,
        },
        {
          key: "library" as CoachTab,
          label: "برنامه‌های من",
          icon: <Library className="w-4 h-4" />,
          badge: 0,
        },
        {
          key: "profile" as CoachTab,
          label: "پروفایل",
          icon: <UserIcon className="w-4 h-4" />,
          badge: 0,
        },
      ]
    : [
        {
          key: "program" as AthleteTab,
          label: "برنامه من",
          icon: <ClipboardList className="w-4 h-4" />,
          badge: 0,
        },
        {
          key: "chat" as AthleteTab,
          label: "پیام‌ها",
          icon: <MessageSquare className="w-4 h-4" />,
          badge: unreadMessages,
        },
        {
          key: "coaches" as AthleteTab,
          label: "مربی من",
          icon: <Trophy className="w-4 h-4" />,
          badge: pendingCount,
        },
        {
          key: "profile" as AthleteTab,
          label: "پروفایل",
          icon: <UserIcon className="w-4 h-4" />,
          badge: 0,
        },
      ];

  const activeTab = isCoach ? coachTab : athleteTab;
  const setActiveTab = (key: string) =>
    isCoach ? setCoachTab(key as CoachTab) : setAthleteTab(key as AthleteTab);

  return (
    <div className="min-h-screen bg-[#0B0E14] text-white">
      {/* هدر */}
      <header className="sticky top-0 z-40 bg-[#0B0E14]/90 backdrop-blur-xl border-b border-[#1B2230]">
        <div className="max-w-7xl mx-auto px-4 lg:px-8 h-16 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <Image
              src="/kineticlink-logo.svg"
              alt="لوگوی کینتیک‌لینک"
              width={40}
              height={40}
              priority
              unoptimized
              className="w-10 h-10 shrink-0"
            />
            <div>
              <div className="text-sm font-extrabold tracking-tight">
                کینتیک<span className="text-[#D7FF3E]">لینک</span>
              </div>
              <div className="text-[10px] font-mono text-[#6B7688] tracking-widest hidden sm:block">
                COACH × ATHLETE
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Pill tone={isCoach ? "volt" : "orange"}>
              {isCoach ? "پنل مربی" : "پنل ورزشکار"}
            </Pill>
            <div className="flex items-center gap-2 bg-[#141922] border border-[#212937] rounded-2xl ps-3 pe-1.5 py-1.5">
              <Avatar name={viewer.name} color={viewer.avatarColor} size="sm" />
              <div className="hidden sm:block">
                <div className="text-xs font-extrabold leading-tight">
                  {viewer.name}
                </div>
                <div
                  dir="ltr"
                  className="text-[10px] text-[#6B7688] font-mono text-left"
                >
                  @{viewer.handle}
                </div>
              </div>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              className="w-10 h-10 rounded-2xl bg-[#141922] border border-[#212937] text-[#8C97A8] hover:text-[#FF8A8A] flex items-center justify-center transition"
              title="خروج از حساب"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 lg:px-8 py-6 grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* ناوبری کناری */}
        <aside className="lg:col-span-3 hidden lg:block sticky top-24">
          <Panel className="p-3 flex flex-col gap-1.5">
            {navItems.map((item) => {
              const active = activeTab === item.key;
              return (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => setActiveTab(item.key)}
                  className={`flex items-center gap-3 px-4 py-3 rounded-2xl text-start transition ${
                    active
                      ? "bg-[#D7FF3E] text-[#0B0E14]"
                      : "text-[#A8B2C1] hover:bg-[#1B2230] hover:text-white"
                  }`}
                >
                  {item.icon}
                  <span className="text-xs font-extrabold flex-1">
                    {item.label}
                  </span>
                  {item.badge > 0 && (
                    <span
                      className={`min-w-5 h-5 px-1.5 rounded-full text-[10px] font-extrabold flex items-center justify-center ${
                        active
                          ? "bg-[#0B0E14] text-[#D7FF3E]"
                          : "bg-[#FF7A2F] text-[#0B0E14]"
                      }`}
                    >
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </Panel>

          {/* کارت خلاصه */}
          <Panel className="p-4 mt-4 flex flex-col gap-3">
            <div className="text-[11px] font-bold text-[#8C97A8]">
              {isCoach ? "خلاصه مربی" : "خلاصه من"}
            </div>
            {isCoach ? (
              <>
                <Row
                  label="ورزشکاران فعال"
                  value={
                    data.connections.filter(
                      (c) => c.coachId === viewer.id && c.status === "active"
                    ).length
                  }
                />
                <Row
                  label="برنامه‌های ذخیره‌شده"
                  value={
                    data.templates.filter(
                      (t) => t.coachId === viewer.id && !t.isArchived
                    ).length
                  }
                />
                <Row
                  label="درخواست‌های جدید"
                  value={pendingCount}
                  tone={pendingCount > 0 ? "volt" : undefined}
                />
              </>
            ) : (
              <>
                <Row
                  label="برنامه فعال"
                  value={myAssignment ? myAssignment.title.slice(0, 18) + "…" : "—"}
                />
                <Row
                  label="هفته"
                  value={myAssignment ? `${myAssignment.currentWeek}` : "—"}
                />
                <Row
                  label="پیام خوانده‌نشده"
                  value={unreadMessages}
                  tone={unreadMessages > 0 ? "volt" : undefined}
                />
              </>
            )}
          </Panel>
        </aside>

        {/* محتوای اصلی */}
        <main className="lg:col-span-9 pb-24 lg:pb-6 flex flex-col gap-5">
          {isCoach ? (
            <>
              {coachTab === "chat" && (
                <ChatWorkspace
                  viewer={viewer}
                  users={data.users}
                  connections={data.connections}
                  messages={data.messages}
                  templates={data.templates}
                  assignments={data.assignments}
                  logs={data.logs}
                  onSend={handleSendMessage}
                  onMarkRead={handleMarkRead}
                  onAssignProgram={(athleteId, templateId) =>
                    handleAssign(athleteId, templateId)
                  }
                />
              )}

              {coachTab === "roster" && (
                <RosterPanel
                  viewer={viewer}
                  users={data.users}
                  connections={data.connections}
                  assignments={data.assignments}
                  templates={data.templates}
                  logs={data.logs}
                  onAccept={handleAccept}
                  onDecline={handleDecline}
                  onRequest={handleRequestFromCoach}
                  onAssign={handleAssign}
                  onOpenChat={openChatWith}
                />
              )}

              {coachTab === "library" && (
                <ProgramLibrary
                  viewer={viewer}
                  templates={data.templates}
                  library={data.library}
                  users={data.users}
                  connections={data.connections}
                  assignments={data.assignments}
                  onCreate={handleCreateTemplate}
                  onUpdate={handleUpdateTemplate}
                  onCreateExercise={handleCreateExercise}
                  onDuplicate={handleDuplicate}
                  onDelete={handleDeleteTemplate}
                  onToggleArchive={handleToggleArchive}
                  onAssign={(athleteId, templateId, message) =>
                    handleAssign(athleteId, templateId, message)
                  }
                />
              )}

              {coachTab === "profile" && (
                <ProfilePanel viewer={viewer} onSave={handleSaveProfile} />
              )}
            </>
          ) : (
            <>
              {athleteTab === "program" && (
                <AthleteProgram
                  viewer={viewer}
                  assignment={myAssignment || null}
                  template={myTemplate}
                  library={data.library}
                  coach={myCoach}
                  logs={data.logs}
                  onLog={handleLog}
                  onOpenChat={() => setAthleteTab("chat")}
                />
              )}

              {athleteTab === "chat" && (
                <ChatWorkspace
                  viewer={viewer}
                  users={data.users}
                  connections={data.connections}
                  messages={data.messages}
                  templates={data.templates}
                  assignments={data.assignments}
                  logs={data.logs}
                  onSend={handleSendMessage}
                  onMarkRead={handleMarkRead}
                  onAssignProgram={async () => {}}
                />
              )}

              {athleteTab === "coaches" && (
                <CoachesPanel
                  viewer={viewer}
                  users={data.users}
                  connections={data.connections}
                  assignments={data.assignments}
                  templates={data.templates}
                  onRequest={handleRequestFromAthlete}
                  onAccept={handleAccept}
                  onDecline={handleDecline}
                  onOpenChat={() => setAthleteTab("chat")}
                />
              )}

              {athleteTab === "profile" && (
                <ProfilePanel viewer={viewer} onSave={handleSaveProfile} />
              )}
            </>
          )}
        </main>
      </div>

      {/* ناوبری پایین (موبایل) */}
      <nav className="lg:hidden fixed bottom-0 inset-x-0 z-40 bg-[#10151D]/95 backdrop-blur-xl border-t border-[#1B2230] px-2 py-2">
        <div className="grid grid-cols-4 gap-1">
          {navItems.map((item) => {
            const active = activeTab === item.key;
            return (
              <button
                key={item.key}
                type="button"
                onClick={() => setActiveTab(item.key)}
                className={`relative flex flex-col items-center gap-1 py-2 rounded-xl transition ${
                  active ? "text-[#D7FF3E] bg-[#1B2230]" : "text-[#6B7688]"
                }`}
              >
                {item.icon}
                <span className="text-[10px] font-bold">{item.label}</span>
                {item.badge > 0 && (
                  <span className="absolute top-1 end-3 min-w-4 h-4 px-1 rounded-full bg-[#FF7A2F] text-[#0B0E14] text-[9px] font-extrabold flex items-center justify-center">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </nav>

      {/* اعلان */}
      {toast && (
        <div className="fixed bottom-24 lg:bottom-6 inset-x-4 lg:inset-x-auto lg:start-1/2 lg:-translate-x-1/2 z-50 bg-[#D7FF3E] text-[#0B0E14] text-xs font-extrabold px-5 py-3 rounded-2xl shadow-2xl text-center">
          {toast}
        </div>
      )}
    </div>
  );
}

function Row({
  label,
  value,
  tone,
}: {
  label: string;
  value: string | number;
  tone?: "volt";
}) {
  return (
    <div className="flex items-center justify-between gap-2 text-xs">
      <span className="text-[#8C97A8]">{label}</span>
      <span
        className={`font-extrabold truncate max-w-[55%] ${
          tone === "volt" ? "text-[#D7FF3E]" : "text-white"
        }`}
      >
        {value}
      </span>
    </div>
  );
}

function ProfilePanel({
  viewer,
  onSave,
}: {
  viewer: User;
  onSave: (patch: Record<string, unknown>) => Promise<void>;
}) {
  const [name, setName] = useState(viewer.name);
  const [phone, setPhone] = useState(viewer.phone || "");
  const [gymName, setGymName] = useState(viewer.gymName || "");
  const [specialty, setSpecialty] = useState(viewer.specialty || "");
  const [bio, setBio] = useState(viewer.bio || "");
  const [busy, setBusy] = useState(false);

  const colors = ["#D7FF3E", "#FF7A2F", "#4EA8FF", "#FF5C8A", "#3ED8C0", "#9B8CFF"];

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      await onSave({
        name: name.trim(),
        phone,
        gymName,
        specialty,
        bio,
      });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <SectionHeader
        title="پروفایل"
        subtitle={viewer.role === "coach" ? "کارت مربی" : "کارت ورزشکار"}
        icon={<UserIcon className="w-5 h-5" />}
      />

      <Panel className="p-6 flex flex-col gap-5">
        <div className="flex items-center gap-4">
          <Avatar name={viewer.name} color={viewer.avatarColor} size="lg" />
          <div className="flex flex-col gap-2">
            <div className="text-[11px] font-bold text-[#8C97A8]">
              رنگ پروفایل
            </div>
            <div className="flex items-center gap-2">
              {colors.map((c) => (
                <button
                  key={c}
                  type="button"
                  onClick={() => onSave({ avatarColor: c })}
                  className={`w-7 h-7 rounded-full border-2 transition ${
                    viewer.avatarColor === c
                      ? "border-white scale-110"
                      : "border-transparent"
                  }`}
                  style={{ backgroundColor: c }}
                />
              ))}
            </div>
          </div>
        </div>

        <form onSubmit={submit} className="flex flex-col gap-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Field label="نام و نام خانوادگی">
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                className={inputClass}
              />
            </Field>
            <Field label="نام کاربری">
              <input
                value={viewer.handle}
                disabled
                className={`${inputClass} font-mono opacity-60`}
              />
            </Field>
            <Field label="شماره تماس">
              <input
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className={inputClass}
              />
            </Field>
            {viewer.role === "coach" ? (
              <Field label="نام باشگاه">
                <input
                  value={gymName}
                  onChange={(e) => setGymName(e.target.value)}
                  className={inputClass}
                />
              </Field>
            ) : (
              <Field label="هدف / رشته">
                <input
                  value={specialty}
                  onChange={(e) => setSpecialty(e.target.value)}
                  className={inputClass}
                />
              </Field>
            )}
            <Field
              label={viewer.role === "coach" ? "تخصص" : "درباره من"}
              className="sm:col-span-2"
            >
              {viewer.role === "coach" ? (
                <input
                  value={specialty}
                  onChange={(e) => setSpecialty(e.target.value)}
                  className={inputClass}
                />
              ) : (
                <textarea
                  rows={2}
                  value={bio}
                  onChange={(e) => setBio(e.target.value)}
                  className={inputClass}
                />
              )}
            </Field>
            {viewer.role === "coach" && (
              <Field label="درباره من" className="sm:col-span-2">
                <textarea
                  rows={2}
                  value={bio}
                  onChange={(e) => setBio(e.target.value)}
                  className={inputClass}
                />
              </Field>
            )}
          </div>

          <div className="flex items-center justify-between gap-3 flex-wrap">
            <div className="flex items-center gap-2 flex-wrap">
              <Pill tone="volt">
                {viewer.role === "coach" ? "مربی" : "ورزشکار"}
              </Pill>
              {viewer.gymName && <Pill>{viewer.gymName}</Pill>}
            </div>
            <Button type="submit" disabled={busy}>
              ذخیره تغییرات
            </Button>
          </div>
        </form>
      </Panel>
    </div>
  );
}
