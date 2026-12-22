import { Card } from "@resana/ui/card";
import { EmptyState } from "@resana/ui/empty-state";
import { Save } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { ActionForm, SubmitButton } from "@/components/action-form";
import { AppLink } from "@/components/app-link";
import { LevelField, LevelMark } from "@/components/level-field";
import { SkillHelp } from "@/components/opportunities";
import { Disclosure, Facts, Section } from "@/components/parts";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { formatter } from "@/lib/format";
import { rateSkill } from "@/lib/mutations";
import { inLocale } from "@/lib/names";
import { pageLocale, recordId, type RecordProps, titled } from "@/lib/page";
import { statementsOf } from "@/lib/statements";
import { getGoal } from "../goal";
import { GoalHead } from "../head";

export const generateMetadata = titled("gaps");

export default async function GapsPage({ params }: RecordProps) {
  const locale = await pageLocale(params);
  const id = await recordId(params);
  const t = await getTranslations("gaps");
  const levels = await getTranslations("levels");
  const common = await getTranslations("common");
  const f = formatter(locale);
  const say = inLocale(locale);
  const [goal, gaps] = await Promise.all([
    getGoal(id),
    (await api()).GET("/api/v1/goals/{goal_id}/gaps", { params: { path: { goal_id: id } } }).then(unwrap),
  ]);
  const groups = [
    { key: "essential", items: gaps.essential_gaps ?? [] },
    { key: "bonus", items: gaps.bonus_gaps ?? [] },
  ] as const;
  const statements = await statementsOf(groups.flatMap((group) => group.items.map((gap) => gap.skill_id)), locale);
  const { summary } = gaps;
  return (
    <>
      <GoalHead goal={goal} locale={locale} view="gaps" scene="skills" />
      <div className="grid gap-5">
        <Section title={t("summary")} description={t("hoursBody")}>
          <Facts
            items={[
              [t("coveredCount"), t("of", { n: f.number(summary.covered_skills_count), all: f.number(summary.total_required_skills) })],
              [t("gapCount"), f.number(summary.gap_skills_count)],
              [t("hours"), t("hoursValue", { n: f.number(summary.total_estimated_hours) })],
              [t("readiness"), f.percent(summary.readiness_percentage / 100)],
            ]}
          />
        </Section>
        {summary.gap_skills_count === 0 ? (
          <Card>
            <EmptyState art="chart" product={BRAND_ID} locale={f.locale} title={t("none")} description={t("noneBody")} />
          </Card>
        ) : null}
        <p className="text-sm text-muted">{levels("key")}</p>
        {groups.map(({ key, items }) =>
          items.length ? (
            <section key={key} className="grid gap-3">
              <h2 className="font-semibold">{t(key)}</h2>
              {items.map((gap) => (
                <Disclosure
                  key={gap.skill_id}
                  title={
                    <span className="flex min-w-0 flex-1 flex-wrap items-center gap-x-5 gap-y-1">
                      <span className="min-w-40 flex-1">{say.skill(gap)}</span>
                      <LevelMark level={gap.current_level} needed={gap.required_level} />
                      <span className="text-muted">{t("hoursValue", { n: f.number(gap.estimated_hours) })}</span>
                      <span className="w-28 text-muted">{gap.market_demand == null ? t("notMeasured") : t("demand", { share: f.percent(gap.market_demand) })}</span>
                    </span>
                  }
                >
                  <p className="text-sm leading-6 text-muted">{f.digits(locale === "fa" ? gap.rationale_fa : gap.rationale_en)}</p>
                  <ActionForm action={rateSkill} success={common("saved")} className="grid gap-3">
                    <input type="hidden" name="skill_id" value={gap.skill_id} />
                    <LevelField name="level" label={t("myLevel")} statements={statements.get(gap.skill_id) ?? []} defaultValue={gap.current_level} required />
                    <div className="flex flex-wrap items-center gap-4">
                      <SubmitButton variant="outline"><Save aria-hidden /> {common("save")}</SubmitButton>
                      <AppLink href={`/resources?skill_id=${gap.skill_id}`} className="text-sm underline underline-offset-4">
                        {t("resources")}
                      </AppLink>
                    </div>
                  </ActionForm>
                  <Suspense fallback={null}>
                    <SkillHelp goal={id} skill={gap.skill_id} locale={locale} />
                  </Suspense>
                </Disclosure>
              ))}
            </section>
          ) : null,
        )}
      </div>
    </>
  );
}
