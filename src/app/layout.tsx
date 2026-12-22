import type { Metadata } from "next";
import type { ReactNode } from "react";
import "@fontsource-variable/estedad";
import "@fontsource-variable/jetbrains-mono";
import "./globals.css";

export const metadata: Metadata = {
  applicationName: "ورزینو",
  title: "ورزینو؛ همراهِ مسیر پیشرفت",
  description:
    "ورزینو همراه مربی و ورزشکار برای ساخت برنامهٔ تمرینی، گفتگو و پیگیری مسیر پیشرفت است.",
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
