import { NextRequest, NextResponse } from "next/server";
import { db } from "@/db";
import { messages } from "@/db/schema";
import { and, eq, ne } from "drizzle-orm";

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const {
      coachId,
      athleteId,
      senderRole,
      body: text,
      attachmentType,
      attachmentTitle,
      attachmentId,
      fileId,
      fileName,
      fileSize,
      fileMime,
    } = body;

    if (!coachId || !athleteId || !senderRole) {
      return NextResponse.json(
        { error: "coachId، athleteId و senderRole الزامی است" },
        { status: 400 }
      );
    }
    if (!text || String(text).trim().length === 0) {
      return NextResponse.json(
        { error: "متن پیام نمی‌تواند خالی باشد" },
        { status: 400 }
      );
    }

    const [created] = await db
      .insert(messages)
      .values({
        coachId: Number(coachId),
        athleteId: Number(athleteId),
        senderRole: senderRole === "coach" ? "coach" : "athlete",
        body: String(text).trim(),
        attachmentType: attachmentType ? String(attachmentType) : null,
        attachmentTitle: attachmentTitle ? String(attachmentTitle) : null,
        attachmentId: attachmentId ? Number(attachmentId) : null,
        fileId: fileId ? Number(fileId) : null,
        fileName: fileName ? String(fileName) : null,
        fileSize: fileSize ? Number(fileSize) : null,
        fileMime: fileMime ? String(fileMime) : null,
        isRead: false,
      })
      .returning();

    return NextResponse.json({ message: created });
  } catch (error) {
    console.error("POST /api/messages error:", error);
    return NextResponse.json(
      { error: "ارسال پیام ناموفق بود" },
      { status: 500 }
    );
  }
}

// خوانده‌شدن همه پیام‌های یک گفتگو (به‌جز پیام‌های خود کاربر)
export async function PATCH(req: NextRequest) {
  try {
    const body = await req.json();
    const { coachId, athleteId, viewerRole } = body;

    if (!coachId || !athleteId) {
      return NextResponse.json(
        { error: "coachId و athleteId الزامی است" },
        { status: 400 }
      );
    }

    const otherRole = viewerRole === "coach" ? "athlete" : "coach";

    await db
      .update(messages)
      .set({ isRead: true })
      .where(
        and(
          eq(messages.coachId, Number(coachId)),
          eq(messages.athleteId, Number(athleteId)),
          eq(messages.senderRole, otherRole),
          ne(messages.isRead, true)
        )
      );

    return NextResponse.json({ markedRead: true });
  } catch (error) {
    console.error("PATCH /api/messages error:", error);
    return NextResponse.json(
      { error: "بروزرسانی وضعیت خوانده‌شدن ناموفق بود" },
      { status: 500 }
    );
  }
}
