import { NextRequest, NextResponse } from "next/server";
import { db } from "@/db";
import { connections } from "@/db/schema";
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
    const { id, status } = body;
    if (!id) {
      return NextResponse.json({ error: "id الزامی است" }, { status: 400 });
    }

    const [updated] = await db
      .update(connections)
      .set({ status: status === "active" ? "active" : "pending" })
      .where(eq(connections.id, Number(id)))
      .returning();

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
