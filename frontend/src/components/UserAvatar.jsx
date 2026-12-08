/** A user's Google picture, or the first letter of their display name when there is none (req_031). */
export default function UserAvatar({ user, size = "small" }) {
  const box = size === "large" ? "h-16 w-16 text-2xl" : "h-8 w-8 text-sm";
  if (user.avatar_url) {
    return <img src={user.avatar_url} alt="" referrerPolicy="no-referrer" className={`${box} flex-none rounded-full`} />;
  }
  const letter = [...(user.display_name || "?").trim()][0]?.toUpperCase() ?? "?";
  return (
    <span aria-hidden="true" className={`${box} inline-flex flex-none items-center justify-center rounded-full bg-brand-100 font-semibold text-brand-700`}>
      {letter}
    </span>
  );
}
