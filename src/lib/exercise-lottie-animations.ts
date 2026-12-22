const LOTTIE_ANIMATIONS_BY_ENGLISH = new Map<string, string>([
  ["barbell back squat", "/exercises/barbell-back-squat.json"],
]);

const LOTTIE_ANIMATIONS_BY_NAME = new Map<string, string>([
  ["اسکات هالتر پشت", "/exercises/barbell-back-squat.json"],
]);

export function getExerciseLottieAnimationUrl(
  englishName?: string | null,
  name?: string | null
): string | null {
  if (englishName) {
    const url = LOTTIE_ANIMATIONS_BY_ENGLISH.get(
      englishName.trim().toLocaleLowerCase()
    );
    if (url) return url;
  }

  if (name) {
    return LOTTIE_ANIMATIONS_BY_NAME.get(name.trim()) ?? null;
  }

  return null;
}
