import { Link, useLocation } from "react-router";
import { useAuth } from "../hooks/useAuth.js";

/** Shows its children only to an admin (admin is a flag, not a role: any active role works). TC-017-07. */
export default function RequireAdmin({ children }) {
  const { me, loading } = useAuth();
  const location = useLocation();
  if (loading) return <p className="py-10 text-center text-slate-500">Loading…</p>;
  if (!me) {
    const next = encodeURIComponent(location.pathname + location.search);
    return (
      <p className="py-10 text-center text-slate-600">
        Please <Link to={`/signin?next=${next}`} className="text-brand-600 hover:underline">sign in</Link> first.
      </p>
    );
  }
  if (!me.is_admin) {
    return (
      <div className="py-10 text-center">
        <h1 className="text-2xl font-bold text-slate-900">Not allowed</h1>
        <p className="mt-2 text-slate-600">Only admins can open this page.</p>
      </div>
    );
  }
  return children;
}
