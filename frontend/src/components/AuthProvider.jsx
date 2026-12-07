import { useCallback, useEffect, useMemo, useState } from "react";
import { AuthContext } from "../hooks/authContext.js";
import { getMe, logout } from "../services/account.js";

/** Loads the signed-in user once (`me` = null for guests) and shares it through useAuth(). */
export default function AuthProvider({ children }) {
  const [me, setMe] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getMe()
      .then(setMe)
      .catch(() => setMe(null)) // 401 → guest
      .finally(() => setLoading(false));
  }, []);

  const signOut = useCallback(async () => {
    await logout();
    setMe(null);
  }, []);

  const value = useMemo(() => ({ me, loading, setMe, signOut }), [me, loading, signOut]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
