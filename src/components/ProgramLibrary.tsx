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
  Dumbbell,
  Target,
  Video,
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
  SelectDropdown,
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
import { getExerciseAnimationUrl } from "@/lib/exercise-animations";
import { getExerciseLottieAnimationUrl } from "@/lib/exercise-lottie-animations";
import { LazyLottieExercisePreview } from "./LazyLottieExercisePreview";

type DraftExercise = ProgramTemplateDraftExercise;
type DraftDay = ProgramTemplateDraftDay;

const GOALS = ["عضله‌سازی", "افزایش قدرت", "کاهش وزن", "تناسب اندام عمومی", "آمادگی مسابقه"];
const LEVELS = ["مبتدی", "متوسط", "پیشرفته"];

function getSafeExternalUrl(url?: string | null) {
  if (!url) return null;

  try {
    const parsed = new URL(url);
    return parsed.protocol === "https:" || parsed.protocol === "http:"
      ? parsed.toString()
      : null;
  } catch {
    return null;
  }
}

function getVideoPreview(url?: string | null) {
  if (!url) return null;

  try {
    const parsed = new URL(url);
    if (parsed.protocol !== "https:" && parsed.protocol !== "http:") return null;

    const host = parsed.hostname.toLocaleLowerCase().replace(/^www\./, "");
    let videoId: string | null = null;

    if (host === "youtu.be") {
      videoId = parsed.pathname.split("/").filter(Boolean)[0] || null;
    } else if (host === "youtube.com" || host === "youtube-nocookie.com") {
      videoId =
        parsed.searchParams.get("v") ||
        parsed.pathname.match(/^\/(?:embed|shorts|live)\/([^/?]+)/)?.[1] ||
        null;
    }

    if (videoId && /^[a-zA-Z0-9_-]{6,}$/.test(videoId)) {
      return {
        kind: "embed" as const,
        url: `https://www.youtube-nocookie.com/embed/${videoId}?rel=0`,
      };
    }

    if (host === "vimeo.com" || host === "player.vimeo.com") {
      const vimeoId = parsed.pathname.match(/(?:video\/)?(\d+)/)?.[1];
      if (vimeoId) {
        return { kind: "embed" as const, url: `https://player.vimeo.com/video/${vimeoId}` };
      }
    }

    if (/\.(?:mp4|webm|ogg)$/i.test(parsed.pathname)) {
      return { kind: "file" as const, url: parsed.toString() };
    }
  } catch {
    return null;
  }

  return null;
}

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
  const [activeExerciseSelection, setActiveExerciseSelection] = useState({
    dayIndex: 0,
    exerciseIndex: 0,
  });
  const [previewMode, setPreviewMode] = useState<"motion" | "video">("motion");

  const myTemplates = useMemo(
    () => templates.filter((t) => t.coachId === viewer.id),
    [templates, viewer.id]
  );
  const visibleTemplates = myTemplates.filter((t) => !t.isArchived);
  const archivedTemplates = myTemplates.filter((t) => t.isArchived);
  const activeExercise =
    days[activeExerciseSelection.dayIndex]?.exercises[
      activeExerciseSelection.exerciseIndex
    ] ?? null;
  const activeLibraryExercise = activeExercise
    ? library.find(
        (exercise) =>
          exercise.name.trim().toLocaleLowerCase() ===
          activeExercise.name.trim().toLocaleLowerCase()
      )
    : undefined;
  const activeAnimationUrl = activeExercise
    ? getExerciseAnimationUrl(activeLibraryExercise?.englishName, activeExercise.name)
    : null;
  const activeLottieAnimationUrl = activeExercise
    ? getExerciseLottieAnimationUrl(
        activeLibraryExercise?.englishName,
        activeExercise.name
      )
    : null;
  const activePreviewVideoUrl = activeExercise
    ? activeExercise.videoUrl !== null && activeExercise.videoUrl !== undefined
      ? activeExercise.videoUrl.trim()
      : activeLibraryExercise?.videoUrl ||
        (activeExercise.name.trim()
          ? exerciseVideoSearchUrl(
              activeExercise.name,
              activeLibraryExercise?.englishName
            )
          : "")
    : "";
  const activeVideoPreview = getVideoPreview(activePreviewVideoUrl);
  const activeExternalVideoUrl = getSafeExternalUrl(activePreviewVideoUrl);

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
    setPreviewMode("motion");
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
    setActiveExerciseSelection({ dayIndex: 0, exerciseIndex: 0 });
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
    setActiveExerciseSelection({ dayIndex: 0, exerciseIndex: 0 });
    setPreviewMode("motion");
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
            ? "در چند مرحله، یک برنامهٔ تمرینی حرفه‌ای و اصولی بساز"
            : "مشخصات برنامه، حرکت‌ها و جزئیات اجرایی را تغییر بده"
        }
        extraWide
        topAligned
        headerIcon={<Dumbbell className="h-5 w-5" />}
      >
        <div className="-m-5 flex flex-col">
          <div
            dir="ltr"
            className="grid grid-cols-1 items-stretch gap-4 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)] lg:gap-5"
          >
            <section
              dir="rtl"
              className="flex h-full min-w-0 flex-col gap-4 rounded-3xl border border-[#283345] bg-[radial-gradient(ellipse_at_100%_0%,rgba(215,255,62,0.09),transparent_48%),linear-gradient(145deg,#171F2C,#111720)] p-4 sm:p-5"
            >
              <div className="flex flex-1 flex-col">
                <div className="mb-4 flex items-center gap-3">
                  <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl border border-[#8B78FF]/25 bg-[#8B78FF]/[0.09] text-[#A99BFF]">
                    <Target className="h-5 w-5" />
                  </span>
                  <div className="min-w-0">
                    <div className="text-[10px] font-bold text-[#A99BFF]">اطلاعات برنامه</div>
                    <h4 className="mt-0.5 text-sm font-extrabold text-white">
                      چارچوب تمرین را تنظیم کن
                    </h4>
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <Field label="عنوان برنامه" className="sm:col-span-2">
                    <input
                      value={title}
                      onChange={(event) => setTitle(event.target.value)}
                      placeholder="مثلاً: هایپرتروفی بالاتنه و پایین‌تنه — ۴ روز"
                      className={inputClass}
                    />
                  </Field>

                  <div className="flex flex-col gap-1.5">
                    <span className="text-[11px] font-bold text-[#8C97A8]">
                      هدف برنامه
                    </span>
                    <SelectDropdown
                      value={goal}
                      options={GOALS}
                      onChange={setGoal}
                      ariaLabel="هدف برنامه"
                    />
                  </div>

                  <div className="flex flex-col gap-1.5">
                    <span className="text-[11px] font-bold text-[#8C97A8]">
                      سطح ورزشکار
                    </span>
                    <SelectDropdown
                      value={level}
                      options={LEVELS}
                      onChange={setLevel}
                      ariaLabel="سطح ورزشکار"
                    />
                  </div>

                  <Field label="تعداد هفته">
                    <div className="relative">
                      <input
                        type="number"
                        min={1}
                        max={24}
                        value={weeks}
                        onChange={(event) => setWeeks(Number(event.target.value))}
                        className={`${inputClass} pe-14`}
                      />
                      <span className="pointer-events-none absolute end-3 top-1/2 -translate-y-1/2 text-[10px] font-bold text-[#748095]">
                        هفته
                      </span>
                    </div>
                  </Field>

                  <Field label="روز در هفته">
                    <div className="relative">
                      <input
                        type="number"
                        min={1}
                        max={7}
                        value={daysPerWeek}
                        onChange={(event) => setDaysPerWeek(Number(event.target.value))}
                        className={`${inputClass} pe-14`}
                      />
                      <span className="pointer-events-none absolute end-3 top-1/2 -translate-y-1/2 text-[10px] font-bold text-[#748095]">
                        روز
                      </span>
                    </div>
                  </Field>

                  <Field label="توضیح کوتاه برای ورزشکار" className="sm:col-span-2">
                    <textarea
                      rows={4}
                      value={description}
                      onChange={(event) => setDescription(event.target.value)}
                      placeholder="مثلاً: هر هفته ۲.۵ کیلوگرم به حرکات اصلی اضافه کن."
                      className={`${inputClass} min-h-28 resize-y leading-relaxed`}
                    />
                  </Field>
                </div>

                <div className="mt-4 rounded-2xl border border-[#273244] bg-[#111720]/80 p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-2 text-[10px] font-extrabold text-white">
                      <CalendarDays className="h-3.5 w-3.5 text-[#D7FF3E]" />
                      تقسیم‌بندی روزها
                    </span>
                    <span className="text-[9px] text-[#778397]">{days.length} جلسه</span>
                  </div>
                  <div className="mt-2 grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                    {days.slice(0, 4).map((day, dayIndex) => (
                      <div
                        key={`${day.title}-${dayIndex}`}
                        className="flex min-w-0 items-center justify-between gap-2 rounded-xl bg-[#0D1219] px-3 py-2"
                      >
                        <span className="min-w-0 truncate text-[10px] font-semibold text-[#C6D0DF]">
                          {day.title.trim() || `روز ${dayIndex + 1}`}
                        </span>
                        <span className="shrink-0 text-[9px] text-[#748095]">
                          {day.exercises.length} حرکت
                        </span>
                      </div>
                    ))}
                    {days.length > 4 && (
                      <div className="rounded-xl bg-[#0D1219] px-3 py-2 text-[9px] text-[#748095]">
                        و {days.length - 4} جلسهٔ دیگر
                      </div>
                    )}
                    {days.length === 0 && (
                      <p className="col-span-full text-[10px] text-[#748095]">
                        هنوز روزی اضافه نشده است.
                      </p>
                    )}
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-2">
                <div className="rounded-2xl border border-[#273244] bg-[#141A24] px-2.5 py-2.5">
                  <div className="text-[9px] font-bold text-[#7D899D]">مدت</div>
                  <div className="mt-1 text-sm font-extrabold text-[#D7FF3E]">{weeks} هفته</div>
                </div>
                <div className="rounded-2xl border border-[#273244] bg-[#141A24] px-2.5 py-2.5">
                  <div className="text-[9px] font-bold text-[#7D899D]">جلسه/هفته</div>
                  <div className="mt-1 text-sm font-extrabold text-[#D7FF3E]">{daysPerWeek} روز</div>
                </div>
                <div className="rounded-2xl border border-[#273244] bg-[#141A24] px-2.5 py-2.5">
                  <div className="text-[9px] font-bold text-[#7D899D]">حرکت‌ها</div>
                  <div className="mt-1 text-sm font-extrabold text-[#D7FF3E]">
                    {days.reduce((count, day) => count + day.exercises.length, 0)}
                  </div>
                </div>
              </div>
            </section>

            <aside
              dir="rtl"
              className="flex h-full min-w-0 flex-col gap-3 self-stretch rounded-3xl border border-[#263143] bg-[#0F141C] p-4 sm:p-5"
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-[#D7FF3E] text-[#11150B] shadow-[0_6px_20px_rgba(215,255,62,0.2)]">
                    <Play className="h-5 w-5 fill-current" />
                  </span>
                  <div>
                    <h4 className="text-sm font-extrabold text-white">پیش‌نمایش حرکت</h4>
                    <p className="mt-0.5 max-w-56 truncate text-[10px] text-[#788599]">
                      {activeExercise?.name.trim()
                        ? [
                            activeExercise.name.trim(),
                            activeLibraryExercise?.muscle,
                            days[activeExerciseSelection.dayIndex]?.title.trim(),
                          ]
                            .filter(Boolean)
                            .join(" · ")
                        : "یک حرکت از برنامه انتخاب کن"}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-1 rounded-xl border border-[#293346] bg-[#10151D] p-1">
                  <button
                    type="button"
                    onClick={() => setPreviewMode("motion")}
                    aria-pressed={previewMode === "motion"}
                    className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-2 text-[10px] font-extrabold transition ${
                      previewMode === "motion"
                        ? "bg-[#D7FF3E] text-[#11150B] shadow-[0_4px_12px_rgba(215,255,62,0.16)]"
                        : "text-[#98A5B7] hover:text-white"
                    }`}
                  >
                    <Eye className="h-3.5 w-3.5" />
                    تصویر
                  </button>
                  <button
                    type="button"
                    onClick={() => setPreviewMode("video")}
                    aria-pressed={previewMode === "video"}
                    className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-2 text-[10px] font-extrabold transition ${
                      previewMode === "video"
                        ? "bg-[#8B5CF6] text-white shadow-[0_4px_12px_rgba(139,92,246,0.25)]"
                        : "text-[#98A5B7] hover:text-white"
                    }`}
                  >
                    <Play className="h-3.5 w-3.5 fill-current" />
                    ویدئو
                  </button>
                </div>
              </div>

              {activeExercise?.name.trim() ? (
                <>
                  <div className="overflow-hidden rounded-2xl border border-[#2B3547] bg-[#10151D]">
                    {previewMode === "video" ? (
                      activeVideoPreview?.kind === "embed" ? (
                        <div className="aspect-video bg-black">
                          <iframe
                            src={activeVideoPreview.url}
                            title={`ویدئوی آموزشی ${activeExercise.name}`}
                            className="h-full w-full"
                            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                            referrerPolicy="strict-origin-when-cross-origin"
                            allowFullScreen
                          />
                        </div>
                      ) : activeVideoPreview?.kind === "file" ? (
                        <video
                          controls
                          preload="metadata"
                          src={activeVideoPreview.url}
                          className="aspect-video w-full bg-black object-contain"
                        >
                          مرورگر شما از پخش این ویدئو پشتیبانی نمی‌کند.
                        </video>
                      ) : (
                        <div className="flex aspect-video flex-col items-center justify-center gap-2 bg-[radial-gradient(ellipse_at_50%_0%,rgba(139,120,255,0.16),transparent_60%),linear-gradient(145deg,#151D2A,#0D1219)] px-4 text-center">
                          <span className="flex h-12 w-12 items-center justify-center rounded-2xl border border-[#8B78FF]/25 bg-[#8B78FF]/[0.1] text-[#A99BFF]">
                            <Play className="h-5 w-5 fill-current" />
                          </span>
                          <span className="text-[11px] font-extrabold text-white">ویدئوی حرکت</span>
                          <span className="max-w-56 text-[9px] leading-relaxed text-[#7D899D]">
                            لینک مستقیم یا ویدئوهای آموزشی این حرکت را باز کن.
                          </span>
                          {activeExternalVideoUrl && (
                            <a
                              href={activeExternalVideoUrl}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="mt-1 rounded-lg border border-[#8B78FF]/30 bg-[#8B78FF]/[0.1] px-3 py-2 text-[10px] font-extrabold text-[#C4B8FF] hover:bg-[#8B78FF]/[0.18]"
                            >
                              {activePreviewVideoUrl.includes("youtube.com/results?")
                                ? "جست‌وجوی ویدئو"
                                : "بازکردن لینک"}
                            </a>
                          )}
                        </div>
                      )
                    ) : (
                      <div className="p-2">
                        {activeLottieAnimationUrl ||
                        activeAnimationUrl ||
                        activeLibraryExercise?.instructions ? (
                          <ExerciseGuide
                            exerciseName={activeExercise.name}
                            englishName={activeLibraryExercise?.englishName}
                            instructions={activeLibraryExercise?.instructions}
                            library={library}
                            compact
                          />
                        ) : (
                          <div className="flex aspect-video flex-col items-center justify-center gap-2 rounded-xl border border-dashed border-[#2B3547] bg-[#0E131B] px-4 text-center">
                            <Dumbbell className="h-6 w-6 text-[#647187]" />
                            <span className="text-[10px] font-bold text-[#A8B4C5]">
                              پیش‌نمایش تصویری این حرکت در دسترس نیست
                            </span>
                          </div>
                        )}
                      </div>
                    )}
                  </div>

                  <details className="group rounded-xl border border-[#263143] bg-[#141A24]">
                    <summary className="flex cursor-pointer list-none items-center justify-between gap-2 px-3 py-2.5 text-[10px] font-bold text-[#C5CFDD] marker:hidden">
                      <span className="inline-flex items-center gap-2">
                        <Video className="h-4 w-4 text-[#A99BFF]" />
                        لینک ویدئوی حرکت
                      </span>
                      <span className="ms-auto text-[9px] text-[#748095]">
                        {activeExercise.videoUrl ?? activeLibraryExercise?.videoUrl
                          ? "لینک ثبت شده"
                          : "اختیاری"}
                      </span>
                      <ChevronDown className="h-3.5 w-3.5 shrink-0 text-[#748095] transition-transform group-open:rotate-180" />
                    </summary>
                    <div className="border-t border-[#263143] px-3 pb-3 pt-2">
                      <input
                        type="url"
                        dir="ltr"
                        value={
                          activeExercise.videoUrl ??
                          activeLibraryExercise?.videoUrl ??
                          ""
                        }
                        onChange={(event) =>
                          updateExercise(
                            activeExerciseSelection.dayIndex,
                            activeExerciseSelection.exerciseIndex,
                            { videoUrl: event.target.value }
                          )
                        }
                        placeholder="https://..."
                        className={`${inputClass} !rounded-xl text-xs`}
                        aria-label="لینک ویدئوی حرکت"
                      />
                      <span className="mt-1.5 block text-[9px] leading-relaxed text-[#667287]">
                        لینک مستقیم ویدئو یا نشانی YouTube و Vimeo را وارد کن.
                      </span>
                      {activeExternalVideoUrl && (
                        <a
                          href={activeExternalVideoUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="mt-2 inline-flex items-center gap-1.5 text-[10px] font-bold text-[#B7A9FF] hover:text-white"
                        >
                          <Play className="h-3.5 w-3.5 fill-current" />
                          {activePreviewVideoUrl.includes("youtube.com/results?")
                            ? "جست‌وجوی ویدئو"
                            : "بازکردن لینک"}
                        </a>
                      )}
                    </div>
                  </details>

                  <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                    <Field label="تعداد ست">
                      <input
                        type="number"
                        min={1}
                        value={activeExercise.sets}
                        onChange={(event) =>
                          updateExercise(
                            activeExerciseSelection.dayIndex,
                            activeExerciseSelection.exerciseIndex,
                            { sets: Number(event.target.value) }
                          )
                        }
                        className={`${inputClass} !rounded-xl !px-2 !py-2 text-center text-xs font-mono`}
                        aria-label="تعداد ست"
                      />
                    </Field>
                    <Field label="تعداد تکرار">
                      <input
                        value={activeExercise.reps}
                        onChange={(event) =>
                          updateExercise(
                            activeExerciseSelection.dayIndex,
                            activeExerciseSelection.exerciseIndex,
                            { reps: event.target.value }
                          )
                        }
                        className={`${inputClass} !rounded-xl !px-2 !py-2 text-center text-xs font-mono`}
                        aria-label="تعداد تکرار"
                      />
                    </Field>
                    <Field label="استراحت (ثانیه)">
                      <input
                        type="number"
                        min={0}
                        value={activeExercise.restSec}
                        onChange={(event) =>
                          updateExercise(
                            activeExerciseSelection.dayIndex,
                            activeExerciseSelection.exerciseIndex,
                            { restSec: Number(event.target.value) }
                          )
                        }
                        className={`${inputClass} !rounded-xl !px-2 !py-2 text-center text-xs font-mono`}
                        aria-label="استراحت به ثانیه"
                      />
                    </Field>
                    <Field label="شدت RPE">
                      <input
                        type="number"
                        step="0.5"
                        min="5"
                        max="10"
                        value={activeExercise.rpe}
                        onChange={(event) =>
                          updateExercise(
                            activeExerciseSelection.dayIndex,
                            activeExerciseSelection.exerciseIndex,
                            { rpe: Number(event.target.value) }
                          )
                        }
                        className={`${inputClass} !rounded-xl !px-2 !py-2 text-center text-xs font-mono`}
                        aria-label="شدت RPE"
                      />
                    </Field>
                  </div>

                  <Field label="نکتهٔ اجرایی برای این حرکت">
                    <input
                      value={activeExercise.note}
                      onChange={(event) =>
                        updateExercise(
                          activeExerciseSelection.dayIndex,
                          activeExerciseSelection.exerciseIndex,
                          { note: event.target.value }
                        )
                      }
                      placeholder="مثلاً: مکث کوتاه در پایین حرکت"
                      className={`${inputClass} !rounded-xl text-xs`}
                    />
                  </Field>
                </>
              ) : (
                <div className="flex aspect-video flex-col items-center justify-center rounded-2xl border border-dashed border-[#303B4D] bg-[#131A24] px-5 text-center">
                  <span className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#1C2431] text-[#8591A4]">
                    <Dumbbell className="h-5 w-5" />
                  </span>
                  <span className="text-xs font-extrabold text-white">حرکتی انتخاب نشده</span>
                  <span className="mt-1 max-w-52 text-[10px] leading-relaxed text-[#738096]">
                    یک حرکت اضافه کن تا تصویر، ویدئو و تنظیمات آن را اینجا ببینی.
                  </span>
                </div>
              )}
            </aside>
          </div>

          <section className="flex flex-col gap-4 border-t border-[#263143] bg-[#111720] p-4 sm:p-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <span className="flex h-9 w-9 items-center justify-center rounded-2xl bg-[#D7FF3E]/[0.09] text-[#D7FF3E]">
                  <CalendarDays className="h-4.5 w-4.5" />
                </span>
                <div>
                  <h4 className="text-sm font-extrabold text-white">روزهای تمرینی</h4>
                  <p className="mt-0.5 text-[10px] text-[#788599]">
                    {days.length} روز · {days.reduce((count, day) => count + day.exercises.length, 0)} حرکت
                  </p>
                </div>
              </div>
              <Button
                variant="outline"
                className="!rounded-xl !px-3 !py-2"
                onClick={() => {
                  const newDayIndex = days.length;
                  setDays((previous) => [
                    ...previous,
                    {
                      title: `روز ${previous.length + 1}`,
                      exercises: [
                        {
                          name: "",
                          sets: 3,
                          reps: "10-12",
                          restSec: 90,
                          rpe: 8,
                          note: "",
                          videoUrl: null,
                        },
                      ],
                    },
                  ]);
                  setActiveExerciseSelection({ dayIndex: newDayIndex, exerciseIndex: 0 });
                }}
              >
                <Plus className="h-3.5 w-3.5" />
                افزودن روز
              </Button>
            </div>

            <div className="flex flex-col gap-3">
              {days.map((day, dayIndex) => (
                <article
                  key={dayIndex}
                  className="overflow-visible rounded-2xl border border-[#263143] bg-[#0E131B] shadow-[0_12px_30px_rgba(0,0,0,0.12)]"
                >
                  <div className="flex items-center gap-2 border-b border-[#222C3B] px-3 py-3 sm:px-4">
                    <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl border border-[#D7FF3E]/20 bg-[#D7FF3E]/[0.08] text-[#D7FF3E]">
                      <GripVertical className="h-4 w-4" />
                    </span>
                    <span className="shrink-0 text-[10px] font-extrabold text-[#D7FF3E]">
                      روز {String(dayIndex + 1).padStart(2, "0")}
                    </span>
                    <input
                      value={day.title}
                      onChange={(event) =>
                        updateDay(dayIndex, { title: event.target.value })
                      }
                      placeholder="عنوان روز (مثلاً سینه و پشت‌بازو)"
                      aria-label={`عنوان روز ${dayIndex + 1}`}
                      className="min-w-0 flex-1 bg-transparent text-xs font-extrabold text-white placeholder:text-[#606D80] focus:outline-none focus:text-[#D7FF3E]"
                    />
                    <span className="hidden shrink-0 rounded-full bg-[#151C27] px-2 py-1 text-[9px] font-bold text-[#7E899A] sm:inline-flex">
                      {day.exercises.length} حرکت
                    </span>
                    {days.length > 1 && (
                      <button
                        type="button"
                        onClick={() => {
                          setDays((previous) =>
                            previous.filter((_, index) => index !== dayIndex)
                          );
                          setActiveExerciseSelection((current) => {
                            if (current.dayIndex === dayIndex) {
                              return {
                                dayIndex: Math.min(dayIndex, days.length - 2),
                                exerciseIndex: 0,
                              };
                            }
                            return current.dayIndex > dayIndex
                              ? { ...current, dayIndex: current.dayIndex - 1 }
                              : current;
                          });
                        }}
                        aria-label={`حذف روز ${dayIndex + 1}`}
                        className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl text-[#69768A] transition hover:bg-[#FF5C5C]/10 hover:text-[#FF8A8A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FF8A8A]/50"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    )}
                  </div>

                  <div className="flex flex-col gap-2.5 p-3 sm:p-4">
                    {day.exercises.map((exercise, exerciseIndex) => {
                      const isActive =
                        activeExerciseSelection.dayIndex === dayIndex &&
                        activeExerciseSelection.exerciseIndex === exerciseIndex;
                      const exerciseLibraryItem = library.find(
                        (item) =>
                          item.name.trim().toLocaleLowerCase() ===
                          exercise.name.trim().toLocaleLowerCase()
                      );
                      const animationUrl = getExerciseAnimationUrl(
                        exerciseLibraryItem?.englishName,
                        exercise.name
                      );
                      const lottieAnimationUrl = getExerciseLottieAnimationUrl(
                        exerciseLibraryItem?.englishName,
                        exercise.name
                      );

                      return (
                        <div
                          key={exerciseIndex}
                          dir="ltr"
                          className={`flex min-w-0 items-center gap-2 rounded-2xl border p-2.5 transition sm:gap-3 sm:p-3 ${
                            isActive
                              ? "border-[#D7FF3E]/55 bg-[#D7FF3E]/[0.035] shadow-[0_0_0_1px_rgba(215,255,62,0.06)]"
                              : "border-[#252F3E] bg-[#141A24] hover:border-[#354257]"
                          }`}
                        >
                          <span
                            className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full border text-[10px] font-extrabold ${
                              isActive
                                ? "border-[#D7FF3E] bg-[#D7FF3E] text-[#10150A]"
                                : "border-[#465267] bg-[#111720] text-[#A7B4C6]"
                            }`}
                          >
                            {exerciseIndex + 1}
                          </span>
                          {exercise.name.trim() && (
                            <div className="relative flex h-14 w-16 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-[#2B3547] bg-[#0E131B] sm:h-16 sm:w-20">
                              {lottieAnimationUrl ? (
                                <LazyLottieExercisePreview
                                  src={lottieAnimationUrl}
                                  fallbackSrc={animationUrl}
                                  alt={`پیش‌نمایش ${exercise.name}`}
                                />
                              ) : animationUrl ? (
                                // eslint-disable-next-line @next/next/no-img-element
                                <img
                                  src={animationUrl}
                                  alt={`پیش‌نمایش ${exercise.name}`}
                                  className="h-full w-full object-contain"
                                  loading="lazy"
                                />
                              ) : (
                                <Dumbbell className="h-5 w-5 text-[#69768A]" />
                              )}
                            </div>
                          )}
                          {isActive ? (
                            <div dir="rtl" className="min-w-0 flex-1">
                              <ExercisePicker
                                value={exercise.name}
                                exercises={library}
                                coachId={viewer.id}
                                videoUrl={exercise.videoUrl}
                                showGuide={false}
                                autoOpen={!exercise.name.trim()}
                                onChange={(name, selectedExercise) => {
                                  setActiveExerciseSelection({ dayIndex, exerciseIndex });
                                  updateExercise(dayIndex, exerciseIndex, {
                                    name,
                                    videoUrl: selectedExercise?.videoUrl || null,
                                  });
                                }}
                                onCreateExercise={onCreateExercise}
                              />
                            </div>
                          ) : (
                            <button
                              type="button"
                              dir="rtl"
                              onClick={() =>
                                setActiveExerciseSelection({ dayIndex, exerciseIndex })
                              }
                              aria-pressed={isActive}
                              className="min-w-0 flex-1 text-start focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D7FF3E]/40"
                            >
                              <span className="block truncate text-xs font-extrabold text-white">
                                {exercise.name.trim() || "حرکت جدید — برای انتخاب کلیک کن"}
                              </span>
                              <span className="mt-1 block truncate text-[10px] text-[#8895A8]">
                                {exercise.sets} ست <span className="text-[#526075">·</span> {exercise.reps || "—"} تکرار <span className="text-[#526075">·</span> {exercise.restSec} ثانیه استراحت
                              </span>
                              {exercise.note && (
                                <span className="mt-1 block truncate text-[9px] text-[#68768B]">
                                  نکته: {exercise.note}
                                </span>
                              )}
                            </button>
                          )}
                          <div className="flex shrink-0 items-center gap-1">
                            {exercise.name.trim() && !isActive && (
                              <button
                                type="button"
                                onClick={() =>
                                  setActiveExerciseSelection({ dayIndex, exerciseIndex })
                                }
                                aria-label={`ویرایش تنظیمات حرکت ${exerciseIndex + 1}`}
                                className="inline-flex h-8 items-center justify-center gap-1 rounded-lg border border-[#2E394B] bg-[#1A2230] px-2 text-[9px] font-extrabold text-[#C1CAD7] transition hover:border-[#D7FF3E]/35 hover:text-[#D7FF3E] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D7FF3E]/40 sm:px-2.5"
                              >
                                <Pencil className="h-3 w-3" />
                                <span className="hidden sm:inline">ویرایش</span>
                              </button>
                            )}
                            <button
                              type="button"
                              onClick={() => {
                                setDays((previous) =>
                                  previous.map((currentDay, currentDayIndex) =>
                                    currentDayIndex === dayIndex
                                      ? {
                                          ...currentDay,
                                          exercises: currentDay.exercises.filter(
                                            (_, index) => index !== exerciseIndex
                                          ),
                                        }
                                      : currentDay
                                  )
                                );
                                setActiveExerciseSelection((current) => {
                                  if (current.dayIndex !== dayIndex) return current;
                                  if (current.exerciseIndex === exerciseIndex) {
                                    return {
                                      ...current,
                                      exerciseIndex: Math.max(0, exerciseIndex - 1),
                                    };
                                  }
                                  return current.exerciseIndex > exerciseIndex
                                    ? {
                                        ...current,
                                        exerciseIndex: current.exerciseIndex - 1,
                                      }
                                    : current;
                                });
                              }}
                              aria-label={`حذف حرکت ${exerciseIndex + 1} از ${day.title}`}
                              className="flex h-8 w-8 items-center justify-center rounded-lg text-[#69768A] transition hover:bg-[#FF5C5C]/10 hover:text-[#FF8A8A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FF8A8A]/50"
                            >
                              <Trash2 className="h-4 w-4" />
                            </button>
                          </div>
                        </div>
                      );
                    })}

                    {day.exercises.length === 0 && (
                      <div className="rounded-xl border border-dashed border-[#303B4D] px-4 py-5 text-center text-[11px] text-[#758196]">
                        هنوز حرکتی برای این روز اضافه نشده است.
                      </div>
                    )}

                    <Button
                      variant="outline"
                      className="w-full !rounded-xl !py-2.5"
                      onClick={() => {
                        const newExerciseIndex = day.exercises.length;
                        setDays((previous) =>
                          previous.map((currentDay, currentDayIndex) =>
                            currentDayIndex === dayIndex
                              ? {
                                  ...currentDay,
                                  exercises: [
                                    ...currentDay.exercises,
                                    {
                                      name: "",
                                      sets: 3,
                                      reps: "10-12",
                                      restSec: 90,
                                      rpe: 8,
                                      note: "",
                                      videoUrl: null,
                                    },
                                  ],
                                }
                              : currentDay
                          )
                        );
                        setActiveExerciseSelection({
                          dayIndex,
                          exerciseIndex: newExerciseIndex,
                        });
                      }}
                    >
                      <Plus className="h-3.5 w-3.5" />
                      افزودن حرکت جدید
                    </Button>
                  </div>
                </article>
              ))}
            </div>
          </section>

          <div className="sticky bottom-0 z-20 border-t border-[#273244] bg-[#111720]/95 px-4 py-3 backdrop-blur-xl sm:px-6">
            <div
              dir="ltr"
              className="grid w-full grid-cols-2 items-center gap-2 sm:grid-cols-[1fr_auto_1fr]"
            >
              <Button
                variant="ghost"
                className="w-full !rounded-xl sm:w-auto sm:justify-self-start"
                onClick={() => {
                  setBuilderOpen(false);
                  setEditingTemplateId(null);
                }}
              >
                انصراف
              </Button>
              <div className="hidden text-center text-[10px] text-[#718096] sm:block">
                تغییرات پس از ذخیره در کتابخانهٔ برنامه‌های تو ثبت می‌شود.
              </div>
              <Button
                className="w-full !rounded-xl sm:w-auto sm:justify-self-end"
                onClick={handleSaveBuilder}
                disabled={busy || !title.trim() || days.length === 0}
              >
                {editingTemplateId === null ? (
                  <Plus className="h-4 w-4" />
                ) : (
                  <Save className="h-4 w-4" />
                )}
                {editingTemplateId === null
                  ? "ذخیره در پروفایل مربی"
                  : "ذخیره تغییرات برنامه"}
              </Button>
            </div>
          </div>
        </div>
      </Modal>
    </div>
  );
}
