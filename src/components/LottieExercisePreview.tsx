"use client";

import { useMemo, useState } from "react";
import { LottieLight } from "lottie-react";

export function LottieExercisePreview({
  src,
  fallbackSrc,
  alt,
}: {
  src: string;
  fallbackSrc: string | null;
  alt: string;
}) {
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);
  const subscriptions = useMemo(
    () => ({
      ready: () => setReady(true),
      error: () => setFailed(true),
    }),
    []
  );
  const showFallback = Boolean(fallbackSrc) && (!ready || failed);

  return (
    <div className="absolute inset-0">
      {showFallback && fallbackSrc ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={fallbackSrc}
          alt={alt}
          className="absolute inset-0 h-full w-full object-contain"
          loading="lazy"
          draggable={false}
        />
      ) : null}

      {!failed && (
        <LottieLight
          src={src}
          loop
          autoplay
          role="img"
          aria-label={alt}
          className={`absolute inset-0 h-full w-full transition-opacity duration-200 ${
            ready ? "opacity-100" : "opacity-0"
          }`}
          style={{ width: "100%", height: "100%" }}
          subscriptions={subscriptions}
        />
      )}

      {!fallbackSrc && !ready && !failed && (
        <div
          className="absolute inset-0 animate-pulse bg-[#121822]"
          aria-hidden="true"
        />
      )}

      {failed && !fallbackSrc && (
        <div className="absolute inset-0 flex items-center justify-center bg-[#121822] px-4 text-center text-[10px] text-[#738096]">
          انیمیشن این حرکت در دسترس نیست.
        </div>
      )}
    </div>
  );
}
