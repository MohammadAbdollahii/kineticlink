"use client";

import React from "react";
import dynamic from "next/dynamic";
import type { LibraryExercise } from "@/lib/types";
import { getExerciseAnimationUrl } from "@/lib/exercise-animations";
import { getExerciseLottieAnimationUrl } from "@/lib/exercise-lottie-animations";

const LottieExercisePreview = dynamic(
  () =>
    import("./LottieExercisePreview").then(
      (module) => module.LottieExercisePreview
    ),
  {
    ssr: false,
    loading: () => (
      <div
        className="absolute inset-0 animate-pulse bg-[#121822]"
        aria-hidden="true"
      />
    ),
  }
);

type MotionKind = "squat" | "bench" | "deadlift" | "push-up" | "curl";

const MOTION_ALIASES: Record<MotionKind, string[]> = {
  squat: ["barbell back squat", "اسکات هالتر پشت"],
  bench: ["barbell bench press", "پرس سینه هالتر"],
  deadlift: ["conventional deadlift", "ددلیفت کلاسیک"],
  "push-up": ["push-up", "شنا سوئدی"],
  curl: ["standing barbell curl", "جلو بازو هالتر ایستاده"],
};

const MOTION_LABELS: Record<MotionKind, string> = {
  squat: "اسکات هالتر پشت",
  bench: "پرس سینه هالتر",
  deadlift: "ددلیفت کلاسیک",
  "push-up": "شنا سوئدی",
  curl: "جلو بازو هالتر ایستاده",
};

function normalizeExerciseName(value: string) {
  return value.normalize("NFKC").trim().toLocaleLowerCase();
}

function getMotionKind(name: string, englishName?: string | null): MotionKind | null {
  const names = [name, englishName || ""].map(normalizeExerciseName);
  return (
    (Object.entries(MOTION_ALIASES).find(([, aliases]) =>
      aliases.some((alias) => names.includes(normalizeExerciseName(alias)))
    )?.[0] as MotionKind | undefined) || null
  );
}

function Barbell({ y, x1 = 118, x2 = 242 }: { y: number; x1?: number; x2?: number }) {
  return (
    <g aria-hidden="true">
      <line x1={x1} y1={y} x2={x2} y2={y} stroke="#C5D0DF" strokeWidth="5" strokeLinecap="round" />
      <rect x={x1 + 1} y={y - 13} width="9" height="26" rx="3" fill="#75849A" />
      <rect x={x1 + 12} y={y - 9} width="6" height="18" rx="2" fill="#A8B5C7" />
      <rect x={x2 - 10} y={y - 13} width="9" height="26" rx="3" fill="#75849A" />
      <rect x={x2 - 18} y={y - 9} width="6" height="18" rx="2" fill="#A8B5C7" />
    </g>
  );
}

function SquatScene() {
  const pose = (low: boolean) => {
    const headY = low ? 51 : 31;
    const shoulderY = low ? 75 : 56;
    const hipY = low ? 108 : 91;
    const kneeY = low ? 137 : 126;
    const leftKneeX = low ? 143 : 156;
    const rightKneeX = low ? 215 : 203;
    const barY = low ? 72 : 52;
    return (
      <g>
        <Barbell y={barY} x1={108} x2={252} />
        <g fill="none" stroke="#E7EDF5" strokeWidth="8" strokeLinecap="round" strokeLinejoin="round">
          <path d={`M178 ${shoulderY} L176 ${hipY}`} />
          <path d={`M178 ${shoulderY + 3} L159 ${barY + 2} L150 ${barY}`} />
          <path d={`M178 ${shoulderY + 3} L198 ${barY + 2} L207 ${barY}`} />
          <path d={`M176 ${hipY} L${leftKneeX} ${kneeY} L${leftKneeX - 3} 165`} />
          <path d={`M176 ${hipY} L${rightKneeX} ${kneeY} L${rightKneeX + 3} 165`} />
          <path d={`M${leftKneeX - 3} 165 L${leftKneeX - 19} 166`} />
          <path d={`M${rightKneeX + 3} 165 L${rightKneeX + 18} 166`} />
        </g>
        <circle cx="178" cy={headY} r="12" fill="#FFC99A" stroke="#FFE0C1" strokeWidth="2" />
        <circle cx="176" cy={hipY} r="5" fill="#D7FF3E" />
        <circle cx={leftKneeX} cy={kneeY} r="4.5" fill="#72D8FF" />
        <circle cx={rightKneeX} cy={kneeY} r="4.5" fill="#72D8FF" />
      </g>
    );
  };

  return (
    <>
      <line x1="82" y1="170" x2="278" y2="170" stroke="#293547" strokeWidth="3" strokeLinecap="round" />
      <g className="exercise-pose-start">{pose(false)}</g>
      <g className="exercise-pose-end">{pose(true)}</g>
      <path d="M292 60 V139 M286 132 L292 140 L298 132" className="exercise-motion-path" />
    </>
  );
}

