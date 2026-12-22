import { NextRequest, NextResponse } from "next/server";
import { and, eq, sql } from "drizzle-orm";
import { db } from "@/db";
import { ensureSchema } from "@/db/seed";
import { users } from "@/db/schema";
import { toPublicUser, verifyPassword } from "@/lib/auth";

export const runtime = "nodejs";

export async function POST(req: NextRequest) {
  try {
    const body = (await req.json()) as Record<string, unknown>;
    const handle = typeof body.handle === "string" ? body.handle.trim().toLowerCase() : "";
    const password = typeof body.password === "string" ? body.password : "";
    const role = body.role;

    if (!handle || !password || (role !== "coach" && role !== "athlete")) {
      return NextResponse.json(
        { error: "نام کاربری، رمز عبور و نقش حساب الزامی است." },
        { status: 400 }
      );
    }
    if (password.length > 128) {
      return NextResponse.json(
        { error: "نام کاربری یا رمز عبور نادرست است." },
        { status: 401 }
      );
    }

    await ensureSchema();
    const [user] = await db
      .select()
      .from(users)
      .where(
        and(
          sql`lower(${users.handle}) = ${handle}`,
          eq(users.role, role)
        )
      )
      .limit(1);

    if (!user?.passwordHash || !(await verifyPassword(password, user.passwordHash))) {
      return NextResponse.json(
        { error: "نام کاربری یا رمز عبور نادرست است." },
        { status: 401 }
      );
    }

    return NextResponse.json({ user: toPublicUser(user) });
  } catch (error) {
    console.error("POST /api/auth/login error:", error);
    return NextResponse.json(
      { error: "ورود به حساب ناموفق بود." },
      { status: 500 }
    );
  }
}
