import { useCallback, useEffect, useEffectEvent, useMemo, useState } from "react";
import { useNavigate } from "react-router";
import { AuthContext } from "../hooks/authContext.js";
import { getMe, logout } from "../services/account.js";
import { ACCOUNT_BANNED_EVENT } from "../services/api.js";
import { clearAllDrafts } from "../utils/sessionDrafts.js";

/** Loads the signed-in user once (`me` = null for guests) and shares it through useAuth(). */
export default function AuthProvider({ children }) {
  const [me, setMe] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();
  // The backend has just ended the session of a site-banned user (req_013): fired by apiFetch for any request.
  const onBanned = useEffectEvent((event) => {
    setMe(null);
    navigate(`/banned?until=${encodeURIComponent(event.detail.expires_at ?? "permanent")}`, { replace: true });
  });

  useEffect(() => {
    window.addEventListener(ACCOUNT_BANNED_EVENT, onBanned);
    return () => window.removeEventListener(ACCOUNT_BANNED_EVENT, onBanned);
  }, []);

  useEffect(() => {
    getMe()
      .then(setMe)
      .catch(() => setMe(null)) // 401 → guest; 403 ACCOUNT_BANNED is handled by onBanned
      .finally(() => setLoading(false));
  }, []);

  const signOut = useCallback(async () => {
    await logout();
    clearAllDrafts(); // unsaved chapters stay with the user who wrote them
    setMe(null);
  }, []);

  const value = useMemo(() => ({ me, loading, setMe, signOut }), [me, loading, signOut]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
