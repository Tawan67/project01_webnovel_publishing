import { useContext } from "react";
import { AuthContext } from "./authContext.js";

/** { me, loading, setMe, signOut } — `me` is null for guests. */
export function useAuth() {
  return useContext(AuthContext);
}
