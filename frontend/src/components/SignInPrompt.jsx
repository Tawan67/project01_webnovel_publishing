import { Link, useLocation } from "react-router";
import { linkClasses } from "./buttonClasses.js";

/** "Please sign in first." with a link that comes back to the current page. */
export default function SignInPrompt() {
  const location = useLocation();
  const next = encodeURIComponent(location.pathname + location.search);
  return (
    <p className="py-10 text-center text-slate-600">
      Please <Link to={`/signin?next=${next}`} className={linkClasses()}>sign in</Link> first.
    </p>
  );
}
