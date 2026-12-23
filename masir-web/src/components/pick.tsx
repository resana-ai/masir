"use client";

import { Button } from "@resana/ui/button";
import { Scale } from "lucide-react";
import { useTranslations } from "next-intl";
import { useSearchParams } from "next/navigation";
import { useTransition } from "react";
import { usePathname, useRouter } from "@/i18n/navigation";
import { SIDE_BY_SIDE } from "@/lib/options";

/** Puts a course beside others. The choice lives in the address, so it survives a new search or another page. */
export function Pick({ id, title }: { id: string; title: string }) {
  const t = useTranslations("compare");
  const params = useSearchParams();
  const pathname = usePathname();
  const router = useRouter();
  const [pending, start] = useTransition();
  const picked = (params.get("pick") ?? "").split(",").filter(Boolean);
  const on = picked.includes(id);
  const toggle = () => {
    const next = new URLSearchParams(params.toString());
    const ids = on ? picked.filter((one) => one !== id) : [...picked, id];
    if (ids.length) next.set("pick", ids.join(","));
    else next.delete("pick");
    const query = next.toString();
    start(() => router.replace(`${pathname}${query ? `?${query}` : ""}` as never, { scroll: false }));
  };
  return (
    <Button
      type="button"
      variant={on ? "secondary" : "ghost"}
      size="sm"
      aria-pressed={on}
      aria-label={t("pickThis", { title })}
      loading={pending}
      disabled={!on && picked.length >= SIDE_BY_SIDE}
      onClick={toggle}
    >
      <Scale aria-hidden /> {on ? t("picked") : t("pick")}
    </Button>
  );
}
