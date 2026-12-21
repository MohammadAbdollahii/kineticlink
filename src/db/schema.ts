import { sql } from "drizzle-orm";
import {
  pgTable,
  serial,
  text,
  integer,
  real,
  boolean,
  timestamp,
  uniqueIndex,
} from "drizzle-orm/pg-core";

// ── کاربران (مربی یا ورزشکار) ──────────────────────────────────────────────
export const users = pgTable("kp_users", {
  id: serial("id").primaryKey(),
  role: text("role").notNull(), // "coach" | "athlete"
  name: text("name").notNull(),
  handle: text("handle").notNull(), // نام کاربری ساده برای ورود
  passwordHash: text("password_hash"),
  avatarColor: text("avatar_color").notNull().default("#D7FF3E"),
  phone: text("phone"),
  gymName: text("gym_name"),
  specialty: text("specialty"), // برای مربی: تخصص | برای ورزشکار: دسته وزنی/هدف
  bio: text("bio"),
  createdAt: timestamp("created_at").defaultNow(),
}, (table) => [
  uniqueIndex("kp_users_handle_unique").on(sql`lower(${table.handle})`),
]);

// ── ارتباط مربی و شاگرد ────────────────────────────────────────────────────
export const connections = pgTable("kp_connections", {
  id: serial("id").primaryKey(),
  coachId: integer("coach_id").notNull(),
  athleteId: integer("athlete_id").notNull(),
  status: text("status").notNull().default("pending"), // pending | active
  requestedBy: text("requested_by").notNull().default("athlete"), // coach | athlete
  note: text("note"),
  createdAt: timestamp("created_at").defaultNow(),
});

// ── کتابخانه برنامه‌های مربی (قابل استفاده مجدد) ───────────────────────────
export const programTemplates = pgTable("kp_program_templates", {
  id: serial("id").primaryKey(),
  coachId: integer("coach_id").notNull(),
  title: text("title").notNull(),
  goal: text("goal").notNull(), // عضله‌سازی | قدرت | چربی‌سوزی ...
  weeks: integer("weeks").notNull().default(8),
  daysPerWeek: integer("days_per_week").notNull().default(4),
  level: text("level").notNull().default("متوسط"),
  description: text("description"),
  timesAssigned: integer("times_assigned").notNull().default(0),
  isArchived: boolean("is_archived").notNull().default(false),
  createdAt: timestamp("created_at").defaultNow(),
});

export const templateDays = pgTable("kp_template_days", {
  id: serial("id").primaryKey(),
  templateId: integer("template_id").notNull(),
  dayNumber: integer("day_number").notNull(),
  title: text("title").notNull(),
});

export const templateExercises = pgTable("kp_template_exercises", {
  id: serial("id").primaryKey(),
  templateDayId: integer("template_day_id").notNull(),
  orderIndex: integer("order_index").notNull().default(1),
  name: text("name").notNull(),
  sets: integer("sets").notNull().default(3),
  reps: text("reps").notNull().default("10-12"),
  restSec: integer("rest_sec").notNull().default(90),
  rpe: real("rpe").notNull().default(8),
  note: text("note"),
  videoUrl: text("video_url"),
});

// ── برنامه اختصاص‌یافته به یک ورزشکار ─────────────────────────────────────
export const assignments = pgTable("kp_assignments", {
  id: serial("id").primaryKey(),
  coachId: integer("coach_id").notNull(),
  athleteId: integer("athlete_id").notNull(),
  templateId: integer("template_id").notNull(),
  title: text("title").notNull(),
  currentWeek: integer("current_week").notNull().default(1),
  status: text("status").notNull().default("active"), // active | paused | done
  coachMessage: text("coach_message"),
  createdAt: timestamp("created_at").defaultNow(),
});

// ── پیام‌رسانی مربی ↔ ورزشکار (قلب نرم‌افزار) ──────────────────────────────
export const messages = pgTable("kp_messages", {
  id: serial("id").primaryKey(),
  coachId: integer("coach_id").notNull(),
  athleteId: integer("athlete_id").notNull(),
  senderRole: text("sender_role").notNull(), // coach | athlete
  body: text("body").notNull(),
  attachmentType: text("attachment_type"), // program | report | file | null
  attachmentTitle: text("attachment_title"),
  attachmentId: integer("attachment_id"),
  fileId: integer("file_id"),
  fileName: text("file_name"),
  fileSize: integer("file_size"),
  fileMime: text("file_mime"),
  isRead: boolean("is_read").notNull().default(false),
  createdAt: timestamp("created_at").defaultNow(),
});

// ── فایل‌های پیوست (ذخیره به‌صورت base64 در دیتابیس) ────────────────────────
export const files = pgTable("kp_files", {
  id: serial("id").primaryKey(),
  name: text("name").notNull(),
  mime: text("mime").notNull().default("application/octet-stream"),
  size: integer("size").notNull().default(0),
  data: text("data").notNull(), // base64
  uploaderRole: text("uploader_role").notNull().default("coach"),
  uploaderId: integer("uploader_id").notNull().default(0),
  createdAt: timestamp("created_at").defaultNow(),
});

// ── ثبت ساده تمرین توسط ورزشکار ────────────────────────────────────────────
export const workoutLogs = pgTable("kp_workout_logs", {
  id: serial("id").primaryKey(),
  assignmentId: integer("assignment_id").notNull(),
  athleteId: integer("athlete_id").notNull(),
  dayNumber: integer("day_number").notNull(),
  exerciseName: text("exercise_name").notNull(),
  setIndex: integer("set_index").notNull(),
  weightKg: real("weight_kg").notNull().default(0),
  reps: integer("reps").notNull().default(0),
  rpe: real("rpe").notNull().default(8),
  done: boolean("done").notNull().default(false),
  note: text("note"),
  loggedAt: timestamp("logged_at").defaultNow(),
});

// ── بانک ساده حرکات ────────────────────────────────────────────────────────
export const exerciseLibrary = pgTable("kp_exercise_library", {
  id: serial("id").primaryKey(),
  name: text("name").notNull(),
  englishName: text("english_name"),
  muscle: text("muscle").notNull(),
  equipment: text("equipment").notNull(),
  videoUrl: text("video_url"),
  instructions: text("instructions"),
  coachId: integer("coach_id"), // null means included in the shared catalog
  createdAt: timestamp("created_at").defaultNow(),
});
