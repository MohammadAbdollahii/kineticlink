import type { Metadata } from "next";
import type { ReactNode } from "react";
import "@fontsource-variable/estedad";
import "@fontsource-variable/jetbrains-mono";
import "./globals.css";

export const metadata: Metadata = {
  title: "کینتیک‌لینک | ارتباط و مدیریت مربی و ورزشکار",
  description:
    "پلتفرم ساده و ورزشی برای ارتباط مربی و بدنساز، ساخت و ذخیره برنامه‌های تمرینی در پروفایل مربی، گفتگو و ارسال فایل.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="fa" dir="rtl" className="dark">
      <body className="bg-[#0B0E14] text-white font-sans antialiased">
        {children}
      </body>
    </html>
  );
}
