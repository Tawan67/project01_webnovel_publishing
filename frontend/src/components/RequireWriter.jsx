import { useAuth } from "../hooks/useAuth.js";
import PageState from "./PageState.jsx";
import RoleSwitch from "./RoleSwitch.jsx";
import SignInPrompt from "./SignInPrompt.jsx";

/** Shows its children only to a signed-in user in the Writer role. */
export default function RequireWriter({ children }) {
  const { me, loading } = useAuth();
  if (loading) return <PageState loading />;
  if (!me) return <SignInPrompt />;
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
