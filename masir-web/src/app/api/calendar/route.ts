import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { SESSION_COOKIE } from "@/lib/constants";
import { env } from "@/lib/env";

/** The signed-in person's weekly plans as a calendar file. */
export async function GET() {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  if (!token) return NextResponse.json({ title: "Sign in first", status: 401 }, { status: 401 });
  const answer = await fetch(`${env().API_INTERNAL_URL}/api/v1/me/calendar.ics`, {
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
    signal: AbortSignal.timeout(15_000),
  });
  if (!answer.ok) return NextResponse.json({ title: "No calendar", status: answer.status }, { status: answer.status });
  return new NextResponse(await answer.text(), {
    headers: {
      "Content-Type": "text/calendar; charset=utf-8",
      "Content-Disposition": 'attachment; filename="masir.ics"',
      "Cache-Control": "no-store",
    },
  });
}
