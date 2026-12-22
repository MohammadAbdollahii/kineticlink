"use client";

import React, { useEffect, useId, useRef, useState } from "react";
import { Check, ChevronDown, X } from "lucide-react";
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

export function SelectDropdown({
  value,
  options,
  onChange,
  ariaLabel,
  placeholder = "انتخاب کنید",
}: {
  value: string;
  options: readonly string[];
  onChange: (value: string) => void;
  ariaLabel: string;
  placeholder?: string;
}) {
  const [open, setOpen] = useState(false);
  const [highlightedIndex, setHighlightedIndex] = useState(() =>
    Math.max(0, options.indexOf(value))
  );
  const rootRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const optionRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const listboxId = `select-listbox-${useId().replace(/:/g, "")}`;
  const selectedIndex = options.indexOf(value);

  const openMenu = () => {
    setHighlightedIndex(selectedIndex >= 0 ? selectedIndex : 0);
    setOpen(true);
  };

  const chooseOption = (option: string) => {
    onChange(option);
    setOpen(false);
    triggerRef.current?.focus();
  };

  useEffect(() => {
    if (!open) return;

    const closeOnOutsidePointer = (event: PointerEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    };

    document.addEventListener("pointerdown", closeOnOutsidePointer);
    return () =>
      document.removeEventListener("pointerdown", closeOnOutsidePointer);
  }, [open]);

  useEffect(() => {
    if (open) {
      optionRefs.current[highlightedIndex]?.scrollIntoView({ block: "nearest" });
    }
  }, [highlightedIndex, open]);

  const handleKeyDown = (event: React.KeyboardEvent<HTMLButtonElement>) => {
    if (options.length === 0) return;

    if (event.key === "ArrowDown") {
      event.preventDefault();
      if (!open) openMenu();
      else setHighlightedIndex((index) => Math.min(index + 1, options.length - 1));
      return;
    }

    if (event.key === "ArrowUp") {
      event.preventDefault();
      if (!open) openMenu();
      else setHighlightedIndex((index) => Math.max(index - 1, 0));
      return;
    }

    if (event.key === "Home" && open) {
      event.preventDefault();
      setHighlightedIndex(0);
      return;
    }

    if (event.key === "End" && open) {
      event.preventDefault();
      setHighlightedIndex(options.length - 1);
      return;
    }

    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      if (!open) openMenu();
      else if (options[highlightedIndex]) chooseOption(options[highlightedIndex]);
      return;
    }

    if (event.key === "Escape" && open) {
      event.preventDefault();
      setOpen(false);
      return;
    }

    if (event.key === "Tab") setOpen(false);
  };

  return (
    <div ref={rootRef} className="relative w-full">
      <button
        ref={triggerRef}
        type="button"
        role="combobox"
        aria-label={ariaLabel}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listboxId}
        aria-activedescendant={
          open ? `${listboxId}-option-${highlightedIndex}` : undefined
        }
        onClick={() => (open ? setOpen(false) : openMenu())}
        onKeyDown={handleKeyDown}
        className={`flex w-full items-center justify-between gap-3 rounded-2xl border bg-[#0E131B] px-3.5 py-3 text-start text-sm font-bold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D7FF3E]/35 ${
          open
            ? "border-[#D7FF3E] shadow-[0_0_0_3px_rgba(215,255,62,0.09)]"
            : "border-[#2B3547] hover:border-[#D7FF3E]/55 hover:bg-[#121923]"
        }`}
      >
        <span className={value ? "truncate text-[#D7FF3E]" : "text-[#788396]"}>
          {value || placeholder}
        </span>
        <ChevronDown
          className={`h-4 w-4 shrink-0 transition-transform duration-200 ${
            open ? "rotate-180 text-[#D7FF3E]" : "text-[#8C97A8]"
          }`}
          aria-hidden="true"
        />
      </button>

      {open && (
        <div
          id={listboxId}
          role="listbox"
          aria-label={ariaLabel}
          className="absolute inset-x-0 top-[calc(100%+0.5rem)] z-[60] flex max-h-64 flex-col gap-1 overflow-y-auto rounded-2xl border border-[#2B3547] bg-[#10151D] p-1.5 shadow-[0_18px_40px_rgba(0,0,0,0.55)]"
        >
          {options.map((option, index) => {
            const selected = option === value;
            const highlighted = index === highlightedIndex;

            return (
              <button
                key={option}
                ref={(element) => {
                  optionRefs.current[index] = element;
                }}
                id={`${listboxId}-option-${index}`}
                type="button"
                role="option"
                aria-selected={selected}
                onMouseDown={(event) => event.preventDefault()}
                onMouseEnter={() => setHighlightedIndex(index)}
                onClick={() => chooseOption(option)}
                className={`flex w-full items-center justify-between gap-3 rounded-xl border px-3 py-2.5 text-start text-sm font-semibold transition-colors ${
                  selected
                    ? "border-[#D7FF3E] bg-[#D7FF3E] text-[#0B0E14] shadow-[0_4px_14px_rgba(215,255,62,0.18)]"
                    : highlighted
                      ? "border-[#D7FF3E]/30 bg-[#D7FF3E]/12 text-[#D7FF3E]"
                      : "border-transparent text-[#C7D0DE] hover:border-[#D7FF3E]/25 hover:bg-[#D7FF3E]/10 hover:text-white"
                }`}
              >
                <span>{option}</span>
                {selected && <Check className="h-4 w-4 shrink-0" aria-hidden="true" />}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}

export function Modal({
  open,
  onClose,
  title,
  subtitle,
  children,
  wide = false,
  extraWide = false,
  topAligned = false,
  headerIcon,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  children: React.ReactNode;
  wide?: boolean;
  extraWide?: boolean;
  topAligned?: boolean;
  headerIcon?: React.ReactNode;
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
          extraWide
            ? "sm:max-w-5xl xl:max-w-6xl"
            : wide
              ? "sm:max-w-3xl"
              : "sm:max-w-lg"
        } ${panelHeight} flex flex-col overflow-hidden shadow-2xl`}
      >
        <div className="flex items-start justify-between gap-3 p-5 border-b border-[#212937] shrink-0">
          <div className="flex min-w-0 items-center gap-3">
            {headerIcon && (
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl border border-[#D7FF3E]/25 bg-[#D7FF3E]/10 text-[#D7FF3E]">
                {headerIcon}
              </span>
            )}
            <div className="min-w-0">
              <h3 className="text-base font-extrabold text-white">{title}</h3>
              {subtitle && (
                <p className="text-xs text-[#8C97A8] mt-1">{subtitle}</p>
              )}
            </div>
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
