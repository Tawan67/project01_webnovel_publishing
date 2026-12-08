import { useSearchParams } from "react-router";
import PageTitle from "../components/PageTitle.jsx";
import { banEnd } from "../utils/formatDate.js";

/** Where the backend sends a banned user after Google sign-in, and where the SPA sends them on 403 ACCOUNT_BANNED (req_013). */
export default function BannedPage() {
  const [params] = useSearchParams();
  const emailBlocked = params.get("reason") === "email_blocked";

  return (
    <div className="mx-auto max-w-md rounded-lg border border-danger-200 bg-surface p-8 text-center shadow-sm">
      <PageTitle>{emailBlocked ? "Sign-up blocked" : "Account banned"}</PageTitle>
      <p className="mt-3 text-fg-body">
        {emailBlocked
          ? "This email address is blocked, so it cannot be used to create an account."
          : `This account is banned ${banEnd(params.get("until"))}. You cannot sign in until the ban ends.`}
      </p>
    </div>
  );
}
