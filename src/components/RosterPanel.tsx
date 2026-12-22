"use client";

import React, { useMemo, useState } from "react";
import {
  Users,
  UserPlus,
  Check,
  X,
  MessageSquare,
  Dumbbell,
  Search,
  CalendarCheck,
  Trash2,
} from "lucide-react";
import {
  Avatar,
  Button,
  EmptyState,
  Field,
  Modal,
  Panel,
  Pill,
  SectionHeader,
  inputClass,
} from "./ui";
import {
  timeAgo,
  type Assignment,
  type Connection,
  type ProgramTemplate,
  type User,
  type WorkoutLog,
} from "@/lib/types";

export function RosterPanel({
  viewer,
  users,
  connections,
  assignments,
  templates,
  logs,
  onAccept,
  onDecline,
  onRequest,
  onAssign,
  onOpenChat,
}: {
  viewer: User;
  users: User[];
  connections: Connection[];
  assignments: Assignment[];
  templates: ProgramTemplate[];
  logs: WorkoutLog[];
  onAccept: (connectionId: number) => Promise<void>;
  onDecline: (connectionId: number) => Promise<void>;
  onRequest: (athleteId: number, note: string) => Promise<void>;
  onAssign: (
    athleteId: number,
    templateId: number,
    message: string
  ) => Promise<void>;
  onOpenChat: (athleteId: number) => void;
}) {
  const [assignTarget, setAssignTarget] = useState<User | null>(null);
  const [selectedTemplate, setSelectedTemplate] = useState<number>(0);
  const [assignMessage, setAssignMessage] = useState("");
  const [discoverOpen, setDiscoverOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [busy, setBusy] = useState(false);

  const userById = useMemo(() => new Map(users.map((u) => [u.id, u])), [users]);
  const myTemplates = templates.filter((t) => t.coachId === viewer.id);

  const myConnections = connections.filter((c) => c.coachId === viewer.id);
  const pending = myConnections.filter((c) => c.status === "pending");
  const incomingRequests = pending.filter((c) => c.requestedBy === "athlete");
  const sentRequests = pending.filter((c) => c.requestedBy === "coach");
  const active = myConnections.filter((c) => c.status === "active");

  const athletes = users.filter(
    (u) => u.role === "athlete" && u.handle !== "demo"
  );

  const connectedIds = new Set(myConnections.map((c) => c.athleteId));
  const discoverResults = athletes
    .filter((a) => !connectedIds.has(a.id))
    .filter(
      (a) =>
        search.trim() === "" ||
        a.name.includes(search.trim()) ||
        a.handle.includes(search.trim().toLowerCase())
    );

  const assignmentFor = (athleteId: number) =>
    assignments.find(
      (a) => a.athleteId === athleteId && a.coachId === viewer.id && a.status !== "done"
    );

  const progressFor = (assignment?: Assignment) => {
    if (!assignment) return { done: 0, total: 0, pct: 0 };
    const tpl = myTemplates.find((t) => t.id === assignment.templateId);
    const total =
      tpl?.days.reduce(
        (sum, d) => sum + d.exercises.reduce((s, e) => s + e.sets, 0),
        0
      ) || 0;
    const done = logs.filter(
      (l) => l.assignmentId === assignment.id && l.done
    ).length;
    return { done, total, pct: total > 0 ? Math.round((done / total) * 100) : 0 };
  };

  const handleAssign = async () => {
    if (!assignTarget || !selectedTemplate) return;
    setBusy(true);
    try {
      await onAssign(assignTarget.id, selectedTemplate, assignMessage.trim());
      setAssignTarget(null);
      setAssignMessage("");
      setSelectedTemplate(0);
    } finally {
      setBusy(false);
    }
  };

  const handleRequest = async (athleteId: number) => {
    setBusy(true);
    try {
      await onRequest(
        athleteId,
        "سلام، خوشحال می‌شم با هم همکاری کنیم. برنامه‌ات را می‌فرستم."
      );
      setDiscoverOpen(false);
      setSearch("");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <SectionHeader
        title="ورزشکاران من"
        subtitle={`${active.length} همکاری فعال • ${pending.length} درخواست در انتظار`}
        icon={<Users className="w-5 h-5" />}
        action={
          <Button onClick={() => setDiscoverOpen(true)}>
            <UserPlus className="w-4 h-4" />
            افزودن ورزشکار
          </Button>
        }
      />

      {/* درخواست‌های شاگردان؛ فقط مربی می‌تواند درخواست شاگرد را بپذیرد. */}
      {incomingRequests.length > 0 && (
        <Panel className="p-5 flex flex-col gap-3">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-[#FF7A2F] animate-pulse" />
            <h3 className="text-sm font-extrabold text-white">
              درخواست‌های همکاری دریافتی
            </h3>
          </div>

          <div className="flex flex-col gap-2.5">
            {incomingRequests.map((c) => {
              const athlete = userById.get(c.athleteId);
              if (!athlete) return null;
              return (
                <div
                  key={c.id}
                  className="bg-[#0E131B] border border-[#262F40] rounded-2xl p-4 flex flex-col sm:flex-row sm:items-center gap-3"
                >
                  <Avatar name={athlete.name} color={athlete.avatarColor} />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm font-extrabold text-white">
                        {athlete.name}
                      </span>
                      <span className="text-[11px] text-[#6B7688] font-mono">
                        @{athlete.handle}
                      </span>
                      <span className="text-[11px] text-[#6B7688]">
                        {timeAgo(null)}
                      </span>
                    </div>
                    {c.note && (
                      <p className="text-xs text-[#8C97A8] mt-1 leading-relaxed">
                        «{c.note}»
                      </p>
                    )}
                    {athlete.specialty && (
                      <p className="text-[11px] text-[#6B7688] mt-1">
                        {athlete.specialty}
                      </p>
                    )}
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <Button
                      className="!py-2"
                      onClick={() => onAccept(c.id)}
                    >
                      <Check className="w-4 h-4" />
                      پذیرش
                    </Button>
                    <Button
                      variant="danger"
                      className="!py-2"
                      onClick={() => onDecline(c.id)}
                    >
                      <X className="w-4 h-4" />
                      رد
                    </Button>
                  </div>
                </div>
              );
            })}
          </div>
        </Panel>
      )}

      {sentRequests.length > 0 && (
        <Panel className="p-5 flex flex-col gap-3">
          <h3 className="text-sm font-extrabold text-white">
            درخواست‌های ارسال‌شده — منتظر پاسخ ورزشکار
          </h3>
          <div className="flex flex-col gap-2.5">
            {sentRequests.map((c) => {
              const athlete = userById.get(c.athleteId);
              if (!athlete) return null;
              return (
                <div
                  key={c.id}
                  className="bg-[#0E131B] border border-[#262F40] rounded-2xl p-4 flex flex-col sm:flex-row sm:items-center gap-3"
                >
                  <Avatar name={athlete.name} color={athlete.avatarColor} />
                  <div className="flex-1 min-w-0">
                    <div className="text-sm font-extrabold text-white truncate">
                      {athlete.name}
                    </div>
                    <div className="text-[11px] text-[#8C97A8] truncate mt-0.5">
                      @{athlete.handle}
                    </div>
                    {c.note && (
                      <p className="text-xs text-[#C7D0DE] mt-2 leading-relaxed">
                        «{c.note}»
                      </p>
                    )}
                  </div>
                  <Pill tone="orange">در انتظار پذیرش ورزشکار</Pill>
                </div>
              );
            })}
          </div>
        </Panel>
      )}

      {/* فهرست ورزشکاران فعال */}
      {active.length === 0 ? (
        <Panel>
          <EmptyState
            icon={<Users className="w-6 h-6" />}
            title="هنوز ورزشکار فعالی نداری"
            hint="با «افزودن ورزشکار» یک درخواست همکاری بفرست یا درخواست‌های دریافتی را بپذیر."
          />
        </Panel>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {active.map((c) => {
            const athlete = userById.get(c.athleteId);
            if (!athlete) return null;
            const assignment = assignmentFor(athlete.id);
            const prog = progressFor(assignment);

            return (
              <Panel
                key={c.id}
                className="p-5 flex flex-col gap-4 hover:border-[#2E3A4E] transition"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3 min-w-0">
                    <Avatar
                      name={athlete.name}
                      color={athlete.avatarColor}
                      ring
                    />
                    <div className="min-w-0">
                      <div className="text-sm font-extrabold text-white truncate">
                        {athlete.name}
                      </div>
                      <div className="text-[11px] text-[#8C97A8] truncate">
                        {athlete.specialty || "ورزشکار"}
                      </div>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => onDecline(c.id)}
                    className="text-[#5B6577] hover:text-[#FF8A8A] transition shrink-0"
                    title="پایان همکاری"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>

                {assignment ? (
                  <div className="bg-[#0E131B] border border-[#262F40] rounded-2xl p-3.5 flex flex-col gap-2.5">
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <div className="text-[11px] text-[#8C97A8]">
                          برنامه فعال
                        </div>
                        <div className="text-xs font-extrabold text-white truncate mt-0.5">
                          {assignment.title}
                        </div>
                      </div>
                      <Pill
                        tone={assignment.status === "active" ? "green" : "orange"}
                      >
                        هفته {assignment.currentWeek}
                      </Pill>
                    </div>

                    <div>
                      <div className="flex items-center justify-between text-[11px] text-[#8C97A8] mb-1">
                        <span>پیشرفت جلسه جاری</span>
                        <span className="font-mono text-white">
                          {prog.done} / {prog.total} ست
                        </span>
                      </div>
                      <div className="h-1.5 rounded-full bg-[#1B2230] overflow-hidden">
                        <div
                          className="h-full bg-[#D7FF3E] transition-all duration-500"
                          style={{ width: `${prog.pct}%` }}
                        />
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="bg-[#0E131B] border border-dashed border-[#2B3547] rounded-2xl p-4 text-center">
                    <p className="text-xs text-[#8C97A8]">
                      هنوز برنامه‌ای به این ورزشکار نداده‌ای
                    </p>
                  </div>
                )}

                <div className="flex items-center gap-2">
                  <Button
                    variant="outline"
                    className="flex-1 !py-2"
                    onClick={() => onOpenChat(athlete.id)}
                  >
                    <MessageSquare className="w-3.5 h-3.5" />
                    پیام
                  </Button>
                  <Button
                    className="flex-1 !py-2"
                    onClick={() => {
                      setAssignTarget(athlete);
                      setSelectedTemplate(myTemplates[0]?.id || 0);
                    }}
                  >
                    <Dumbbell className="w-3.5 h-3.5" />
                    {assignment ? "برنامه جدید" : "دادن برنامه"}
                  </Button>
                </div>
              </Panel>
            );
          })}
        </div>
      )}

      {/* مودال اختصاص برنامه */}
      <Modal
        open={!!assignTarget}
        onClose={() => setAssignTarget(null)}
        title={`انتخاب برنامه برای ${assignTarget?.name || ""}`}
        subtitle="از کتابخانه برنامه‌های ذخیره‌شده خودت انتخاب کن — قابل استفاده مجدد برای همه شاگردان"
      >
        <div className="flex flex-col gap-4">
          <div className="flex flex-col gap-2 max-h-[38vh] overflow-y-auto">
            {myTemplates.length === 0 && (
              <p className="text-xs text-[#8C97A8] py-4 text-center">
                کتابخانه برنامه‌ات خالی است. اول از «برنامه‌های من» یک برنامه
                بساز.
              </p>
            )}
            {myTemplates.map((tpl) => (
              <button
                key={tpl.id}
                type="button"
                onClick={() => setSelectedTemplate(tpl.id)}
                className={`text-start p-4 rounded-2xl border transition ${
                  selectedTemplate === tpl.id
                    ? "bg-[#1B2230] border-[#D7FF3E]"
                    : "bg-[#0E131B] border-[#262F40] hover:border-[#3A4759]"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="text-sm font-extrabold text-white truncate">
                      {tpl.title}
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5 mt-2">
                      <Pill tone="volt">{tpl.goal}</Pill>
                      <Pill>{tpl.daysPerWeek} روز</Pill>
                      <Pill>{tpl.weeks} هفته</Pill>
                      <Pill tone="blue">{tpl.level}</Pill>
                    </div>
                  </div>
                  <span className="text-[10px] text-[#6B7688] font-mono shrink-0">
                    {tpl.days.length} روز •{" "}
                    {tpl.days.reduce((s, d) => s + d.exercises.length, 0)} حرکت
                  </span>
                </div>
              </button>
            ))}
          </div>

          <Field label="پیام همراه برنامه (در چت ارسال می‌شود)">
            <textarea
              rows={2}
              value={assignMessage}
              onChange={(e) => setAssignMessage(e.target.value)}
              placeholder="مثلاً: این هفته وزنه‌ها را ۲.۵ کیلوگرم بیشتر کن و استراحت بین ست‌ها را جدی بگیر."
              className={inputClass}
            />
          </Field>

          <Button onClick={handleAssign} disabled={busy || !selectedTemplate}>
            <CalendarCheck className="w-4 h-4" />
            فعال‌سازی و ارسال برنامه
          </Button>
        </div>
      </Modal>

      {/* مودال یافتن ورزشکار */}
      <Modal
        open={discoverOpen}
        onClose={() => setDiscoverOpen(false)}
        title="افزودن ورزشکار جدید"
        subtitle="با نام یا نام کاربری جستجو و درخواست همکاری بفرست"
      >
        <div className="flex flex-col gap-4">
          <div className="relative">
            <Search className="absolute inset-y-0 start-3 my-auto w-4 h-4 text-[#5B6577]" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="جستجوی ورزشکار..."
              className={`${inputClass} ps-9`}
            />
          </div>

          <div className="flex flex-col gap-2 max-h-[42vh] overflow-y-auto">
            {discoverResults.length === 0 && (
              <p className="text-xs text-[#8C97A8] py-6 text-center">
                ورزشکاری پیدا نشد.
              </p>
            )}
            {discoverResults.map((a) => (
              <div
                key={a.id}
                className="bg-[#0E131B] border border-[#262F40] rounded-2xl p-3.5 flex items-center gap-3"
              >
                <Avatar name={a.name} color={a.avatarColor} size="sm" />
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-extrabold text-white truncate">
                    {a.name}
                  </div>
                  <div className="text-[11px] text-[#8C97A8] truncate">
                    {a.specialty || `@${a.handle}`}
                  </div>
                </div>
                <Button
                  variant="outline"
                  className="!py-2 shrink-0"
                  onClick={() => handleRequest(a.id)}
                  disabled={busy}
                >
                  <UserPlus className="w-3.5 h-3.5" />
                  درخواست
                </Button>
              </div>
            ))}
          </div>
        </div>
      </Modal>
    </div>
  );
}