function BenchScene() {
  const pose = (lowered: boolean) => {
    const barY = lowered ? 94 : 55;
    const elbowY = lowered ? 94 : 78;
    const handLeftX = 174;
    const handRightX = 216;
    return (
      <g>
        <path d="M104 127 H250 M120 127 V163 M235 127 V163" stroke="#75849A" strokeWidth="7" strokeLinecap="round" />
        <path d="M222 119 L174 121 L142 121" stroke="#E7EDF5" strokeWidth="9" strokeLinecap="round" />
        <circle cx="245" cy="111" r="12" fill="#FFC99A" stroke="#FFE0C1" strokeWidth="2" />
        <path d="M141 122 L120 137 L107 157 M141 122 L155 139 L170 157" fill="none" stroke="#E7EDF5" strokeWidth="8" strokeLinecap="round" strokeLinejoin="round" />
        <g fill="none" stroke="#E7EDF5" strokeWidth="8" strokeLinecap="round" strokeLinejoin="round">
          <path d={`M215 117 L${handLeftX + 6} ${elbowY} L${handLeftX} ${barY}`} />
          <path d={`M215 117 L${handRightX - 6} ${elbowY} L${handRightX} ${barY}`} />
        </g>
        <circle cx={handLeftX} cy={barY} r="4" fill="#D7FF3E" />
        <circle cx={handRightX} cy={barY} r="4" fill="#D7FF3E" />
        <Barbell y={barY} x1={140} x2={250} />
      </g>
    );
  };

  return (
    <>
      <line x1="80" y1="170" x2="280" y2="170" stroke="#293547" strokeWidth="3" strokeLinecap="round" />
      <g className="exercise-pose-start">{pose(false)}</g>
      <g className="exercise-pose-end">{pose(true)}</g>
      <path d="M292 54 V103 M286 96 L292 104 L298 96" className="exercise-motion-path" />
    </>
  );
}

function DeadliftScene() {
  const pose = (standing: boolean) => {
    const headX = standing ? 180 : 223;
    const headY = standing ? 31 : 62;
    const shoulderX = standing ? 180 : 203;
    const shoulderY = standing ? 59 : 80;
    const hipX = standing ? 180 : 168;
    const hipY = standing ? 99 : 108;
    const kneeY = standing ? 128 : 132;
    const barY = standing ? 101 : 145;
    return (
      <g>
        <Barbell y={barY} x1={110} x2={250} />
        <g fill="none" stroke="#E7EDF5" strokeWidth="8" strokeLinecap="round" strokeLinejoin="round">
          <path d={`M${shoulderX} ${shoulderY} L${hipX} ${hipY}`} />
          <path d={`M${shoulderX - 3} ${shoulderY + 2} L${hipX - 13} ${barY - 2}`} />
          <path d={`M${shoulderX + 3} ${shoulderY + 2} L${hipX + 13} ${barY - 2}`} />
          <path d={`M${hipX} ${hipY} L${hipX - 20} ${kneeY} L${hipX - 22} 164`} />
          <path d={`M${hipX} ${hipY} L${hipX + 21} ${kneeY} L${hipX + 23} 164`} />
          <path d={`M${hipX - 22} 164 L${hipX - 38} 166`} />
          <path d={`M${hipX + 23} 164 L${hipX + 39} 166`} />
        </g>
        <circle cx={headX} cy={headY} r="12" fill="#FFC99A" stroke="#FFE0C1" strokeWidth="2" />
        <circle cx={hipX} cy={hipY} r="5" fill="#D7FF3E" />
        <circle cx={hipX - 20} cy={kneeY} r="4.5" fill="#72D8FF" />
        <circle cx={hipX + 21} cy={kneeY} r="4.5" fill="#72D8FF" />
      </g>
    );
  };

  return (
    <>
      <line x1="76" y1="170" x2="284" y2="170" stroke="#293547" strokeWidth="3" strokeLinecap="round" />
      <g className="exercise-pose-start">{pose(false)}</g>
      <g className="exercise-pose-end">{pose(true)}</g>
      <path d="M292 148 V91 M286 98 L292 90 L298 98" className="exercise-motion-path" />
    </>
  );
}

