"use client";

import { Button } from "@resana/ui/button";
import { Alert } from "@resana/ui/alert";
import { CopyButton } from "@resana/ui/copy-button";
import { Field } from "@resana/ui/field";
import { Input } from "@resana/ui/input";
import { Download, Link2, Link2Off } from "lucide-react";
import { unstable_rethrow } from "next/navigation";
import { useTranslations } from "next-intl";
import { useRef, useState } from "react";
import type { ActionResult } from "@/lib/action-result";
import { ActionButton } from "@/components/action-form";
import { createCalendarFeed, removeCalendarFeed } from "@/lib/mutations";

/** The private address of the calendar feed; the API returns it once, so it is only here after it was made. */
export function CalendarFeed() {
  const t = useTranslations("reminders");
  const [changing, setChanging] = useState(false);
  const [url, setUrl] = useState<string>();
  const [unknown, setUnknown] = useState(false);
  const active = useRef(false);
  const unconfirmed = (status: number) => {
    // The API may have committed the change even though its response was lost.
    setUrl(undefined);
    setUnknown(true);
    return { ok: false as const, error: { title: t("calendarUnknown"), status } };
  };
  // Do not restore an old response over a later revocation, even across two quick clicks.
  const exclusive = <T,>(run: () => Promise<ActionResult<T>>) => async (): Promise<ActionResult<T>> => {
    if (active.current) return { ok: false, error: { title: t("calendarPending"), status: 409 } };
    active.current = true;
    setChanging(true);
    try {
      const result = await run();
      if (result.ok) setUnknown(false);
      else if (result.error.status >= 500) return unconfirmed(result.error.status);
      return result;
    } catch (error) {
      unstable_rethrow(error);
      return unconfirmed(504);
    } finally {
      active.current = false;
      setChanging(false);
    }
  };
  const issue = exclusive(async () => {
    const result = await createCalendarFeed();
    if (result.ok) setUrl(result.data?.url);
    return result;
  });
  const remove = exclusive(async () => {
    const result = await removeCalendarFeed();
    if (result.ok) setUrl(undefined);
    return result;
  });
  return (
    <div className="grid min-w-0 gap-4">
      {unknown ? <Alert role="alert" tone="warning">{t("calendarUnknown")}</Alert> : null}
      {url ? (
        <div className="grid min-w-0 gap-3">
          <Alert tone="success" title={t("feedMade")}>
            <p>{t("feedOnce")}</p>
          </Alert>
          <div className="grid min-w-0 gap-3">
            <Field label={t("feedAddress")}>
              <Input readOnly dir="ltr" value={url} onFocus={(event) => event.target.select()} />
            </Field>
            <CopyButton key={url} text={url} disabled={changing} label={t("feedCopy")} className="min-h-[44px]" />
          </div>
        </div>
      ) : null}
      <div className="flex flex-wrap gap-2">
        <ActionButton
          action={issue}
          disabled={changing}
          variant="outline"
          className="min-h-[44px]"
          confirm={{ title: t("feedNew"), description: t("feedBody"), label: t("feedNew") }}
        >
          <Link2 aria-hidden /> {t("feedNew")}
        </ActionButton>
        <Button asChild variant="outline" className="min-h-[44px] max-w-full whitespace-normal">
          <a href="/api/calendar" download>
            <Download aria-hidden /> {t("feedFile")}
          </a>
        </Button>
        <ActionButton
          action={remove}
          disabled={changing}
          className="min-h-[44px]"
          variant="danger-ghost"
          success={t("feedOff")}
          confirm={{ title: t("feedRemove"), description: t("feedRemoveBody"), label: t("feedRemove"), tone: "danger" }}
        >
          <Link2Off aria-hidden /> {t("feedRemove")}
        </ActionButton>
      </div>
    </div>
  );
}
