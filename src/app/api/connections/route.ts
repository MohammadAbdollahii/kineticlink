import { NextRequest, NextResponse } from "next/server";
import { db } from "@/db";
import { connections, users } from "@/db/schema";
import { and, eq } from "drizzle-orm";

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const { coachId, athleteId, requestedBy = "athlete", note } = body;

    if (!coachId || !athleteId) {
      return NextResponse.json(
        { error: "coachId و athleteId الزامی است" },
        { status: 400 }
      );
    }

    const existing = await db
      .select()
      .from(connections)
      .where(
        and(
          eq(connections.coachId, Number(coachId)),
          eq(connections.athleteId, Number(athleteId))
        )
      );

    if (existing.length > 0) {
      const [reactivated] = await db
        .update(connections)
        .set({
          status: "pending",
          requestedBy: String(requestedBy),
          note: note ? String(note) : existing[0].note,
        })
        .where(eq(connections.id, existing[0].id))
        .returning();
      return NextResponse.json({ connection: reactivated });
    }

    const [created] = await db
      .insert(connections)
      .values({
        coachId: Number(coachId),
        athleteId: Number(athleteId),
        status: "pending",
        requestedBy: String(requestedBy),
        note: note ? String(note) : null,
      })
      .returning();

    return NextResponse.json({ connection: created });
  } catch (error) {
    console.error("POST /api/connections error:", error);
    return NextResponse.json(
      { error: "ثبت درخواست همکاری ناموفق بود" },
      { status: 500 }
    );
  }
}

export async function PATCH(req: NextRequest) {
  try {
    const body = await req.json();
    const id = Number(body.id);
    const actorId = Number(body.actorId);

    if (
      !Number.isSafeInteger(id) ||
      id < 1 ||
      !Number.isSafeInteger(actorId) ||
      actorId < 1
    ) {
      return NextResponse.json(
        { error: "شناسهٔ درخواست یا کاربر معتبر نیست" },
        { status: 400 }
      );
    }

    if (body.status !== "active") {
      return NextResponse.json(
        { error: "وضعیت درخواست نامعتبر است" },
        { status: 400 }
      );
    }

    const [connection] = await db
      .select()
      .from(connections)
      .where(eq(connections.id, id))
      .limit(1);

    if (!connection) {
      return NextResponse.json(
        { error: "درخواست همکاری پیدا نشد" },
        { status: 404 }
      );
    }

    if (connection.status !== "pending") {
      return NextResponse.json(
        { error: "این درخواست دیگر در انتظار پاسخ نیست" },
        { status: 409 }
      );
    }

    const expectedRole =
      connection.requestedBy === "athlete"
        ? "coach"
        : connection.requestedBy === "coach"
          ? "athlete"
          : null;
    const expectedActorId =
      expectedRole === "coach" ? connection.coachId : connection.athleteId;

    if (!expectedRole || actorId !== expectedActorId) {
      return NextResponse.json(
        { error: "فقط دریافت‌کنندهٔ درخواست می‌تواند آن را بپذیرد" },
        { status: 403 }
      );
    }

    const [actor] = await db
      .select({ role: users.role })
      .from(users)
      .where(eq(users.id, actorId))
      .limit(1);

    if (!actor || actor.role !== expectedRole) {
      return NextResponse.json(
        { error: "نقش کاربر با دریافت‌کنندهٔ درخواست مطابقت ندارد" },
        { status: 403 }
      );
    }

    const [updated] = await db
      .update(connections)
      .set({ status: "active" })
      .where(
        and(eq(connections.id, id), eq(connections.status, "pending"))
      )
      .returning();

    if (!updated) {
      return NextResponse.json(
        { error: "این درخواست پیش‌تر پاسخ داده شده است" },
        { status: 409 }
      );
    }

    return NextResponse.json({ connection: updated });
  } catch (error) {
    console.error("PATCH /api/connections error:", error);
    return NextResponse.json(
      { error: "بروزرسانی وضعیت ارتباط ناموفق بود" },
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
    await db.delete(connections).where(eq(connections.id, Number(id)));
    return NextResponse.json({ deleted: true });
  } catch (error) {
    console.error("DELETE /api/connections error:", error);
    return NextResponse.json(
      { error: "حذف ارتباط ناموفق بود" },
      { status: 500 }
    );
  }
}
