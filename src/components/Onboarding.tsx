"use client";

import React, { useState } from "react";
import {
  Dumbbell,
  MessageSquare,
  Library,
  ClipboardList,
  ArrowLeft,
  UserPlus,
  LogIn,
} from "lucide-react";
import { Avatar, Button, Field, Pill, inputClass } from "./ui";
import type { Role, User } from "@/lib/types";

const HERO_IMAGE =
  "https://images.pexels.com/photos/3912944/pexels-photo-3912944.jpeg?auto=compress&cs=tinysrgb&fit=crop&h=1200&w=800";

const FEATURES = [
  {
    icon: <MessageSquare className="w-4 h-4" />,
    title: "گفتگوی مستقیم مربی و شاگرد",
    text: "پیام، برنامه و گزارش هفتگی در یک گفتگوی ساده",
  },
  {
    icon: <Library className="w-4 h-4" />,
    title: "کتابخانه برنامه‌های مربی",
    text: "یک بار بساز، بارها برای شاگردان مختلف استفاده کن",
  },
  {
    icon: <ClipboardList className="w-4 h-4" />,
    title: "ثبت آسان تمرین",
    text: "ورزشکار با یک لمس، ست انجام‌شده را ثبت می‌کند",
  },
];

export function Onboarding({
  users,
  onLogin,
  onRegister,
}: {
  users: User[];
  onLogin: (user: User, selectedRole: Role) => boolean;
  onRegister: (payload: {
    name: string;
    handle: string;
    role: Role;
    phone: string;
    specialty: string;
    gymName: string;
  }) => Promise<void>;
}) {
  const [role, setRole] = useState<Role>("coach");
  const [mode, setMode] = useState<"login" | "register">("login");
  const [name, setName] = useState("");
  const [handle, setHandle] = useState("");
  const [phone, setPhone] = useState("");
  const [specialty, setSpecialty] = useState("");
  const [gymName, setGymName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const candidates = users.filter((u) => u.role === role);

  const submitLogin = (user: User) => {
    if (user.role !== role) {
      setError(
        user.role === "coach"
          ? "این حساب مربی است؛ برای ورود تب مربی را انتخاب کن."
          : "این حساب ورزشکار است؛ برای ورود تب ورزشکار را انتخاب کن."
      );
      return;
    }

    setError("");
    if (!onLogin(user, role)) {
      setError("نوع حساب با نقش انتخاب‌شده مطابقت ندارد.");
    }
  };

  const submitRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!name.trim() || !handle.trim()) {
      setError("نام و نام کاربری الزامی است.");
      return;
    }
    setBusy(true);
    try {
      await onRegister({
        name: name.trim(),
        handle: handle.trim(),
        role,
        phone,
        specialty,
        gymName,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "ثبت‌نام ناموفق بود");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0B0E14] text-white grid grid-cols-1 lg:grid-cols-2">
      {/* پنل تصویری */}
      <div className="relative h-[46vh] min-h-[300px] sm:h-[48vh] sm:min-h-[340px] lg:h-auto lg:min-h-screen overflow-hidden">
        <img
          src={HERO_IMAGE}
          alt="مربی و ورزشکار در باشگاه"
          className="absolute inset-0 w-full h-full object-cover object-[50%_25%] lg:object-center"
        />
        {/* سایه پایین برای خوانایی متن برند */}
        <div className="absolute inset-0 bg-gradient-to-t from-[#0B0E14] via-[#0B0E14]/40 to-transparent" />
        {/* سایه ملایم بالا برای خوانایی لوگو */}
        <div className="absolute inset-0 bg-gradient-to-b from-[#0B0E14]/70 via-transparent to-transparent" />

        <div className="relative h-full flex flex-col justify-between p-8 lg:p-12">
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 rounded-2xl bg-[#D7FF3E] flex items-center justify-center text-[#0B0E14]">
              <Dumbbell className="w-6 h-6 stroke-[2.5]" />
            </div>
            <div>
              <div className="text-lg font-extrabold tracking-tight">
                کینتیک<span className="text-[#D7FF3E]">لینک</span>
              </div>
              <div className="text-[10px] font-mono text-[#8C97A8] tracking-widest">
                COACH × ATHLETE PLATFORM
              </div>
            </div>
          </div>

          <div className="hidden lg:flex flex-col gap-6 max-w-md">
            <div>
              <h1 className="text-4xl font-extrabold leading-tight">
                مربی و شاگرد،
                <br />
                <span className="text-[#D7FF3E]">همیشه در تماس.</span>
              </h1>
              <p className="text-sm text-[#A8B2C1] mt-4 leading-relaxed">
                برنامه بساز، ذخیره کن، برای هر ورزشکار بفرست و در همان گفتگو
                پیشرفتشان را دنبال کن. ساده، سریع و ورزشی.
              </p>
            </div>

            <div className="flex flex-col gap-3">
              {FEATURES.map((f) => (
                <div key={f.title} className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-xl bg-[#D7FF3E]/12 border border-[#D7FF3E]/30 flex items-center justify-center text-[#D7FF3E] shrink-0">
                    {f.icon}
                  </div>
                  <div>
                    <div className="text-xs font-extrabold">{f.title}</div>
                    <div className="text-[11px] text-[#8C97A8]">{f.text}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* پنل ورود / ثبت‌نام */}
      <div className="flex items-center justify-center p-6 lg:p-12">
        <div className="w-full max-w-md flex flex-col gap-6">
          {/* انتخاب نقش */}
          <div className="flex flex-col gap-3">
            <div className="text-xs font-bold text-[#8C97A8]">
              من هستم ...
            </div>
            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => {
                  setRole("coach");
                  setError("");
                }}
                className={`p-4 rounded-2xl border text-start transition ${
                  role === "coach"
                    ? "bg-[#D7FF3E] border-[#D7FF3E] text-[#0B0E14]"
                    : "bg-[#141922] border-[#212937] text-white hover:border-[#2E3A4E]"
                }`}
              >
                <Dumbbell className="w-5 h-5 mb-2" />
                <div className="text-sm font-extrabold">مربی</div>
                <div
                  className={`text-[11px] mt-0.5 ${
                    role === "coach" ? "text-[#0B0E14]/70" : "text-[#8C97A8]"
                  }`}
                >
                  برنامه می‌سازم و شاگرد مدیریت می‌کنم
                </div>
              </button>

              <button
                type="button"
                onClick={() => {
                  setRole("athlete");
                  setError("");
                }}
                className={`p-4 rounded-2xl border text-start transition ${
                  role === "athlete"
                    ? "bg-[#FF7A2F] border-[#FF7A2F] text-[#0B0E14]"
                    : "bg-[#141922] border-[#212937] text-white hover:border-[#2E3A4E]"
                }`}
              >
                <ClipboardList className="w-5 h-5 mb-2" />
                <div className="text-sm font-extrabold">ورزشکار</div>
                <div
                  className={`text-[11px] mt-0.5 ${
                    role === "athlete" ? "text-[#0B0E14]/70" : "text-[#8C97A8]"
                  }`}
                >
                  برنامه‌ام را اجرا و ثبت می‌کنم
                </div>
              </button>
            </div>
          </div>

          {/* تب ورود / ثبت‌نام */}
          <div className="flex items-center gap-1 bg-[#141922] border border-[#212937] rounded-2xl p-1">
            <button
              type="button"
              onClick={() => setMode("login")}
              className={`flex-1 py-2.5 rounded-xl text-xs font-extrabold transition ${
                mode === "login"
                  ? "bg-[#1B2230] text-[#D7FF3E]"
                  : "text-[#8C97A8] hover:text-white"
              }`}
            >
              ورود به حساب
            </button>
            <button
              type="button"
              onClick={() => setMode("register")}
              className={`flex-1 py-2.5 rounded-xl text-xs font-extrabold transition ${
                mode === "register"
                  ? "bg-[#1B2230] text-[#D7FF3E]"
                  : "text-[#8C97A8] hover:text-white"
              }`}
            >
              ساخت حساب جدید
            </button>
          </div>

          {error && (
            <div className="text-xs font-bold text-[#FF8A8A] bg-[#FF5C5C]/10 border border-[#FF5C5C]/30 rounded-xl px-3 py-2">
              {error}
            </div>
          )}

          {mode === "login" ? (
            <div className="flex flex-col gap-3">
              <div className="text-xs font-bold text-[#8C97A8]">
                {role === "coach" ? "مربیان" : "ورزشکاران"} نمونه — با یک
                کلیک وارد شو:
              </div>

              <div className="flex flex-col gap-2">
                {candidates.length === 0 ? (
                  <div className="rounded-2xl border border-[#212937] bg-[#141922] px-4 py-5 text-center text-xs text-[#8C97A8]">
                    حسابی برای این نقش پیدا نشد. برای ساخت حساب جدید، تب ثبت‌نام را انتخاب کن.
                  </div>
                ) : (
                  candidates.map((u) => (
                    <button
                      key={u.id}
                      type="button"
                      onClick={() => submitLogin(u)}
                      className="flex items-center gap-3 bg-[#141922] hover:bg-[#1B2230] border border-[#212937] hover:border-[#D7FF3E]/50 rounded-2xl p-3.5 text-start transition group"
                    >
                      <Avatar name={u.name} color={u.avatarColor} />
                      <div className="flex-1 min-w-0">
                        <div className="text-sm font-extrabold text-white truncate">
                          {u.name}
                        </div>
                        <div className="text-[11px] text-[#8C97A8] truncate">
                          {u.specialty || `@${u.handle}`}
                        </div>
                      </div>
                      <ArrowLeft className="w-4 h-4 text-[#5B6577] group-hover:text-[#D7FF3E] transition shrink-0" />
                    </button>
                  ))
                )}
              </div>

              <div className="flex items-center gap-2 pt-1">
                <Pill tone="volt">بدون رمز عبور</Pill>
                <span className="text-[11px] text-[#6B7688]">
                  نسخه نمایشی — حساب واقعی در دیتابیس ساخته می‌شود
                </span>
              </div>
            </div>
          ) : (
            <form onSubmit={submitRegister} className="flex flex-col gap-4">
              <Field label="نام و نام خانوادگی">
                <input
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder={role === "coach" ? "مثلاً رضا شریفی" : "مثلاً امیر تهرانی"}
                  className={inputClass}
                />
              </Field>

              <div className="grid grid-cols-2 gap-3">
                <Field label="نام کاربری (لاتین)">
                  <input
                    value={handle}
                    onChange={(e) => setHandle(e.target.value)}
                    placeholder="reza"
                    className={`${inputClass} font-mono`}
                  />
                </Field>
                <Field label="شماره تماس">
                  <input
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    placeholder="۰۹۱۲..."
                    className={inputClass}
                  />
                </Field>
              </div>

              {role === "coach" ? (
                <>
                  <Field label="نام باشگاه">
                    <input
                      value={gymName}
                      onChange={(e) => setGymName(e.target.value)}
                      placeholder="باشگاه پاورهاوس"
                      className={inputClass}
                    />
                  </Field>
                  <Field label="تخصص">
                    <input
                      value={specialty}
                      onChange={(e) => setSpecialty(e.target.value)}
                      placeholder="بدنسازی و هایپرتروفی"
                      className={inputClass}
                    />
                  </Field>
                </>
              ) : (
                <Field label="هدف یا رشته ورزشی">
                  <input
                    value={specialty}
                    onChange={(e) => setSpecialty(e.target.value)}
                    placeholder="افزایش حجم • فیزیک"
                    className={inputClass}
                  />
                </Field>
              )}

              <Button type="submit" disabled={busy} className="w-full">
                <UserPlus className="w-4 h-4" />
                ساخت حساب و ورود
              </Button>

              <button
                type="button"
                onClick={() => setMode("login")}
                className="text-[11px] text-[#8C97A8] hover:text-white flex items-center justify-center gap-1"
              >
                <LogIn className="w-3.5 h-3.5" />
                حساب داری؟ وارد شو
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
