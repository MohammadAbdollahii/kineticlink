"use client";

import React, { useEffect, useMemo, useState } from "react";
import { Library, LoaderCircle, Play, Plus, Search, X } from "lucide-react";
import { Field, inputClass } from "./ui";
import { exerciseVideoSearchUrl } from "@/lib/exercise-utils";
import { ExerciseGuide } from "./ExerciseGuide";
import type { LibraryExercise, NewLibraryExercise } from "@/lib/types";

export function ExercisePicker({
  value,
  exercises,
  coachId,
  onChange,
  onCreateExercise,
  videoUrl,
  showGuide = true,
  autoOpen = false,
}: {
  value: string;
  exercises: LibraryExercise[];
  coachId: number;
  onChange: (name: string, exercise: LibraryExercise | null) => void;
  onCreateExercise: (payload: NewLibraryExercise) => Promise<LibraryExercise>;
  videoUrl?: string | null;
  showGuide?: boolean;
  autoOpen?: boolean;
}) {
  const [open, setOpen] = useState(autoOpen);
  const [query, setQuery] = useState("");
  const [muscleFilter, setMuscleFilter] = useState("همه عضلات");
  const [customOpen, setCustomOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [customExercise, setCustomExercise] = useState<NewLibraryExercise>({
    name: "",
    englishName: "",
    muscle: "",
    equipment: "",
    videoUrl: "",
    instructions: "",
  });

  const availableExercises = useMemo(
    () => [
      ...exercises.filter((exercise) => exercise.coachId === coachId),
      ...exercises.filter((exercise) => exercise.coachId === null),
    ],
    [exercises, coachId]
  );
  const muscleGroups = useMemo(
    () => ["همه عضلات", ...Array.from(new Set(availableExercises.map((exercise) => exercise.muscle)))],
    [availableExercises]
  );
  const filteredExercises = useMemo(() => {
    const normalizedQuery = query.trim().toLocaleLowerCase();
    return availableExercises.filter((exercise) => {
      if (muscleFilter !== "همه عضلات" && exercise.muscle !== muscleFilter) return false;
      if (!normalizedQuery) return true;
      const searchable = [
        exercise.name,
        exercise.englishName || "",
        exercise.muscle,
        exercise.equipment,
      ].join(" ").toLocaleLowerCase();
      return searchable.includes(normalizedQuery);
    });
  }, [availableExercises, muscleFilter, query]);

  const selectedExercise = availableExercises.find(
    (exercise) => exercise.name.toLocaleLowerCase() === value.trim().toLocaleLowerCase()
  );
  const demoUrl =
    videoUrl !== null && videoUrl !== undefined
      ? videoUrl.trim()
      : selectedExercise?.videoUrl ||
        (value.trim()
          ? exerciseVideoSearchUrl(value, selectedExercise?.englishName)
          : "");
  const isSearchVideo = demoUrl.includes("youtube.com/results?");

  const openPicker = () => {
    setQuery("");
    setMuscleFilter("همه عضلات");
    setCustomOpen(false);
    setError("");
    setOpen((current) => !current);
  };

  const beginCustomExercise = () => {
    setCustomExercise({
      name: value.trim() || query.trim(),
      englishName: "",
      muscle: muscleFilter === "همه عضلات" ? "" : muscleFilter,
      equipment: "",
      videoUrl: "",
      instructions: "",
    });
    setError("");
    setCustomOpen(true);
  };

  const saveCustomExercise = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!customExercise.name?.trim() || !customExercise.muscle?.trim() || !customExercise.equipment?.trim()) {
      setError("نام حرکت، عضله هدف و وسیلهٔ موردنیاز را وارد کن.");
      return;
    }

    setSaving(true);
    setError("");
    try {
      const created = await onCreateExercise({
        name: customExercise.name.trim(),
        englishName: customExercise.englishName?.trim() || undefined,
        muscle: customExercise.muscle.trim(),
        equipment: customExercise.equipment.trim(),
        videoUrl: customExercise.videoUrl?.trim() || undefined,
        instructions: customExercise.instructions?.trim() || undefined,
      });
      onChange(created.name, created);
      setOpen(false);
      setCustomOpen(false);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "ذخیرهٔ حرکت ناموفق بود.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="flex flex-col gap-2 min-w-0 flex-1">
      <div className="flex items-center gap-2">
        <input
          value={value}
          onChange={(event) => {
            const nextValue = event.target.value;
            if (!nextValue.trim()) {
              setQuery("");
              setMuscleFilter("همه عضلات");
              setCustomOpen(false);
              setError("");
              setOpen(true);
            }
            onChange(nextValue, null);
          }}
          placeholder="نام حرکت"
          aria-label="نام حرکت"
          className="flex-1 min-w-0 bg-[#0E131B] border border-[#262F40] rounded-lg px-3 py-2 text-xs text-white placeholder:text-[#5B6577] focus:border-[#D7FF3E] focus:outline-none"
        />
        <button
          type="button"
          onClick={openPicker}
          aria-expanded={open}
          className={`shrink-0 inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-2 text-[11px] font-bold transition ${
            open
              ? "border-[#D7FF3E]/60 bg-[#D7FF3E]/10 text-[#D7FF3E]"
              : "border-[#2B3547] bg-[#1B2230] text-[#C7D0DE] hover:border-[#D7FF3E]/50 hover:text-[#D7FF3E]"
          }`}
        >
          <Library className="w-3.5 h-3.5" />
          انتخاب حرکت
        </button>
        {demoUrl && (
          <a
            href={demoUrl}
            target="_blank"
            rel="noopener noreferrer"
            title={isSearchVideo ? "جست‌وجوی ویدئوی آموزشی در YouTube" : "مشاهده ویدئوی حرکت"}
            className="shrink-0 inline-flex items-center gap-1 rounded-lg border border-[#D7FF3E]/30 bg-[#D7FF3E]/10 px-2.5 py-2 text-[11px] font-bold text-[#D7FF3E] hover:bg-[#D7FF3E]/20 transition"
          >
            <Play className="w-3.5 h-3.5 fill-current" />
            ویدئو
          </a>
        )}
      </div>

      {showGuide && selectedExercise && (
        <ExerciseGuide
          exerciseName={selectedExercise.name}
          englishName={selectedExercise.englishName}
          instructions={selectedExercise.instructions}
        />
      )}

      {open && (
        <div className="rounded-xl border border-[#2B3547] bg-[#10151D] p-3 flex flex-col gap-3">
          <div className="grid grid-cols-1 sm:grid-cols-[1fr_auto] gap-2">
            <div className="relative">
              <Search className="absolute start-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[#6B7688]" />
              <input
                autoFocus
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="جست‌وجوی فارسی یا انگلیسی، عضله یا وسیله..."
                className={`${inputClass} ps-9`}
              />
            </div>
            <select
              value={muscleFilter}
              onChange={(event) => setMuscleFilter(event.target.value)}
              className={`${inputClass} sm:w-52`}
              aria-label="فیلتر عضله"
            >
              {muscleGroups.map((muscle) => (
                <option key={muscle} value={muscle}>{muscle}</option>
              ))}
            </select>
          </div>

          <div className="flex items-center justify-between gap-2 text-[10px] text-[#7E899A]">
            <span>{filteredExercises.length} حرکت قابل انتخاب</span>
            <button
              type="button"
              onClick={() => setOpen(false)}
              className="inline-flex items-center gap-1 hover:text-white transition"
            >
              <X className="w-3.5 h-3.5" />
              بستن
            </button>
          </div>

          <div className="max-h-64 overflow-y-auto flex flex-col gap-1.5 pe-1">
            {filteredExercises.map((exercise) => {
              const videoUrl = exercise.videoUrl || exerciseVideoSearchUrl(exercise.name, exercise.englishName);
              const searchVideo = videoUrl.includes("youtube.com/results?");
              return (
                <div
                  key={exercise.id}
                  className="flex items-center gap-2 rounded-xl border border-[#212937] bg-[#141922] p-2 hover:border-[#39465B] transition"
                >
                  <button
                    type="button"
                    onClick={() => {
                      onChange(exercise.name, exercise);
                      setOpen(false);
                    }}
                    className="flex-1 min-w-0 text-start"
                  >
                    <span className="block text-xs font-extrabold text-white truncate">{exercise.name}</span>
                    <span className="block text-[10px] text-[#8390A2] truncate">
                      {[exercise.englishName, exercise.muscle, exercise.equipment].filter(Boolean).join(" · ")}
                    </span>
                    {exercise.instructions && (
                      <span className="block text-[10px] text-[#657185] mt-1 line-clamp-1">{exercise.instructions}</span>
                    )}
                  </button>
                  <a
                    href={videoUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    title={searchVideo ? "جست‌وجوی ویدئوهای آموزشی" : "مشاهده ویدئوی حرکت"}
                    onClick={(event) => event.stopPropagation()}
                    className="shrink-0 inline-flex items-center gap-1 rounded-lg bg-[#D7FF3E]/10 px-2.5 py-2 text-[10px] font-bold text-[#D7FF3E] hover:bg-[#D7FF3E]/20 transition"
                  >
                    <Play className="w-3.5 h-3.5 fill-current" />
                    ویدئو
                  </a>
                </div>
              );
            })}
            {filteredExercises.length === 0 && (
              <div className="rounded-xl border border-dashed border-[#2B3547] p-4 text-center text-xs text-[#7E899A]">
                حرکتی پیدا نشد؛ می‌توانی آن را به کتابخانهٔ شخصی‌ات اضافه کنی.
              </div>
            )}
          </div>

          <button
            type="button"
            onClick={beginCustomExercise}
            className="self-start inline-flex items-center gap-2 rounded-xl border border-[#D7FF3E]/35 bg-[#D7FF3E]/10 px-3 py-2 text-[11px] font-extrabold text-[#D7FF3E] hover:bg-[#D7FF3E]/15 transition"
          >
            <Plus className="w-3.5 h-3.5" />
            افزودن حرکت جدید به کتابخانهٔ من
          </button>

          {customOpen && (
            <form onSubmit={saveCustomExercise} className="rounded-xl border border-[#2B3547] bg-[#141922] p-3 flex flex-col gap-3">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <div className="text-xs font-extrabold text-white">حرکت اختصاصی مربی</div>
                  <div className="text-[10px] text-[#7E899A] mt-0.5">اگر لینک ویدئو نگذاری، جست‌وجوی آموزشی YouTube ساخته می‌شود.</div>
                </div>
                <button type="button" onClick={() => setCustomOpen(false)} className="text-[#778397] hover:text-white" aria-label="بستن فرم">
                  <X className="w-4 h-4" />
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <Field label="نام حرکت">
                  <input
                    required
                    maxLength={120}
                    value={customExercise.name || ""}
                    onChange={(event) => setCustomExercise((current) => ({ ...current, name: event.target.value }))}
                    className={inputClass}
                    placeholder="مثلاً پرس سینه با کش"
                  />
                </Field>
                <Field label="نام انگلیسی (اختیاری)">
                  <input
                    maxLength={120}
                    value={customExercise.englishName || ""}
                    onChange={(event) => setCustomExercise((current) => ({ ...current, englishName: event.target.value }))}
                    className={inputClass}
                    placeholder="Band Chest Press"
                    dir="ltr"
                  />
                </Field>
                <Field label="عضله یا گروه حرکتی">
                  <input
                    required
                    maxLength={80}
                    value={customExercise.muscle || ""}
                    onChange={(event) => setCustomExercise((current) => ({ ...current, muscle: event.target.value }))}
                    className={inputClass}
                    placeholder="مثلاً سینه"
                  />
                </Field>
                <Field label="تجهیزات">
                  <input
                    required
                    maxLength={120}
                    value={customExercise.equipment || ""}
                    onChange={(event) => setCustomExercise((current) => ({ ...current, equipment: event.target.value }))}
                    className={inputClass}
                    placeholder="مثلاً کش مقاومتی"
                  />
                </Field>
                <Field label="لینک مستقیم ویدئو (اختیاری)" className="sm:col-span-2">
                  <input
                    type="url"
                    maxLength={1000}
                    value={customExercise.videoUrl || ""}
                    onChange={(event) => setCustomExercise((current) => ({ ...current, videoUrl: event.target.value }))}
                    className={`${inputClass} font-mono text-xs`}
                    placeholder="https://www.youtube.com/watch?v=..."
                    dir="ltr"
                  />
                </Field>
                <Field label="نکتهٔ اجرای حرکت (اختیاری)" className="sm:col-span-2">
                  <textarea
                    rows={2}
                    maxLength={1000}
                    value={customExercise.instructions || ""}
                    onChange={(event) => setCustomExercise((current) => ({ ...current, instructions: event.target.value }))}
                    className={inputClass}
                    placeholder="نکتهٔ کوتاه برای اجرای ایمن و صحیح..."
                  />
                </Field>
              </div>

              {error && <p role="alert" className="text-xs font-bold text-[#FF8A8A]">{error}</p>}
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setCustomOpen(false)}
                  className="rounded-xl px-3 py-2 text-xs font-bold text-[#9AA6B8] hover:bg-[#1B2230] transition"
                >
                  انصراف
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex items-center gap-2 rounded-xl bg-[#D7FF3E] px-4 py-2 text-xs font-extrabold text-[#0B0E14] disabled:opacity-50"
                >
                  {saving ? <LoaderCircle className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
                  ذخیره در کتابخانهٔ شخصی
                </button>
              </div>
            </form>
          )}
        </div>
      )}
    </div>
  );
}
