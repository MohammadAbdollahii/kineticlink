"use client";

import React, { useMemo, useState } from "react";
import {
  Dumbbell,
  Check,
  Timer,
  MessageSquare,
  Flame,
  CalendarDays,
  ClipboardList,
  Pause,
  Play,
} from "lucide-react";
import {
  Avatar,
  Button,
  EmptyState,
  Panel,
  Pill,
  SectionHeader,
} from "./ui";
import type {
  Assignment,
  LibraryExercise,
  ProgramTemplate,
  User,
  WorkoutLog,
} from "@/lib/types";
import { exerciseVideoSearchUrl } from "@/lib/exercise-utils";
import { ExerciseGuide } from "./ExerciseGuide";

export function AthleteProgram({
  viewer,
  assignment,
  template,
  library,
  coach,
  logs,
  onLog,
  onOpenChat,
}: {
  viewer: User;
  assignment?: Assignment | null;
  template?: ProgramTemplate | null;
  library: LibraryExercise[];
  coach?: User | null;
  logs: WorkoutLog[];
  onLog: (payload: {
    dayNumber: number;
    exerciseName: string;
    setIndex: number;
    weightKg: number;
    reps: number;
    rpe: number;
    done: boolean;
  }) => Promise<void>;
  onOpenChat: () => void;
}) {
  const [activeDay, setActiveDay] = useState<number>(1);
  const [busyKey, setBusyKey] = useState<string | null>(null);

  const day = template?.days.find((d) => d.dayNumber === activeDay) || null;

  const myLogs = useMemo(
    () => (assignment ? logs.filter((l) => l.assignmentId === assignment.id) : []),
    [logs, assignment]
  );

  const totals = useMemo(() => {
    if (!template) return { total: 0, done: 0 };
    const total = template.days.reduce(
      (s, d) => s + d.exercises.reduce((a, e) => a + e.sets, 0),
      0
    );
    const done = myLogs.filter((l) => l.done).length;
    return { total, done };
  }, [template, myLogs]);

  const dayDone = useMemo(() => {
    if (!day) return { total: 0, done: 0 };
    const total = day.exercises.reduce((s, e) => s + e.sets, 0);
    const done = myLogs.filter((l) => l.done && l.dayNumber === day.dayNumber)
      .length;
    return { total, done };
  }, [day, myLogs]);

  const findLog = (dayNumber: number, name: string, setIndex: number) =>
    myLogs.find(
      (l) =>
        l.dayNumber === dayNumber &&
        l.exerciseName === name &&
        l.setIndex === setIndex
    );

  const handleToggle = async (
    dayNumber: number,
    name: string,
    setIndex: number,
    weight: number,
    reps: number,
    rpe: number,
    done: boolean
  ) => {
    const key = `${dayNumber}-${name}-${setIndex}`;
    setBusyKey(key);
    try {
      await onLog({
        dayNumber,
        exerciseName: name,
        setIndex,
        weightKg: weight,
        reps,
        rpe,
        done,
      });
    } finally {
      setBusyKey(null);
    }
  };

  if (!assignment || !template) {
    return (
      <div className="flex flex-col gap-5">
        <SectionHeader
          title="برنامه تمرینی من"
          subtitle="برنامه‌ای که مربی برایت فعال کرده اینجا نمایش داده می‌شود"
          icon={<Dumbbell className="w-5 h-5" />}
        />
        <Panel>
          <EmptyState
            icon={<ClipboardList className="w-6 h-6" />}
            title="هنوز برنامه فعالی نداری"
            hint={
              coach
                ? `به ${coach.name} پیام بده و درخواست برنامه کن.`
                : "ابتدا با یک مربی ارتباط برقرار کن."
            }
          />
          <div className="px-5 pb-5">
            <Button onClick={onOpenChat} className="w-full">
              <MessageSquare className="w-4 h-4" />
              پیام به مربی
            </Button>
          </div>
        </Panel>
      </div>
    );
  }

  const pct = totals.total > 0 ? Math.round((totals.done / totals.total) * 100) : 0;

  return (
    <div className="flex flex-col gap-5">
      {/* کارت برنامه فعال */}
      <Panel className="p-6 relative overflow-hidden">
        <div
          className="absolute inset-x-0 top-0 h-40 opacity-[0.07] pointer-events-none"
          style={{
            backgroundImage:
              "radial-gradient(circle at 80% 0%, #D7FF3E 0%, transparent 60%)",
          }}
        />
        <div className="relative flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2 mb-2">
              <Pill tone="volt">{template.goal}</Pill>
              <Pill tone={assignment.status === "active" ? "green" : "orange"}>
                {assignment.status === "active"
                  ? `هفته ${assignment.currentWeek} از ${template.weeks}`
                  : "موقتاً متوقف"}
              </Pill>
              <Pill>{template.level}</Pill>
            </div>
            <h2 className="text-xl font-extrabold text-white leading-snug">
              {assignment.title}
            </h2>
            <div className="flex items-center gap-2 mt-3">
              {coach && (
                <>
                  <Avatar name={coach.name} color={coach.avatarColor} size="sm" />
                  <div>
                    <div className="text-[11px] text-[#8C97A8]">مربی شما</div>
                    <div className="text-xs font-extrabold text-white">
                      {coach.name}
                    </div>
                  </div>
                </>
              )}
              <Button
                variant="outline"
                className="!py-1.5 ms-2"
                onClick={onOpenChat}
              >
                <MessageSquare className="w-3.5 h-3.5" />
                پیام به مربی
              </Button>
            </div>
          </div>

          <div className="text-end">
            <div className="text-4xl font-extrabold text-[#D7FF3E] tabular-nums">
              {pct}%
            </div>
            <div className="text-[11px] text-[#8C97A8] mt-1">
              {totals.done} از {totals.total} ست ثبت شده
            </div>
          </div>
        </div>

        {assignment.coachMessage && (
          <div className="relative mt-5 bg-[#0E131B] border border-[#262F40] rounded-2xl p-4 flex gap-3">
            <div className="w-9 h-9 rounded-xl bg-[#D7FF3E]/12 border border-[#D7FF3E]/30 flex items-center justify-center text-[#D7FF3E] shrink-0">
              <Flame className="w-4 h-4" />
            </div>
            <div>
              <div className="text-[11px] font-bold text-[#D7FF3E]">
                پیام مربی برای این برنامه
              </div>
              <p className="text-xs text-[#C7D0DE] mt-1 leading-relaxed">
                {assignment.coachMessage}
              </p>
            </div>
          </div>
        )}
      </Panel>

      {/* انتخاب روز */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1">
        {template.days.map((d) => {
          const isActive = d.dayNumber === activeDay;
          const dTotal = d.exercises.reduce((s, e) => s + e.sets, 0);
          const dDone = myLogs.filter(
            (l) => l.done && l.dayNumber === d.dayNumber
          ).length;
          return (
            <button
              key={d.id}
              type="button"
              onClick={() => setActiveDay(d.dayNumber)}
              className={`px-4 py-3 rounded-2xl border text-start transition shrink-0 min-w-[160px] ${
                isActive
                  ? "bg-[#D7FF3E] border-[#D7FF3E] text-[#0B0E14]"
                  : "bg-[#141922] border-[#212937] text-white hover:border-[#2E3A4E]"
              }`}
            >
              <div
                className={`text-[10px] font-bold ${
                  isActive ? "text-[#0B0E14]/60" : "text-[#8C97A8]"
                }`}
              >
                روز {d.dayNumber}
              </div>
              <div className="text-xs font-extrabold mt-0.5 truncate">
                {d.title}
              </div>
              <div
                className={`text-[10px] font-mono mt-1 ${
                  isActive ? "text-[#0B0E14]/70" : "text-[#6B7688]"
                }`}
              >
                {dDone}/{dTotal} ست
              </div>
            </button>
          );
        })}
      </div>

      {/* حرکات روز */}
      {day && (
        <div className="flex flex-col gap-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-[#8C97A8] flex items-center gap-1.5">
              <CalendarDays className="w-3.5 h-3.5" />
              {dayDone.done} از {dayDone.total} ست امروز انجام شده
            </span>
            {assignment.status === "paused" && (
              <Pill tone="orange">
                <Pause className="w-3 h-3" />
                توسط مربی متوقف شده
              </Pill>
            )}
          </div>

          {day.exercises.map((ex, exIdx) => (
            <Panel key={ex.id} className="p-5 flex flex-col gap-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex items-start gap-3 min-w-0">
                  <span className="w-8 h-8 rounded-xl bg-[#1B2230] border border-[#262F40] text-[#D7FF3E] text-xs font-extrabold flex items-center justify-center shrink-0">
                    {exIdx + 1}
                  </span>
                  <div className="min-w-0">
                    <h3 className="text-sm font-extrabold text-white">
                      {ex.name}
                    </h3>
                    {ex.note && (
                      <p className="text-[11px] text-[#8C97A8] mt-1 leading-relaxed">
                        {ex.note}
                      </p>
                    )}
                    <a
                      href={ex.videoUrl || exerciseVideoSearchUrl(ex.name)}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="mt-1 inline-flex items-center gap-1.5 text-[10px] font-bold text-[#D7FF3E] hover:underline"
                    >
                      <Play className="w-3 h-3 fill-current" />
                      ویدئوی آموزشی
                    </a>
                  </div>
                </div>

                <div className="flex items-center gap-1.5 flex-wrap">
                  <Pill tone="volt">
                    {ex.sets} × {ex.reps}
                  </Pill>
                  <Pill tone="blue">RPE {ex.rpe}</Pill>
                  <Pill>
                    <Timer className="w-3 h-3" />
                    {ex.restSec}s
                  </Pill>
                </div>
              </div>

              <ExerciseGuide exerciseName={ex.name} library={library} />

              {/* ست‌ها */}
              <div className="flex flex-col gap-2">
                {Array.from({ length: ex.sets }).map((_, i) => {
                  const setIndex = i + 1;
                  const log = findLog(day.dayNumber, ex.name, setIndex);
                  const done = log?.done || false;
                  const weight = log?.weightKg ?? 0;
                  const reps = log?.reps ?? 0;
                  const rpe = log?.rpe ?? ex.rpe;
                  const key = `${day.dayNumber}-${ex.name}-${setIndex}`;

                  return (
                    <div
                      key={setIndex}
                      className={`flex items-center gap-2 rounded-xl px-3 py-2 border transition ${
                        done
                          ? "bg-[#3ED88A]/8 border-[#3ED88A]/35"
                          : "bg-[#0E131B] border-[#212937]"
                      }`}
                    >
                      <span
                        className={`text-[11px] font-bold w-12 shrink-0 ${
                          done ? "text-[#5CE5A0]" : "text-[#6B7688]"
                        }`}
                      >
                        ست {setIndex}
                      </span>

                      <div className="flex items-center gap-1.5 flex-1">
                        <input
                          type="number"
                          value={weight || ""}
                          placeholder="وزنه"
                          onChange={(e) =>
                            handleToggle(
                              day.dayNumber,
                              ex.name,
                              setIndex,
                              Number(e.target.value),
                              reps,
                              rpe,
                              done
                            )
                          }
                          className="w-20 bg-[#141922] border border-[#262F40] rounded-lg px-2 py-1.5 text-xs font-mono text-white text-center placeholder:text-[#5B6577] focus:border-[#D7FF3E] focus:outline-none"
                        />
                        <span className="text-[10px] text-[#6B7688]">kg</span>
                        <input
                          type="number"
                          value={reps || ""}
                          placeholder="تکرار"
                          onChange={(e) =>
                            handleToggle(
                              day.dayNumber,
                              ex.name,
                              setIndex,
                              weight,
                              Number(e.target.value),
                              rpe,
                              done
                            )
                          }
                          className="w-16 bg-[#141922] border border-[#262F40] rounded-lg px-2 py-1.5 text-xs font-mono text-white text-center placeholder:text-[#5B6577] focus:border-[#D7FF3E] focus:outline-none"
                        />
                        <span className="text-[10px] text-[#6B7688]">تکرار</span>
                      </div>

                      <button
                        type="button"
                        disabled={busyKey === key}
                        onClick={() =>
                          handleToggle(
                            day.dayNumber,
                            ex.name,
                            setIndex,
                            weight,
                            reps,
                            rpe,
                            !done
                          )
                        }
                        className={`w-9 h-9 rounded-xl flex items-center justify-center transition shrink-0 ${
                          done
                            ? "bg-[#3ED88A] text-[#0B0E14]"
                            : "bg-[#141922] border border-[#2B3547] text-[#6B7688] hover:border-[#D7FF3E] hover:text-[#D7FF3E]"
                        }`}
                        title={done ? "انجام شد" : "ثبت به‌عنوان انجام‌شده"}
                      >
                        <Check className="w-4 h-4 stroke-[3]" />
                      </button>
                    </div>
                  );
                })}
              </div>
            </Panel>
          ))}
        </div>
      )}
    </div>
  );
}
