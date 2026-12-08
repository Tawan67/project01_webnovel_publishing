import { useState } from "react";
import { useAuth } from "../hooks/useAuth.js";
import { switchRole } from "../services/account.js";
import { FOCUS_RING } from "./buttonClasses.js";

const ROLES = [
  { value: "READER", label: "Reader" },
  { value: "WRITER", label: "Writer" },
];

/** Reader ⇄ Writer switch (req_003). Updates the signed-in user in place — no page reload. */
export default function RoleSwitch() {
  const { me, setMe } = useAuth();
  const [busy, setBusy] = useState(false);
  if (!me) return null;

  async function choose(role) {
    if (role === me.active_role || busy) return;
    setBusy(true);
    try {
      setMe(await switchRole(role));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div role="group" aria-label="Role" className="inline-flex rounded-md border border-line-strong bg-surface p-0.5">
      {ROLES.map(({ value, label }) => {
        const active = me.active_role === value;
        return (
          <button
            key={value}
            type="button"
            aria-pressed={active}
            disabled={busy}
            onClick={() => choose(value)}
            className={`min-h-9 rounded px-3 py-1 text-sm font-medium ${FOCUS_RING} ${
              active ? "bg-brand-600 text-on-brand" : "text-fg-muted hover:bg-surface-strong"
            }`}
          >
            {label}
          </button>
        );
      })}
    </div>
  );
}
