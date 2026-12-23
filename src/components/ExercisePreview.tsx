"use client";

import { useEffect, useState } from "react";
import { getExerciseIllustration, getMuscleLabel } from "@/lib/exercise-illustrations";

const FRAME_HOLD_MS = 1250;

function getFrameLabel(position: string) {
  const labels: Record<string, string> = {
    start: "شروع",
    end: "پایان",
    mid: "میانی",
    peak: "اوج",
    main: "نمونه",
  };
  return labels[position] || position;
}

type ExercisePreviewProps = {
  exerciseName: string;
  englishName?: string | null;
  fallbackSrc?: string | null;
  alt: string;
  showToggle?: boolean;
  showAttribution?: boolean;
};

export function ExercisePreview({
  exerciseName,
  englishName,
  fallbackSrc,
  alt,
  showToggle = true,
  showAttribution = true,
}: ExercisePreviewProps) {
  const illustration = getExerciseIllustration(englishName, exerciseName);
  const [viewState, setViewState] = useState<{ key: string; view: "dataset" | "muscles" }>({
    key: "",
    view: "dataset",
  });
  const [frameState, setFrameState] = useState<{ key: string; index: number }>({
    key: "",
    index: 0,
  });
  const frames = illustration?.frames ?? [];
  const animationKey = illustration?.englishName ?? englishName ?? exerciseName;
  const view = viewState.key === animationKey ? viewState.view : "dataset";
  const frameIndex = frameState.key === animationKey ? frameState.index : 0;
  const showingDataset = Boolean(illustration && view === "dataset");
  const canToggleView = Boolean(showToggle && illustration && fallbackSrc);

  useEffect(() => {
    if (!showingDataset || frames.length < 2) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    const timer = window.setInterval(() => {
      setFrameState((current) => {
        const currentIndex = current.key === animationKey ? current.index : 0;
        return { key: animationKey, index: (currentIndex + 1) % frames.length };
      });
    }, FRAME_HOLD_MS);

    return () => window.clearInterval(timer);
  }, [animationKey, showingDataset, frames.length]);

  return (
    <div className="absolute inset-0">
      {showingDataset ? (
        frames.map((frame, index) => (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            key={frame.src}
            src={frame.src}
            alt={index === frameIndex ? `${alt}، وضعیت ${getFrameLabel(frame.position)}` : ""}
            aria-hidden={index !== frameIndex}
            loading="lazy"
            decoding="async"
            className={`absolute inset-0 h-full w-full bg-[#121822] object-contain transition-opacity duration-300 motion-reduce:transition-none ${
              index === frameIndex ? "opacity-100" : "opacity-0"
            }`}
          />
        ))
      ) : fallbackSrc ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={fallbackSrc}
          alt={`${alt}، نمایش عضلات هدف با رنگ زرد`}
          loading="lazy"
          decoding="async"
          className="absolute inset-0 h-full w-full bg-[#121822] object-contain"
        />
      ) : (
        <div className="absolute inset-0 flex items-center justify-center text-center text-xs text-[#8F9EB2]">
          تصویری برای این حرکت موجود نیست.
        </div>
      )}

      {showAttribution && showingDataset && illustration?.source === "repdb" && (
        <a
          href="https://repdb.co"
          target="_blank"
          rel="nofollow noreferrer"
          className="absolute bottom-2 right-2 z-10 max-w-[calc(100%-5.5rem)] rounded-lg border border-white/15 bg-[#0B1018]/90 px-2 py-1 text-[8px] font-bold leading-3 text-white shadow-lg backdrop-blur transition hover:border-[#72D8FF]/60 hover:text-[#72D8FF] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#72D8FF]"
        >
          Exercise data by RepDB (repdb.co)
        </a>
      )}

      {canToggleView && (
        <button
          type="button"
          onClick={() =>
            setViewState((current) => {
              const currentView = current.key === animationKey ? current.view : "dataset";
              return {
                key: animationKey,
                view: currentView === "dataset" ? "muscles" : "dataset",
              };
            })
          }
          aria-label={
            view === "dataset"
              ? "نمایش تصویر سه‌بعدی با هایلایت عضلات"
              : illustration?.source === "repdb"
                ? "بازگشت به تصاویر RepDB"
                : "بازگشت به فریم‌های حرکتی CC0"
          }
          className="absolute bottom-2 left-2 z-10 rounded-lg border border-white/15 bg-[#0B1018]/90 px-2.5 py-1.5 text-[10px] font-extrabold text-white shadow-lg backdrop-blur transition hover:border-[#D7FF3E]/50 hover:text-[#D7FF3E] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D7FF3E]"
        >
          {view === "dataset"
            ? "نمای عضلات"
            : illustration?.source === "repdb"
              ? "تصاویر RepDB"
              : "فریم‌های حرکت"}
        </button>
      )}
    </div>
  );
}

type ExerciseMuscleLegendProps = {
  exerciseName: string;
  englishName?: string | null;
  compact?: boolean;
};

export function ExerciseMuscleLegend({
  exerciseName,
  englishName,
  compact = false,
}: ExerciseMuscleLegendProps) {
  const illustration = getExerciseIllustration(englishName, exerciseName);
  if (!illustration) return null;

  return (
    <div className={`flex flex-col gap-1.5 ${compact ? "mt-2" : "mt-3"}`} dir="rtl">
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="me-0.5 text-[9px] font-extrabold text-[#9AA8BC]">اصلی</span>
        {illustration.primaryMuscles.map((muscle) => (
          <span
            key={`primary-${muscle}`}
            className="inline-flex items-center gap-1 rounded-full border border-[#D7FF3E]/25 bg-[#D7FF3E]/10 px-2 py-1 text-[9px] font-bold text-[#D7FF3E]"
          >
            <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-[#D7FF3E]" />
            {getMuscleLabel(muscle)}
          </span>
        ))}
        {illustration.secondaryMuscles.length > 0 && (
          <>
            <span className="ms-1 text-[9px] font-extrabold text-[#9AA8BC]">کمکی</span>
            {illustration.secondaryMuscles.map((muscle) => (
              <span
                key={`secondary-${muscle}`}
                className="inline-flex items-center gap-1 rounded-full border border-[#72D8FF]/25 bg-[#72D8FF]/10 px-2 py-1 text-[9px] font-bold text-[#72D8FF]"
              >
                <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-[#72D8FF]" />
                {getMuscleLabel(muscle)}
              </span>
            ))}
          </>
        )}
      </div>
      {!compact && (
        <p className="text-[9px] leading-relaxed text-[#738096]">
          برچسب‌ها از فرادادهٔ حرکت هستند؛ میزان درگیری با فرم اجرا تغییر می‌کند.
        </p>
      )}
    </div>
  );
}