function PushUpScene() {
  const pose = (lowered: boolean) => {
    const headY = lowered ? 122 : 92;
    const shoulderY = lowered ? 127 : 98;
    const hipY = lowered ? 119 : 100;
    const elbowY = lowered ? 148 : 133;
    return (
      <g>
        <g fill="none" stroke="#E7EDF5" strokeWidth="9" strokeLinecap="round" strokeLinejoin="round">
          <path d={`M93 ${headY + 3} L128 ${shoulderY} L211 ${hipY} L289 105`} />
          <path d={`M128 ${shoulderY} L${lowered ? 151 : 135} ${elbowY} L130 163`} />
          <path d={`M135 ${shoulderY + 2} L${lowered ? 164 : 148} ${elbowY} L146 163`} />
          <path d="M289 105 L311 108 M130 163 L115 165 M146 163 L159 165" />
        </g>
        <circle cx="80" cy={headY} r="12" fill="#FFC99A" stroke="#FFE0C1" strokeWidth="2" />
        <circle cx="128" cy={shoulderY} r="5" fill="#D7FF3E" />
        <circle cx="211" cy={hipY} r="5" fill="#72D8FF" />
      </g>
    );
  };

  return (
    <>
      <line x1="80" y1="170" x2="316" y2="170" stroke="#293547" strokeWidth="3" strokeLinecap="round" />
      <g className="exercise-pose-start">{pose(false)}</g>
      <g className="exercise-pose-end">{pose(true)}</g>
      <path d="M314 88 V127 M308 120 L314 128 L320 120" className="exercise-motion-path" />
    </>
  );
}

function CurlScene() {
  const pose = (curled: boolean) => {
    const barY = curled ? 77 : 133;
    const handY = curled ? 78 : 130;
    return (
      <g>
        <Barbell y={barY} x1={128} x2={232} />
        <g fill="none" stroke="#E7EDF5" strokeWidth="8" strokeLinecap="round" strokeLinejoin="round">
          <path d="M180 60 L180 111" />
          <path d="M180 68 L155 83 L155 103" />
          <path d="M180 68 L205 83 L205 103" />
          <path d={`M155 103 L${curled ? 164 : 150} ${handY}`} />
          <path d={`M205 103 L${curled ? 196 : 210} ${handY}`} />
          <path d="M180 111 L163 139 L161 165 M180 111 L198 139 L200 165" />
          <path d="M161 165 H145 M200 165 H216" />
        </g>
        <circle cx="180" cy="35" r="12" fill="#FFC99A" stroke="#FFE0C1" strokeWidth="2" />
        <circle cx="155" cy="103" r="4.5" fill="#D7FF3E" />
        <circle cx="205" cy="103" r="4.5" fill="#D7FF3E" />
      </g>
    );
  };

  return (
    <>
      <line x1="95" y1="170" x2="265" y2="170" stroke="#293547" strokeWidth="3" strokeLinecap="round" />
      <g className="exercise-pose-start">{pose(false)}</g>
      <g className="exercise-pose-end">{pose(true)}</g>
      <path d="M292 137 V78 M286 85 L292 77 L298 85" className="exercise-motion-path" />
    </>
  );
}

function Scene({ motion }: { motion: MotionKind }) {
  switch (motion) {
    case "squat":
      return <SquatScene />;
    case "bench":
      return <BenchScene />;
    case "deadlift":
      return <DeadliftScene />;
    case "push-up":
      return <PushUpScene />;
    case "curl":
      return <CurlScene />;
  }
}

