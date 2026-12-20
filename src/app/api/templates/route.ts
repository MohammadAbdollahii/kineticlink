import { NextRequest, NextResponse } from "next/server";
import { db } from "@/db";
import {
  programTemplates,
  templateDays,
  templateExercises,
} from "@/db/schema";
import { eq } from "drizzle-orm";
import { exerciseVideoSearchUrl } from "@/lib/exercise-utils";

function safeExerciseVideoUrl(value: unknown, exerciseName: string): string {
  if (typeof value === "string" && value.trim()) {
    try {
      const url = new URL(value.trim());
      if (url.protocol === "https:" || url.protocol === "http:") {
        return url.toString();
      }
    } catch {
      // Use the standard video search link for malformed or unsafe URLs.
    }
  }
  return exerciseVideoSearchUrl(exerciseName);
}

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const {
      coachId,
      title,
      goal = "عضله‌سازی",
      weeks = 8,
      daysPerWeek = 4,
      level = "متوسط",
      description = "",
      days = [],
      duplicateFromId,
    } = body;

    if (!coachId) {
      return NextResponse.json(
        { error: "coachId الزامی است" },
        { status: 400 }
      );
    }

    // ── کپی از یک برنامه ذخیره‌شده (استفاده مجدد سریع) ──────────────────
    if (duplicateFromId) {
      const sourceRows = await db
        .select()
        .from(programTemplates)
        .where(eq(programTemplates.id, Number(duplicateFromId)));
      if (sourceRows.length === 0) {
        return NextResponse.json(
          { error: "برنامه مبدأ یافت نشد" },
          { status: 404 }
        );
      }
      const source = sourceRows[0];
      const sourceDays = await db
        .select()
        .from(templateDays)
        .where(eq(templateDays.templateId, source.id));
      const sourceExercises = await db
        .select()
        .from(templateExercises);

      const [copy] = await db
        .insert(programTemplates)
        .values({
          coachId: Number(coachId),
          title: title || `${source.title} (کپی)`,
          goal: source.goal,
          weeks: source.weeks,
          daysPerWeek: source.daysPerWeek,
          level: source.level,
          description: source.description,
          timesAssigned: 0,
        })
        .returning();

      for (const day of sourceDays) {
        const [newDay] = await db
          .insert(templateDays)
          .values({
            templateId: copy.id,
            dayNumber: day.dayNumber,
            title: day.title,
          })
          .returning();
        const dayExercises = sourceExercises.filter(
          (e) => e.templateDayId === day.id
        );
        if (dayExercises.length > 0) {
          await db.insert(templateExercises).values(
            dayExercises.map((e) => ({
              templateDayId: newDay.id,
              orderIndex: e.orderIndex,
              name: e.name,
              sets: e.sets,
              reps: e.reps,
              restSec: e.restSec,
              rpe: e.rpe,
              note: e.note,
              videoUrl: e.videoUrl,
            }))
          );
        }
      }

      return NextResponse.json({ templateId: copy.id, duplicated: true });
    }

    // ── ساخت برنامه جدید همراه با روزها و حرکات ─────────────────────────
    if (!title) {
      return NextResponse.json(
        { error: "عنوان برنامه الزامی است" },
        { status: 400 }
      );
    }

    const [tpl] = await db
      .insert(programTemplates)
      .values({
        coachId: Number(coachId),
        title: String(title),
        goal: String(goal),
        weeks: Number(weeks),
        daysPerWeek: Number(daysPerWeek),
        level: String(level),
        description: description ? String(description) : null,
      })
      .returning();

    const dayList: Array<{ title?: string; exercises?: unknown[] }> =
      Array.isArray(days) && days.length > 0
        ? days
        : [{ title: "روز اول", exercises: [] }];

    for (let i = 0; i < dayList.length; i++) {
      const day = dayList[i];
      const [dayRow] = await db
        .insert(templateDays)
        .values({
          templateId: tpl.id,
          dayNumber: i + 1,
          title: String(day.title || `روز ${i + 1}`),
        })
        .returning();

      const exercises = Array.isArray(day.exercises) ? day.exercises : [];
      if (exercises.length > 0) {
        await db.insert(templateExercises).values(
          exercises.map((raw: unknown, idx: number) => {
            const e = (raw || {}) as Record<string, unknown>;
            const name = String(e.name || "حرکت جدید");
            return {
              templateDayId: dayRow.id,
              orderIndex: idx + 1,
              name,
              sets: Number(e.sets || 3),
              reps: String(e.reps || "10-12"),
              restSec: Number(e.restSec || 90),
              rpe: Number(e.rpe || 8),
              note: e.note ? String(e.note) : null,
              videoUrl: safeExerciseVideoUrl(e.videoUrl, name),
            };
          })
        );
      }
    }

    return NextResponse.json({ templateId: tpl.id });
  } catch (error) {
    console.error("POST /api/templates error:", error);
    return error instanceof Error
      ? NextResponse.json({ error: error.message }, { status: 500 })
      : NextResponse.json(
          { error: "ذخیره برنامه ناموفق بود" },
          { status: 500 }
        );
  }
}

export async function PATCH(req: NextRequest) {
  try {
    const body = await req.json();
    const { id, title, goal, weeks, daysPerWeek, level, description, isArchived } =
      body;
    if (!id) {
      return NextResponse.json({ error: "id الزامی است" }, { status: 400 });
    }

    const rows = await db
      .select()
      .from(programTemplates)
      .where(eq(programTemplates.id, Number(id)));
    if (rows.length === 0) {
      return NextResponse.json({ error: "برنامه یافت نشد" }, { status: 404 });
    }
    const cur = rows[0];

    const [updated] = await db
      .update(programTemplates)
      .set({
        title: title !== undefined ? String(title) : cur.title,
        goal: goal !== undefined ? String(goal) : cur.goal,
        weeks: weeks !== undefined ? Number(weeks) : cur.weeks,
        daysPerWeek:
          daysPerWeek !== undefined ? Number(daysPerWeek) : cur.daysPerWeek,
        level: level !== undefined ? String(level) : cur.level,
        description:
          description !== undefined ? String(description) : cur.description,
        isArchived:
          isArchived !== undefined ? Boolean(isArchived) : cur.isArchived,
      })
      .where(eq(programTemplates.id, Number(id)))
      .returning();

    return NextResponse.json({ template: updated });
  } catch (error) {
    console.error("PATCH /api/templates error:", error);
    return NextResponse.json(
      { error: "بروزرسانی برنامه ناموفق بود" },
      { status: 500 }
    );
  }
}

export async function DELETE(req: NextRequest) {
  try {
    const { searchParams } = new URL(req.url);
    const id = searchParams.get("id");
    if (!id) {
      return NextResponse.json({ error: "id الزامی است" }, { status: 400 });
    }
    const days = await db
      .select()
      .from(templateDays)
      .where(eq(templateDays.templateId, Number(id)));
    for (const d of days) {
      await db
        .delete(templateExercises)
        .where(eq(templateExercises.templateDayId, d.id));
    }
    await db.delete(templateDays).where(eq(templateDays.templateId, Number(id)));
    await db
      .delete(programTemplates)
      .where(eq(programTemplates.id, Number(id)));
    return NextResponse.json({ deleted: true });
  } catch (error) {
    console.error("DELETE /api/templates error:", error);
    return NextResponse.json(
      { error: "حذف برنامه ناموفق بود" },
      { status: 500 }
    );
  }
}
