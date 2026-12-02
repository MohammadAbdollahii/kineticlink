import { NextRequest, NextResponse } from "next/server";
import { db } from "@/db";
import { files } from "@/db/schema";
import { eq } from "drizzle-orm";

export const dynamic = "force-dynamic";

export async function GET(
  req: NextRequest,
  ctx: { params: Promise<{ id: string }> }
) {
  try {
    const { id } = await ctx.params;
    const rows = await db.select().from(files).where(eq(files.id, Number(id)));

    if (rows.length === 0) {
      return NextResponse.json({ error: "فایل یافت نشد" }, { status: 404 });
    }

    const row = rows[0];
    const buffer = Buffer.from(row.data, "base64");
    const download = req.nextUrl.searchParams.get("download") === "1";
    const encodedName = encodeURIComponent(row.name);

    const baseMime = row.mime || "application/octet-stream";
    // فایل‌های متنی باید با UTF-8 سرو شوند تا متن فارسی درست نمایش داده شود
    const contentType =
      baseMime.startsWith("text/") && !baseMime.includes("charset")
        ? `${baseMime}; charset=utf-8`
        : baseMime;

    return new NextResponse(new Uint8Array(buffer), {
      status: 200,
      headers: {
        "Content-Type": contentType,
        "Content-Length": String(buffer.length),
        "Content-Disposition": `${download ? "attachment" : "inline"}; filename*=UTF-8''${encodedName}`,
        "Cache-Control": "private, max-age=3600",
      },
    });
  } catch (error) {
    console.error("GET /api/files/[id] error:", error);
    return NextResponse.json(
      { error: "دریافت فایل ناموفق بود" },
      { status: 500 }
    );
  }
}
