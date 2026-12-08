import { Link } from "react-router";
import { banEnd } from "../utils/formatDate.js";
import { linkClasses } from "./buttonClasses.js";
import ErrorMessage from "./ErrorMessage.jsx";
import PageTitle from "./PageTitle.jsx";

function Message({ title, children }) {
  return (
    <div className="py-10 text-center">
      <PageTitle>{title}</PageTitle>
      <p className="mt-2 text-slate-600">{children}</p>
      <Link to="/" className={`mt-4 inline-block ${linkClasses()}`}>Back to home</Link>
    </div>
  );
}

/** Loading / not found / error states shared by pages that load data. */
export default function PageState({ loading, error }) {
  if (loading) return <p className="py-10 text-center text-slate-500">Loading…</p>;
  if (error?.status === 404) {
    return <Message title="Not found">This page does not exist or has been removed.</Message>;
  }
  if (error?.code === "NOVEL_BANNED_FOR_USER") {
    return (
      <Message title="You cannot open this novel">
        You are banned from this novel {banEnd(error.details.expires_at)}.
      </Message>
    );
  }
  return <ErrorMessage error={error} />;
}
