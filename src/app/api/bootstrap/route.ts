import { NextResponse } from "next/server";
import { db } from "@/db";
import { ensureSchema } from "@/db/seed";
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
} from "@/db/schema";
import { asc, desc } from "drizzle-orm";
import { toPublicUser } from "@/lib/auth";

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    await ensureSchema();

    const [
      allUsers,
      allConnections,
      allTemplates,
      allDays,
      allExercises,
      allAssignments,
      allMessages,
      allLogs,
      allLibrary,
    ] = await Promise.all([
      db.select().from(users).orderBy(asc(users.id)),
      db.select().from(connections).orderBy(asc(connections.id)),
      db
        .select()
        .from(programTemplates)
        .orderBy(asc(programTemplates.coachId), asc(programTemplates.id)),
      db
        .select()
        .from(templateDays)
        .orderBy(asc(templateDays.dayNumber), asc(templateDays.id)),
      db
        .select()
        .from(templateExercises)
        .orderBy(asc(templateExercises.orderIndex), asc(templateExercises.id)),
      db.select().from(assignments).orderBy(asc(assignments.id)),
      db.select().from(messages).orderBy(desc(messages.id)),
      db.select().from(workoutLogs).orderBy(asc(workoutLogs.id)),
      db.select().from(exerciseLibrary).orderBy(asc(exerciseLibrary.id)),
    ]);

    const templates = allTemplates.map((t) => ({
      ...t,
      days: allDays
        .filter((d) => d.templateId === t.id)
        .map((d) => ({
          ...d,
          exercises: allExercises.filter((e) => e.templateDayId === d.id),
        })),
    }));

    return NextResponse.json({
      users: allUsers.map(toPublicUser),
      connections: allConnections,
      templates,
      assignments: allAssignments,
      messages: allMessages,
      logs: allLogs,
      library: allLibrary,
    });
  } catch (error) {
    console.error("bootstrap error:", error);
    return NextResponse.json(
      { error: "Failed to load app data" },
      { status: 500 }
    );
  }
}

