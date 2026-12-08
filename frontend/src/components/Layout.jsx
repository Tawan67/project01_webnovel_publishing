import { useState } from "react";
import { Link, Outlet, useLocation, useNavigate } from "react-router";
import { useAuth } from "../hooks/useAuth.js";
import { useHideOnScroll } from "../hooks/useHideOnScroll.js";
import { buttonClasses, linkClasses } from "./buttonClasses.js";
import RoleSwitch from "./RoleSwitch.jsx";

export default function Layout() {
  const { me, loading, signOut } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const next = encodeURIComponent(location.pathname + location.search);
  // Set by the reader page (useReaderHeader): show "Novel info" and hide the header while scrolling down.
  const [readerNovelId, setReaderNovelId] = useState(null);
  const reading = readerNovelId !== null;
  const hidden = useHideOnScroll(reading);

  async function handleSignOut() {
    await signOut();
    navigate("/");
  }

  return (
    <div className="min-h-screen font-sans text-slate-900 wrap-anywhere">
      <header
        className={`border-b border-slate-200 bg-white ${reading ? "sticky top-0 z-20 transition-transform duration-200 focus-within:translate-y-0" : ""} ${hidden ? "-translate-y-full" : ""}`}>
        <nav aria-label="Site" className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3">
          <Link to="/" className="text-lg font-bold text-brand-700">Web Novel</Link>
          {reading && (
            <Link to={`/novels/${readerNovelId}`} aria-label="Novel info" className={buttonClasses("secondary", "compact")}>
              <span aria-hidden="true">ℹ Info</span>
            </Link>
          )}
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
        <Outlet context={{ setReaderNovelId }} />
      </main>
    </div>
  );
}
