"use client";

import React from "react";
import { X } from "lucide-react";
import { initials } from "@/lib/types";

export function Avatar({
  name,
  color,
  size = "md",
  ring = false,
}: {
  name: string;
  color: string;
  size?: "sm" | "md" | "lg";
  ring?: boolean;
}) {
  const dims =
    size === "sm"
      ? "w-8 h-8 text-[11px]"
      : size === "lg"
      ? "w-16 h-16 text-lg"
      : "w-11 h-11 text-sm";
  return (
    <div
      className={`${dims} rounded-2xl flex items-center justify-center font-extrabold shrink-0`}
      style={{
        backgroundColor: `${color}22`,
        color,
        border: `1px solid ${color}55`,
        boxShadow: ring ? `0 0 0 2px #0B0E14, 0 0 0 3.5px ${color}66` : undefined,
      }}
    >
      {initials(name)}
    </div>
  );
}

export function Panel({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`bg-[#141922] border border-[#212937] rounded-3xl ${className}`}
    >
      {children}
    </div>
  );
}

export function SectionHeader({
  title,
  subtitle,
  icon,
  action,
}: {
  title: string;
  subtitle?: string;
  icon?: React.ReactNode;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div className="flex items-center gap-3">
        {icon && (
          <div className="w-11 h-11 rounded-2xl bg-[#D7FF3E]/12 border border-[#D7FF3E]/30 flex items-center justify-center text-[#D7FF3E]">
            {icon}
          </div>
        )}
        <div>
          <h2 className="text-lg font-extrabold text-white leading-tight">
            {title}
          </h2>
          {subtitle && (
            <p className="text-xs text-[#8C97A8] mt-0.5">{subtitle}</p>
          )}
        </div>
      </div>
      {action}
    </div>
  );
}

export function Pill({
  children,
  tone = "neutral",
}: {
  children: React.ReactNode;
  tone?: "volt" | "orange" | "blue" | "green" | "neutral" | "red";
}) {
  const tones: Record<string, string> = {
    volt: "bg-[#D7FF3E]/15 text-[#D7FF3E] border-[#D7FF3E]/35",
    orange: "bg-[#FF7A2F]/15 text-[#FF9A5C] border-[#FF7A2F]/35",
    blue: "bg-[#4EA8FF]/15 text-[#7CC0FF] border-[#4EA8FF]/35",
    green: "bg-[#3ED88A]/15 text-[#5CE5A0] border-[#3ED88A]/35",
    red: "bg-[#FF5C5C]/15 text-[#FF8A8A] border-[#FF5C5C]/35",
    neutral: "bg-[#1B2230] text-[#9AA6B8] border-[#262F40]",
  };
  return (
    <span
      className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full border text-[11px] font-bold whitespace-nowrap ${tones[tone]}`}
    >
      {children}
    </span>
  );
}

export function Button({
  children,
  onClick,
  variant = "primary",
  type = "button",
  disabled,
  className = "",
  title,
  ariaLabel,
}: {
  children: React.ReactNode;
  onClick?: () => void;
  variant?: "primary" | "ghost" | "outline" | "danger";
  type?: "button" | "submit";
  disabled?: boolean;
  className?: string;
  title?: string;
  ariaLabel?: string;
}) {
  const styles: Record<string, string> = {
    primary:
      "bg-[#D7FF3E] text-[#0B0E14] hover:bg-[#E4FF70] shadow-[0_8px_24px_-8px_rgba(215,255,62,0.6)]",
    outline:
      "bg-[#1B2230] text-white border border-[#2B3547] hover:border-[#D7FF3E]/60 hover:text-[#D7FF3E]",
    ghost: "bg-transparent text-[#8C97A8] hover:text-white hover:bg-[#1B2230]",
    danger:
      "bg-[#FF5C5C]/12 text-[#FF8A8A] border border-[#FF5C5C]/30 hover:bg-[#FF5C5C]/20",
  };
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      title={title}
      aria-label={ariaLabel}
      className={`px-4 py-2.5 rounded-xl text-xs font-extrabold transition flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed ${styles[variant]} ${className}`}
    >
      {children}
    </button>
  );
}

export function Field({
  label,
  children,
  className = "",
}: {
  label: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <label className={`flex flex-col gap-1.5 ${className}`}>
      <span className="text-[11px] font-bold text-[#8C97A8]">{label}</span>
      {children}
    </label>
  );
}

export const inputClass =
  "bg-[#0E131B] border border-[#262F40] rounded-xl px-3 py-2.5 text-sm text-white placeholder:text-[#5B6577] focus:border-[#D7FF3E] focus:outline-none transition w-full";

export function Modal({
  open,
  onClose,
  title,
  subtitle,
  children,
  wide = false,
  topAligned = false,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  children: React.ReactNode;
  wide?: boolean;
  topAligned?: boolean;
}) {
  if (!open) return null;

  const overlayPosition = topAligned
    ? "items-end sm:items-start sm:px-4 sm:pt-6 sm:pb-4"
    : "items-end sm:items-center sm:p-4";
  const panelHeight = topAligned
    ? "max-h-[calc(100dvh-0.5rem)] sm:max-h-[calc(100dvh-2.5rem)]"
    : "max-h-[calc(100dvh-0.5rem)] sm:max-h-[calc(100dvh-2rem)]";

  return (
    <div
      className={`fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex justify-center overflow-y-auto ${overlayPosition}`}
    >
      <div
        className={`bg-[#141922] border border-[#262F40] rounded-t-3xl sm:rounded-3xl w-full ${
          wide ? "sm:max-w-3xl" : "sm:max-w-lg"
        } ${panelHeight} flex flex-col overflow-hidden shadow-2xl`}
      >
        <div className="flex items-start justify-between gap-3 p-5 border-b border-[#212937] shrink-0">
          <div>
            <h3 className="text-base font-extrabold text-white">{title}</h3>
            {subtitle && (
              <p className="text-xs text-[#8C97A8] mt-1">{subtitle}</p>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="w-8 h-8 rounded-xl bg-[#1B2230] text-[#8C97A8] hover:text-white flex items-center justify-center transition shrink-0"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="p-5 min-h-0 overflow-y-auto overscroll-contain">
          {children}
        </div>
      </div>
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  hint,
}: {
  icon: React.ReactNode;
  title: string;
  hint?: string;
}) {
  return (
    <div className="flex flex-col items-center justify-center text-center py-14 px-6 gap-3">
      <div className="w-14 h-14 rounded-2xl bg-[#1B2230] border border-[#262F40] flex items-center justify-center text-[#5B6577]">
        {icon}
      </div>
      <p className="text-sm font-bold text-[#C7D0DE]">{title}</p>
      {hint && <p className="text-xs text-[#8C97A8] max-w-sm">{hint}</p>}
    </div>
  );
}
