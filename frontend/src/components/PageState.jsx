import { Link } from "react-router";
import { banEnd } from "../utils/formatDate.js";
import ErrorMessage from "./ErrorMessage.jsx";

/** Loading / not found / error states shared by pages that load data. */
export default function PageState({ loading, error }) {
  if (loading) return <p className="py-10 text-center text-slate-500">Loading…</p>;
  if (error?.status === 404) {
    return (
      <div className="py-10 text-center">
        <h1 className="text-2xl font-bold text-slate-900">Not found</h1>
        <p className="mt-2 text-slate-600">This page does not exist or has been removed.</p>
        <Link to="/" className="mt-4 inline-block text-brand-600 hover:underline">Back to home</Link>
      </div>
    );
  }
  if (error?.code === "NOVEL_BANNED_FOR_USER") {
    return (
      <div className="py-10 text-center">
        <h1 className="text-2xl font-bold text-slate-900">You cannot open this novel</h1>
        <p className="mt-2 text-slate-600">You are banned from this novel {banEnd(error.details.expires_at)}.</p>
        <Link to="/" className="mt-4 inline-block text-brand-600 hover:underline">Back to home</Link>
      </div>
    );
  }
  return <ErrorMessage error={error} />;
}
