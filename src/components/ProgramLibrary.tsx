"use client";

import React, { useMemo, useState } from "react";
import {
  Library,
  Plus,
  Copy,
  Trash2,
  Archive,
  Eye,
  Send,
  CalendarDays,
  Repeat,
  ChevronDown,
  GripVertical,
  Play,
  Pencil,
  Save,
} from "lucide-react";
import { ExercisePicker } from "./ExercisePicker";
import { ExerciseGuide } from "./ExerciseGuide";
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
import type {
  Assignment,
  Connection,
  LibraryExercise,
  NewLibraryExercise,
  ProgramTemplate,
  ProgramTemplateDraft,
  ProgramTemplateDraftDay,
  ProgramTemplateDraftExercise,
  User,
} from "@/lib/types";
import { exerciseVideoSearchUrl } from "@/lib/exercise-utils";

type DraftExercise = ProgramTemplateDraftExercise;
type DraftDay = ProgramTemplateDraftDay;

const GOALS = ["عضله‌سازی", "افزایش قدرت", "کاهش وزن", "تناسب اندام عمومی", "آمادگی مسابقه"];
const LEVELS = ["مبتدی", "متوسط", "پیشرفته"];

export function ProgramLibrary({
  viewer,
  templates,
  library,
  users,
  connections,
  assignments,
  onCreate,
  onUpdate,
  onCreateExercise,
  onDuplicate,
  onDelete,
  onToggleArchive,
  onAssign,
}: {
  viewer: User;
  templates: ProgramTemplate[];
  library: LibraryExercise[];
  users: User[];
  connections: Connection[];
  assignments: Assignment[];
  onCreate: (payload: ProgramTemplateDraft) => Promise<void>;
  onUpdate: (templateId: number, payload: ProgramTemplateDraft) => Promise<void>;
  onCreateExercise: (payload: NewLibraryExercise) => Promise<LibraryExercise>;
  onDuplicate: (templateId: number) => Promise<void>;
  onDelete: (templateId: number) => Promise<void>;
  onToggleArchive: (template: ProgramTemplate) => Promise<void>;
  onAssign: (
    athleteId: number,
    templateId: number,
    message: string
  ) => Promise<void>;
}) {
  const [builderOpen, setBuilderOpen] = useState(false);
  const [preview, setPreview] = useState<ProgramTemplate | null>(null);
  const [assignTemplate, setAssignTemplate] = useState<ProgramTemplate | null>(
    null
  );
  const [assignAthleteId, setAssignAthleteId] = useState<number>(0);
  const [assignMessage, setAssignMessage] = useState("");
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [editingTemplateId, setEditingTemplateId] = useState<number | null>(null);

  // فرم ساخت یا ویرایش برنامه
  const [title, setTitle] = useState("");
  const [goal, setGoal] = useState(GOALS[0]);
  const [weeks, setWeeks] = useState(8);
  const [daysPerWeek, setDaysPerWeek] = useState(4);
  const [level, setLevel] = useState(LEVELS[1]);
  const [description, setDescription] = useState("");
  const [days, setDays] = useState<DraftDay[]>([
    {
      title: "روز اول — بالاتنه",
      exercises: [
        {
          name: library[0]?.name || "پرس سینه هالتر",
          sets: 4,
          reps: "8-10",
          restSec: 120,
          rpe: 8,
          note: "",
          videoUrl: library[0]?.videoUrl || null,
        },
      ],
    },
  ]);

  const myTemplates = useMemo(
    () => templates.filter((t) => t.coachId === viewer.id),
    [templates, viewer.id]
  );
  const visibleTemplates = myTemplates.filter((t) => !t.isArchived);
  const archivedTemplates = myTemplates.filter((t) => t.isArchived);

  const myAthletes = useMemo(() => {
    const ids = connections
      .filter((c) => c.coachId === viewer.id && c.status === "active")
      .map((c) => c.athleteId);
    return users.filter((u) => ids.includes(u.id));
  }, [connections, users, viewer.id]);

  const resetBuilder = () => {
    setTitle("");
    setGoal(GOALS[0]);
    setWeeks(8);
    setDaysPerWeek(4);
    setLevel(LEVELS[1]);
    setDescription("");
    setDays([
      {
        title: "روز اول — بالاتنه",
        exercises: [
          {
            name: library[0]?.name || "پرس سینه هالتر",
            sets: 4,
            reps: "8-10",
            restSec: 120,
            rpe: 8,
            note: "",
            videoUrl: library[0]?.videoUrl || null,
          },
        ],
      },
    ]);
  };

  const openBuilderForEdit = (template: ProgramTemplate) => {
    setEditingTemplateId(template.id);
    setTitle(template.title);
    setGoal(template.goal);
    setWeeks(template.weeks);
    setDaysPerWeek(template.daysPerWeek);
    setLevel(template.level);
    setDescription(template.description || "");
    setDays(
      [...template.days]
        .sort((a, b) => a.dayNumber - b.dayNumber)
        .map((day) => ({
          title: day.title,
          exercises: day.exercises.map((exercise) => ({
            name: exercise.name,
            sets: exercise.sets,
            reps: exercise.reps,
            restSec: exercise.restSec,
            rpe: exercise.rpe,
            note: exercise.note || "",
            videoUrl: exercise.videoUrl,
          })),
        }))
    );
    setBuilderOpen(true);
  };

  const updateDay = (idx: number, patch: Partial<DraftDay>) =>
    setDays((prev) => prev.map((d, i) => (i === idx ? { ...d, ...patch } : d)));

  const updateExercise = (
    dayIdx: number,
    exIdx: number,
    patch: Partial<DraftExercise>
  ) =>
    setDays((prev) =>
      prev.map((d, i) =>
        i === dayIdx
          ? {
              ...d,
              exercises: d.exercises.map((e, j) =>
                j === exIdx ? { ...e, ...patch } : e
              ),
            }
          : d
      )
    );

  const handleSaveBuilder = async () => {
    if (!title.trim()) return;
    setBusy(true);
    try {
      const payload: ProgramTemplateDraft = {
        title: title.trim(),
        goal,
        weeks,
        daysPerWeek,
        level,
        description: description.trim(),
        days: days.map((day) => ({
          title: day.title.trim() || "روز تمرینی",
          exercises: day.exercises
            .filter((exercise) => exercise.name.trim() !== "")
            .map((exercise) => ({ ...exercise, name: exercise.name.trim() })),
        })),
      };

      if (editingTemplateId !== null) {
        await onUpdate(editingTemplateId, payload);
      } else {
        await onCreate(payload);
      }

      setBuilderOpen(false);
      setEditingTemplateId(null);
      resetBuilder();
    } catch {
      // Keep the editor open so the coach can retry after a failed save.
    } finally {
      setBusy(false);
    }
  };

  const handleAssign = async () => {
    if (!assignTemplate || !assignAthleteId) return;
    setBusy(true);
    try {
      await onAssign(assignAthleteId, assignTemplate.id, assignMessage.trim());
      setAssignTemplate(null);
      setAssignMessage("");
      setAssignAthleteId(0);
    } finally {
      setBusy(false);
    }
  };

  const totalSets = (tpl: ProgramTemplate) =>
    tpl.days.reduce(
      (sum, d) => sum + d.exercises.reduce((s, e) => s + e.sets, 0),
      0
    );

  const athletesUsing = (tplId: number) =>
    assignments.filter((a) => a.templateId === tplId && a.status === "active");

  return (
    <div className="flex flex-col gap-5">
      <SectionHeader
        title="برنامه‌های من"
        subtitle="یک بار بساز، بارها برای شاگردان مختلف استفاده کن"
        icon={<Library className="w-5 h-5" />}
        action={
          <Button
            onClick={() => {
              setEditingTemplateId(null);
              resetBuilder();
              setBuilderOpen(true);
            }}
          >
            <Plus className="w-4 h-4" />
            ساخت برنامه جدید
          </Button>
        }
      />

      {visibleTemplates.length === 0 ? (
        <Panel>
          <EmptyState
            icon={<Library className="w-6 h-6" />}
            title="کتابخانه برنامه‌ات خالی است"
            hint="اولین برنامه تمرینی خودت را بساز و ذخیره کن تا بعداً با یک کلیک برای هر ورزشکار فعالش کنی."
          />
        </Panel>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {visibleTemplates.map((tpl) => {
            const using = athletesUsing(tpl.id);
            const expanded = expandedId === tpl.id;
            return (
              <Panel
                key={tpl.id}
                className="min-w-0 p-5 flex flex-col gap-4 hover:border-[#2E3A4E] transition"
              >
                <div>
                  <div className="flex flex-wrap items-center gap-1.5 mb-2">
                    <Pill tone="volt">{tpl.goal}</Pill>
                    <Pill tone="blue">{tpl.level}</Pill>
                  </div>
                  <h3 className="text-sm font-extrabold text-white leading-snug">
                    {tpl.title}
                  </h3>
                  {tpl.description && (
                    <p className="text-[11px] text-[#8C97A8] mt-2 leading-relaxed line-clamp-2">
                      {tpl.description}
                    </p>
                  )}
                </div>

                <div className="grid grid-cols-4 gap-2 text-center">
                  <div className="bg-[#0E131B] border border-[#212937] rounded-xl py-2.5">
                    <div className="text-base font-extrabold text-white">
                      {tpl.days.length}
                    </div>
                    <div className="text-[10px] text-[#8C97A8] mt-0.5">روز</div>
                  </div>
                  <div className="bg-[#0E131B] border border-[#212937] rounded-xl py-2.5">
                    <div className="text-base font-extrabold text-white">
                      {tpl.days.reduce((s, d) => s + d.exercises.length, 0)}
                    </div>
                    <div className="text-[10px] text-[#8C97A8] mt-0.5">حرکت</div>
                  </div>
                  <div className="bg-[#0E131B] border border-[#212937] rounded-xl py-2.5">
                    <div className="text-base font-extrabold text-white">
                      {totalSets(tpl)}
                    </div>
                    <div className="text-[10px] text-[#8C97A8] mt-0.5">ست</div>
                  </div>
                  <div className="bg-[#0E131B] border border-[#212937] rounded-xl py-2.5">
                    <div className="text-base font-extrabold text-[#D7FF3E]">
                      {tpl.timesAssigned}
                    </div>
                    <div className="text-[10px] text-[#8C97A8] mt-0.5">
                      استفاده
                    </div>
                  </div>
                </div>

                {using.length > 0 && (
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-[11px] text-[#8C97A8]">در حال اجرا:</span>
                    <div className="flex -space-x-2 space-x-reverse">
                      {using.slice(0, 4).map((a) => {
                        const u = users.find((x) => x.id === a.athleteId);
                        if (!u) return null;
                        return (
                          <Avatar
                            key={a.id}
                            name={u.name}
                            color={u.avatarColor}
                            size="sm"
                          />
                        );
                      })}
                    </div>
                  </div>
                )}

                {/* پیش‌نمایش روزها */}
                <button
                  type="button"
                  onClick={() => setExpandedId(expanded ? null : tpl.id)}
                  className="flex items-center justify-between text-[11px] font-bold text-[#8C97A8] hover:text-[#D7FF3E] transition"
                >
                  <span className="flex items-center gap-1.5">
                    <CalendarDays className="w-3.5 h-3.5" />
                    {expanded ? "بستن جزئیات" : "مشاهده روزها و حرکات"}
                  </span>
                  <ChevronDown
                    className={`w-4 h-4 transition ${expanded ? "rotate-180" : ""}`}
                  />
                </button>

                {expanded && (
                  <div className="flex flex-col gap-2 max-h-56 overflow-y-auto">
                    {tpl.days.map((d) => (
                      <div
                        key={d.id}
                        className="bg-[#0E131B] border border-[#212937] rounded-xl p-3"
                      >
                        <div className="flex items-center justify-between gap-2 mb-2">
                          <span className="text-xs font-extrabold text-[#D7FF3E]">
                            روز {d.dayNumber} — {d.title}
                          </span>
                          <span className="text-[10px] text-[#6B7688] font-mono">
                            {d.exercises.length} حرکت
                          </span>
                        </div>
                        <div className="flex flex-col gap-1">
                          {d.exercises.map((e) => (
                            <div
                              key={e.id}
                              className="flex items-center justify-between gap-2 text-[11px] py-1 border-b border-[#161C26] last:border-0"
                            >
                              <span className="text-[#C7D0DE] truncate">
                                {e.name}
                              </span>
                              <span className="text-[#6B7688] font-mono shrink-0">
                                {e.sets}×{e.reps} • {e.restSec}s
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                <div className="grid grid-cols-3 sm:grid-cols-6 gap-2 pt-1">
                  <Button
                    className="w-full min-w-0 !px-2 !py-2"
                    onClick={() => {
                      setAssignTemplate(tpl);
                      setAssignAthleteId(myAthletes[0]?.id || 0);
                    }}
                    title="ارسال برنامه به ورزشکار"
                    ariaLabel="ارسال برنامه به ورزشکار"
                    disabled={myAthletes.length === 0}
                  >
                    <Send className="w-3.5 h-3.5" />
                  </Button>
                  <Button
                    variant="outline"
                    className="w-full min-w-0 !px-2 !py-2"
                    onClick={() => openBuilderForEdit(tpl)}
                    title="ویرایش برنامه"
                    ariaLabel="ویرایش برنامه"
                  >
                    <Pencil className="w-3.5 h-3.5" />
                  </Button>
                  <Button
                    variant="outline"
                    className="w-full min-w-0 !px-2 !py-2"
                    onClick={() => onDuplicate(tpl.id)}
                    title="کپی برای استفاده مجدد"
                    ariaLabel="کپی برای استفاده مجدد"
                  >
                    <Copy className="w-3.5 h-3.5" />
                  </Button>
                  <Button
                    variant="outline"
                    className="w-full min-w-0 !px-2 !py-2"
                    onClick={() => setPreview(tpl)}
                    title="پیش‌نمایش کامل"
                    ariaLabel="پیش‌نمایش کامل"
                  >
                    <Eye className="w-3.5 h-3.5" />
                  </Button>
                  <Button
                    variant="outline"
                    className="w-full min-w-0 !px-2 !py-2"
                    onClick={() => onToggleArchive(tpl)}
                    title="آرشیو"
                    ariaLabel="آرشیو"
                  >
                    <Archive className="w-3.5 h-3.5" />
                  </Button>
                  <Button
                    variant="danger"
                    className="w-full min-w-0 !px-2 !py-2"
                    onClick={() => onDelete(tpl.id)}
                    title="حذف"
                    ariaLabel="حذف"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </Button>
                </div>
              </Panel>
            );
          })}
        </div>
      )}

      {/* آرشیو */}
      {archivedTemplates.length > 0 && (
        <Panel className="p-5 flex flex-col gap-3">
          <h3 className="text-sm font-extrabold text-[#8C97A8] flex items-center gap-2">
            <Archive className="w-4 h-4" />
            برنامه‌های آرشیوشده ({archivedTemplates.length})
          </h3>
          <div className="flex flex-col gap-2">
            {archivedTemplates.map((tpl) => (
              <div
                key={tpl.id}
                className="flex items-center justify-between gap-3 bg-[#0E131B] border border-[#212937] rounded-xl px-4 py-3"
              >
                <span className="text-xs font-bold text-[#8C97A8] truncate">
                  {tpl.title}
                </span>
                <Button
                  variant="outline"
                  className="!py-1.5 shrink-0"
                  onClick={() => onToggleArchive(tpl)}
                >
                  <Repeat className="w-3.5 h-3.5" />
                  بازگردانی
                </Button>
              </div>
            ))}
          </div>
        </Panel>
      )}

      {/* مودال پیش‌نمایش کامل */}
      <Modal
        open={!!preview}
        onClose={() => setPreview(null)}
        title={preview?.title || ""}
        subtitle={preview ? `${preview.goal} • ${preview.weeks} هفته • ${preview.level}` : ""}
        wide
      >
        {preview && (
          <div className="flex flex-col gap-3 max-h-[60vh] overflow-y-auto">
            {preview.description && (
              <p className="text-xs text-[#8C97A8] leading-relaxed bg-[#0E131B] border border-[#212937] rounded-xl p-3.5">
                {preview.description}
              </p>
            )}
            {preview.days.map((d) => (
              <div
                key={d.id}
                className="bg-[#0E131B] border border-[#212937] rounded-2xl p-4"
              >
                <div className="text-xs font-extrabold text-[#D7FF3E] mb-3">
                  روز {d.dayNumber} — {d.title}
                </div>
                <div className="flex flex-col gap-2">
                  {d.exercises.map((e, i) => (
                    <div
                      key={e.id}
                      className="flex items-start gap-3 py-2 border-b border-[#161C26] last:border-0"
                    >
                      <span className="w-6 h-6 rounded-lg bg-[#1B2230] text-[#8C97A8] text-[11px] font-bold flex items-center justify-center shrink-0">
                        {i + 1}
                      </span>
                      <div className="flex-1 min-w-0">
                        <div className="text-xs font-bold text-white">
                          {e.name}
                        </div>
                        {e.note && (
                          <div className="text-[11px] text-[#8C97A8] mt-1 leading-relaxed">
                            {e.note}
                          </div>
                        )}
                        <ExerciseGuide exerciseName={e.name} library={library} />
                        <a
                          href={e.videoUrl || exerciseVideoSearchUrl(e.name)}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="mt-1 inline-flex items-center gap-1 text-[10px] font-bold text-[#D7FF3E] hover:underline"
                        >
                          <Play className="w-3 h-3 fill-current" />
                          ویدئوی آموزشی در YouTube
                        </a>
                      </div>
                      <div className="text-[11px] font-mono text-[#8C97A8] shrink-0 text-end">
                        <div>
                          {e.sets} × {e.reps}
                        </div>
                        <div className="text-[#6B7688]">
                          {e.restSec}s • RPE {e.rpe}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </Modal>

      {/* مودال اختصاص به ورزشکار */}
      <Modal
        open={!!assignTemplate}
        onClose={() => setAssignTemplate(null)}
        title="فعال‌سازی برنامه برای یک ورزشکار"
        subtitle={assignTemplate?.title}
      >
        <div className="flex flex-col gap-4">
          <Field label="انتخاب ورزشکار">
            <select
              value={assignAthleteId}
              onChange={(e) => setAssignAthleteId(Number(e.target.value))}
              className={inputClass}
            >
              {myAthletes.length === 0 && (
                <option value={0}>ورزشکار فعالی نداری</option>
              )}
              {myAthletes.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name} — {a.specialty || a.handle}
                </option>
              ))}
            </select>
          </Field>

          <Field label="پیام همراه برنامه">
            <textarea
              rows={3}
              value={assignMessage}
              onChange={(e) => setAssignMessage(e.target.value)}
              placeholder="توضیح کوتاه درباره نحوه اجرای برنامه..."
              className={inputClass}
            />
          </Field>

          <Button
            onClick={handleAssign}
            disabled={busy || !assignAthleteId}
          >
            <Send className="w-4 h-4" />
            ارسال و فعال‌سازی
          </Button>
        </div>
      </Modal>

      {/* مودال ساخت یا ویرایش برنامه */}
      <Modal
        open={builderOpen}
        onClose={() => {
          setBuilderOpen(false);
          setEditingTemplateId(null);
        }}
        title={
          editingTemplateId === null
            ? "ساخت برنامه تمرینی جدید"
            : "ویرایش برنامه تمرینی"
        }
        subtitle={
          editingTemplateId === null
            ? "در پروفایل مربی ذخیره می‌شود و بارها قابل استفاده است"
            : "عنوان، مشخصات، روزها و حرکات برنامه را تغییر بده"
        }
        wide
        topAligned
      >
        <div className="flex flex-col gap-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Field label="عنوان برنامه" className="sm:col-span-2">
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="مثلاً: هایپرتروفی بالاتنه و پایین‌تنه — ۴ روز"
                className={inputClass}
              />
            </Field>

            <Field label="هدف برنامه">
              <select
                value={goal}
                onChange={(e) => setGoal(e.target.value)}
                className={inputClass}
              >
                {GOALS.map((g) => (
                  <option key={g} value={g}>
                    {g}
                  </option>
                ))}
              </select>
            </Field>

            <Field label="سطح ورزشکار">
              <select
                value={level}
                onChange={(e) => setLevel(e.target.value)}
                className={inputClass}
              >
                {LEVELS.map((l) => (
                  <option key={l} value={l}>
                    {l}
                  </option>
                ))}
              </select>
            </Field>

            <Field label="تعداد هفته">
              <input
                type="number"
                min={1}
                max={24}
                value={weeks}
                onChange={(e) => setWeeks(Number(e.target.value))}
                className={inputClass}
              />
            </Field>

            <Field label="روز در هفته">
              <input
                type="number"
                min={1}
                max={7}
                value={daysPerWeek}
                onChange={(e) => setDaysPerWeek(Number(e.target.value))}
                className={inputClass}
              />
            </Field>

            <Field label="توضیح کوتاه برای ورزشکار" className="sm:col-span-2">
              <textarea
                rows={2}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="مثلاً: هر هفته ۲.۵ کیلوگرم به حرکات اصلی اضافه کن."
                className={inputClass}
              />
            </Field>
          </div>

          {/* روزها */}
          <div className="flex flex-col gap-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-extrabold text-white">
                روزهای تمرینی ({days.length})
              </span>
              <Button
                variant="outline"
                className="!py-1.5"
                onClick={() =>
                  setDays((prev) => [
                    ...prev,
                    {
                      title: `روز ${prev.length + 1}`,
                      exercises: [
                        {
                          name: "",
                          sets: 3,
                          reps: "10-12",
                          restSec: 90,
                          rpe: 8,
                          note: "",
                        },
                      ],
                    },
                  ])
                }
              >
                <Plus className="w-3.5 h-3.5" />
                افزودن روز
              </Button>
            </div>

            <div className="flex flex-col gap-3 max-h-[46vh] overflow-y-auto pe-1">
              {days.map((day, dIdx) => (
                <div
                  key={dIdx}
                  className="bg-[#0E131B] border border-[#212937] rounded-2xl p-4 flex flex-col gap-3"
                >
                  <div className="flex items-center gap-2">
                    <GripVertical className="w-4 h-4 text-[#3A4759]" />
                    <input
                      value={day.title}
                      onChange={(e) =>
                        updateDay(dIdx, { title: e.target.value })
                      }
                      placeholder="عنوان روز (مثلاً سینه و پشت‌بازو)"
                      className="flex-1 bg-transparent text-xs font-extrabold text-[#D7FF3E] focus:outline-none"
                    />
                    {days.length > 1 && (
                      <button
                        type="button"
                        onClick={() =>
                          setDays((prev) => prev.filter((_, i) => i !== dIdx))
                        }
                        className="text-[#5B6577] hover:text-[#FF8A8A] transition"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </div>

                  <div className="flex flex-col gap-2">
                    {day.exercises.map((ex, eIdx) => (
                      <div
                        key={eIdx}
                        className="bg-[#141922] border border-[#212937] rounded-xl p-3 flex flex-col gap-2"
                      >
                        <div className="flex items-center gap-2">
                          <ExercisePicker
                            value={ex.name}
                            exercises={library}
                            coachId={viewer.id}
                            onChange={(name, exercise) =>
                              updateExercise(dIdx, eIdx, {
                                name,
                                videoUrl: exercise?.videoUrl || null,
                              })
                            }
                            onCreateExercise={onCreateExercise}
                          />
                          <button
                            type="button"
                            onClick={() =>
                              updateDay(dIdx, {
                                exercises: day.exercises.filter(
                                  (_, i) => i !== eIdx
                                ),
                              })
                            }
                            className="text-[#5B6577] hover:text-[#FF8A8A] transition p-1"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>

                        <div className="grid grid-cols-4 gap-2">
                          <input
                            type="number"
                            min={1}
                            value={ex.sets}
                            onChange={(e) =>
                              updateExercise(dIdx, eIdx, {
                                sets: Number(e.target.value),
                              })
                            }
                            className="bg-[#0E131B] border border-[#262F40] rounded-lg px-2 py-1.5 text-[11px] font-mono text-white text-center focus:border-[#D7FF3E] focus:outline-none"
                            title="تعداد ست"
                          />
                          <input
                            value={ex.reps}
                            onChange={(e) =>
                              updateExercise(dIdx, eIdx, {
                                reps: e.target.value,
                              })
                            }
                            className="bg-[#0E131B] border border-[#262F40] rounded-lg px-2 py-1.5 text-[11px] font-mono text-white text-center focus:border-[#D7FF3E] focus:outline-none"
                            title="تکرار"
                          />
                          <input
                            type="number"
                            value={ex.restSec}
                            onChange={(e) =>
                              updateExercise(dIdx, eIdx, {
                                restSec: Number(e.target.value),
                              })
                            }
                            className="bg-[#0E131B] border border-[#262F40] rounded-lg px-2 py-1.5 text-[11px] font-mono text-white text-center focus:border-[#D7FF3E] focus:outline-none"
                            title="استراحت (ثانیه)"
                          />
                          <input
                            type="number"
                            step="0.5"
                            min="5"
                            max="10"
                            value={ex.rpe}
                            onChange={(e) =>
                              updateExercise(dIdx, eIdx, {
                                rpe: Number(e.target.value),
                              })
                            }
                            className="bg-[#0E131B] border border-[#262F40] rounded-lg px-2 py-1.5 text-[11px] font-mono text-white text-center focus:border-[#D7FF3E] focus:outline-none"
                            title="RPE"
                          />
                        </div>

                        <input
                          value={ex.note}
                          onChange={(e) =>
                            updateExercise(dIdx, eIdx, { note: e.target.value })
                          }
                          placeholder="نکته اجرایی (اختیاری)"
                          className="bg-[#0E131B] border border-[#262F40] rounded-lg px-3 py-1.5 text-[11px] text-[#C7D0DE] placeholder:text-[#5B6577] focus:border-[#D7FF3E] focus:outline-none"
                        />
                      </div>
                    ))}
                  </div>

                  <Button
                    variant="outline"
                    className="!py-1.5 self-start"
                    onClick={() =>
                      updateDay(dIdx, {
                        exercises: [
                          ...day.exercises,
                          {
                            name: "",
                            sets: 3,
                            reps: "10-12",
                            restSec: 90,
                            rpe: 8,
                            note: "",
                          },
                        ],
                      })
                    }
                  >
                    <Plus className="w-3.5 h-3.5" />
                    افزودن حرکت
                  </Button>
                </div>
              ))}
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              className="flex-1"
              onClick={() => {
                setBuilderOpen(false);
                setEditingTemplateId(null);
              }}
            >
              انصراف
            </Button>
            <Button
              className="flex-[2]"
              onClick={handleSaveBuilder}
              disabled={busy || !title.trim() || days.length === 0}
            >
              {editingTemplateId === null ? (
                <Plus className="w-4 h-4" />
              ) : (
                <Save className="w-4 h-4" />
              )}
              {editingTemplateId === null
                ? "ذخیره در پروفایل مربی"
                : "ذخیره تغییرات برنامه"}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
