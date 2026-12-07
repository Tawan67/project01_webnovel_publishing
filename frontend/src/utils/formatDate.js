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
