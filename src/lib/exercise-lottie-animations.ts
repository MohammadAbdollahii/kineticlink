const BARBELL_BACK_SQUAT_LOTTIE_URL = "/exercises/barbell-back-squat.json";

const LOTTIE_ANIMATIONS_BY_ENGLISH = new Map<string, string>([
  ["barbell back squat", BARBELL_BACK_SQUAT_LOTTIE_URL],
  ["barbell squat", BARBELL_BACK_SQUAT_LOTTIE_URL],
  ["back squat", BARBELL_BACK_SQUAT_LOTTIE_URL],
]);

const LOTTIE_ANIMATIONS_BY_NAME = new Map<string, string>([
  ["اسکات هالتر پشت", BARBELL_BACK_SQUAT_LOTTIE_URL],
  ["اسکات با هالتر", BARBELL_BACK_SQUAT_LOTTIE_URL],
  ["اسکات هالتر", BARBELL_BACK_SQUAT_LOTTIE_URL],
  ["اسکوات با هالتر", BARBELL_BACK_SQUAT_LOTTIE_URL],
  ["اسکوات هالتر پشت", BARBELL_BACK_SQUAT_LOTTIE_URL],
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
