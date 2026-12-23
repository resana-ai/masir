"use client";

import { Button } from "@resana/ui/button";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@resana/ui/dropdown-menu";
import { toast } from "@resana/ui/toast";
import { Bookmark, BookmarkX, CalendarPlus, EllipsisVertical, Link2 } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import { useTransition } from "react";
import { getPathname } from "@/i18n/navigation";
import type { ActionResult } from "@/lib/action-result";
import { saveResource, studyThisWeek } from "@/lib/mutations";

/** What can be done with one course of a list without opening it. */
export function CourseMenu({ id, title, saved }: { id: string; title: string; saved: boolean }) {
  const t = useTranslations("courseMenu");
  const resources = useTranslations("resources");
  const locale = useLocale();
  const [pending, start] = useTransition();
  const run = (action: (form: FormData) => Promise<ActionResult>, fields: Record<string, string>, done: string) =>
    start(async () => {
      const form = new FormData();
      form.set("resource_id", id);
      for (const [name, value] of Object.entries(fields)) form.set(name, value);
      const result = await action(form);
      if (result.ok) toast({ title: done, tone: "success" });
      else toast({ title: result.error.title, description: result.error.detail ?? undefined, tone: "danger" });
    });
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(`${location.origin}${getPathname({ href: `/resources/${id}` as "/", locale })}`);
      toast({ title: t("copied"), tone: "success" });
    } catch {
      toast({ title: t("notCopied"), tone: "danger" });
    }
  };
  return (
    <DropdownMenu dir={locale === "fa" ? "rtl" : "ltr"}>
      <DropdownMenuTrigger asChild>
        <Button type="button" variant="ghost" size="icon" loading={pending} aria-label={t("label", { title })}>
          <EllipsisVertical aria-hidden />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuItem onSelect={() => run(saveResource, { is_saved: String(!saved) }, resources(saved ? "unsaved" : "savedDone"))}>
          {saved ? <BookmarkX aria-hidden /> : <Bookmark aria-hidden />} {resources(saved ? "unsave" : "save")}
        </DropdownMenuItem>
        <DropdownMenuItem onSelect={() => run(studyThisWeek, { title }, t("inWeek"))}>
          <CalendarPlus aria-hidden /> {t("toWeek")}
        </DropdownMenuItem>
        <DropdownMenuItem onSelect={() => void copy()}>
          <Link2 aria-hidden /> {t("copy")}
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
