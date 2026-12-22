"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  Send,
  Paperclip,
  MessageSquare,
  Dumbbell,
  ClipboardList,
  Check,
  CheckCheck,
  Sparkles,
  Inbox,
  Download,
  Image as ImageIcon,
  Film,
  Music,
  FileText,
  File as FileIcon,
  FolderOpen,
  Loader2,
  X,
} from "lucide-react";
import {
  Avatar,
  Button,
  EmptyState,
  Modal,
  Panel,
  Pill,
  SectionHeader,
} from "./ui";
import {
  clockTime,
  fileKind,
  fileUrl,
  formatFileSize,
  timeAgo,
  type Assignment,
  type Connection,
  type Message,
  type ProgramTemplate,
  type UploadedFile,
  type User,
  type WorkoutLog,
} from "@/lib/types";

const MAX_MB = 8;

interface Thread {
  coachId: number;
  athleteId: number;
  other: User;
  unread: number;
  lastMessage: Message | null;
}

function FileKindIcon({ kind }: { kind: string }) {
  if (kind === "image") return <ImageIcon className="w-4 h-4" />;
  if (kind === "video") return <Film className="w-4 h-4" />;
  if (kind === "audio") return <Music className="w-4 h-4" />;
  if (kind === "pdf" || kind === "doc") return <FileText className="w-4 h-4" />;
  return <FileIcon className="w-4 h-4" />;
}

function FileCard({
  message,
  mine,
}: {
  message: Message;
  mine: boolean;
}) {
  const kind = fileKind(message.fileMime, message.fileName);
  const isImage = kind === "image";
  const url = message.fileId ? fileUrl(message.fileId) : "#";

  return (
    <div className="mb-2">
      {isImage ? (
        <a href={url} target="_blank" rel="noreferrer" className="block">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={url}
            alt={message.fileName || "تصویر پیوست"}
            className="rounded-xl max-h-52 w-auto object-cover border border-black/20"
          />
        </a>
      ) : (
        <div
          className={`flex items-center gap-2.5 rounded-xl px-3 py-2.5 border ${
            mine
              ? "bg-[#0B0E14]/10 border-[#0B0E14]/20"
              : "bg-[#0E131B] border-[#262F40]"
          }`}
        >
          <div
            className={`w-9 h-9 rounded-lg flex items-center justify-center shrink-0 ${
              mine
                ? "bg-[#0B0E14]/15 text-[#0B0E14]"
                : "bg-[#D7FF3E]/15 text-[#D7FF3E]"
            }`}
          >
            <FileKindIcon kind={kind} />
          </div>
          <div className="min-w-0 flex-1">
            <div className="text-xs font-extrabold truncate">
              {message.fileName}
            </div>
            <div
              className={`text-[10px] font-mono mt-0.5 ${
                mine ? "text-[#0B0E14]/60" : "text-[#6B7688]"
              }`}
            >
              {formatFileSize(message.fileSize)}
              {message.fileName?.includes(".")
                ? ` • ${message.fileName.split(".").pop()?.toUpperCase()}`
                : ""}
            </div>
          </div>
        </div>
      )}

      <div className="flex items-center gap-2 mt-1.5">
        <a
          href={url}
          target="_blank"
          rel="noreferrer"
          className={`text-[10px] font-bold flex items-center gap-1 hover:underline ${
            mine ? "text-[#0B0E14]/70" : "text-[#8C97A8]"
          }`}
        >
          <FolderOpen className="w-3 h-3" />
          باز کردن
        </a>
        <a
          href={message.fileId ? fileUrl(message.fileId, true) : "#"}
          className={`text-[10px] font-bold flex items-center gap-1 hover:underline ${
            mine ? "text-[#0B0E14]/70" : "text-[#8C97A8]"
          }`}
        >
          <Download className="w-3 h-3" />
          دانلود
        </a>
      </div>
    </div>
  );
}

