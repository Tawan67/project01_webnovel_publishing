import { Link, useLocation } from "react-router";
import { useAuth } from "../hooks/useAuth.js";
import RoleSwitch from "./RoleSwitch.jsx";

/** Shows its children only to a signed-in user in the Writer role. */
export default function RequireWriter({ children }) {
  const { me, loading } = useAuth();
  const location = useLocation();
  if (loading) return <p className="py-10 text-center text-slate-500">Loading…</p>;
  if (!me) {
    const next = encodeURIComponent(location.pathname);
    return (
      <p className="py-10 text-center text-slate-600">
        Please <Link to={`/signin?next=${next}`} className="text-brand-600 hover:underline">sign in</Link> first.
      </p>
    );
  }
  if (me.active_role !== "WRITER") {
    return (
      <div className="space-y-3 py-10 text-center text-slate-600">
        <p>Switch to the Writer role to continue.</p>
        <RoleSwitch />
      </div>
    );
  }
  return children;
}
