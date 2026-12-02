import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { pool } from "./index";
import { db } from "./index";
import {
  users,
  connections,
  programTemplates,
  templateDays,
  templateExercises,
  assignments,
  messages,
  workoutLogs,
  exerciseLibrary,
  files,
} from "./schema";
import { count } from "drizzle-orm";

type MessageSeed = typeof messages.$inferInsert;
type FileSeed = typeof files.$inferInsert;

let initialized = false;

export async function ensureSeeded() {
  if (initialized) return;

  await pool.query(`
    CREATE TABLE IF NOT EXISTS kp_users (
      id SERIAL PRIMARY KEY,
      role TEXT NOT NULL,
      name TEXT NOT NULL,
      handle TEXT NOT NULL,
      avatar_color TEXT NOT NULL DEFAULT '#D7FF3E',
      phone TEXT,
      gym_name TEXT,
      specialty TEXT,
      bio TEXT,
      created_at TIMESTAMP DEFAULT NOW()
    );
    CREATE TABLE IF NOT EXISTS kp_connections (
      id SERIAL PRIMARY KEY,
      coach_id INTEGER NOT NULL,
      athlete_id INTEGER NOT NULL,
      status TEXT NOT NULL DEFAULT 'pending',
      requested_by TEXT NOT NULL DEFAULT 'athlete',
      note TEXT,
      created_at TIMESTAMP DEFAULT NOW()
    );
    CREATE TABLE IF NOT EXISTS kp_program_templates (
      id SERIAL PRIMARY KEY,
      coach_id INTEGER NOT NULL,
      title TEXT NOT NULL,
      goal TEXT NOT NULL,
      weeks INTEGER NOT NULL DEFAULT 8,
      days_per_week INTEGER NOT NULL DEFAULT 4,
      level TEXT NOT NULL DEFAULT 'متوسط',
      description TEXT,
      times_assigned INTEGER NOT NULL DEFAULT 0,
      is_archived BOOLEAN NOT NULL DEFAULT FALSE,
      created_at TIMESTAMP DEFAULT NOW()
    );
    CREATE TABLE IF NOT EXISTS kp_template_days (
      id SERIAL PRIMARY KEY,
      template_id INTEGER NOT NULL,
      day_number INTEGER NOT NULL,
      title TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS kp_template_exercises (
      id SERIAL PRIMARY KEY,
      template_day_id INTEGER NOT NULL,
      order_index INTEGER NOT NULL DEFAULT 1,
      name TEXT NOT NULL,
      sets INTEGER NOT NULL DEFAULT 3,
      reps TEXT NOT NULL DEFAULT '10-12',
      rest_sec INTEGER NOT NULL DEFAULT 90,
      rpe REAL NOT NULL DEFAULT 8,
      note TEXT
    );
    CREATE TABLE IF NOT EXISTS kp_assignments (
      id SERIAL PRIMARY KEY,
      coach_id INTEGER NOT NULL,
      athlete_id INTEGER NOT NULL,
      template_id INTEGER NOT NULL,
      title TEXT NOT NULL,
      current_week INTEGER NOT NULL DEFAULT 1,
      status TEXT NOT NULL DEFAULT 'active',
      coach_message TEXT,
      created_at TIMESTAMP DEFAULT NOW()
    );
    CREATE TABLE IF NOT EXISTS kp_messages (
      id SERIAL PRIMARY KEY,
      coach_id INTEGER NOT NULL,
      athlete_id INTEGER NOT NULL,
      sender_role TEXT NOT NULL,
      body TEXT NOT NULL,
      attachment_type TEXT,
      attachment_title TEXT,
      attachment_id INTEGER,
      file_id INTEGER,
      file_name TEXT,
      file_size INTEGER,
      file_mime TEXT,
      is_read BOOLEAN NOT NULL DEFAULT FALSE,
      created_at TIMESTAMP DEFAULT NOW()
    );
    ALTER TABLE kp_messages ADD COLUMN IF NOT EXISTS file_id INTEGER;
    ALTER TABLE kp_messages ADD COLUMN IF NOT EXISTS file_name TEXT;
    ALTER TABLE kp_messages ADD COLUMN IF NOT EXISTS file_size INTEGER;
    ALTER TABLE kp_messages ADD COLUMN IF NOT EXISTS file_mime TEXT;

    CREATE TABLE IF NOT EXISTS kp_files (
      id SERIAL PRIMARY KEY,
      name TEXT NOT NULL,
      mime TEXT NOT NULL DEFAULT 'application/octet-stream',
      size INTEGER NOT NULL DEFAULT 0,
      data TEXT NOT NULL,
      uploader_role TEXT NOT NULL DEFAULT 'coach',
      uploader_id INTEGER NOT NULL DEFAULT 0,
      created_at TIMESTAMP DEFAULT NOW()
    );
    CREATE TABLE IF NOT EXISTS kp_workout_logs (
      id SERIAL PRIMARY KEY,
      assignment_id INTEGER NOT NULL,
      athlete_id INTEGER NOT NULL,
      day_number INTEGER NOT NULL,
      exercise_name TEXT NOT NULL,
      set_index INTEGER NOT NULL,
      weight_kg REAL NOT NULL DEFAULT 0,
      reps INTEGER NOT NULL DEFAULT 0,
      rpe REAL NOT NULL DEFAULT 8,
      done BOOLEAN NOT NULL DEFAULT FALSE,
      note TEXT,
      logged_at TIMESTAMP DEFAULT NOW()
    );
    CREATE TABLE IF NOT EXISTS kp_exercise_library (
      id SERIAL PRIMARY KEY,
      name TEXT NOT NULL,
      muscle TEXT NOT NULL,
      equipment TEXT NOT NULL
    );
  `);

  const existing = await db.select({ v: count() }).from(users);
  if (existing[0].v > 0) {
    initialized = true;
    return;
  }

  // ── کاربران ────────────────────────────────────────────────────────────
  const [reza, saman, amir, negar, kourosh, sina] = await db
    .insert(users)
    .values([
      {
        role: "coach",
        name: "رضا شریفی",
        handle: "reza",
        avatarColor: "#D7FF3E",
        phone: "۰۹۱۲۱۲۳۴۵۶۷",
        gymName: "باشگاه پاورهاوس تهران",
        specialty: "مربی رسمی فدراسیون بدنسازی • هایپرتروفی و آمادگی مسابقه",
        bio: "۱۲ سال سابقه مربیگری • طراح برنامه‌های تخصصی بدنسازی و پاورلیفتینگ",
      },
      {
        role: "coach",
        name: "سامان رحیمی",
        handle: "saman",
        avatarColor: "#4EA8FF",
        phone: "۰۹۳۵۱۱۱۲۲۳۳",
        gymName: "باشگاه آکادمی غرب",
        specialty: "مربی کراس‌فیت و تناسب اندام عمومی",
        bio: "مدرک NSCA-CPT • تمرکز روی تناسب اندام عمومی و چربی‌سوزی",
      },
      {
        role: "athlete",
        name: "امیر تهرانی",
        handle: "amir",
        avatarColor: "#FF7A2F",
        phone: "۰۹۱۹۵۵۵۶۶۷۷",
        specialty: "فیزیک • هدف: مسابقات استانی",
        bio: "۲ سال سابقه تمرین • هفته‌ای ۵ جلسه",
      },
      {
        role: "athlete",
        name: "نگار موسوی",
        handle: "negar",
        avatarColor: "#FF5C8A",
        phone: "۰۹۰۱۲۲۲۳۳۴۴",
        specialty: "تناسب اندام • هدف: کاهش وزن و فرم‌دهی",
        bio: "شروع تازه • تمرین در خانه و باشگاه",
      },
      {
        role: "athlete",
        name: "کوروش احمدی",
        handle: "kourosh",
        avatarColor: "#9B8CFF",
        phone: "۰۹۳۶۴۴۴۵۵۶۶",
        specialty: "پاورلیفتینگ • رکورد پرس سینه ۱۴۰ کیلوگرم",
        bio: "۴ سال سابقه • تمرکز روی رکوردهای سه‌گانه",
      },
      {
        role: "athlete",
        name: "سینا رستمی",
        handle: "sina",
        avatarColor: "#3ED8C0",
        phone: "۰۹۲۲۳۳۳۴۴۵۵",
        specialty: "بدنسازی • هدف: افزایش حجم",
        bio: "درخواست همکاری ثبت کرده است",
      },
    ])
    .returning();

  // ── ارتباط‌ها ──────────────────────────────────────────────────────────
  await db.insert(connections).values([
    {
      coachId: reza.id,
      athleteId: amir.id,
      status: "active",
      requestedBy: "coach",
      note: "همکاری از مهر ۱۴۰۳",
    },
    {
      coachId: reza.id,
      athleteId: negar.id,
      status: "active",
      requestedBy: "athlete",
      note: "شاگرد آنلاین",
    },
    {
      coachId: reza.id,
      athleteId: kourosh.id,
      status: "active",
      requestedBy: "coach",
      note: "دوره قدرت",
    },
    {
      coachId: reza.id,
      athleteId: sina.id,
      status: "pending",
      requestedBy: "athlete",
      note: "سلام استاد، می‌خوام برای دوره حجم باهاتون کار کنم.",
    },
  ]);

  // ── بانک حرکات ساده ────────────────────────────────────────────────────
  await db.insert(exerciseLibrary).values([
    { name: "پرس سینه هالتر", muscle: "سینه", equipment: "هالتر" },
    { name: "پرس بالاسینه دمبل", muscle: "سینه", equipment: "دمبل" },
    { name: "قفسه سینه دستگاه", muscle: "سینه", equipment: "دستگاه" },
    { name: "بارفیکس دست باز", muscle: "زیربغل", equipment: "وزن بدن" },
    { name: "زیربغل سیم‌کش از جلو", muscle: "زیربغل", equipment: "سیم‌کش" },
    { name: "زیربغل هالتر خم", muscle: "زیربغل", equipment: "هالتر" },
    { name: "اسکات هالتر", muscle: "پا", equipment: "هالتر" },
    { name: "پرس پا دستگاه", muscle: "پا", equipment: "دستگاه" },
    { name: "پشت‌پا دستگاه خوابیده", muscle: "پا", equipment: "دستگاه" },
    { name: "ددلیفت رومانیایی", muscle: "پا", equipment: "هالتر" },
    { name: "ساق پا ایستاده", muscle: "ساق", equipment: "دستگاه" },
    { name: "پرس سرشانه دمبل نشسته", muscle: "سرشانه", equipment: "دمبل" },
    { name: "نشر جانب دمبل", muscle: "سرشانه", equipment: "دمبل" },
    { name: "فیس‌پول سیم‌کش", muscle: "سرشانه", equipment: "سیم‌کش" },
    { name: "جلوبازو دمبل تناوبی", muscle: "جلوبازو", equipment: "دمبل" },
    { name: "جلوبازو هالتر ایستاده", muscle: "جلوبازو", equipment: "هالتر" },
    { name: "پشت‌بازو سیم‌کش طناب", muscle: "پشت‌بازو", equipment: "سیم‌کش" },
    { name: "پشت‌بازو هالتر خوابیده", muscle: "پشت‌بازو", equipment: "هالتر" },
    { name: "کرانچ سیم‌کش", muscle: "شکم", equipment: "سیم‌کش" },
    { name: "پلانک", muscle: "شکم", equipment: "وزن بدن" },
  ]);

  // ── کتابخانه برنامه‌های مربی (برای استفاده مجدد) ────────────────────────
  const [tplHypertrophy, tplStrength, tplFatLoss, tplHome] = await db
    .insert(programTemplates)
    .values([
      {
        coachId: reza.id,
        title: "هایپرتروفی بالاتنه و پایین‌تنه — ۴ روز",
        goal: "عضله‌سازی",
        weeks: 8,
        daysPerWeek: 4,
        level: "متوسط",
        description:
          "اسپلیت کلاسیک دو بخش بالاتنه/پایین‌تنه با اضافه‌بار تدریجی هفتگی. مناسب ورزشکارانی با حداقل یک سال سابقه تمرین.",
        timesAssigned: 3,
      },
      {
        coachId: reza.id,
        title: "قدرت پایه پاورلیفتینگ — ۳ روز",
        goal: "افزایش قدرت",
        weeks: 6,
        daysPerWeek: 3,
        level: "پیشرفته",
        description:
          "تمرکز روی سه حرکت اصلی (اسکات، پرس سینه، ددلیفت) با درصدگیری بر اساس 1RM و ست‌های سنگین کم‌تکرار.",
        timesAssigned: 2,
      },
      {
        coachId: reza.id,
        title: "چربی‌سوزی و فرم‌دهی — ۵ روز",
        goal: "کاهش وزن",
        weeks: 4,
        daysPerWeek: 5,
        level: "مبتدی",
        description:
          "ترکیب تمرین مقاومتی مدار با استراحت کوتاه و ۲۰ دقیقه هوازی پایان جلسه. همراه با راهنمای ساده تغذیه.",
        timesAssigned: 5,
      },
      {
        coachId: saman.id,
        title: "تمرین در خانه بدون وسیله — ۳ روز",
        goal: "تناسب اندام عمومی",
        weeks: 4,
        daysPerWeek: 3,
        level: "مبتدی",
        description: "فول‌بادی با وزن بدن، مناسب افرادی که به باشگاه دسترسی ندارند.",
        timesAssigned: 1,
      },
    ])
    .returning();

  // ── روزهای برنامه اول (هایپرتروفی) ─────────────────────────────────────
  const [d1, d2, d3, d4] = await db
    .insert(templateDays)
    .values([
      { templateId: tplHypertrophy.id, dayNumber: 1, title: "سینه و پشت‌بازو" },
      { templateId: tplHypertrophy.id, dayNumber: 2, title: "زیربغل و جلوبازو" },
      { templateId: tplHypertrophy.id, dayNumber: 3, title: "پا و ساق" },
      {
        templateId: tplHypertrophy.id,
        dayNumber: 4,
        title: "سرشانه و شکم",
      },
    ])
    .returning();

  await db.insert(templateExercises).values([
    // روز ۱
    {
      templateDayId: d1.id,
      orderIndex: 1,
      name: "پرس سینه هالتر",
      sets: 4,
      reps: "8-10",
      restSec: 120,
      rpe: 8,
      note: "کتف‌ها را پایین و عقب نگه دار، هالتر را روی سینه پرتاب نکن.",
    },
    {
      templateDayId: d1.id,
      orderIndex: 2,
      name: "پرس بالاسینه دمبل",
      sets: 3,
      reps: "10-12",
      restSec: 90,
      rpe: 8.5,
      note: "در پایین‌ترین نقطه کشش کامل بگیر.",
    },
    {
      templateDayId: d1.id,
      orderIndex: 3,
      name: "قفسه سینه دستگاه",
      sets: 3,
      reps: "12-15",
      restSec: 60,
      rpe: 9,
    },
    {
      templateDayId: d1.id,
      orderIndex: 4,
      name: "پشت‌بازو سیم‌کش طناب",
      sets: 3,
      reps: "12-15",
      restSec: 60,
      rpe: 8.5,
      note: "آرنج‌ها را کنار بدن ثابت نگه دار.",
    },
    {
      templateDayId: d1.id,
      orderIndex: 5,
      name: "پشت‌بازو هالتر خوابیده",
      sets: 3,
      reps: "8-10",
      restSec: 90,
      rpe: 8,
    },
    // روز ۲
    {
      templateDayId: d2.id,
      orderIndex: 1,
      name: "بارفیکس دست باز",
      sets: 4,
      reps: "6-10",
      restSec: 120,
      rpe: 8.5,
      note: "در صورت نیاز از کمکی استفاده کن؛ فرم کامل مهم‌تر از تعداد است.",
    },
    {
      templateDayId: d2.id,
      orderIndex: 2,
      name: "زیربغل سیم‌کش از جلو",
      sets: 4,
      reps: "10-12",
      restSec: 90,
      rpe: 8,
    },
    {
      templateDayId: d2.id,
      orderIndex: 3,
      name: "زیربغل هالتر خم",
      sets: 3,
      reps: "8-10",
      restSec: 120,
      rpe: 8.5,
      note: "کمر کاملاً صاف، از تاب دادن بدن پرهیز کن.",
    },
    {
      templateDayId: d2.id,
      orderIndex: 4,
      name: "جلوبازو دمبل تناوبی",
      sets: 3,
      reps: "10-12",
      restSec: 60,
      rpe: 8.5,
    },
    {
      templateDayId: d2.id,
      orderIndex: 5,
      name: "جلوبازو هالتر ایستاده",
      sets: 3,
      reps: "10-12",
      restSec: 60,
      rpe: 9,
    },
    // روز ۳
    {
      templateDayId: d3.id,
      orderIndex: 1,
      name: "اسکات هالتر",
      sets: 4,
      reps: "6-8",
      restSec: 180,
      rpe: 8,
      note: "تا جایی پایین برو که زانو درد نگیرد؛ عمق حداقل تا موازی ران.",
    },
    {
      templateDayId: d3.id,
      orderIndex: 2,
      name: "ددلیفت رومانیایی",
      sets: 3,
      reps: "8-10",
      restSec: 120,
      rpe: 8,
    },
    {
      templateDayId: d3.id,
      orderIndex: 3,
      name: "پرس پا دستگاه",
      sets: 3,
      reps: "10-12",
      restSec: 90,
      rpe: 8.5,
    },
    {
      templateDayId: d3.id,
      orderIndex: 4,
      name: "پشت‌پا دستگاه خوابیده",
      sets: 3,
      reps: "12-15",
      restSec: 60,
      rpe: 9,
    },
    {
      templateDayId: d3.id,
      orderIndex: 5,
      name: "ساق پا ایستاده",
      sets: 4,
      reps: "15-20",
      restSec: 45,
      rpe: 9,
    },
    // روز ۴
    {
      templateDayId: d4.id,
      orderIndex: 1,
      name: "پرس سرشانه دمبل نشسته",
      sets: 4,
      reps: "8-10",
      restSec: 120,
      rpe: 8.5,
    },
    {
      templateDayId: d4.id,
      orderIndex: 2,
      name: "نشر جانب دمبل",
      sets: 4,
      reps: "12-15",
      restSec: 60,
      rpe: 9,
      note: "وزنه سبک، تمرکز روی انقباض سرشانه کناری.",
    },
    {
      templateDayId: d4.id,
      orderIndex: 3,
      name: "فیس‌پول سیم‌کش",
      sets: 3,
      reps: "15",
      restSec: 60,
      rpe: 8,
    },
    {
      templateDayId: d4.id,
      orderIndex: 4,
      name: "کرانچ سیم‌کش",
      sets: 3,
      reps: "15-20",
      restSec: 45,
      rpe: 9,
    },
    {
      templateDayId: d4.id,
      orderIndex: 5,
      name: "پلانک",
      sets: 3,
      reps: "۴۵ ثانیه",
      restSec: 45,
      rpe: 8,
    },
  ]);

  // ── روزهای برنامه قدرت ─────────────────────────────────────────────────
  const [s1, s2, s3] = await db
    .insert(templateDays)
    .values([
      { templateId: tplStrength.id, dayNumber: 1, title: "اسکات و میان‌تنه" },
      { templateId: tplStrength.id, dayNumber: 2, title: "پرس سینه و پشت‌بازو" },
      { templateId: tplStrength.id, dayNumber: 3, title: "ددلیفت و زیربغل" },
    ])
    .returning();

  await db.insert(templateExercises).values([
    {
      templateDayId: s1.id,
      orderIndex: 1,
      name: "اسکات هالتر",
      sets: 5,
      reps: "5",
      restSec: 180,
      rpe: 8.5,
      note: "۸۰٪ یک تکرار بیشینه.",
    },
    {
      templateDayId: s1.id,
      orderIndex: 2,
      name: "پرس پا دستگاه",
      sets: 3,
      reps: "8-10",
      restSec: 120,
      rpe: 8,
    },
    {
      templateDayId: s1.id,
      orderIndex: 3,
      name: "پلانک",
      sets: 3,
      reps: "۶۰ ثانیه",
      restSec: 60,
      rpe: 8,
    },
    {
      templateDayId: s2.id,
      orderIndex: 1,
      name: "پرس سینه هالتر",
      sets: 5,
      reps: "5",
      restSec: 180,
      rpe: 8.5,
    },
    {
      templateDayId: s2.id,
      orderIndex: 2,
      name: "پرس بالاسینه دمبل",
      sets: 3,
      reps: "8-10",
      restSec: 120,
      rpe: 8,
    },
    {
      templateDayId: s2.id,
      orderIndex: 3,
      name: "پشت‌بازو هالتر خوابیده",
      sets: 3,
      reps: "8-10",
      restSec: 90,
      rpe: 8,
    },
    {
      templateDayId: s3.id,
      orderIndex: 1,
      name: "ددلیفت رومانیایی",
      sets: 4,
      reps: "6",
      restSec: 210,
      rpe: 8.5,
    },
    {
      templateDayId: s3.id,
      orderIndex: 2,
      name: "زیربغل هالتر خم",
      sets: 4,
      reps: "8",
      restSec: 120,
      rpe: 8,
    },
    {
      templateDayId: s3.id,
      orderIndex: 3,
      name: "جلوبازو هالتر ایستاده",
      sets: 3,
      reps: "10",
      restSec: 90,
      rpe: 8,
    },
  ]);

  // ── روزهای برنامه چربی‌سوزی ────────────────────────────────────────────
  const [f1, f2] = await db
    .insert(templateDays)
    .values([
      { templateId: tplFatLoss.id, dayNumber: 1, title: "فول‌بادی مدار A" },
      { templateId: tplFatLoss.id, dayNumber: 2, title: "فول‌بادی مدار B + هوازی" },
    ])
    .returning();

  await db.insert(templateExercises).values([
    {
      templateDayId: f1.id,
      orderIndex: 1,
      name: "اسکات هالتر",
      sets: 3,
      reps: "12-15",
      restSec: 45,
      rpe: 8,
    },
    {
      templateDayId: f1.id,
      orderIndex: 2,
      name: "زیربغل سیم‌کش از جلو",
      sets: 3,
      reps: "12-15",
      restSec: 45,
      rpe: 8,
    },
    {
      templateDayId: f1.id,
      orderIndex: 3,
      name: "پرس سرشانه دمبل نشسته",
      sets: 3,
      reps: "12-15",
      restSec: 45,
      rpe: 8,
    },
    {
      templateDayId: f1.id,
      orderIndex: 4,
      name: "پلانک",
      sets: 3,
      reps: "۴۰ ثانیه",
      restSec: 30,
      rpe: 8,
    },
    {
      templateDayId: f2.id,
      orderIndex: 1,
      name: "ددلیفت رومانیایی",
      sets: 3,
      reps: "12",
      restSec: 45,
      rpe: 8,
    },
    {
      templateDayId: f2.id,
      orderIndex: 2,
      name: "پرس سینه دمبل",
      sets: 3,
      reps: "12-15",
      restSec: 45,
      rpe: 8,
    },
    {
      templateDayId: f2.id,
      orderIndex: 3,
      name: "نشر جانب دمبل",
      sets: 3,
      reps: "15",
      restSec: 30,
      rpe: 8.5,
    },
    {
      templateDayId: f2.id,
      orderIndex: 4,
      name: "پیاده‌روی سریع روی تردمیل",
      sets: 1,
      reps: "۲۰ دقیقه",
      restSec: 0,
      rpe: 6,
    },
  ]);

  // ── برنامه‌های اختصاص‌یافته ────────────────────────────────────────────
  const [asgAmir, asgNegar, asgKourosh] = await db
    .insert(assignments)
    .values([
      {
        coachId: reza.id,
        athleteId: amir.id,
        templateId: tplHypertrophy.id,
        title: tplHypertrophy.title,
        currentWeek: 2,
        status: "active",
        coachMessage:
          "امیر جان، این هفته فقط وزنه‌های حرکات اصلی را ۲.۵ کیلوگرم بیشتر کن. تعداد تکرار را تغییر نده.",
      },
      {
        coachId: reza.id,
        athleteId: negar.id,
        templateId: tplFatLoss.id,
        title: tplFatLoss.title,
        currentWeek: 1,
        status: "active",
        coachMessage:
          "نگار عزیز، استراحت بین ست‌ها را کوتاه نگه دار. اگر احساس سرگیجه کردی استراحت را بیشتر کن.",
      },
      {
        coachId: reza.id,
        athleteId: kourosh.id,
        templateId: tplStrength.id,
        title: tplStrength.title,
        currentWeek: 4,
        status: "paused",
        coachMessage: "به دلیل درد زانو، هفته چهارم موقتاً متوقف شد.",
      },
    ])
    .returning();

  // ── زمان‌های نمونه برای گفتگوها ────────────────────────────────────────
  const now = Date.now();
  const mins = (n: number) => new Date(now - n * 60000);

  // ── فایل‌های نمونه برای نمایش بخش ارسال فایل ────────────────────────────
  const demoFiles: FileSeed[] = [];

  const imagePath = path.join(process.cwd(), "public", "demo", "form-check.jpg");
  if (existsSync(imagePath)) {
    const imageBuffer = readFileSync(imagePath);
    demoFiles.push({
      name: "فرم-پرس-بالاسینه-ست-آخر.jpg",
      mime: "image/jpeg",
      size: imageBuffer.length,
      data: imageBuffer.toString("base64"),
      uploaderRole: "athlete",
      uploaderId: amir.id,
    });
  }

  const noteText = [
    "نکات تغذیه هفته دوم — امیر تهرانی",
    "",
    "۱) وعده قبل تمرین (۹۰ دقیقه قبل): ۸۰ گرم برنج + ۱۵۰ گرم سینه مرغ + سالاد",
    "۲) وعده بعد تمرین (تا ۴۵ دقیقه): ۴۰ گرم whey + ۶۰ گرم خرما یا ۱ موز بزرگ",
    "۳) آب: حداقل ۴ لیتر در روز، در زمان تمرین هر ۱۵ دقیقه چند جرعه",
    "۴) کافئین: حداکثر ۲۰۰ میلی‌گرم، فقط قبل از تمرین‌های سنگین",
    "۵) خواب: ۸ ساعت — ریکاوری عضلانی مستقیماً به خواب وابسته است",
    "",
    "هدف کالری روز تمرین: ۳۲۵۰ کیلوکالری | پروتئین ۲۳۰ گرم",
  ].join("\n");
  const noteBuffer = Buffer.from(noteText, "utf-8");
  demoFiles.push({
    name: "نکات-تغذیه-هفته-دوم.txt",
    mime: "text/plain",
    size: noteBuffer.length,
    data: noteBuffer.toString("base64"),
    uploaderRole: "coach",
    uploaderId: reza.id,
  });

  const insertedFiles =
    demoFiles.length > 0
      ? await db.insert(files).values(demoFiles).returning()
      : [];
  const imageFile =
    insertedFiles.find((f) => f.mime === "image/jpeg") || null;
  const noteFile = insertedFiles.find((f) => f.mime === "text/plain") || null;

  // ── گفتگوها ────────────────────────────────────────────────────────────
  const messageRows: MessageSeed[] = [
    {
      coachId: reza.id,
      athleteId: amir.id,
      senderRole: "coach",
      body: "سلام امیر، برنامه جدید هفته دوم را برات فرستادم. حتماً قبل از شروع نگاهش کن.",
      attachmentType: "program",
      attachmentTitle: tplHypertrophy.title,
      attachmentId: tplHypertrophy.id,
      isRead: true,
      createdAt: mins(1440),
    },
    {
      coachId: reza.id,
      athleteId: amir.id,
      senderRole: "athlete",
      body: "سلام استاد، ممنون. دریافت شد. روز پا را همان فردا انجام بدم یا پس‌فردا؟",
      isRead: true,
      createdAt: mins(1400),
    },
    {
      coachId: reza.id,
      athleteId: amir.id,
      senderRole: "coach",
      body: "فردا بالاتنه سینه و پشت‌بازو را بزن، روز پا را شنبه بگذار. بین جلسه پا و زیربغل حداقل ۴۸ ساعت فاصله باشد.",
      isRead: true,
      createdAt: mins(1380),
    },
    {
      coachId: reza.id,
      athleteId: amir.id,
      senderRole: "athlete",
      body: "استاد امروز پرس سینه را ۸۵ کیلو ۴ ست ۹ تایی زدم، ست آخر خیلی سخت بود. زیاد است؟",
      isRead: false,
      createdAt: mins(95),
    },
    {
      coachId: reza.id,
      athleteId: amir.id,
      senderRole: "athlete",
      body: "یک ویدیو هم از فرم اجرای ست آخر گرفتم، اگر فرصت کردید نگاه کنید.",
      isRead: false,
      createdAt: mins(90),
    },

    {
      coachId: reza.id,
      athleteId: negar.id,
      senderRole: "coach",
      body: "نگار جان، برنامه چربی‌سوزی چهار هفته‌ای را شروع کردیم. هفته اول فقط روی یادگیری فرم صحیح تمرکز کن، وزنه سنگین نزن.",
      attachmentType: "program",
      attachmentTitle: tplFatLoss.title,
      attachmentId: tplFatLoss.id,
      isRead: true,
      createdAt: mins(2880),
    },
    {
      coachId: reza.id,
      athleteId: negar.id,
      senderRole: "athlete",
      body: "سلام استاد، روز اول را انجام دادم. خیلی خوب بود فقط فردای تمرین پا کمی درد داشتم.",
      isRead: true,
      createdAt: mins(600),
    },
    {
      coachId: reza.id,
      athleteId: negar.id,
      senderRole: "coach",
      body: "طبیعی است، چون تازه شروع کردی. حتماً بعد از تمرین ۱۰ دقیقه حرکات کششی انجام بده و پروتئین کافی بخور.",
      isRead: false,
      createdAt: mins(300),
    },

    {
      coachId: reza.id,
      athleteId: kourosh.id,
      senderRole: "athlete",
      body: "استاد زانوم در اسکات سنگین اذیت می‌کند. فکر کنم باید استراحت کنم.",
      isRead: true,
      createdAt: mins(4320),
    },
    {
      coachId: reza.id,
      athleteId: kourosh.id,
      senderRole: "coach",
      body: "برنامه را موقتاً متوقف کردم. اول برو فیزیوتراپی و بعد از تأیید پزشک، هفته چهارم را از ابتدا با ۱۰٪ وزنه کمتر شروع می‌کنیم.",
      isRead: true,
      createdAt: mins(4300),
    },

    {
      coachId: reza.id,
      athleteId: sina.id,
      senderRole: "athlete",
      body: "سلام استاد، می‌خوام برای دوره حجم باهاتون کار کنم. ۲ سال سابقه تمرین دارم و قدم ۱۸۰ و وزنم ۷۴ کیلو است.",
      isRead: false,
      createdAt: mins(45),
    },
  ];

  // پیام‌های دارای فایل پیوست
  if (noteFile) {
    messageRows.push({
      coachId: reza.id,
      athleteId: amir.id,
      senderRole: "coach",
      body: "نکات تغذیه هفته دوم را هم برات فرستادم، فایل را باز کن و نگاهش کن.",
      attachmentType: "file",
      attachmentTitle: noteFile.name,
      fileId: noteFile.id,
      fileName: noteFile.name,
      fileSize: noteFile.size,
      fileMime: noteFile.mime,
      isRead: true,
      createdAt: mins(1370),
    });
  }

  if (imageFile) {
    messageRows.push({
      coachId: reza.id,
      athleteId: amir.id,
      senderRole: "athlete",
      body: "استاد این عکس فرم اجرای ست آخر پرس بالاسینه است. آرنج راست کمی باز می‌شود؟",
      attachmentType: "file",
      attachmentTitle: imageFile.name,
      fileId: imageFile.id,
      fileName: imageFile.name,
      fileSize: imageFile.size,
      fileMime: imageFile.mime,
      isRead: false,
      createdAt: mins(88),
    });
  }

  await db.insert(messages).values(messageRows);

  // ── ثبت تمرین امیر (روز اول) ───────────────────────────────────────────
  await db.insert(workoutLogs).values([
    {
      assignmentId: asgAmir.id,
      athleteId: amir.id,
      dayNumber: 1,
      exerciseName: "پرس سینه هالتر",
      setIndex: 1,
      weightKg: 75,
      reps: 10,
      rpe: 7,
      done: true,
    },
    {
      assignmentId: asgAmir.id,
      athleteId: amir.id,
      dayNumber: 1,
      exerciseName: "پرس سینه هالتر",
      setIndex: 2,
      weightKg: 80,
      reps: 9,
      rpe: 8,
      done: true,
    },
    {
      assignmentId: asgAmir.id,
      athleteId: amir.id,
      dayNumber: 1,
      exerciseName: "پرس سینه هالتر",
      setIndex: 3,
      weightKg: 85,
      reps: 9,
      rpe: 9,
      done: true,
      note: "ست آخر خیلی سنگین بود",
    },
    {
      assignmentId: asgAmir.id,
      athleteId: amir.id,
      dayNumber: 1,
      exerciseName: "پرس سینه هالتر",
      setIndex: 4,
      weightKg: 85,
      reps: 8,
      rpe: 9.5,
      done: true,
    },
    {
      assignmentId: asgAmir.id,
      athleteId: amir.id,
      dayNumber: 1,
      exerciseName: "پرس بالاسینه دمبل",
      setIndex: 1,
      weightKg: 26,
      reps: 11,
      rpe: 8,
      done: true,
    },
    {
      assignmentId: asgAmir.id,
      athleteId: amir.id,
      dayNumber: 1,
      exerciseName: "پرس بالاسینه دمبل",
      setIndex: 2,
      weightKg: 26,
      reps: 10,
      rpe: 8.5,
      done: false,
    },
    {
      assignmentId: asgNegar.id,
      athleteId: negar.id,
      dayNumber: 1,
      exerciseName: "اسکات هالتر",
      setIndex: 1,
      weightKg: 35,
      reps: 14,
      rpe: 7,
      done: true,
    },
    {
      assignmentId: asgNegar.id,
      athleteId: negar.id,
      dayNumber: 1,
      exerciseName: "اسکات هالتر",
      setIndex: 2,
      weightKg: 35,
      reps: 13,
      rpe: 7.5,
      done: true,
    },
  ]);

  initialized = true;
}
