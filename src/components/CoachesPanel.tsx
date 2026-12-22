"use client";

import React, { useMemo, useState } from "react";
import {
  UserCheck,
  Search,
  UserPlus,
  Check,
  X,
  MessageSquare,
  Trophy,
  Dumbbell,
} from "lucide-react";
import {
  Avatar,
  Button,
  EmptyState,
  Modal,
  Panel,
  Pill,
  SectionHeader,
  inputClass,
} from "./ui";
import type {
  Assignment,
  Connection,
  ProgramTemplate,
  User,
} from "@/lib/types";

export function CoachesPanel({
  viewer,
  users,
  connections,
  assignments,
  templates,
  onRequest,
  onAccept,
  onDecline,
  onOpenChat,
}: {
  viewer: User;
  users: User[];
  connections: Connection[];
  assignments: Assignment[];
  templates: ProgramTemplate[];
  onRequest: (coachId: number, note: string) => Promise<void>;
  onAccept: (connectionId: number) => Promise<void>;
  onDecline: (connectionId: number) => Promise<void>;
  onOpenChat: () => void;
}) {
  const [discoverOpen, setDiscoverOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [note, setNote] = useState("");
  const [target, setTarget] = useState<User | null>(null);
  const [busy, setBusy] = useState(false);

  const userById = useMemo(() => new Map(users.map((u) => [u.id, u])), [users]);
  const myConnections = connections.filter((c) => c.athleteId === viewer.id);
  const pending = myConnections.filter((c) => c.status === "pending");
  const incomingRequests = pending.filter((c) => c.requestedBy === "coach");
  const sentRequests = pending.filter((c) => c.requestedBy === "athlete");
  const active = myConnections.filter((c) => c.status === "active");

  const connectedCoachIds = new Set(myConnections.map((c) => c.coachId));
  const coaches = users.filter((u) => u.role === "coach");
  const results = coaches
    .filter((c) => !connectedCoachIds.has(c.id))
    .filter(
      (c) =>
        search.trim() === "" ||
        c.name.includes(search.trim()) ||
        c.handle.includes(search.trim().toLowerCase()) ||
        (c.gymName || "").includes(search.trim())
    );

  const myAssignment = assignments.find(
    (a) => a.athleteId === viewer.id && a.status !== "done"
  );
  const myTemplate = myAssignment
    ? templates.find((t) => t.id === myAssignment.templateId)
    : null;

  const handleRequest = async () => {
    if (!target) return;
    setBusy(true);
    try {
      await onRequest(
        target.id,
        note.trim() ||
          `سلام استاد ${target.name}، خوشحال می‌شم تحت نظر شما تمرین کنم.`
      );
      setTarget(null);
      setNote("");
      setDiscoverOpen(false);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <SectionHeader
        title="مربی من"
        subtitle="ارتباط، درخواست همکاری و برنامه فعال"
        icon={<UserCheck className="w-5 h-5" />}
        action={
          <Button onClick={() => setDiscoverOpen(true)}>
            <Search className="w-4 h-4" />
            یافتن مربی
          </Button>
        }
      />

      {/* درخواست‌های دریافتی از مربیان؛ فقط مربی می‌تواند درخواست شاگرد را بپذیرد. */}
      {incomingRequests.length > 0 && (
        <Panel className="p-5 flex flex-col gap-3">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-[#FF7A2F] animate-pulse" />
            <h3 className="text-sm font-extrabold text-white">
              درخواست‌های دریافتی از مربیان
            </h3>
          </div>
          {incomingRequests.map((c) => {
            const coach = userById.get(c.coachId);
            if (!coach) return null;
            return (
              <div
                key={c.id}
                className="bg-[#0E131B] border border-[#262F40] rounded-2xl p-4 flex flex-col sm:flex-row sm:items-center gap-3"
              >
                <Avatar name={coach.name} color={coach.avatarColor} />
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-extrabold text-white truncate">
                    {coach.name}
                  </div>
                  <div className="text-[11px] text-[#8C97A8] truncate mt-0.5">
                    {coach.specialty || coach.gymName}
                  </div>
                  {c.note && (
                    <p className="text-xs text-[#C7D0DE] mt-2 leading-relaxed">
                      «{c.note}»
                    </p>
                  )}
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <Button className="!py-2" onClick={() => onAccept(c.id)}>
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
        </Panel>
      )}

      {sentRequests.length > 0 && (
        <Panel className="p-5 flex flex-col gap-3">
          <h3 className="text-sm font-extrabold text-white">
            درخواست‌های ارسال‌شده — منتظر پاسخ مربی
          </h3>
          {sentRequests.map((c) => {
            const coach = userById.get(c.coachId);
            if (!coach) return null;
            return (
              <div
                key={c.id}
                className="bg-[#0E131B] border border-[#262F40] rounded-2xl p-4 flex flex-col sm:flex-row sm:items-center gap-3"
              >
                <Avatar name={coach.name} color={coach.avatarColor} />
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-extrabold text-white truncate">
                    {coach.name}
                  </div>
                  <div className="text-[11px] text-[#8C97A8] truncate mt-0.5">
                    {coach.specialty || coach.gymName || "مربی"}
                  </div>
                  {c.note && (
                    <p className="text-xs text-[#C7D0DE] mt-2 leading-relaxed">
                      «{c.note}»
                    </p>
                  )}
                </div>
                <Pill tone="orange">در انتظار پذیرش مربی</Pill>
              </div>
            );
          })}
        </Panel>
      )}

      {/* مربیان فعال */}
      {active.length === 0 ? (
        <Panel>
          <EmptyState
            icon={<Trophy className="w-6 h-6" />}
            title="هنوز مربی فعالی نداری"
            hint="با «یافتن مربی» یک درخواست همکاری بفرست یا درخواست‌های دریافتی را بپذیر."
          />
        </Panel>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {active.map((c) => {
            const coach = userById.get(c.coachId);
            if (!coach) return null;
            const isMyCoach = myAssignment?.coachId === coach.id;

            return (
              <Panel key={c.id} className="p-5 flex flex-col gap-4">
                <div className="flex items-start gap-3">
                  <Avatar name={coach.name} color={coach.avatarColor} ring />
                  <div className="min-w-0 flex-1">
                    <div className="text-sm font-extrabold text-white truncate">
                      {coach.name}
                    </div>
                    <div className="text-[11px] text-[#8C97A8] truncate mt-0.5">
                      {coach.specialty || "مربی"}
                    </div>
                    {coach.gymName && (
                      <div className="text-[11px] text-[#6B7688] mt-1">
                        {coach.gymName}
                      </div>
                    )}
                  </div>
                  <Pill tone="green">فعال</Pill>
                </div>

                {isMyCoach && myAssignment && myTemplate && (
                  <div className="bg-[#0E131B] border border-[#262F40] rounded-2xl p-4 flex flex-col gap-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[11px] text-[#8C97A8]">
                        برنامه فعال من
                      </span>
                      <Pill tone={myAssignment.status === "active" ? "volt" : "orange"}>
                        {myAssignment.status === "active"
                          ? `هفته ${myAssignment.currentWeek}`
                          : "متوقف"}
                      </Pill>
                    </div>
                    <div className="text-xs font-extrabold text-white truncate">
                      {myAssignment.title}
                    </div>
                    <div className="flex items-center gap-1.5 flex-wrap">
                      <Pill>{myTemplate.days.length} روز تمرین</Pill>
                      <Pill tone="blue">{myTemplate.goal}</Pill>
                    </div>
                  </div>
                )}

                <div className="flex items-center gap-2">
                  <Button className="flex-1 !py-2" onClick={onOpenChat}>
                    <MessageSquare className="w-3.5 h-3.5" />
                    پیام دادن
                  </Button>
                  <Button
                    variant="danger"
                    className="!py-2"
                    onClick={() => onDecline(c.id)}
                  >
                    <X className="w-3.5 h-3.5" />
                    پایان همکاری
                  </Button>
                </div>
              </Panel>
            );
          })}
        </div>
      )}

      {/* مودال یافتن مربی */}
      <Modal
        open={discoverOpen}
        onClose={() => setDiscoverOpen(false)}
        title="یافتن مربی"
        subtitle="با نام، نام کاربری یا باشگاه جستجو کن"
      >
        <div className="flex flex-col gap-4">
          <div className="relative">
            <Search className="absolute inset-y-0 start-3 my-auto w-4 h-4 text-[#5B6577]" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="جستجوی مربی..."
              className={`${inputClass} ps-9`}
            />
          </div>

          <div className="flex flex-col gap-2 max-h-[46vh] overflow-y-auto">
            {results.length === 0 && (
              <p className="text-xs text-[#8C97A8] py-6 text-center">
                مربی‌ای پیدا نشد.
              </p>
            )}
            {results.map((c) => (
              <div
                key={c.id}
                className="bg-[#0E131B] border border-[#262F40] rounded-2xl p-3.5 flex items-center gap-3"
              >
                <Avatar name={c.name} color={c.avatarColor} size="sm" />
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-extrabold text-white truncate">
                    {c.name}
                  </div>
                  <div className="text-[11px] text-[#8C97A8] truncate flex items-center gap-1">
                    <Dumbbell className="w-3 h-3" />
                    {c.specialty || c.gymName || `@${c.handle}`}
                  </div>
                </div>
                <Button
                  variant="outline"
                  className="!py-2 shrink-0"
                  onClick={() => setTarget(c)}
                >
                  <UserPlus className="w-3.5 h-3.5" />
                  درخواست
                </Button>
              </div>
            ))}
          </div>
        </div>
      </Modal>

      {/* مودال ارسال درخواست */}
      <Modal
        open={!!target}
        onClose={() => setTarget(null)}
        title={`درخواست همکاری با ${target?.name || ""}`}
        subtitle="یک پیام کوتاه بنویس تا مربی بداند چه هدفی داری"
      >
        <div className="flex flex-col gap-4">
          <textarea
            rows={4}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="مثلاً: سلام استاد، ۲ سال سابقه تمرین دارم و می‌خوام برای دوره حجم برنامه بگیرم."
            className={inputClass}
          />
          <Button onClick={handleRequest} disabled={busy}>
            <UserPlus className="w-4 h-4" />
            ارسال درخواست
          </Button>
        </div>
      </Modal>
    </div>
  );
}
