import { NextRequest, NextResponse } from "next/server";
import { and, eq, sql } from "drizzle-orm";
import { db } from "@/db";
import { ensureSchema } from "@/db/seed";
import { exerciseLibrary, users } from "@/db/schema";
import { exerciseVideoSearchUrl } from "@/lib/exercise-utils";

export const dynamic = "force-dynamic";

function textValue(value: unknown, maxLength: number): string {
  return typeof value === "string" ? value.trim().slice(0, maxLength) : "";
}

function optionalHttpUrl(value: unknown): string | null | undefined {
  if (value === undefined || value === null || value === "") return null;
  if (typeof value !== "string") return undefined;

  try {
    const url = new URL(value.trim());
    if (url.protocol !== "https:" && url.protocol !== "http:") return undefined;
    return url.toString();
  } catch {
    return undefined;
  }
}

export async function POST(req: NextRequest) {
  try {
    const body = (await req.json()) as Record<string, unknown>;
    const coachId = Number(body.coachId);
    const name = textValue(body.name, 120);
    const englishName = textValue(body.englishName, 120);
    const muscle = textValue(body.muscle, 80);
    const equipment = textValue(body.equipment, 120);
    const instructions = textValue(body.instructions, 1000);
    const videoUrl = optionalHttpUrl(body.videoUrl);

    if (!Number.isSafeInteger(coachId) || coachId < 1) {
      return NextResponse.json({ error: "شناسه مربی معتبر نیست." }, { status: 400 });
    }
    if (name.length < 2 || !muscle || !equipment) {
      return NextResponse.json(
        { error: "نام حرکت، عضله هدف و وسیله موردنیاز الزامی است." },
        { status: 400 }
      );
    }
    if (videoUrl === undefined) {
      return NextResponse.json(
        { error: "لینک ویدئو باید یک آدرس معتبر HTTP یا HTTPS باشد." },
        { status: 400 }
      );
    }

    await ensureSchema();

    const [coach] = await db
      .select({ id: users.id })
      .from(users)
      .where(and(eq(users.id, coachId), eq(users.role, "coach")))
      .limit(1);
    if (!coach) {
      return NextResponse.json({ error: "حساب مربی پیدا نشد." }, { status: 404 });
    }

    const [existing] = await db
      .select({ id: exerciseLibrary.id })
      .from(exerciseLibrary)
      .where(
        and(
          eq(exerciseLibrary.coachId, coachId),
          sql`lower(${exerciseLibrary.name}) = ${name.toLowerCase()}`
        )
      )
      .limit(1);
    if (existing) {
      return NextResponse.json(
        { error: "این حرکت قبلاً به کتابخانه شخصی شما اضافه شده است." },
        { status: 409 }
      );
    }

    const [exercise] = await db
      .insert(exerciseLibrary)
      .values({
        coachId,
        name,
        englishName: englishName || null,
        muscle,
        equipment,
        videoUrl: videoUrl || exerciseVideoSearchUrl(name, englishName),
        instructions: instructions || null,
      })
      .returning();

    return NextResponse.json({ exercise }, { status: 201 });
  } catch (error) {
    console.error("POST /api/exercises error:", error);
    return NextResponse.json(
      { error: "افزودن حرکت به کتابخانه ناموفق بود." },
      { status: 500 }
    );
  }
}
