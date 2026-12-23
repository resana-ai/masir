import { BookOpen, Flag, Gauge } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { formatter } from "@/lib/format";
import { inLocale } from "@/lib/names";
import type { MonthItem, MonthMilestone, MonthReadiness } from "@/lib/types";
import { Section } from "./parts";
import { OpenResource } from "./resource-row";

/** The milestones, finished courses and readiness of a month, for its owner and for the page they share. */
export async function MonthParts({
  milestones,
  finished,
  readiness,
  locale,
}: {
  milestones?: MonthMilestone[] | null;
  finished?: MonthItem[] | null;
  readiness?: MonthReadiness[] | null;
  locale: string;
}) {
  const t = await getTranslations("month");
  const f = formatter(locale);
  const say = inLocale(locale);
  const rows = (items: { title: string; on: string; url: string | null; open: string }[]) => (
    <ul className="divide-y divide-line">
      {items.map((one) => (
        <li key={`${one.title}-${one.on}`} className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
          <span className="grid gap-1">
            <bdi className="font-medium">{one.title}</bdi>
            <span className="text-sm text-muted">{f.date(one.on)}</span>
          </span>
          {one.url ? <OpenResource url={one.url} label={one.open} /> : null}
        </li>
      ))}
    </ul>
  );
  return (
    <>
      {milestones?.length ? (
        <Section icon={Flag} title={t("milestones")}>{rows(milestones.map((one) => ({ title: one.title, on: one.completed_on, url: one.project_url, open: t("project") })))}</Section>
      ) : null}
      {finished?.length ? (
        <Section icon={BookOpen} title={t("finished")}>{rows(finished.map((one) => ({ title: one.title, on: one.finished_on, url: one.certificate_url, open: t("certificate") })))}</Section>
      ) : null}
      {readiness?.length ? (
        <Section icon={Gauge} title={t("readiness")} description={t("readinessBody")}>
          <ul className="grid gap-3">
            {readiness.map((one) => (
              <li key={one.role_title_en} className="flex flex-wrap items-baseline justify-between gap-3">
                <bdi className="font-medium">{say.role(one)}</bdi>
                <span className="text-sm tabular-nums text-muted">
                  {one.first === one.last ? f.percent(one.last / 100) : t("change", { from: f.percent(one.first / 100), to: f.percent(one.last / 100) })}
                </span>
              </li>
            ))}
          </ul>
        </Section>
      ) : null}
    </>
  );
}
