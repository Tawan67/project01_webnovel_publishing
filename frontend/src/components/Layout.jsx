import { Link, Outlet, useLocation, useNavigate } from "react-router";
import { useAuth } from "../hooks/useAuth.js";
import { linkClasses } from "./buttonClasses.js";
import RoleSwitch from "./RoleSwitch.jsx";

export default function Layout() {
  const { me, loading, signOut } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const next = encodeURIComponent(location.pathname + location.search);

  async function handleSignOut() {
    await signOut();
    navigate("/");
  }

  return (
    <div className="min-h-screen font-sans text-slate-900 wrap-anywhere">
      <header className="border-b border-slate-200 bg-white">
        <nav className="mx-auto flex max-w-5xl flex-wrap items-center gap-4 px-4 py-3">
          <Link to="/" className="text-lg font-bold text-brand-700">Web Novel</Link>
          <div className="ml-auto flex items-center gap-3">
            {!loading && !me && (
              <Link to={`/signin?next=${next}`} className={`text-sm font-medium ${linkClasses()}`}>
                Sign in
              </Link>
            )}
            {me && (
              <>
                {me.active_role === "WRITER" && (
                  <Link to="/dashboard" className={`text-sm font-medium ${linkClasses()}`}>Dashboard</Link>
                )}
                {me.is_admin && (
                  <Link to="/admin" className="text-sm font-medium text-red-700 hover:underline">Admin</Link>
                )}
                <RoleSwitch />
                {me.avatar_url && (
                  <img src={me.avatar_url} alt="" referrerPolicy="no-referrer" className="h-8 w-8 rounded-full" />
                )}
                <span className="hidden text-sm text-slate-700 sm:inline">{me.display_name}</span>
                <button type="button" onClick={handleSignOut} className="text-sm text-slate-600 hover:underline">
                  Sign out
                </button>
              </>
            )}
          </div>
        </nav>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-6">
        <Outlet />
      </main>
    </div>
  );
}
