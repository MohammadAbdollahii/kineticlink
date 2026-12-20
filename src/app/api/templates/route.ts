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
    const body = (await req.json()) as Record<string, unknown>;
    if (!body || typeof body !== "object" || Array.isArray(body)) {
      return NextResponse.json({ error: "درخواست نامعتبر است" }, { status: 400 });
    }

    const id = Number(body.id);
    if (!Number.isSafeInteger(id) || id <= 0) {
      return NextResponse.json({ error: "id معتبر الزامی است" }, { status: 400 });
    }

    const hasDays = Object.prototype.hasOwnProperty.call(body, "days");
    if (hasDays && (!Array.isArray(body.days) || body.days.length === 0)) {
      return NextResponse.json(
        { error: "برنامه باید دست‌کم یک روز تمرینی داشته باشد" },
        { status: 400 }
      );
    }
    if (hasDays) {
      for (const rawDay of body.days as unknown[]) {
        if (!rawDay || typeof rawDay !== "object" || Array.isArray(rawDay)) {
          return NextResponse.json(
            { error: "ساختار روزهای برنامه نامعتبر است" },
            { status: 400 }
          );
        }
        const day = rawDay as Record<string, unknown>;
        if (day.exercises !== undefined && !Array.isArray(day.exercises)) {
          return NextResponse.json(
            { error: "ساختار حرکات برنامه نامعتبر است" },
            { status: 400 }
          );
        }
      }
    }
    if (
      body.title !== undefined &&
      (typeof body.title !== "string" || !body.title.trim())
    ) {
      return NextResponse.json(
        { error: "عنوان برنامه الزامی است" },
        { status: 400 }
      );
    }
    if (
      body.goal !== undefined &&
      (typeof body.goal !== "string" || !body.goal.trim())
    ) {
      return NextResponse.json({ error: "هدف برنامه نامعتبر است" }, { status: 400 });
    }
    if (
      body.level !== undefined &&
      (typeof body.level !== "string" || !body.level.trim())
    ) {
      return NextResponse.json({ error: "سطح برنامه نامعتبر است" }, { status: 400 });
    }
    if (
      body.description !== undefined &&
      body.description !== null &&
      typeof body.description !== "string"
    ) {
      return NextResponse.json(
        { error: "توضیحات برنامه نامعتبر است" },
        { status: 400 }
      );
    }
    if (body.isArchived !== undefined && typeof body.isArchived !== "boolean") {
      return NextResponse.json({ error: "وضعیت آرشیو نامعتبر است" }, { status: 400 });
    }

    const weeks = body.weeks === undefined ? undefined : Number(body.weeks);
    const daysPerWeek =
      body.daysPerWeek === undefined ? undefined : Number(body.daysPerWeek);
    if (weeks !== undefined && (!Number.isInteger(weeks) || weeks < 1)) {
      return NextResponse.json({ error: "تعداد هفته نامعتبر است" }, { status: 400 });
    }
    if (
      daysPerWeek !== undefined &&
      (!Number.isInteger(daysPerWeek) || daysPerWeek < 1 || daysPerWeek > 7)
    ) {
      return NextResponse.json(
        { error: "تعداد روزهای تمرین در هفته نامعتبر است" },
        { status: 400 }
      );
    }

    const requestedDays = hasDays ? (body.days as unknown[]) : [];
    const result = await db.transaction(async (tx) => {
      const rows = await tx
        .select()
        .from(programTemplates)
        .where(eq(programTemplates.id, id));
      if (rows.length === 0) return null;

      const current = rows[0];
      const [updated] = await tx
        .update(programTemplates)
        .set({
          title:
            body.title !== undefined ? (body.title as string).trim() : current.title,
          goal:
            body.goal !== undefined ? (body.goal as string).trim() : current.goal,
          weeks: weeks !== undefined ? weeks : current.weeks,
          daysPerWeek:
            daysPerWeek !== undefined ? daysPerWeek : current.daysPerWeek,
          level:
            body.level !== undefined ? (body.level as string).trim() : current.level,
          description:
            body.description === undefined
              ? current.description
              : typeof body.description === "string" && body.description.trim()
                ? body.description.trim()
                : null,
          isArchived:
            body.isArchived !== undefined
              ? (body.isArchived as boolean)
              : current.isArchived,
        })
        .where(eq(programTemplates.id, id))
        .returning();

      if (hasDays) {
        const currentDays = await tx
          .select()
          .from(templateDays)
          .where(eq(templateDays.templateId, id));
        for (const day of currentDays) {
          await tx
            .delete(templateExercises)
            .where(eq(templateExercises.templateDayId, day.id));
        }
        await tx
          .delete(templateDays)
          .where(eq(templateDays.templateId, id));

        for (let dayIndex = 0; dayIndex < requestedDays.length; dayIndex++) {
          const rawDay = requestedDays[dayIndex] as Record<string, unknown>;
          const dayTitle =
            typeof rawDay.title === "string" && rawDay.title.trim()
              ? rawDay.title.trim()
              : `روز ${dayIndex + 1}`;
          const [newDay] = await tx
            .insert(templateDays)
            .values({
              templateId: id,
              dayNumber: dayIndex + 1,
              title: dayTitle,
            })
            .returning();

          const rawExercises = Array.isArray(rawDay.exercises)
            ? rawDay.exercises
            : [];
          const exerciseValues = rawExercises.flatMap((rawExercise, orderIndex) => {
            if (
              !rawExercise ||
              typeof rawExercise !== "object" ||
              Array.isArray(rawExercise)
            ) {
              return [];
            }
            const exercise = rawExercise as Record<string, unknown>;
            const name = typeof exercise.name === "string" ? exercise.name.trim() : "";
            if (!name) return [];

            const rawSets = Number(exercise.sets);
            const rawRestSec = Number(exercise.restSec);
            const rawRpe = Number(exercise.rpe);
            return [
              {
                templateDayId: newDay.id,
                orderIndex: orderIndex + 1,
                name,
                sets: Number.isFinite(rawSets) ? Math.max(1, Math.trunc(rawSets)) : 3,
                reps:
                  typeof exercise.reps === "string" && exercise.reps.trim()
                    ? exercise.reps.trim()
                    : "10-12",
                restSec: Number.isFinite(rawRestSec)
                  ? Math.max(0, Math.trunc(rawRestSec))
                  : 90,
                rpe: Number.isFinite(rawRpe)
                  ? Math.min(10, Math.max(1, rawRpe))
                  : 8,
                note:
                  typeof exercise.note === "string" && exercise.note.trim()
                    ? exercise.note.trim()
                    : null,
                videoUrl: safeExerciseVideoUrl(exercise.videoUrl, name),
              },
            ];
          });
          if (exerciseValues.length > 0) {
            await tx.insert(templateExercises).values(exerciseValues);
          }
        }
      }

      return updated || current;
    });

    if (!result) {
      return NextResponse.json({ error: "برنامه یافت نشد" }, { status: 404 });
    }
    return NextResponse.json({ template: result });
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
