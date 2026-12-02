import { NextRequest, NextResponse } from "next/server";
import { db } from "@/db";
import { workoutLogs } from "@/db/schema";
import { and, eq } from "drizzle-orm";

// ثبت یا بروزرسانی یک ست (بر اساس برنامه + روز + حرکت + شماره ست)
export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const {
      assignmentId,
      athleteId,
      dayNumber,
      exerciseName,
      setIndex,
      weightKg = 0,
      reps = 0,
      rpe = 8,
      done = false,
      note,
    } = body;

    if (!assignmentId || !athleteId || !exerciseName) {
      return NextResponse.json(
        { error: "assignmentId، athleteId و exerciseName الزامی است" },
        { status: 400 }
      );
    }

    const existing = await db
      .select()
      .from(workoutLogs)
      .where(
        and(
          eq(workoutLogs.assignmentId, Number(assignmentId)),
          eq(workoutLogs.dayNumber, Number(dayNumber)),
          eq(workoutLogs.exerciseName, String(exerciseName)),
          eq(workoutLogs.setIndex, Number(setIndex))
        )
      );

    if (existing.length > 0) {
      const cur = existing[0];
      const [updated] = await db
        .update(workoutLogs)
        .set({
          weightKg: weightKg !== undefined ? Number(weightKg) : cur.weightKg,
          reps: reps !== undefined ? Number(reps) : cur.reps,
          rpe: rpe !== undefined ? Number(rpe) : cur.rpe,
          done: done !== undefined ? Boolean(done) : cur.done,
          note: note !== undefined ? note : cur.note,
          loggedAt: new Date(),
        })
        .where(eq(workoutLogs.id, cur.id))
        .returning();
      return NextResponse.json({ log: updated });
    }

    const [created] = await db
      .insert(workoutLogs)
      .values({
        assignmentId: Number(assignmentId),
        athleteId: Number(athleteId),
        dayNumber: Number(dayNumber),
        exerciseName: String(exerciseName),
        setIndex: Number(setIndex),
        weightKg: Number(weightKg),
        reps: Number(reps),
        rpe: Number(rpe),
        done: Boolean(done),
        note: note ? String(note) : null,
      })
      .returning();

    return NextResponse.json({ log: created });
  } catch (error) {
    console.error("POST /api/logs error:", error);
    return NextResponse.json(
      { error: "ثبت تمرین ناموفق بود" },
      { status: 500 }
    );
  }
}
