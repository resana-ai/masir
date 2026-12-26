import { describe, expect, it } from "vitest";
import { onlyTimes } from "./calendar-file";

const file = [
  "BEGIN:VCALENDAR", "PRODID:-//Google//EN", "X-WR-CALNAME:sara@example.com",
  "BEGIN:VEVENT", "UID:abc@google.com", "DTSTART;TZID=Asia/Tehran:20261227T180000", "DTEND;TZID=Asia/Tehran:20261227T190000",
  "SUMMARY:Doctor appoint", " ment", "ATTENDEE;CN=Omid:mailto:omid@example.com", "LOCATION:Tehran",
  "BEGIN:VALARM", "TRIGGER:-PT10M", "DURATION:PT5M", "END:VALARM", "RRULE:FREQ=WEEKLY", "END:VEVENT", "END:VCALENDAR",
].join("\r\n");

describe("onlyTimes", () => {
  it("keeps the times and drops everything that says what, where and with whom", () => {
    const kept = onlyTimes(file)!;
    expect(kept).toContain("DTSTART;TZID=Asia/Tehran:20261227T180000");
    expect(kept).toContain("RRULE:FREQ=WEEKLY");
    expect(kept).not.toMatch(/doctor|ment|omid|sara|google|tehran\r\n|VALARM|PT5M/i);
  });
  it("gives moved events the same number as their series", () => {
    const twice = file.replace("END:VCALENDAR", "BEGIN:VEVENT\r\nUID:abc@google.com\r\nDTSTART:20270103T180000\r\nEND:VEVENT\r\nEND:VCALENDAR");
    expect(onlyTimes(twice)!.match(/UID:0/g)).toHaveLength(2);
  });
  it("refuses what is not a calendar with events", () => {
    expect(onlyTimes("hello")).toBeNull();
    expect(onlyTimes("BEGIN:VCALENDAR\r\nEND:VCALENDAR")).toBeNull();
  });
});
