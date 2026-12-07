import { useId } from "react";

/** Labelled input / textarea / select with the API's per-field validation errors underneath. */
export default function TextField({ label, error, as = "input", hint, children, ...props }) {
  const id = useId();
  const Control = as;
  const messages = Array.isArray(error) ? error : error ? [String(error)] : [];
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-sm font-medium text-slate-700">{label}</label>
      <Control
        id={id}
        aria-invalid={messages.length > 0 || undefined}
        aria-describedby={messages.length ? `${id}-error` : undefined}
        className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-slate-900 focus:border-brand-600 focus:outline-none focus:ring-1 focus:ring-brand-600 aria-invalid:border-red-500"
        {...props}
      >
        {children}
      </Control>
      {hint && <p className="text-xs text-slate-500">{hint}</p>}
      {messages.length > 0 && (
        <p id={`${id}-error`} className="text-sm text-red-600">{messages.join(" ")}</p>
      )}
    </div>
  );
}
