import { Power } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import { ActionButton } from "@/components/action-form";
import { Status } from "@/components/status";
import type { components } from "@/lib/api/schema";
import { formatter } from "@/lib/format";
import { switchSource } from "@/lib/mutations";
import { inLocale } from "@/lib/names";

/** Last sync is historical even after staff turn off future updates. */
export function CourseSite({ source }: { source: components["schemas"]["SourceState"] }) {
  const locale = useLocale();
  const t = useTranslations("staff");
  const f = formatter(locale);
  const name = inLocale(locale).name(source);
  const label = `course-site-${source.key}`;
  return (
    <li className="flex flex-wrap items-center justify-between gap-x-5 gap-y-3 py-4 first:pt-0 last:pb-0">
      <div className="min-w-0 flex-1 basis-64">
        <p className="flex flex-wrap items-center gap-2 font-medium">
          <span id={label}>{name}</span>
          <Status value={!source.allowed ? "closed" : source.enabled ? source.status : "off"} />
        </p>
        <p className="mt-1 flex flex-wrap gap-x-3 text-muted">
          {source.allowed ? (
            <>
              <span>{t("sourceRows", { n: f.number(source.courses ?? 0), exercises: f.number(source.exercises ?? 0) })}</span>
              <span>{source.last_success ? t("sourceRead", { time: f.dateTime(source.last_success) }) : t("sourceNever")}</span>
              {source.enabled && source.next_at ? <span>{t("sourceNext", { time: f.dateTime(source.next_at) })}</span> : null}
            </>
          ) : (
            <span>{t("sourceClosed")}</span>
          )}
        </p>
        {source.enabled && source.status === "stopped" ? <p className="mt-1">{t("sourceStopped")}</p> : null}
        {source.enabled && source.error ? (
          <p dir="ltr" className="mt-1 break-words text-xs text-muted">
            {source.error}
          </p>
        ) : null}
      </div>
      {source.allowed ? (
        <ActionButton
          action={switchSource}
          aria-describedby={label}
          className="min-h-[44px]"
          fields={{ key: source.key, enabled: String(!source.enabled) }}
          variant="outline"
          size="sm"
          success={source.enabled ? t("sourceOff") : t("sourceOn")}
          confirm={
            source.enabled
              ? undefined
              : { title: t("switchOn", { name }), description: t("switchOnBody"), label: t("on") }
          }
        >
          <Power aria-hidden /> {source.enabled ? t("off") : t("on")}
        </ActionButton>
      ) : null}
    </li>
  );
}
