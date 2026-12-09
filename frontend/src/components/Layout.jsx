import { useState } from "react";
import { Link, Outlet, useLocation } from "react-router";
import { useAuth } from "../hooks/useAuth.js";
import { useHideOnScroll } from "../hooks/useHideOnScroll.js";
import { FOCUS_RING, buttonClasses, linkClasses } from "./buttonClasses.js";
import UserAvatar from "./UserAvatar.jsx";

export default function Layout() {
  const { me, loading } = useAuth();
  const location = useLocation();
  const next = encodeURIComponent(location.pathname + location.search);
  // Set by the reader page (useReaderHeader): show "Novel info" and hide the header while scrolling down.
  const [readerNovelId, setReaderNovelId] = useState(null);
  const reading = readerNovelId !== null;
  const hidden = useHideOnScroll(reading);

  return (
    <div className="min-h-screen font-sans text-fg wrap-anywhere">
      <header
        className={`border-b border-line bg-surface ${reading ? "sticky top-0 z-20 transition-transform duration-200 focus-within:translate-y-0" : ""} ${hidden ? "-translate-y-full" : ""}`}>
        <nav aria-label="Site" className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3">
          <Link to="/" className={`flex items-center gap-2 font-display text-lg font-bold ${FOCUS_RING} rounded-sm`}>
            <img src="/brand/logo-64.webp" alt="" width="32" height="32" className="size-8 flex-none" />
            <span><span className="text-brand-600">Spiral</span><span className="text-fg">Novel</span></span>
          </Link>
          {reading && (
            <Link to={`/novels/${readerNovelId}`} aria-label="Novel info" className={buttonClasses("secondary", "compact")}>
              <span aria-hidden="true">ℹ Info</span>
            </Link>
          )}
          <div className="ml-auto flex items-center gap-3">
            <Link to="/novels" className={`text-sm font-medium ${linkClasses()}`}>Browse</Link>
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
                  <Link to="/admin" className={`text-sm font-medium text-danger-700 hover:underline ${FOCUS_RING} rounded-sm`}>Admin</Link>
                )}
                {/* Profile page (req_031): display name, role switch, sign out. */}
                <Link to="/profile" aria-label="Your profile" title={me.display_name}
                  className="rounded-full focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600">
                  <UserAvatar user={me} />
                </Link>
              </>
            )}
          </div>
        </nav>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-6">
        {/* Each new page fades in (DESIGN.md §6); keyed by path so it also plays between two chapters. */}
        <div key={location.pathname} className="motion-safe:animate-page-in">
          <Outlet context={{ setReaderNovelId }} />
        </div>
      </main>
    </div>
  );
}
