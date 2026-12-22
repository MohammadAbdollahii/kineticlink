
import { NextRequest, NextResponse } from "next/server";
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
import { asc, desc, eq, sql } from "drizzle-orm";
import { hashPassword, toPublicUser } from "@/lib/auth";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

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
      db.select().from(programTemplates)
        .orderBy(asc(programTemplates.coachId), asc(programTemplates.id)),
      db.select().from(templateDays)
        .orderBy(asc(templateDays.dayNumber), asc(templateDays.id)),
      db.select().from(templateExercises)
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
          exercises: allExercises.filter(
            (e) => e.templateDayId === d.id
          ),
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

function optionalText(value: unknown): string | null {
  if (value === undefined || value === null) return null;
  const text = String(value).trim();
  return text.length > 0 ? text : null;
}

function isPostgresErrorCode(error: unknown, code: string): boolean {
  return (
    typeof error === "object" &&
    error !== null &&
    "code" in error &&
    (error as { code?: unknown }).code === code
  );
}

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const name = typeof body.name === "string" ? body.name.trim() : "";
    const handle =
      typeof body.handle === "string" ? body.handle.trim().toLowerCase() : "";
    const role = body.role;

    if (!name || !handle) {
      return NextResponse.json(
        { error: "نام و نام کاربری الزامی است." },
        { status: 400 }
      );
    }
    if (role !== "coach" && role !== "athlete") {
      return NextResponse.json(
        { error: "نقش حساب باید مربی یا ورزشکار باشد." },
        { status: 400 }
      );
    }
    if (!/^[a-z0-9._-]{3,32}$/.test(handle)) {
      return NextResponse.json(
        { error: "نام کاربری باید ۳ تا ۳۲ حرف لاتین، عدد یا . _ - باشد." },
        { status: 400 }
      );
    }

    const password = typeof body.password === "string" ? body.password : "";
    if (password.length < 8 || password.length > 128) {
      return NextResponse.json(
        { error: "رمز عبور باید بین ۸ تا ۱۲۸ نویسه باشد." },
        { status: 400 }
      );
    }

    await ensureSchema();
    const existing = await db
      .select({ id: users.id })
      .from(users)
      .where(sql`lower(${users.handle}) = ${handle}`)
      .limit(1);

    if (existing.length > 0) {
      return NextResponse.json(
        { error: "این نام کاربری قبلاً استفاده شده است." },
        { status: 409 }
      );
    }

    const [user] = await db
      .insert(users)
      .values({
        role,
        name,
        handle,
        passwordHash: await hashPassword(password),
        phone: optionalText(body.phone),
        gymName: role === "coach" ? optionalText(body.gymName) : null,
        specialty: optionalText(body.specialty),
        bio: optionalText(body.bio),
      })
      .returning();

    return NextResponse.json({ user: toPublicUser(user) }, { status: 201 });
  } catch (error) {
    if (isPostgresErrorCode(error, "23505")) {
      return NextResponse.json(
        { error: "این نام کاربری قبلاً استفاده شده است." },
        { status: 409 }
      );
    }

    console.error("POST /api/users error:", error);
    return NextResponse.json(
      { error: "ساخت حساب ناموفق بود." },
      { status: 500 }
    );
  }
}

export async function PATCH(req: NextRequest) {
  try {
    const body = await req.json();
    const id = Number(body.id);
    if (!Number.isSafeInteger(id) || id < 1) {
      return NextResponse.json({ error: "شناسه کاربر معتبر نیست." }, { status: 400 });
    }

    const updates: Partial<typeof users.$inferInsert> = {};
    if (body.name !== undefined) {
      const name = typeof body.name === "string" ? body.name.trim() : "";
      if (!name) {
        return NextResponse.json(
          { error: "نام نمی‌تواند خالی باشد." },
          { status: 400 }
        );
      }
      updates.name = name;
    }
    if (body.phone !== undefined) updates.phone = optionalText(body.phone);
    if (body.gymName !== undefined) updates.gymName = optionalText(body.gymName);
    if (body.specialty !== undefined) {
      updates.specialty = optionalText(body.specialty);
    }
    if (body.bio !== undefined) updates.bio = optionalText(body.bio);
    if (body.avatarColor !== undefined) {
      const avatarColor = String(body.avatarColor);
      if (!/^#[0-9a-f]{6}$/i.test(avatarColor)) {
        return NextResponse.json(
          { error: "رنگ پروفایل معتبر نیست." },
          { status: 400 }
        );
      }
      updates.avatarColor = avatarColor;
    }

    if (Object.keys(updates).length === 0) {
      return NextResponse.json(
        { error: "تغییری برای ذخیره وجود ندارد." },
        { status: 400 }
      );
    }

    await ensureSchema();
    const [user] = await db
      .update(users)
      .set(updates)
      .where(eq(users.id, id))
      .returning();

    if (!user) {
      return NextResponse.json(
        { error: "حساب کاربری پیدا نشد." },
        { status: 404 }
      );
    }

    return NextResponse.json({ user: toPublicUser(user) });
  } catch (error) {
    console.error("PATCH /api/users error:", error);
    return NextResponse.json(
      { error: "بروزرسانی حساب ناموفق بود." },
      { status: 500 }
    );
  }
}
