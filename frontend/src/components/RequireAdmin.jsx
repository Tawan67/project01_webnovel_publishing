import { useAuth } from "../hooks/useAuth.js";
import PageState from "./PageState.jsx";
import PageTitle from "./PageTitle.jsx";
import SignInPrompt from "./SignInPrompt.jsx";

/** Shows its children only to an admin (admin is a flag, not a role: any active role works). TC-017-07. */
export default function RequireAdmin({ children }) {
  const { me, loading } = useAuth();
  if (loading) return <PageState loading />;
  if (!me) return <SignInPrompt />;
  if (!me.is_admin) {
    return (
      <div className="py-10 text-center">
        <PageTitle>Not allowed</PageTitle>
        <p className="mt-2 text-slate-600">Only admins can open this page.</p>
      </div>
    );
  }
  return children;
}
