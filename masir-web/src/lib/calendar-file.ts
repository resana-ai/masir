/** What Masir needs from a calendar file: when, never what, where or with whom. */
const KEEP = new Set([
  "BEGIN", "END", "VERSION", "PRODID", "DTSTART", "DTEND", "DURATION", "RRULE", "EXDATE", "RECURRENCE-ID", "TRANSP", "STATUS",
  "TZID", "TZOFFSETFROM", "TZOFFSETTO",
]);
const BLOCKS = new Set(["VCALENDAR", "VEVENT", "VTIMEZONE", "STANDARD", "DAYLIGHT"]);

/** Longest text the API reads. */
export const MAX_CALENDAR = 900_000;

/** The times of a calendar file, or null when it holds no event. Runs in the browser, before anything is sent. */
export function onlyTimes(file: string): string | null {
  const ids = new Map<string, number>();
  const lines: string[] = [];
  let skipping = "";
  for (const line of file.replace(/\r\n?/g, "\n").replace(/\n[ \t]/g, "").split("\n")) {
    const [, name = "", value = ""] = /^([A-Za-z-]+)(?:;[^:]*)?:(.*)$/.exec(line) ?? [];
    const key = name.toUpperCase();
    if (skipping) {
      if (key === "END" && value.toUpperCase() === skipping) skipping = "";
    } else if (key === "BEGIN" && !BLOCKS.has(value.toUpperCase())) {
      skipping = value.toUpperCase(); // reminders, tasks and journals say nothing about free time
    } else if (key === "UID") {
      if (!ids.has(value)) ids.set(value, ids.size);
      lines.push(`UID:${ids.get(value)}`);
    } else if (KEEP.has(key)) {
      lines.push(key === "PRODID" ? "PRODID:-//Resana//Masir//EN" : line);
    }
  }
  const text = lines.join("\r\n");
  return lines[0]?.toUpperCase() === "BEGIN:VCALENDAR" && text.includes("BEGIN:VEVENT") ? `${text}\r\n` : null;
}