export function ExerciseGuide({
  exerciseName,
  englishName,
  instructions,
  library,
  compact = false,
}: {
  exerciseName: string;
  englishName?: string | null;
  instructions?: string | null;
  library?: LibraryExercise[];
  compact?: boolean;
}) {
  const normalizedName = normalizeExerciseName(exerciseName);
  const libraryExercise = library?.find(
    (exercise) => normalizeExerciseName(exercise.name) === normalizedName
  );
  const resolvedEnglishName = englishName ?? libraryExercise?.englishName;
  const resolvedInstructions = instructions ?? libraryExercise?.instructions;
  const animationUrl = getExerciseAnimationUrl(resolvedEnglishName, exerciseName);
  const lottieAnimationUrl = getExerciseLottieAnimationUrl(
    resolvedEnglishName,
    exerciseName
  );
  const motion = getMotionKind(exerciseName, resolvedEnglishName);
  if (!lottieAnimationUrl && !animationUrl && !motion && !resolvedInstructions) {
    return null;
  }

  return (
    <div
      className={`flex flex-col rounded-xl border border-[#263143] bg-[#0E131B] ${
        compact ? "gap-1.5 p-2" : "gap-2 p-3"
      }`}
    >
      {lottieAnimationUrl ? (
        <div>
          <div className="mb-2 flex items-center justify-between gap-2">
            <div className="text-[11px] font-extrabold text-white">انیمیشن برداری حرکت</div>
            <div className="rounded-full border border-[#D7FF3E]/20 bg-[#D7FF3E]/8 px-2 py-1 text-[9px] font-bold text-[#D7FF3E]">
              {libraryExercise?.muscle || "عضلات هدف"}
            </div>
          </div>
          <div
            className={`relative overflow-hidden rounded-xl border border-[#263143] bg-[#121822] ${
              compact ? "aspect-video" : "aspect-[5/4]"
            }`}
          >
            <LottieExercisePreview
              src={lottieAnimationUrl}
              fallbackSrc={animationUrl}
              alt={`انیمیشن ${resolvedEnglishName || exerciseName}`}
            />
          </div>
          {!compact && (
            <p className="mt-2 text-[9px] leading-relaxed text-[#738096]">
              انیمیشن حرکت به‌صورت حلقه‌ای پخش می‌شود.
            </p>
          )}
        </div>
      ) : animationUrl ? (
        <div>
          <div className="mb-2 flex items-center justify-between gap-2">
            <div className="text-[11px] font-extrabold text-white">انیمیشن سه‌بعدی حرکت</div>
            <div className="rounded-full border border-[#D7FF3E]/20 bg-[#D7FF3E]/8 px-2 py-1 text-[9px] font-bold text-[#D7FF3E]">
              {libraryExercise?.muscle || "عضلات هدف"}
            </div>
          </div>
          <div className="relative overflow-hidden rounded-xl border border-[#263143] bg-[#121822]">
            {/* Animated WebP loop (0->1->0 seamless cycle); plain img avoids Next image optimization disabling animation */}
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={animationUrl}
              alt={`انیمیشن سه‌بعدی ${resolvedEnglishName || exerciseName} با نمایش عضلات هدف`}
              className={`block ${compact ? "aspect-video" : "aspect-[5/4]"} w-full bg-[#121822] object-contain`}
              loading="lazy"
            />
          </div>
          {!compact && (
            <p className="mt-2 text-[9px] leading-relaxed text-[#738096]">
              عضلات هدف هر حرکت با رنگ زرد درخشان مشخص شده‌اند.
            </p>
          )}
        </div>
      ) : motion ? (
        <div>
          <div className="mb-2 flex items-center justify-between gap-2">
            <div className="text-[11px] font-extrabold text-white">انیمیشن شماتیک</div>
            <div className="rounded-full border border-[#D7FF3E]/20 bg-[#D7FF3E]/8 px-2 py-1 text-[9px] font-bold text-[#D7FF3E]">
              {MOTION_LABELS[motion]}
            </div>
          </div>
          <div className="relative overflow-hidden rounded-xl border border-[#263143] bg-[radial-gradient(ellipse_at_50%_12%,rgba(215,255,62,0.12),transparent_54%),linear-gradient(145deg,#131B27,#0B1018)]">
            <div className="pointer-events-none absolute inset-0 opacity-30" style={{ backgroundImage: "linear-gradient(rgba(132,153,182,.07) 1px, transparent 1px), linear-gradient(90deg, rgba(132,153,182,.07) 1px, transparent 1px)", backgroundSize: "24px 24px" }} />
            <svg
              viewBox="0 0 360 190"
              className={`relative block ${compact ? "h-36" : "h-44"} w-full`}
              role="img"
              aria-label={`انیمیشن شماتیک حرکت ${exerciseName}`}
            >
              <Scene motion={motion} />
            </svg>
            <div className="pointer-events-none absolute inset-x-2 bottom-2 flex items-center justify-between text-[9px] font-bold text-[#A9B6C8]">
              <span className="rounded-full bg-[#111823]/90 px-2 py-1">شروع حرکت</span>
              <span className="rounded-full bg-[#111823]/90 px-2 py-1">دامنهٔ حرکت</span>
            </div>
          </div>
          <p className="mt-2 text-[9px] leading-relaxed text-[#738096]">
            {compact
              ? "حرکت را کنترل‌شده و در دامنهٔ بدون درد انجام بده."
              : "تصویر شماتیک فقط مسیر کلی حرکت را نشان می‌دهد؛ وزنه و دامنه را با راهنمایی مربی و بدون درد انتخاب کن."}
          </p>
        </div>
      ) : null}
      {resolvedInstructions && (
        <div className="rounded-lg border border-[#212937] bg-[#141922] px-3 py-2">
          <div className="mb-1 text-[10px] font-extrabold text-[#72D8FF]">نکتهٔ اجرای حرکت</div>
          <p className="text-[10px] leading-relaxed text-[#C1CBDA]">{resolvedInstructions}</p>
        </div>
      )}
    </div>
  );
}
