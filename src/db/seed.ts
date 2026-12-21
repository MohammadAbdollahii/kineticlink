
import { pool } from "./index";
import { DEFAULT_EXERCISES } from "./exercise-catalog";
import { exerciseVideoSearchUrl } from "@/lib/exercise-utils";

let schemaPromise: Promise<void> | null = null;

async function seedDefaultExercises(): Promise<void> {
  const params: string[] = [];
  const rows = DEFAULT_EXERCISES.map((exercise, index) => {
    const offset = index * 6;
    params.push(
      exercise.name,
      exercise.englishName,
      exercise.muscle,
      exercise.equipment,
      exerciseVideoSearchUrl(exercise.name, exercise.englishName),
      exercise.instructions
    );
    return `($${offset + 1}, $${offset + 2}, $${offset + 3}, $${offset + 4}, $${offset + 5}, $${offset + 6})`;
  });
  const catalogCte = `WITH catalog(name, english_name, muscle, equipment, video_url, instructions) AS (VALUES ${rows.join(", ")})`;

  // Enrich the original starter rows without overwriting coach-supplied data.
  await pool.query(
    `${catalogCte}
      UPDATE kp_exercise_library AS existing
      SET english_name = COALESCE(NULLIF(existing.english_name, ''), catalog.english_name),
          video_url = COALESCE(NULLIF(existing.video_url, ''), catalog.video_url),
          instructions = COALESCE(NULLIF(existing.instructions, ''), catalog.instructions)
      FROM catalog
      WHERE existing.coach_id IS NULL
        AND lower(existing.name) = lower(catalog.name);`,
    params
  );

  // Add the rest of the shared library idempotently. Coach-owned exercises are
  // kept separate even when they happen to have the same name.
  await pool.query(
    `${catalogCte}
      INSERT INTO kp_exercise_library
        (name, english_name, muscle, equipment, video_url, instructions, coach_id)
      SELECT catalog.name, catalog.english_name, catalog.muscle, catalog.equipment,
             catalog.video_url, catalog.instructions, NULL
      FROM catalog
      WHERE NOT EXISTS (
        SELECT 1
        FROM kp_exercise_library AS existing
        WHERE existing.coach_id IS NULL
          AND lower(existing.name) = lower(catalog.name)
      )
      ON CONFLICT (lower(name)) WHERE coach_id IS NULL DO NOTHING;`,
    params
  );
}

export async function ensureSchema(): Promise<void> {
  if (!schemaPromise) {
    schemaPromise = pool
      .query(`
        CREATE TABLE IF NOT EXISTS kp_users (
          id SERIAL PRIMARY KEY,
          role TEXT NOT NULL,
          name TEXT NOT NULL,
          handle TEXT NOT NULL,
          password_hash TEXT,
          avatar_color TEXT NOT NULL DEFAULT '#D7FF3E',
          phone TEXT,
          gym_name TEXT,
          specialty TEXT,
          bio TEXT,
          created_at TIMESTAMP DEFAULT NOW()
        );

        ALTER TABLE kp_users
          ADD COLUMN IF NOT EXISTS password_hash TEXT;

        CREATE UNIQUE INDEX IF NOT EXISTS kp_users_handle_unique
          ON kp_users (LOWER(handle));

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
          note TEXT,
          video_url TEXT
        );

        ALTER TABLE kp_template_exercises
          ADD COLUMN IF NOT EXISTS video_url TEXT;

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

        ALTER TABLE kp_messages
          ADD COLUMN IF NOT EXISTS file_id INTEGER;

        ALTER TABLE kp_messages
          ADD COLUMN IF NOT EXISTS file_name TEXT;

        ALTER TABLE kp_messages
          ADD COLUMN IF NOT EXISTS file_size INTEGER;

        ALTER TABLE kp_messages
          ADD COLUMN IF NOT EXISTS file_mime TEXT;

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
          english_name TEXT,
          muscle TEXT NOT NULL,
          equipment TEXT NOT NULL,
          video_url TEXT,
          instructions TEXT,
          coach_id INTEGER,
          created_at TIMESTAMP DEFAULT NOW()
        );

        ALTER TABLE kp_exercise_library
          ADD COLUMN IF NOT EXISTS english_name TEXT;
        ALTER TABLE kp_exercise_library
          ADD COLUMN IF NOT EXISTS video_url TEXT;
        ALTER TABLE kp_exercise_library
          ADD COLUMN IF NOT EXISTS instructions TEXT;
        ALTER TABLE kp_exercise_library
          ADD COLUMN IF NOT EXISTS coach_id INTEGER;
        ALTER TABLE kp_exercise_library
          ADD COLUMN IF NOT EXISTS created_at TIMESTAMP DEFAULT NOW();

        CREATE UNIQUE INDEX IF NOT EXISTS kp_exercise_library_shared_name_unique
          ON kp_exercise_library (LOWER(name))
          WHERE coach_id IS NULL;
      `)
      .then(async () => {
        await seedDefaultExercises();
      })
      .catch((error) => {
        schemaPromise = null;
        throw error;
      });
  }

  await schemaPromise;
}
