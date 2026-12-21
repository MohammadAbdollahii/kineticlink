export type Role = "coach" | "athlete";

export interface User {
  id: number;
  role: Role;
  name: string;
  handle: string;
  avatarColor: string;
  phone: string | null;
  gymName: string | null;
  specialty: string | null;
  bio: string | null;
}

export interface Connection {
  id: number;
  coachId: number;
  athleteId: number;
  status: "pending" | "active" | string;
  requestedBy: "coach" | "athlete" | string;
  note: string | null;
}

export interface TemplateExercise {
  id: number;
  templateDayId: number;
  orderIndex: number;
  name: string;
  sets: number;
  reps: string;
  restSec: number;
  rpe: number;
  note: string | null;
  videoUrl: string | null;
}

export interface TemplateDay {
  id: number;
  templateId: number;
  dayNumber: number;
  title: string;
  exercises: TemplateExercise[];
}

export interface ProgramTemplate {
  id: number;
  coachId: number;
  title: string;
  goal: string;
  weeks: number;
  daysPerWeek: number;
  level: string;
  description: string | null;
  timesAssigned: number;
  isArchived: boolean;
  days: TemplateDay[];
}

export interface ProgramTemplateDraftExercise {
  name: string;
  sets: number;
  reps: string;
  restSec: number;
  rpe: number;
  note: string;
  videoUrl?: string | null;
}

export interface ProgramTemplateDraftDay {
  title: string;
  exercises: ProgramTemplateDraftExercise[];
}

export interface ProgramTemplateDraft {
  title: string;
  goal: string;
  weeks: number;
  daysPerWeek: number;
  level: string;
  description: string;
  days: ProgramTemplateDraftDay[];
}

export interface Assignment {
  id: number;
  coachId: number;
  athleteId: number;
  templateId: number;
  title: string;
  currentWeek: number;
  status: "active" | "paused" | "done" | string;
  coachMessage: string | null;
}

export interface Message {
  id: number;
  coachId: number;
  athleteId: number;
  senderRole: Role;
  body: string;
  attachmentType: "program" | "report" | "file" | string | null;
  attachmentTitle: string | null;
  attachmentId: number | null;
  fileId: number | null;
  fileName: string | null;
  fileSize: number | null;
  fileMime: string | null;
  isRead: boolean;
  createdAt: string | null;
}

export interface UploadedFile {
  id: number;
  name: string;
  mime: string;
  size: number;
}

export function fileUrl(id: number, download = false): string {
  return `/api/files/${id}${download ? "?download=1" : ""}`;
}

export function formatFileSize(bytes: number | null | undefined): string {
  if (!bytes || bytes <= 0) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export type FileKind = "image" | "video" | "audio" | "pdf" | "doc" | "other";

export function fileKind(mime: string | null, name: string | null): FileKind {
  const m = (mime || "").toLowerCase();
  const n = (name || "").toLowerCase();
  if (m.startsWith("image/")) return "image";
  if (m.startsWith("video/")) return "video";
  if (m.startsWith("audio/")) return "audio";
  if (m === "application/pdf" || n.endsWith(".pdf")) return "pdf";
  if (
    n.endsWith(".doc") ||
    n.endsWith(".docx") ||
    n.endsWith(".txt") ||
    n.endsWith(".rtf")
  )
    return "doc";
  return "other";
}

export interface WorkoutLog {
  id: number;
  assignmentId: number;
  athleteId: number;
  dayNumber: number;
  exerciseName: string;
  setIndex: number;
  weightKg: number;
  reps: number;
  rpe: number;
  done: boolean;
  note: string | null;
}

export interface LibraryExercise {
  id: number;
  name: string;
  englishName: string | null;
  muscle: string;
  equipment: string;
  videoUrl: string | null;
  instructions: string | null;
  coachId: number | null;
  createdAt: string | null;
}

export interface NewLibraryExercise {
  name: string;
  englishName?: string;
  muscle: string;
  equipment: string;
  videoUrl?: string;
  instructions?: string;
}

export interface WorkspaceData {
  users: User[];
  connections: Connection[];
  templates: ProgramTemplate[];
  assignments: Assignment[];
  messages: Message[];
  logs: WorkoutLog[];
  library: LibraryExercise[];
}

export async function api<T = unknown>(
  url: string,
  method: "GET" | "POST" | "PATCH" | "DELETE",
  payload?: Record<string, unknown>
): Promise<T> {
  const res = await fetch(url, {
    method,
    headers: { "Content-Type": "application/json" },
    body: payload ? JSON.stringify(payload) : undefined,
    cache: "no-store",
  });
  if (!res.ok) {
    const err = (await res.json().catch(() => ({}))) as { error?: string };
    throw new Error(err.error || "خطا در ارتباط با سرور");
  }
  return (await res.json()) as T;
}

export function initials(name: string): string {
  const parts = name.trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2);
  return (parts[0][0] || "") + (parts[1][0] || "");
}

export function timeAgo(iso: string | null): string {
  if (!iso) return "";
  const then = new Date(iso).getTime();
  const diffMin = Math.max(0, Math.round((Date.now() - then) / 60000));
  if (diffMin < 1) return "همین حالا";
  if (diffMin < 60) return `${diffMin} دقیقه پیش`;
  const hours = Math.round(diffMin / 60);
  if (hours < 24) return `${hours} ساعت پیش`;
  const days = Math.round(hours / 24);
  return `${days} روز پیش`;
}

export function clockTime(iso: string | null): string {
  if (!iso) return "";
  try {
    return new Date(iso).toLocaleTimeString("fa-IR", {
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "";
  }
}
