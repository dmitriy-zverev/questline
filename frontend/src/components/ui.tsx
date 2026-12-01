import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from "react";

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "ghost";
};

const BUTTON_VARIANTS = {
  primary:
    "bg-emerald-500 text-emerald-950 hover:bg-emerald-400 disabled:bg-emerald-500/40 disabled:text-emerald-950/60",
  ghost:
    "border border-neutral-800 text-neutral-300 hover:border-neutral-700 hover:text-neutral-100",
} as const;

export function Button({ variant = "primary", className = "", ...props }: ButtonProps) {
  return (
    <button
      className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-lg px-4 text-sm font-medium transition-colors disabled:cursor-not-allowed ${BUTTON_VARIANTS[variant]} ${className}`}
      {...props}
    />
  );
}

type InputProps = InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string };

export function Input({ label, hint, id, className = "", ...props }: InputProps) {
  const inputId = id ?? props.name;
  return (
    <label className="flex flex-col gap-1.5 text-sm" htmlFor={inputId}>
      <span className="font-medium text-neutral-300">{label}</span>
      <input
        id={inputId}
        className={`min-h-11 rounded-lg border border-neutral-800 bg-neutral-950 px-3 text-neutral-100 outline-none transition-colors placeholder:text-neutral-600 focus:border-emerald-500 ${className}`}
        {...props}
      />
      {hint !== undefined && <span className="text-xs text-neutral-500">{hint}</span>}
    </label>
  );
}

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-xl border border-neutral-800 bg-neutral-900/60 p-5 ${className}`}>
      {children}
    </section>
  );
}
