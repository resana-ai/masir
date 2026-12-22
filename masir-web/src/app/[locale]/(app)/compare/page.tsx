import { Alert } from "@resana/ui/alert";
import { Badge } from "@resana/ui/badge";
import { Button } from "@resana/ui/button";
import { Card } from "@resana/ui/card";
import { EmptyState } from "@resana/ui/empty-state";
import { PageHeader } from "@resana/ui/page-header";
import { ArrowUpRight, Scale, Target } from "lucide-react";
import { getTranslations } from "next-intl/server";
import type { ReactNode } from "react";
import { AppLink } from "@/components/app-link";
import { ComparisonRegion } from "@/components/comparison-region";
import { SelectField } from "@/components/form-field";
import { param } from "@/components/pager";
import { Section } from "@/components/parts";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { formatter } from "@/lib/format";
import { inLocale } from "@/lib/names";
import { isId, pageLocale, type PageProps, titled } from "@/lib/page";
import type { ComparedPath } from "@/lib/types";

export const generateMetadata = titled("paths");

const HOURS = Array.from({ length: 39 }, (_, i) => i + 2); // the range a goal accepts
const PLACES = ["a", "b", "c"] as const;

/** Two or three roles for the same person: what is missing, how long it takes and what is open now. No role is recommended. */
export default async function PathsPage({ params, searchParams }: PageProps) {
  const locale = await pageLocale(params);
  const sp = await searchParams;
  const t = await getTranslations("paths");
  const f = formatter(locale);
  const say = inLocale(locale);
  const client = await api();
  const [{ goals }, { roles }] = await Promise.all([
    client.GET("/api/v1/goals").then(unwrap),
    client.GET("/api/v1/roles", { params: { query: { limit: 100 } } }).then(unwrap),
  ]);
  const goal = goals.find((one) => one.status === "active");
  const asked = Number(param(sp, "hours"));
  const hours = HOURS.includes(asked) ? asked : (goal?.weekly_hours ?? 8);
  const chosen = PLACES.map((place, i) => param(sp, place) ?? (i ? "" : (goal?.role_id ?? "")));
  const ids = [...new Set(chosen.filter(isId))];
  const paths = ids.length > 1 ? unwrap(await client.GET("/api/v1/goals/compare", { params: { query: { role_id: ids, weekly_hours: hours } } })).paths : [];
  const shared = paths[0]?.gaps.filter((gap) => gap.shared) ?? [];
  const options = roles.map((role) => ({ value: role.id, label: say.title(role) })).sort((a, b) => a.label.localeCompare(b.label, locale));
  const lines: { label: string; show: (path: ComparedPath) => ReactNode }[] = [
    { label: t("ready"), show: (path) => <span className="tabular-nums">{f.percent(path.readiness_percentage / 100)}</span> },
    { label: t("hours"), show: (path) => (path.hours ? t("hoursWeeks", { hours: f.number(path.hours), weeks: f.number(path.weeks) }) : t("nothing")) },
    {
      label: t("openings"),
      show: ({ openings }) =>
        openings ? (
          <span className="grid gap-1">
            {openings.count ? (
              <a href={openings.url} className="inline-flex items-center gap-1 underline underline-offset-4">
                {openings.more ? t("openAtLeast", { n: f.number(openings.count) }) : t("open", { n: f.number(openings.count) })}
                <ArrowUpRight aria-hidden className="size-4 rtl:-scale-x-100" />
              </a>
            ) : (
              t("openNone")
            )}
            {openings.newest_at ? <span className="text-xs text-muted">{t("newest", { date: f.date(openings.newest_at) })}</span> : null}
          </span>
        ) : (
          t("notAsked")
        ),
    },
    {
      label: t("missing"),
      show: (path) =>
        path.gaps.length ? (
          <ul className="grid gap-2">
            {path.gaps.map((gap) => (
              <li key={gap.skill_id} className="grid gap-0.5">
                <span className="font-medium">{say.skill(gap)}</span>
                <span className="flex flex-wrap items-center gap-2 text-xs text-muted">
                  {t("levels", { now: f.number(gap.current_level), needed: f.number(gap.required_level) })}
                  {gap.importance === "bonus" ? <Badge tone="outline">{t("bonus")}</Badge> : null}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          t("nothing")
        ),
    },
  ];
  return (
    <>
      <PageHeader title={t("title")} description={t("description")} />
      <Section title={t("choose")}>
        <form className="grid items-end gap-4 sm:grid-cols-2 xl:grid-cols-[repeat(3,minmax(0,1fr))_9rem_auto]">
          {PLACES.map((place, i) => (
            <SelectField
              key={place}
              name={place}
              label={t(`place.${place}`)}
              defaultValue={chosen[i]}
              required={i < 2}
              options={[{ value: "", label: i < 2 ? t("pick") : t("none") }, ...options]}
            />
          ))}
          <SelectField name="hours" label={t("weekly")} defaultValue={hours} options={HOURS.map((n) => ({ value: String(n), label: f.number(n) }))} />
          <Button type="submit" className="justify-self-start">
            <Scale aria-hidden /> {t("compare")}
          </Button>
        </form>
      </Section>
      {paths.length ? (
        <div className="mt-5 grid gap-5">
          {shared.length ? (
            <Alert tone="info" title={t("shared")}>
              {t("sharedBody", { skills: f.list(shared.map((gap) => say.skill(gap))) })}
            </Alert>
          ) : null}
          <Card>
            <ComparisonRegion label={t("title")}>
              <table className="w-full min-w-xl table-fixed text-sm">
                <thead>
                  <tr className="border-b border-line align-top">
                    <td className="w-28 p-4 sm:w-40" />
                    {paths.map((path) => (
                      <th key={path.role_id} scope="col" className="p-4 text-start font-medium">
                        <AppLink href={`/roles/${path.role_slug}`} className="inline-block max-w-full underline-offset-4 hover:underline [overflow-wrap:anywhere]">
                          {say.role(path)}
                        </AppLink>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {lines.map((line) => (
                    <tr key={line.label} className="align-top">
                      <th scope="row" className="p-4 text-start font-normal text-muted">
                        {line.label}
                      </th>
                      {paths.map((path) => (
                        <td key={path.role_id} className="p-4">
                          {line.show(path)}
                        </td>
                      ))}
                    </tr>
                  ))}
                  <tr>
                    <td className="p-4" />
                    {paths.map((path) => (
                      <td key={path.role_id} className="p-4">
                        <Button asChild variant="outline" size="sm" className="h-auto min-h-11 max-w-full whitespace-normal py-2 text-center">
                          <AppLink href={path.goal_id ? `/goals/${path.goal_id}` : `/goals/new?role=${path.role_slug}`}>
                            <Target aria-hidden />
                            <span className="min-w-0 [overflow-wrap:anywhere]">{path.goal_id ? t("openGoal") : t("makeGoal")}</span>
                          </AppLink>
                        </Button>
                      </td>
                    ))}
                  </tr>
                </tbody>
              </table>
            </ComparisonRegion>
          </Card>
          <p className="text-xs leading-5 text-muted">{t("note")}</p>
        </div>
      ) : (
        <EmptyState art="search" product={BRAND_ID} locale={f.locale} title={t("few")} description={t("fewBody")} />
      )}
    </>
  );
}
