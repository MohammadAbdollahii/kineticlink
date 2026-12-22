"use client";

import dynamic from "next/dynamic";

export const LazyLottieExercisePreview = dynamic(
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
