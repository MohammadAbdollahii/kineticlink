import { NextRequest, NextResponse } from "next/server";
import { db } from "@/db";
import { files } from "@/db/schema";

export const dynamic = "force-dynamic";

const MAX_BYTES = 8 * 1024 * 1024; // ۸ مگابایت

export async function POST(req: NextRequest) {
  try {
    const form = await req.formData();
    const file = form.get("file");

    if (!file || typeof file === "string") {
      return NextResponse.json(
        { error: "فایلی دریافت نشد" },
        { status: 400 }
      );
    }

    const uploaded = file as File;
    if (uploaded.size === 0) {
      return NextResponse.json(
        { error: "فایل خالی است" },
        { status: 400 }
      );
    }
    if (uploaded.size > MAX_BYTES) {
      return NextResponse.json(
        { error: "حجم فایل باید کمتر از ۸ مگابایت باشد" },
        { status: 413 }
      );
    }

    const buffer = Buffer.from(await uploaded.arrayBuffer());
    const uploaderRole = String(form.get("uploaderRole") || "coach");
    const uploaderId = Number(form.get("uploaderId") || 0);

    const [created] = await db
      .insert(files)
      .values({
        name: uploaded.name || "file",
        mime: uploaded.type || "application/octet-stream",
        size: uploaded.size,
        data: buffer.toString("base64"),
        uploaderRole: uploaderRole === "athlete" ? "athlete" : "coach",
        uploaderId,
      })
      .returning();

    return NextResponse.json({
      file: {
        id: created.id,
        name: created.name,
        mime: created.mime,
        size: created.size,
      },
    });
  } catch (error) {
    console.error("POST /api/files error:", error);
    return NextResponse.json(
      { error: "آپلود فایل ناموفق بود" },
      { status: 500 }
    );
  }
}
