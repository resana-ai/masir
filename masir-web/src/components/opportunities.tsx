import { Badge } from "@resana/ui/badge";
import { SectionTitle } from "@resana/ui/section-title";
import { ArrowUpRight, Briefcase } from "lucide-react";
import { getLocale, getTranslations } from "next-intl/server";
import { cache, type ReactNode } from "react";
import { api } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { unwrap } from "@/lib/api/server";
import { formatter } from "@/lib/format";
import { inLocale } from "@/lib/names";
import { Section } from "./parts";

type Data = components["schemas"]["Opportunities"];

function Out({ href, children }: { href: string; children: ReactNode }) {
  if (!/^https?:\/\//.test(href)) return null;
  return (
    <a href={href} rel="noreferrer" className="inline-flex min-h-11 items-center gap-1 font-medium underline underline-offset-4">
      {children}
      <ArrowUpRight aria-hidden className="size-4 rtl:-scale-x-100" />
    </a>
  );
}

/** What the other Resana products have for a goal. A product without an answer is not shown. */
export async function OpportunityList({ data, locale }: { data: Data; locale: string }) {
  const t = await getTranslations("together");
  const f = formatter(locale);
  const say = inLocale(locale);
  const { openings, skills, practice } = data;
  if (!openings && !data.matched_openings && !skills.length && !practice) return null;
  // Matches are the learner's saved alert history, independent of the live vacancy feed.
  const matches = data.matched_openings
    ? <p>{data.matched_openings === 1 ? t("matchedOne") : t("matched", { n: f.number(data.matched_openings) })}</p>
    : null;
  const some = (count: number, more: boolean) => (more ? t("atLeast", { n: f.number(count) }) : f.number(count));
  return (
    <Section icon={Briefcase} title={t("title")} description={t("checked", { time: f.dateTime(data.checked_at) })}>
      <ul className="divide-y divide-line text-sm">
        {openings ? (
          <li className="grid gap-2 py-4 first:pt-0">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <SectionTitle as="h3" className="font-medium">{t("openings")}</SectionTitle>
              {openings.count ? <Out href={openings.url}>{t("seeOpenings")}</Out> : null}
            </div>
            <p className="text-muted">
              {openings.count
                ? t("openingsCount", { n: some(openings.count, openings.more), date: openings.newest_at ? f.date(openings.newest_at) : "" })
                : t("openingsNone")}
            </p>
            {openings.skills.length ? (
              <p className="flex flex-wrap gap-2">
                {openings.skills.map((skill) => (
                  <Badge key={skill.skill_id} tone="outline">
                    {t("named", { skill: say.skill(skill), n: f.number(skill.count), all: f.number(openings.count) })}
                  </Badge>
                ))}
              </p>
            ) : null}
            {matches}
          </li>
        ) : matches ? (
          <li className="grid gap-2 py-4 first:pt-0 last:pb-0">
            <SectionTitle as="h3" className="font-medium">{t("alertHistory")}</SectionTitle>
            {matches}
            <p className="text-muted">{t("openingsUnavailable")}</p>
          </li>
        ) : null}
        {skills.map((skill) => (
          <li key={skill.skill_id} className="flex flex-wrap items-baseline justify-between gap-x-5 gap-y-2 py-4 first:pt-0">
            <h3 className="font-medium">{say.skill(skill)}</h3>
            <div className="flex flex-wrap gap-x-5 gap-y-2">
              {skill.tests ? <Out href={skill.tests.url}>{t("tests", { n: some(skill.tests.count, skill.tests.more) })}</Out> : null}
              {skill.mentors ? <Out href={skill.mentors.url}>{t("mentors", { n: some(skill.mentors.count, skill.mentors.more) })}</Out> : null}
            </div>
          </li>
        ))}
        {practice ? (
          <li className="flex flex-wrap items-baseline justify-between gap-2 py-4 first:pt-0 last:pb-0">
            <div>
              <SectionTitle as="h3" className="font-medium">{t("practice")}</SectionTitle>
              <p className="text-muted">
                {practice.last_at
                  ? practice.completed === 1
                    ? t("practisedOne", { date: f.date(practice.last_at) })
                    : t("practised", { n: f.number(practice.completed), date: f.date(practice.last_at) })
                  : t("practiseBody")}
              </p>
            </div>
            <Out href={practice.url}>{t("practise")}</Out>
          </li>
        ) : null}
      </ul>
    </Section>
  );
}

const read = cache(async (goal: string) => unwrap(await (await api()).GET("/api/v1/goals/{goal_id}/opportunities", { params: { path: { goal_id: goal } } })));

/** The tests of Tavan and the mentors of Tajrobe for one skill, when they have any. */
export async function SkillHelp({ goal, skill, locale }: { goal: string; skill: string; locale: string }) {
  const t = await getTranslations("together");
  const f = formatter(locale);
  const help = (await read(goal)).skills.find((one) => one.skill_id === skill);
  const some = ({ count, more }: { count: number; more: boolean }) => (more ? t("atLeast", { n: f.number(count) }) : f.number(count));
  if (!help) return null;
  return (
    <p className="flex flex-wrap gap-x-5 gap-y-2 text-sm">
      {help.tests ? <Out href={help.tests.url}>{t("tests", { n: some(help.tests) })}</Out> : null}
      {help.mentors ? <Out href={help.mentors.url}>{t("mentors", { n: some(help.mentors) })}</Out> : null}
    </p>
  );
}

/**
 * The way to Vitrin, where the person adds the skills of a finished step, or a certificate, by their own hand.
 * Masir sends nothing there about a certificate; it only shows what to write.
 */
export async function VitrinOffer({ certificate }: { certificate?: { name: string; teacher?: string | null } }) {
  const { url } = unwrap(await (await api()).GET("/api/v1/goals/milestone-offer"));
  // The offer is only a pointer to the empty facts form. Never carry private fields.
  if (!url || !/^https?:\/\/[^?#]+\/facts$/.test(url)) return null;
  const [t, locale] = await Promise.all([getTranslations("together"), getLocale()]);
  const destination = locale === "en" ? url.replace(/\/facts$/, "/en/facts") : url;
  return (
    <div className="grid gap-1 border-t border-line pt-4 text-sm">
      <p className="leading-6 text-muted">{certificate ? t("certificateBody") : t("vitrinBody")}</p>
      {certificate ? (
        <p dir="auto" className="font-medium">
          {[certificate.name, certificate.teacher].filter(Boolean).join(locale === "en" ? ", " : "، ")}
        </p>
      ) : null}
      <p>
        <Out href={destination}>{t("vitrin")}</Out>
      </p>
    </div>
  );
}

export async function Opportunities({ goal, locale }: { goal: string; locale: string }) {
  const data = await read(goal);
  return <OpportunityList data={data} locale={locale} />;
}
