"use client";

import React, { useMemo, useState } from "react";
import { Search, Dumbbell, Sparkles, RotateCcw } from "lucide-react";
import { EXERCISE_ANIMATIONS, EXERCISE_CATEGORIES } from "@/lib/exercise-animations";
import { EXERCISE_ILLUSTRATIONS } from "@/lib/exercise-illustrations";
import { ExerciseMuscleLegend, ExercisePreview } from "@/components/ExercisePreview";

const CC0_ILLUSTRATION_COUNT = EXERCISE_ILLUSTRATIONS.filter(
  (illustration) => illustration.source !== "repdb"
).length;
const REPDB_ILLUSTRATION_COUNT = EXERCISE_ILLUSTRATIONS.filter(
  (illustration) => illustration.source === "repdb"
).length;

export default function ExercisesGalleryPage() {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState<string>("همه");

  const filtered = useMemo(() => {
    const q = query.trim().toLocaleLowerCase();
    return EXERCISE_ANIMATIONS.filter((item) => {
      if (category !== "همه" && item.category !== category) return false;
      if (!q) return true;
      return (
        item.name.includes(query.trim()) ||
        item.englishName.toLocaleLowerCase().includes(q) ||
        item.muscle.includes(query.trim()) ||
        item.equipment.includes(query.trim())
      );
    });
  }, [query, category]);

  return (
    <main className="min-h-screen bg-[#0B0E14] px-4 py-6 text-white sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl">
        <header className="rounded-2xl border border-[#232D3E] bg-[#101620] p-5 sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-[#D7FF3E]/25 bg-[#D7FF3E]/10 px-3 py-1 text-xs font-bold text-[#D7FF3E]">
                <Sparkles className="h-3.5 w-3.5" />
                {CC0_ILLUSTRATION_COUNT.toLocaleString("fa-IR")} حرکت CC0 · {REPDB_ILLUSTRATION_COUNT.toLocaleString("fa-IR")} حرکت RepDB
              </div>
              <h1 className="text-xl font-extrabold sm:text-2xl">کتابخانهٔ حرکات و عضلات هدف</h1>
              <p className="mt-2 text-sm leading-relaxed text-[#A9B6C8]">
                در حرکت‌های چندفریمی، وضعیت‌ها به‌آرامی جابه‌جا می‌شوند؛ دکمهٔ «نمای عضلات» تصویر سه‌بعدی محلی با عضلات هدفِ زرد را نشان می‌دهد.
              </p>
              <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[10px] leading-relaxed text-[#738096]">
                <span>
                  تصاویر CC0 با هوش مصنوعی ساخته شده‌اند و تأیید تخصصی نشده‌اند؛ برای یادگیری فرم، از راهنمای مربی استفاده کن.
                </span>
                <a
                  href="https://repdb.co"
                  target="_blank"
                  rel="nofollow noreferrer"
                  className="font-bold text-[#72D8FF] underline decoration-[#72D8FF]/40 underline-offset-2 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#72D8FF]"
                >
                  Exercise data by RepDB (repdb.co)
                </a>
              </div>
            </div>
            <div className="rounded-xl border border-[#263143] bg-[#0B111A] px-4 py-3 text-center">
              <div className="text-2xl font-extrabold text-[#D7FF3E]">{filtered.length.toLocaleString("fa-IR")}</div>
              <div className="text-xs text-[#8F9EB2]">از {EXERCISE_ANIMATIONS.length.toLocaleString("fa-IR")} حرکت</div>
            </div>
          </div>

          <div className="mt-5 flex items-center gap-3 rounded-xl border border-[#2A3648] bg-[#0B1018] px-4 py-3">
            <Search className="h-5 w-5 shrink-0 text-[#8F9EB2]" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="جستجوی نام حرکت (فارسی یا انگلیسی)، عضله یا وسیله..."
              className="w-full bg-transparent text-sm text-white outline-none placeholder:text-[#64748B]"
            />
            {(query || category !== "همه") && (
              <button
                type="button"
                onClick={() => {
                  setQuery("");
                  setCategory("همه");
                }}
                className="inline-flex items-center gap-1 text-xs font-bold text-[#D7FF3E] hover:underline"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                پاک کردن
              </button>
            )}
          </div>

          <div className="mt-4 flex flex-wrap gap-2">
            {["همه", ...EXERCISE_CATEGORIES].map((cat) => {
              const active = category === cat;
              return (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setCategory(cat)}
                  className={
                    active
                      ? "rounded-full border border-[#D7FF3E] bg-[#D7FF3E] px-3 py-1.5 text-xs font-bold text-[#0B0E14]"
                      : "rounded-full border border-[#2A3648] bg-[#141C28] px-3 py-1.5 text-xs font-medium text-[#C1CBDA] hover:border-[#D7FF3E]/50"
                  }
                >
                  {cat}
                </button>
              );
            })}
          </div>
        </header>

        {filtered.length === 0 ? (
          <div className="mt-8 rounded-2xl border border-[#232D3E] bg-[#101620] p-10 text-center text-sm text-[#A9B6C8]">
            حرکتی با این مشخصات پیدا نشد.
          </div>
        ) : (
          <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {filtered.map((item) => (
              <article
                key={item.index}
                className="overflow-hidden rounded-2xl border border-[#232D3E] bg-[#101620] shadow-lg shadow-black/20 transition hover:border-[#D7FF3E]/40"
              >
                <div className="relative aspect-[5/4] overflow-hidden bg-[#121822]">
                  <ExercisePreview
                    exerciseName={item.name}
                    englishName={item.englishName}
                    fallbackSrc={item.url}
                    alt={`حرکت ${item.name}`}
                  />
                  <span className="absolute right-3 top-3 z-10 rounded-lg bg-[#0B1018]/85 px-2 py-0.5 text-[11px] font-bold text-[#D7FF3E] backdrop-blur">
                    #{(item.index + 1).toLocaleString("fa-IR")}
                  </span>
                  <span className="absolute left-3 top-3 rounded-lg border border-[#D7FF3E]/20 bg-[#0B1018]/85 px-2 py-0.5 text-[10px] font-bold text-[#D7FF3E] backdrop-blur">
                    {item.muscle}
                  </span>
                </div>
                <div className="p-3.5">
                  <h2 className="text-sm font-extrabold text-white">{item.name}</h2>
                  <p dir="ltr" className="mt-1 text-right text-[11px] font-medium text-[#8F9EB2]">
                    {item.englishName}
                  </p>
                  <ExerciseMuscleLegend
                    exerciseName={item.name}
                    englishName={item.englishName}
                    compact
                  />
                  <div className="mt-2.5 inline-flex items-center gap-1.5 rounded-lg bg-[#182130] px-2 py-1 text-[11px] text-[#B8C4D4]">
                    <Dumbbell className="h-3 w-3 text-[#72D8FF]" />
                    {item.equipment}
                  </div>
                  {item.instructions && (
                    <p className="mt-2.5 text-[11px] leading-relaxed text-[#9AA8BC]">{item.instructions}</p>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </main>
  );
}