export function ChatWorkspace({
  viewer,
  users,
  connections,
  messages,
  templates,
  assignments,
  logs,
  onSend,
  onMarkRead,
  onAssignProgram,
}: {
  viewer: User;
  users: User[];
  connections: Connection[];
  messages: Message[];
  templates: ProgramTemplate[];
  assignments: Assignment[];
  logs: WorkoutLog[];
  onSend: (payload: {
    coachId: number;
    athleteId: number;
    senderRole: "coach" | "athlete";
    body: string;
    attachmentType?: string;
    attachmentTitle?: string;
    attachmentId?: number;
    fileId?: number;
    fileName?: string;
    fileSize?: number;
    fileMime?: string;
  }) => Promise<void>;
  onMarkRead: (coachId: number, athleteId: number) => Promise<void>;
  onAssignProgram: (athleteId: number, templateId: number) => Promise<void>;
}) {
  const [activeKey, setActiveKey] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [attachOpen, setAttachOpen] = useState(false);
  const [reportOpen, setReportOpen] = useState(false);
  const [filesOpen, setFilesOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState("");
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const userById = useMemo(
    () => new Map(users.map((u) => [u.id, u])),
    [users]
  );

  const threads = useMemo<Thread[]>(() => {
    const active = connections.filter((c) => c.status === "active");
    const mine =
      viewer.role === "coach"
        ? active.filter((c) => c.coachId === viewer.id)
        : active.filter((c) => c.athleteId === viewer.id);

    return mine
      .map((c) => {
        const otherId = viewer.role === "coach" ? c.athleteId : c.coachId;
        const other = userById.get(otherId);
        if (!other) return null;

        const threadMsgs = messages
          .filter((m) => m.coachId === c.coachId && m.athleteId === c.athleteId)
          .sort(
            (a, b) =>
              new Date(a.createdAt || 0).getTime() -
              new Date(b.createdAt || 0).getTime()
          );

        const unread = threadMsgs.filter(
          (m) => m.senderRole !== viewer.role && !m.isRead
        ).length;

        return {
          coachId: c.coachId,
          athleteId: c.athleteId,
          other,
          unread,
          lastMessage: threadMsgs[threadMsgs.length - 1] || null,
        } as Thread;
      })
      .filter((t): t is Thread => t !== null)
      .sort((a, b) => {
        if (a.unread !== b.unread) return b.unread - a.unread;
        return (
          new Date(b.lastMessage?.createdAt || 0).getTime() -
          new Date(a.lastMessage?.createdAt || 0).getTime()
        );
      });
  }, [connections, viewer, userById, messages]);

  const activeThread =
    threads.find((t) => `${t.coachId}-${t.athleteId}` === activeKey) ||
    threads[0] ||
    null;

  const threadMessages = useMemo(() => {
    if (!activeThread) return [];
    return messages
      .filter(
        (m) =>
          m.coachId === activeThread.coachId &&
          m.athleteId === activeThread.athleteId
      )
      .sort(
        (a, b) =>
          new Date(a.createdAt || 0).getTime() -
          new Date(b.createdAt || 0).getTime()
      );
  }, [messages, activeThread]);

  const threadFiles = useMemo(
    () => threadMessages.filter((m) => m.fileId).reverse(),
    [threadMessages]
  );

  useEffect(() => {
    if (activeThread && activeThread.unread > 0) {
      onMarkRead(activeThread.coachId, activeThread.athleteId);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeThread?.coachId, activeThread?.athleteId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [threadMessages.length]);

  const myTemplates = templates.filter(
    (t) => t.coachId === viewer.id && !t.isArchived
  );

  const activeAssignment = activeThread
    ? assignments.find(
        (a) =>
          a.athleteId === activeThread.athleteId &&
          (viewer.role === "coach"
            ? a.coachId === viewer.id
            : a.coachId === activeThread.coachId) &&
          (a.status === "active" || a.status === "paused")
      )
    : null;

  const weeklyReport = useMemo(() => {
    if (!activeThread) return null;
    const assignment = assignments.find(
      (a) => a.athleteId === activeThread.athleteId && a.status === "active"
    );
    if (!assignment) return null;
    const athleteLogs = logs.filter(
      (l) => l.assignmentId === assignment.id && l.done
    );
    const totalSets = athleteLogs.length;
    const tonnage = athleteLogs.reduce(
      (sum, l) => sum + Math.round(l.weightKg * l.reps),
      0
    );
    const days = new Set(athleteLogs.map((l) => l.dayNumber)).size;
    const avgRpe =
      totalSets > 0
        ? (athleteLogs.reduce((s, l) => s + l.rpe, 0) / totalSets).toFixed(1)
        : "—";
    return { title: assignment.title, totalSets, tonnage, days, avgRpe };
  }, [activeThread, assignments, logs]);

  const handleSend = async () => {
    if (!activeThread || !draft.trim()) return;
    setBusy(true);
    try {
      await onSend({
        coachId: activeThread.coachId,
        athleteId: activeThread.athleteId,
        senderRole: viewer.role,
        body: draft.trim(),
      });
      setDraft("");
    } finally {
      setBusy(false);
    }
  };

  // ── آپلود و ارسال فایل ──────────────────────────────────────────────────
  const handleFileSelected = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file || !activeThread) return;

    setUploadError("");
    if (file.size > MAX_MB * 1024 * 1024) {
      setUploadError(`حجم فایل باید کمتر از ${MAX_MB} مگابایت باشد.`);
      return;
    }

    setUploading(file.name);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("uploaderRole", viewer.role);
      form.append("uploaderId", String(viewer.id));

      const res = await fetch("/api/files", { method: "POST", body: form });
      const json = (await res.json()) as { file?: UploadedFile; error?: string };
      if (!res.ok || !json.file) {
        throw new Error(json.error || "آپلود فایل ناموفق بود");
      }

      const uploaded = json.file;
      const caption = draft.trim();
      await onSend({
        coachId: activeThread.coachId,
        athleteId: activeThread.athleteId,
        senderRole: viewer.role,
        body:
          caption ||
          (fileKind(uploaded.mime, uploaded.name) === "image"
            ? "تصویر پیوست شد."
            : `فایل «${uploaded.name}» ارسال شد.`),
        attachmentType: "file",
        attachmentTitle: uploaded.name,
        fileId: uploaded.id,
        fileName: uploaded.name,
        fileSize: uploaded.size,
        fileMime: uploaded.mime,
      });
      if (caption) setDraft("");
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : "خطا در ارسال فایل");
    } finally {
      setUploading(null);
    }
  };

  const handleAttachProgram = async (
    tpl: ProgramTemplate,
    activate: boolean
  ) => {
    if (!activeThread) return;
    setBusy(true);
    try {
      if (activate) {
        await onAssignProgram(activeThread.athleteId, tpl.id);
      } else {
        await onSend({
          coachId: activeThread.coachId,
          athleteId: activeThread.athleteId,
          senderRole: "coach",
          body: `برنامه «${tpl.title}» را برات فرستادم. نگاهی بنداز و سؤالی داشتی بپرس.`,
          attachmentType: "program",
          attachmentTitle: tpl.title,
          attachmentId: tpl.id,
        });
      }
      setAttachOpen(false);
    } finally {
      setBusy(false);
    }
  };

  const handleSendReport = async () => {
    if (!activeThread || !weeklyReport) return;
    setBusy(true);
    try {
      await onSend({
        coachId: activeThread.coachId,
        athleteId: activeThread.athleteId,
        senderRole: "athlete",
        body: `گزارش تمرین این هفته: ${weeklyReport.days} روز تمرین، ${
          weeklyReport.totalSets
        } ست ثبت‌شده، مجموع وزنه ${weeklyReport.tonnage.toLocaleString(
          "fa-IR"
        )} کیلوگرم و میانگین فشار ${weeklyReport.avgRpe}.`,
        attachmentType: "report",
        attachmentTitle: weeklyReport.title,
      });
      setReportOpen(false);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <SectionHeader
        title="پیام‌ها"
        subtitle="گفتگو، ارسال برنامه، گزارش هفتگی و تبادل فایل"
        icon={<MessageSquare className="w-5 h-5" />}
      />

      {threads.length === 0 ? (
        <Panel>
          <EmptyState
            icon={<Inbox className="w-6 h-6" />}
            title="هنوز گفتگویی نداری"
            hint={
              viewer.role === "coach"
                ? "از بخش «ورزشکاران من» یک درخواست همکاری را بپذیر تا گفتگو باز شود."
                : "از بخش «مربی من» یک درخواست همکاری بفرست تا گفتگو شروع شود."
            }
          />
        </Panel>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
          {/* فهرست گفتگوها */}
          <Panel className="lg:col-span-4 p-3 flex flex-col gap-1.5 max-h-[620px] overflow-y-auto">
            {threads.map((t) => {
              const key = `${t.coachId}-${t.athleteId}`;
              const isActive = activeThread
                ? `${activeThread.coachId}-${activeThread.athleteId}` === key
                : false;
              const lastIsFile = !!t.lastMessage?.fileId;
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => setActiveKey(key)}
                  className={`flex items-center gap-3 p-3 rounded-2xl text-start transition border ${
                    isActive
                      ? "bg-[#1B2230] border-[#D7FF3E]/40"
                      : "border-transparent hover:bg-[#181E29]"
                  }`}
                >
                  <Avatar name={t.other.name} color={t.other.avatarColor} />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-extrabold text-white truncate">
                        {t.other.name}
                      </span>
                      {t.lastMessage && (
                        <span className="text-[10px] text-[#6B7688] shrink-0">
                          {timeAgo(t.lastMessage.createdAt)}
                        </span>
                      )}
                    </div>
                    <div className="flex items-center justify-between gap-2 mt-0.5">
                      <span className="text-[11px] text-[#8C97A8] truncate flex items-center gap-1">
                        {lastIsFile && (
                          <Paperclip className="w-3 h-3 shrink-0 text-[#D7FF3E]" />
                        )}
                        {t.lastMessage
                          ? `${
                              t.lastMessage.senderRole === viewer.role
                                ? "شما: "
                                : ""
                            }${t.lastMessage.body}`
                          : "گفتگو را شروع کن"}
                      </span>
                      {t.unread > 0 && (
                        <span className="shrink-0 min-w-5 h-5 px-1.5 rounded-full bg-[#D7FF3E] text-[#0B0E14] text-[10px] font-extrabold flex items-center justify-center">
                          {t.unread}
                        </span>
                      )}
                    </div>
                  </div>
                </button>
              );
            })}
          </Panel>

          {/* گفتگوی فعال */}
          <Panel className="lg:col-span-8 min-w-0 flex flex-col h-[78vh] min-h-[520px] sm:h-[620px] sm:min-h-0 overflow-hidden">
            {activeThread ? (
              <>
                {/* سربرگ گفتگو */}
                <div className="flex flex-col gap-2.5 p-3 sm:flex-row sm:items-center sm:justify-between sm:gap-3 sm:p-4 border-b border-[#212937] bg-[#10151D]">
                  {/* هویت طرف گفتگو */}
                  <div className="flex items-center gap-3 min-w-0 w-full">
                    <Avatar
                      name={activeThread.other.name}
                      color={activeThread.other.avatarColor}
                      size="sm"
                    />
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2 min-w-0">
                        <span className="text-sm font-extrabold text-white truncate">
                          {activeThread.other.name}
                        </span>
                        {/* در موبایل، وضعیت برنامه کنار نام می‌نشیند */}
                        {activeAssignment && (
                          <span className="sm:hidden shrink-0">
                            <Pill
                              tone={
                                activeAssignment.status === "active"
                                  ? "green"
                                  : "orange"
                              }
                            >
                              {activeAssignment.status === "active"
                                ? "برنامه فعال"
                                : "متوقف"}
                            </Pill>
                          </span>
                        )}
                      </div>
                      <div className="text-[11px] text-[#8C97A8] truncate">
                        {activeThread.other.specialty ||
                          (activeThread.other.role === "coach"
                            ? "مربی"
                            : "ورزشکار")}
                      </div>
                    </div>
                  </div>

                  {/* اکشن‌ها: در موبایل یک ردیف جدا و تمام‌عرض */}
                  <div className="flex items-center gap-2 w-full sm:w-auto sm:shrink-0">
                    {activeAssignment && (
                      <span className="hidden sm:inline-flex shrink-0">
                        <Pill
                          tone={
                            activeAssignment.status === "active"
                              ? "green"
                              : "orange"
                          }
                        >
                          {activeAssignment.status === "active"
                            ? "برنامه فعال"
                            : "متوقف"}
                        </Pill>
                      </span>
                    )}
                    <button
                      type="button"
                      onClick={() => setFilesOpen((v) => !v)}
                      className={`flex-1 sm:flex-none justify-center whitespace-nowrap px-3 py-2 rounded-xl border text-xs font-extrabold flex items-center gap-1.5 transition ${
                        filesOpen
                          ? "bg-[#D7FF3E] border-[#D7FF3E] text-[#0B0E14]"
                          : "bg-[#1B2230] border-[#2B3547] text-[#A8B2C1] hover:text-white"
                      }`}
                    >
                      <FolderOpen className="w-3.5 h-3.5 shrink-0" />
                      فایل‌ها
                      {threadFiles.length > 0 && (
                        <span className="font-mono text-[10px]">
                          {threadFiles.length}
                        </span>
                      )}
                    </button>
                    {viewer.role === "coach" ? (
                      <Button
                        variant="outline"
                        onClick={() => setAttachOpen(true)}
                        className="flex-1 sm:flex-none !px-3 !py-2 whitespace-nowrap"
                      >
                        <Dumbbell className="w-3.5 h-3.5 shrink-0" />
                        ارسال برنامه
                      </Button>
                    ) : (
                      <Button
                        variant="outline"
                        onClick={() => setReportOpen(true)}
                        disabled={!weeklyReport}
                        className="flex-1 sm:flex-none !px-3 !py-2 whitespace-nowrap"
                      >
                        <ClipboardList className="w-3.5 h-3.5 shrink-0" />
                        گزارش هفته
                      </Button>
                    )}
                  </div>
                </div>

                {/* بخش فایل‌های گفتگو */}
                {filesOpen && (
                  <div className="px-4 py-3 border-b border-[#212937] bg-[#10151D] flex flex-col gap-2">
                    <div className="text-[11px] font-bold text-[#8C97A8]">
                      فایل‌های رد و بدل شده در این گفتگو
                    </div>
                    {threadFiles.length === 0 ? (
                      <p className="text-[11px] text-[#6B7688]">
                        هنوز فایلی ارسال نشده. از دکمه گیره کاغذ پایین استفاده
                        کن.
                      </p>
                    ) : (
                      <div className="flex items-center gap-2 overflow-x-auto pb-1">
                        {threadFiles.map((f) => {
                          const kind = fileKind(f.fileMime, f.fileName);
                          return (
                            <a
                              key={f.id}
                              href={f.fileId ? fileUrl(f.fileId) : "#"}
                              target="_blank"
                              rel="noreferrer"
                              className="shrink-0 flex items-center gap-2 bg-[#0E131B] border border-[#262F40] hover:border-[#D7FF3E]/50 rounded-xl px-3 py-2 transition"
                            >
                              {kind === "image" && f.fileId ? (
                                /* eslint-disable-next-line @next/next/no-img-element */
                                <img
                                  src={fileUrl(f.fileId)}
                                  alt={f.fileName || ""}
                                  className="w-8 h-8 rounded-lg object-cover"
                                />
                              ) : (
                                <span className="w-8 h-8 rounded-lg bg-[#D7FF3E]/12 text-[#D7FF3E] flex items-center justify-center">
                                  <FileKindIcon kind={kind} />
                                </span>
                              )}
                              <span className="min-w-0">
                                <span className="block text-[11px] font-extrabold text-white truncate max-w-[140px]">
                                  {f.fileName}
                                </span>
                                <span className="block text-[10px] font-mono text-[#6B7688]">
                                  {formatFileSize(f.fileSize)}
                                </span>
                              </span>
                            </a>
                          );
                        })}
                      </div>
                    )}
                  </div>
                )}

                {/* بدنه پیام‌ها */}
                <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-3 bg-[#0E131B]">
                  {threadMessages.length === 0 && (
                    <div className="m-auto text-center">
                      <p className="text-sm font-bold text-[#C7D0DE]">
                        اولین پیام را بفرست
                      </p>
                      <p className="text-xs text-[#8C97A8] mt-1">
                        متن، برنامه تمرینی یا فایل — همه از همین‌جا.
                      </p>
                    </div>
                  )}

                  {threadMessages.map((m) => {
                    const mine = m.senderRole === viewer.role;
                    return (
                      <div
                        key={m.id}
                        className={`flex ${
                          mine ? "justify-start" : "justify-end"
                        }`}
                      >
                        <div
                          className={`max-w-[82%] rounded-2xl px-4 py-3 border ${
                            mine
                              ? "bg-[#D7FF3E] text-[#0B0E14] border-[#D7FF3E] rounded-bl-md"
                              : "bg-[#181E29] text-white border-[#262F40] rounded-br-md"
                          }`}
                        >
                          {m.fileId ? (
                            <FileCard message={m} mine={mine} />
                          ) : (
                            m.attachmentType && (
                              <div
                                className={`flex items-center gap-2 mb-2 pb-2 border-b ${
                                  mine
                                    ? "border-[#0B0E14]/20"
                                    : "border-[#262F40]"
                                }`}
                              >
                                <div
                                  className={`w-8 h-8 rounded-xl flex items-center justify-center ${
                                    mine
                                      ? "bg-[#0B0E14]/12 text-[#0B0E14]"
                                      : "bg-[#D7FF3E]/15 text-[#D7FF3E]"
                                  }`}
                                >
                                  {m.attachmentType === "program" ? (
                                    <Dumbbell className="w-4 h-4" />
                                  ) : (
                                    <ClipboardList className="w-4 h-4" />
                                  )}
                                </div>
                                <div className="min-w-0">
                                  <div
                                    className={`text-[10px] font-bold ${
                                      mine
                                        ? "text-[#0B0E14]/60"
                                        : "text-[#8C97A8]"
                                    }`}
                                  >
                                    {m.attachmentType === "program"
                                      ? "برنامه تمرینی"
                                      : "گزارش هفتگی"}
                                  </div>
                                  <div className="text-xs font-extrabold truncate">
                                    {m.attachmentTitle}
                                  </div>
                                </div>
                              </div>
                            )
                          )}

                          <p className="text-[13px] leading-relaxed whitespace-pre-wrap">
                            {m.body}
                          </p>

                          <div
                            className={`flex items-center gap-1.5 mt-1.5 text-[10px] ${
                              mine ? "text-[#0B0E14]/55" : "text-[#6B7688]"
                            }`}
                          >
                            <span>{clockTime(m.createdAt)}</span>
                            {mine && (
                              <span
                                role="img"
                                aria-label={
                                  m.isRead
                                    ? "پیام خوانده شده"
                                    : "پیام ارسال شده اما هنوز خوانده نشده"
                                }
                                title={
                                  m.isRead
                                    ? "پیام خوانده شده"
                                    : "پیام هنوز خوانده نشده"
                                }
                                className={`inline-flex items-center gap-0.5 whitespace-nowrap ${
                                  m.isRead
                                    ? "font-extrabold text-[#0B0E14]"
                                    : "font-semibold text-[#0B0E14]/60"
                                }`}
                              >
                                {m.isRead ? (
                                  <CheckCheck
                                    className="w-3 h-3"
                                    aria-hidden="true"
                                  />
                                ) : (
                                  <Check
                                    className="w-3 h-3"
                                    aria-hidden="true"
                                  />
                                )}
                                <span aria-hidden="true">
                                  {m.isRead ? "خوانده شد" : "خوانده نشده"}
                                </span>
                              </span>
                            )}
                          </div>
                        </div>
                      </div>
                    );
                  })}
                  <div ref={bottomRef} />
                </div>

                {/* خطای آپلود */}
                {uploadError && (
                  <div className="px-4 py-2 bg-[#FF5C5C]/10 border-t border-[#FF5C5C]/25 flex items-center justify-between gap-2">
                    <span className="text-[11px] font-bold text-[#FF8A8A]">
                      {uploadError}
                    </span>
                    <button
                      type="button"
                      onClick={() => setUploadError("")}
                      className="text-[#FF8A8A] hover:text-white"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </div>
                )}

                {/* نوار ورودی */}
                <div className="p-3 border-t border-[#212937] bg-[#10151D]">
                  {uploading && (
                    <div className="flex items-center gap-2 mb-2 text-[11px] font-bold text-[#D7FF3E]">
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      در حال ارسال «{uploading}» ...
                    </div>
                  )}
                  <div className="flex min-w-0 items-center gap-2">
                    <input
                      ref={fileInputRef}
                      type="file"
                      className="hidden"
                      accept="image/*,video/*,audio/*,.pdf,.doc,.docx,.txt,.csv,.xlsx"
                      onChange={handleFileSelected}
                    />
                    <button
                      type="button"
                      onClick={() => fileInputRef.current?.click()}
                      disabled={!!uploading}
                      title={`ارسال فایل (حداکثر ${MAX_MB} مگابایت)`}
                      className="w-12 h-12 rounded-xl bg-[#1B2230] border border-[#2B3547] text-[#8C97A8] hover:text-[#D7FF3E] hover:border-[#D7FF3E]/50 flex items-center justify-center transition shrink-0 disabled:opacity-50"
                    >
                      <Paperclip className="w-5 h-5" />
                    </button>

                    <input
                      value={draft}
                      onChange={(e) => setDraft(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" && !e.shiftKey) {
                          e.preventDefault();
                          handleSend();
                        }
                      }}
                      placeholder={
                        viewer.role === "coach"
                          ? "پیام خود را به ورزشکار بنویس..."
                          : "پیام خود را به مربی بنویس..."
                      }
                      className="min-w-0 flex-1 bg-[#0E131B] border border-[#262F40] rounded-xl px-4 py-3 text-sm text-white placeholder:text-[#5B6577] focus:border-[#D7FF3E] focus:outline-none"
                    />
                    <button
                      type="button"
                      onClick={handleSend}
                      disabled={busy || !draft.trim()}
                      className="w-12 h-12 rounded-xl bg-[#D7FF3E] text-[#0B0E14] flex items-center justify-center hover:bg-[#E4FF70] disabled:opacity-40 transition shrink-0"
                    >
                      <Send className="w-5 h-5" />
                    </button>
                  </div>
                  <div className="text-[10px] text-[#5B6577] mt-2 flex items-center gap-1.5">
                    <Sparkles className="w-3 h-3" />
                    می‌توانی عکس فرم اجرا، ویدیو، برنامه PDF یا فایل تغذیه را
                    پیوست کنی — همراه با متن اختیاری.
                  </div>
                </div>
              </>
            ) : (
              <EmptyState
                icon={<MessageSquare className="w-6 h-6" />}
                title="یک گفتگو را انتخاب کن"
              />
            )}
          </Panel>
        </div>
      )}

      {/* مودال پیوست برنامه (مربی) */}
      <Modal
        open={attachOpen}
        onClose={() => setAttachOpen(false)}
        title="ارسال برنامه از کتابخانه"
        subtitle="یکی از برنامه‌های ذخیره‌شده خودت را انتخاب کن"
      >
        <div className="flex flex-col gap-2.5 max-h-[52vh] overflow-y-auto">
          {myTemplates.length === 0 && (
            <p className="text-xs text-[#8C97A8] py-6 text-center">
              هنوز برنامه‌ای ذخیره نکرده‌ای. از بخش «برنامه‌های من» یک برنامه
              بساز.
            </p>
          )}
          {myTemplates.map((tpl) => (
            <div
              key={tpl.id}
              className="bg-[#0E131B] border border-[#262F40] rounded-2xl p-4 flex flex-col gap-3"
            >
              <div className="min-w-0">
                <div className="text-sm font-extrabold text-white truncate">
                  {tpl.title}
                </div>
                <div className="flex flex-wrap items-center gap-1.5 mt-1.5">
                  <Pill tone="volt">{tpl.goal}</Pill>
                  <Pill>{tpl.daysPerWeek} روز در هفته</Pill>
                  <Pill>{tpl.weeks} هفته</Pill>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  className="flex-1 !py-2"
                  onClick={() => handleAttachProgram(tpl, false)}
                  disabled={busy}
                >
                  <Paperclip className="w-3.5 h-3.5" />
                  فقط ارسال در چت
                </Button>
                <Button
                  className="flex-1 !py-2"
                  onClick={() => handleAttachProgram(tpl, true)}
                  disabled={busy}
                >
                  <Sparkles className="w-3.5 h-3.5" />
                  ارسال و فعال‌سازی
                </Button>
              </div>
            </div>
          ))}
        </div>
      </Modal>

      {/* مودال گزارش هفتگی (ورزشکار) */}
      <Modal
        open={reportOpen}
        onClose={() => setReportOpen(false)}
        title="ارسال گزارش تمرین این هفته"
        subtitle="خلاصه خودکار از ست‌هایی که ثبت کرده‌ای"
      >
        {weeklyReport ? (
          <div className="flex flex-col gap-4">
            <div className="grid grid-cols-2 gap-2.5">
              <div className="bg-[#0E131B] border border-[#262F40] rounded-2xl p-4">
                <div className="text-[11px] text-[#8C97A8]">روزهای تمرین</div>
                <div className="text-xl font-extrabold text-[#D7FF3E] mt-1">
                  {weeklyReport.days} روز
                </div>
              </div>
              <div className="bg-[#0E131B] border border-[#262F40] rounded-2xl p-4">
                <div className="text-[11px] text-[#8C97A8]">ست‌های انجام‌شده</div>
                <div className="text-xl font-extrabold text-white mt-1">
                  {weeklyReport.totalSets}
                </div>
              </div>
              <div className="bg-[#0E131B] border border-[#262F40] rounded-2xl p-4">
                <div className="text-[11px] text-[#8C97A8]">مجموع وزنه</div>
                <div className="text-xl font-extrabold text-[#FF9A5C] mt-1">
                  {weeklyReport.tonnage.toLocaleString("fa-IR")} kg
                </div>
              </div>
              <div className="bg-[#0E131B] border border-[#262F40] rounded-2xl p-4">
                <div className="text-[11px] text-[#8C97A8]">میانگین فشار</div>
                <div className="text-xl font-extrabold text-[#7CC0FF] mt-1">
                  RPE {weeklyReport.avgRpe}
                </div>
              </div>
            </div>
            <Button onClick={handleSendReport} disabled={busy}>
              <Send className="w-4 h-4" />
              ارسال گزارش برای مربی
            </Button>
          </div>
        ) : (
          <p className="text-xs text-[#8C97A8] py-6 text-center">
            هنوز برنامه فعالی نداری یا ستی ثبت نکرده‌ای.
          </p>
        )}
      </Modal>
    </div>
  );
}
