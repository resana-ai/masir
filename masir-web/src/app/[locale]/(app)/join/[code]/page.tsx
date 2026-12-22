import { redirect } from "next/navigation";
import { getPathname } from "@/i18n/navigation";
import { pageLocale } from "@/lib/page";

/** An invitation link only fills in the code; the person still reads what is shared and joins by hand. */
export default async function JoinPage({ params }: { params: Promise<{ locale: string; code: string }> }) {
  const locale = await pageLocale(params);
  const { code } = await params;
  redirect(getPathname({ href: { pathname: "/cohorts", query: { code: decodeURIComponent(code).slice(0, 40) } }, locale }));
}
