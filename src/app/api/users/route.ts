import { NextRequest, NextResponse } from "next/server";
import { db } from "@/db";
import { users } from "@/db/schema";
import { eq } from "drizzle-orm";

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const {
      name,
      handle,
      role,
      phone,
      gymName,
      specialty,
      bio,
      avatarColor,
    } = body;

    if (!name || !handle || !role) {
      return NextResponse.json(
        { error: "name, handle و role الزامی است" },
        { status: 400 }
      );
    }

    const palette = ["#D7FF3E", "#FF7A2F", "#4EA8FF", "#FF5C8A", "#3ED8C0"];
    const [created] = await db
      .insert(users)
      .values({
        name: String(name).trim(),
        handle: String(handle).trim().toLowerCase(),
        role: role === "coach" ? "coach" : "athlete",
        phone: phone ? String(phone) : null,
        gymName: gymName ? String(gymName) : null,
        specialty: specialty ? String(specialty) : null,
        bio: bio ? String(bio) : null,
        avatarColor: avatarColor || palette[Math.floor(Math.random() * palette.length)],
      })
      .returning();

    return NextResponse.json({ user: created });
  } catch (error) {
    console.error("POST /api/users error:", error);
    return NextResponse.json(
      { error: "ساخت حساب کاربری ناموفق بود" },
      { status: 500 }
    );
  }
}

export async function PATCH(req: NextRequest) {
  try {
    const body = await req.json();
    const { id, name, phone, gymName, specialty, bio, avatarColor } = body;
    if (!id) {
      return NextResponse.json({ error: "id الزامی است" }, { status: 400 });
    }

    const rows = await db.select().from(users).where(eq(users.id, Number(id)));
    if (rows.length === 0) {
      return NextResponse.json({ error: "کاربر یافت نشد" }, { status: 404 });
    }
    const cur = rows[0];

    const [updated] = await db
      .update(users)
      .set({
        name: name !== undefined ? String(name) : cur.name,
        phone: phone !== undefined ? phone : cur.phone,
        gymName: gymName !== undefined ? gymName : cur.gymName,
        specialty: specialty !== undefined ? specialty : cur.specialty,
        bio: bio !== undefined ? bio : cur.bio,
        avatarColor:
          avatarColor !== undefined ? String(avatarColor) : cur.avatarColor,
      })
      .where(eq(users.id, Number(id)))
      .returning();

    return NextResponse.json({ user: updated });
  } catch (error) {
    console.error("PATCH /api/users error:", error);
    return NextResponse.json(
      { error: "بروزرسانی پروفایل ناموفق بود" },
      { status: 500 }
    );
  }
}
