import { useId } from "react";

/** Labelled input / textarea / select with the API's per-field validation errors underneath. */
export default function TextField({ label, error, as = "input", hint, children, ...props }) {
  const id = useId();
  const Control = as;
  const messages = Array.isArray(error) ? error : error ? [String(error)] : [];
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-sm font-medium text-fg-body">{label}</label>
      <Control
        id={id}
        aria-invalid={messages.length > 0 || undefined}
        aria-describedby={messages.length ? `${id}-error` : undefined}
        className="w-full rounded-md border border-line-strong bg-surface px-3 py-2 text-fg placeholder:text-fg-subtle focus:border-brand-600 focus:outline-none focus:ring-1 focus:ring-brand-600 aria-invalid:border-danger-500 disabled:cursor-not-allowed disabled:bg-surface-muted disabled:text-disabled"
        {...props}
      >
        {children}
      </Control>
      {hint && <p className="text-xs text-fg-subtle">{hint}</p>}
      {messages.length > 0 && (
        <p id={`${id}-error`} className="text-sm text-danger-600">{messages.join(" ")}</p>
      )}
    </div>
  );
}
