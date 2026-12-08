// The API stores and returns UTC; the site shows Thai time (UTC+7) — TC-G-03.
const formatter = new Intl.DateTimeFormat("en-GB", {
  timeZone: "Asia/Bangkok",
  day: "numeric",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
});

export function formatDate(iso) {
  return iso ? formatter.format(new Date(iso)) : "";
}

/** End of a ban for messages: "until 14 Dec 2026, 22:20" (UTC+7), or "permanently" when there is no end (req_013). */
export function banEnd(expiresAt) {
  if (!expiresAt || expiresAt === "permanent") return "permanently";
  const date = new Date(expiresAt);
  return Number.isNaN(date.getTime()) ? "for now" : `until ${formatDate(expiresAt)}`;
}
