import { NextRequest, NextResponse } from "next/server";
import { db } from "@/db";
import { assignments, programTemplates, messages } from "@/db/schema";
import { eq } from "drizzle-orm";

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const { coachId, athleteId, templateId, coachMessage, sendMessage } = body;

    if (!coachId || !athleteId || !templateId) {
      return NextResponse.json(
        { error: "coachId، athleteId و templateId الزامی است" },
        { status: 400 }
      );
    }

    const tplRows = await db
      .select()
      .from(programTemplates)
      .where(eq(programTemplates.id, Number(templateId)));
    if (tplRows.length === 0) {
      return NextResponse.json({ error: "برنامه یافت نشد" }, { status: 404 });
    }
    const tpl = tplRows[0];

    // یک برنامه فعال قبلی برای این ورزشکار وجود داشته باشد، غیرفعال می‌شود
    const current = await db
      .select()
      .from(assignments)
      .where(eq(assignments.athleteId, Number(athleteId)));
    for (const a of current) {
      if (a.status === "active") {
        await db
          .update(assignments)
          .set({ status: "done" })
          .where(eq(assignments.id, a.id));
      }
    }

    const [created] = await db
      .insert(assignments)
      .values({
        coachId: Number(coachId),
        athleteId: Number(athleteId),
        templateId: Number(templateId),
        title: tpl.title,
        currentWeek: 1,
        status: "active",
        coachMessage: coachMessage ? String(coachMessage) : null,
      })
      .returning();

    // شمارنده استفاده مجدد برنامه افزایش می‌یابد
    await db
      .update(programTemplates)
      .set({ timesAssigned: tpl.timesAssigned + 1 })
      .where(eq(programTemplates.id, tpl.id));

    // برنامه به‌صورت خودکار در چت مربی و ورزشکار ارسال می‌شود
    if (sendMessage !== false) {
      await db.insert(messages).values({
        coachId: Number(coachId),
        athleteId: Number(athleteId),
        senderRole: "coach",
        body: coachMessage
          ? String(coachMessage)
          : `برنامه «${tpl.title}» برات فعال شد. موفق باشی!`,
        attachmentType: "program",
        attachmentTitle: tpl.title,
        attachmentId: tpl.id,
        isRead: false,
      });
    }

    return NextResponse.json({ assignment: created });
  } catch (error) {
    console.error("POST /api/assignments error:", error);
    return NextResponse.json(
      { error: "اختصاص برنامه ناموفق بود" },
      { status: 500 }
    );
  }
}

export async function PATCH(req: NextRequest) {
  try {
    const body = await req.json();
    const { id, status, currentWeek, coachMessage } = body;
    if (!id) {
      return NextResponse.json({ error: "id الزامی است" }, { status: 400 });
    }

    const rows = await db
      .select()
      .from(assignments)
      .where(eq(assignments.id, Number(id)));
    if (rows.length === 0) {
      return NextResponse.json({ error: "برنامه فعال یافت نشد" }, { status: 404 });
    }
    const cur = rows[0];

    const [updated] = await db
      .update(assignments)
      .set({
        status: status !== undefined ? String(status) : cur.status,
        currentWeek:
          currentWeek !== undefined ? Number(currentWeek) : cur.currentWeek,
        coachMessage:
          coachMessage !== undefined ? String(coachMessage) : cur.coachMessage,
      })
      .where(eq(assignments.id, Number(id)))
      .returning();

    return NextResponse.json({ assignment: updated });
  } catch (error) {
    console.error("PATCH /api/assignments error:", error);
    return NextResponse.json(
      { error: "بروزرسانی برنامه ورزشکار ناموفق بود" },
      { status: 500 }
    );
  }
}
