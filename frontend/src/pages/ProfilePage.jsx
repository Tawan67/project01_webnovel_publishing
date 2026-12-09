import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router";
import Button from "../components/Button.jsx";
import { linkClasses } from "../components/buttonClasses.js";
import ErrorMessage from "../components/ErrorMessage.jsx";
import PageState from "../components/PageState.jsx";
import PageTitle from "../components/PageTitle.jsx";
import Panel from "../components/Panel.jsx";
import RoleSwitch from "../components/RoleSwitch.jsx";
import TextField from "../components/TextField.jsx";
import UserAvatar from "../components/UserAvatar.jsx";
import { useAction } from "../hooks/useAction.js";
import { useAuth } from "../hooks/useAuth.js";
import { updateMe } from "../services/account.js";
import { formatDate } from "../utils/formatDate.js";

const MAX_NAME = 50;

/** /profile (req_031): account info, display name, Reader ⇄ Writer switch (req_003), sign out. */
export default function ProfilePage() {
  const { me, loading, setMe, signOut } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [name, setName] = useState(null); // null = not editing
  const [saved, setSaved] = useState(false);
  const { run, busy, error } = useAction();

  if (loading) return <PageState loading />;
  if (!me) return <Navigate to={`/signin?next=${encodeURIComponent("/profile")}`} replace />;

  const fieldError = error?.code === "VALIDATION_ERROR" ? error.details?.display_name : null;

  const saveName = (event) => {
    event.preventDefault();
    setSaved(false);
    run(async () => {
      setMe(await updateMe({ display_name: name }));
      setName(null);
      setSaved(true);
    });
  };

  // Back to the previous page of this site; Home when /profile was opened directly (no history entry).
  const goBack = () => (location.key === "default" ? navigate("/") : navigate(-1));

  async function handleSignOut() {
    await signOut();
    navigate("/");
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <Button variant="secondary" onClick={goBack}>← Back</Button>
      <div className="flex items-center gap-4">
        <UserAvatar user={me} size="large" />
        <div className="min-w-0">
          <PageTitle>{me.display_name}</PageTitle>
          <p className="text-sm text-fg-subtle">Member since {formatDate(me.date_joined)}</p>
        </div>
      </div>

      <Panel as="section" aria-labelledby="name-heading" className="space-y-3 p-4">
        <h2 id="name-heading" className="font-semibold text-fg">Display name</h2>
        <p className="text-sm text-fg-muted">Shown next to your comments and as the writer name on your novels.</p>
        {name === null ? (
          <div className="flex flex-wrap items-center gap-3">
            <p className="font-medium text-fg">{me.display_name}</p>
            <Button variant="secondary" onClick={() => { setSaved(false); setName(me.display_name); }}>Edit display name</Button>
            {saved && <p role="status" className="text-sm text-success-700">Saved.</p>}
          </div>
        ) : (
          <form onSubmit={saveName} className="space-y-3" noValidate>
            <TextField label="New display name" value={name} maxLength={MAX_NAME} autoFocus
              hint={`1–${MAX_NAME} characters.`} error={fieldError}
              onChange={(e) => setName(e.target.value)} />
            {error && !fieldError && <ErrorMessage error={error} />}
            <div className="flex gap-2">
              <Button type="submit" disabled={busy}>Save</Button>
              <Button variant="secondary" onClick={() => setName(null)} disabled={busy}>Cancel</Button>
            </div>
          </form>
        )}
      </Panel>

      <Panel as="section" aria-labelledby="reading-heading" className="space-y-3 p-4">
        <h2 id="reading-heading" className="font-semibold text-fg">Reading</h2>
        <ul className="flex flex-wrap gap-x-6 gap-y-2">
          <li><Link to="/likes" className={linkClasses()}>Liked novels</Link></li>
          <li><Link to={`/writers/${me.id}`} className={linkClasses()}>Your writer page</Link></li>
        </ul>
      </Panel>

      <Panel as="section" aria-labelledby="role-heading" className="space-y-3 p-4">
        <h2 id="role-heading" className="font-semibold text-fg">Role</h2>
        <p className="text-sm text-fg-muted">Writers can create novels and publish chapters. Switching back to Reader keeps your novels online.</p>
        <RoleSwitch />
      </Panel>

      <Panel as="section" aria-labelledby="account-heading" className="space-y-3 p-4">
        <h2 id="account-heading" className="font-semibold text-fg">Account</h2>
        <dl className="text-sm">
          <dt className="text-fg-subtle">Email (from Google)</dt>
          <dd className="font-medium text-fg">{me.email}</dd>
        </dl>
        <Button variant="secondary" onClick={handleSignOut}>Sign out</Button>
      </Panel>
    </div>
  );
}
