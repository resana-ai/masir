import { Alert } from "@resana/ui/alert";
import { Button } from "@resana/ui/button";
import { formatNumber } from "@resana/ui/format";
import { Progress, ProgressRing } from "@resana/ui/progress";
import { ArrowLeft, Gauge, Heart, Pause, Play, Puzzle, Route, Save, Trash2, Trophy } from "lucide-react";
import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { ActionButton, ActionForm, SubmitButton } from "@/components/action-form";
import { AppLink } from "@/components/app-link";
import { SelectField } from "@/components/form-field";
import { GoalSchedule } from "@/components/goal-schedule";
import { GoalChoices } from "@/components/goal-choices";
import { LevelMark } from "@/components/level-field";
import { Opportunities } from "@/components/opportunities";
import { Facts, Section } from "@/components/parts";
import { Trend } from "@/components/trend";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { formatter } from "@/lib/format";
import { deleteGoal, setGoalStatus, updateGoal } from "@/lib/mutations";
import { inLocale } from "@/lib/names";
import { paceOf } from "@/lib/pace";
import { pageLocale, recordId, type RecordProps, rightNow } from "@/lib/page";
import { getGoal } from "./goal";
import { GoalHead } from "./head";

export async function generateMetadata({ params }: RecordProps): Promise<Metadata> {
  const { locale } = await params;
  return { title: inLocale(locale).role(await getGoal(await recordId(params))) };
}

export default async function GoalPage({ params }: RecordProps) {
  const locale = await pageLocale(params);
  const id = await recordId(params);
  const t = await getTranslations("goal");
  const choices = await getTranslations("choices");
  const common = await getTranslations("common");
  const levels = await getTranslations("levels");
  const together = await getTranslations("together");
  const f = formatter(locale);
  const targetLabel = (ratio: number) => formatNumber(ratio, f.locale, { style: "percent", maximumFractionDigits: 12 });
  const say = inLocale(locale);
  const client = await api();
  const path = { goal_id: id };
  const [goal, report, history, roadmaps] = await Promise.all([
    getGoal(id),
    client.GET("/api/v1/goals/{goal_id}/readiness", { params: { path } }).then(unwrap),
    client.GET("/api/v1/goals/{goal_id}/readiness/history", { params: { path } }).then(unwrap),
    client.GET("/api/v1/roadmaps", { params: { query: { goal_id: id } } }).then(unwrap),
  ]);
  const roadmap = roadmaps.find((one) => one.status === "active") ?? roadmaps.find((one) => one.status === "draft");
  const now = rightNow();
  const pace = roadmap ? paceOf(roadmap.milestones ?? [], goal.weekly_hours, goal.ready_by, now) : null;
  const missing = report.missing_skills ?? [];
  const covered = report.covered_skills ?? [];
  const steps = report.next_steps ?? [];
  const fields = { goal_id: id };
  return (
    <>
      <GoalHead
        goal={goal}
        locale={locale}
        view="overview"
        scene="goals"
        actions={
          roadmap ? (
            <Button asChild>
              <AppLink href={`/roadmaps/${roadmap.id}`}>
                {t(roadmap.status === "active" ? "openRoadmap" : "reviewDraft")}
                <ArrowLeft aria-hidden className="ltr:rotate-180" />
              </AppLink>
            </Button>
          ) : goal.status === "active" && missing.length ? (
            <Button asChild>
              <AppLink href={`/goals/${id}/roadmaps`}><Route aria-hidden /> {t("makeRoadmap")}</AppLink>
            </Button>
          ) : undefined
        }
      />
      {goal.reason ? (
        <p className="mb-5 flex items-start gap-2 text-sm leading-6">
          <Heart aria-hidden className="mt-1 size-4 shrink-0 text-muted" />
          <span><span className="text-muted">{choices("because")}</span> <bdi>{goal.reason}</bdi></span>
        </p>
      ) : null}
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
        <div className="grid gap-5">
          <Section icon={Gauge} title={t("readiness")} description={t("disclaimer")}>
            <div className="flex flex-wrap items-center gap-6">
              <ProgressRing value={report.readiness_percentage} size={104} label={t("readiness")} />
              <div className="min-w-0 flex-1 basis-60">
                <Facts
                  items={[
                    [t("now"), f.percent(report.readiness_percentage / 100)],
                    [t("target"), targetLabel(report.target_readiness)],
                    [t("covered"), t("of", { n: f.number(report.covered_skills_count), all: f.number(report.total_required_skills) })],
                    [t("posts"), report.is_data_sufficient ? f.number(report.sample_size) : t("postsFew", { n: f.number(report.sample_size) })],
                  ]}
                />
              </div>
            </div>
            {report.threshold_reached ? (
              <Alert tone="success" title={t("reached")}>
                {t("reachedBody")}
              </Alert>
            ) : null}
            <Trend
              label={t("trend")}
              empty={t("trendEmpty")}
              points={history.map((point) => ({ at: point.recorded_at, value: point.readiness_percentage }))}
              target={report.target_readiness * 100}
              locale={locale}
            />
          </Section>
          <Section title={t("next")}>
            {steps.length ? (
              <ol className="grid gap-4">
                {steps.map((step, index) => (
                  <li key={step.title_en} className="grid grid-cols-[2rem_1fr] gap-3">
                    <b className="grid size-7 place-items-center rounded-full bg-surface-2 text-sm">{f.number(index + 1)}</b>
                    <div>
                      <h3 className="font-medium">{f.digits(say.title(step))}</h3>
                      <p className="text-sm leading-6 text-muted">{f.digits(say.description(step))}</p>
                      {step.url && /^https?:\/\//.test(step.url) ? (
                        <a href={step.url} target="_blank" rel="noopener noreferrer" className="text-sm underline underline-offset-4">
                          {t("openStep")}
                        </a>
                      ) : null}
                    </div>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="text-sm text-muted">{t("nextNone")}</p>
            )}
          </Section>
          <Suspense fallback={<p role="status" className="p-5 text-sm text-muted">{together("loading")}</p>}>
            <Opportunities goal={id} locale={locale} />
          </Suspense>
        </div>
        <div className="grid gap-5">
          {roadmap ? (
            <Section title={t("roadmap")}>
              <Progress
                value={roadmap.completion_percentage}
                label={<bdi>{roadmap.title}</bdi>}
                valueText={f.percent(roadmap.completion_percentage / 100)}
              />
              {pace ? (
                <p className="text-sm leading-6">
                  {choices(pace.min === pace.max ? "leftOne" : "left", { min: f.number(pace.min), max: f.number(pace.max) })}{" "}
                  {pace.weeks === undefined
                    ? choices("ends", { hours: f.number(goal.weekly_hours), date: f.date(pace.ends) })
                    : pace.needed === undefined
                      ? choices("over")
                      : choices(pace.needed <= goal.weekly_hours ? "enough" : pace.needed <= 40 ? "tight" : "tooSoon", { n: f.number(pace.needed), hours: f.number(goal.weekly_hours), date: f.date(goal.ready_by!) })}
                </p>
              ) : null}
              <p className="text-sm text-muted">{t("weeks", { min: f.number(roadmap.estimated_weeks_min), max: f.number(roadmap.estimated_weeks_max) })}</p>
            </Section>
          ) : null}
          <Section icon={Puzzle} title={t("skillsNow")} description={levels("key")}>
            {covered.length + missing.length ? (
              <ul className="grid gap-3 text-sm">
                {[...missing, ...covered].map((skill) => (
                  <li key={skill.skill_id} className="flex items-center justify-between gap-3">
                    <span>{say.skill(skill)}</span>
                    <LevelMark level={skill.current_level} needed={skill.required_level} />
                  </li>
                ))}
              </ul>
            ) : null}
            <AppLink href={`/goals/${id}/gaps`} className="justify-self-start text-sm underline underline-offset-4">
              {t("allGaps")}
            </AppLink>
          </Section>
          <Section title={t("settings")}>
            <ActionForm action={updateGoal} success={common("saved")} className="grid gap-4">
              <input type="hidden" name="goal_id" value={id} />
              <GoalSchedule
                key={goal.updated_at}
                now={now}
                initialHours={goal.weekly_hours}
                readyBy={goal.ready_by ?? null}
                steps={(roadmap?.milestones ?? []).map(({ status, estimated_hours_min, estimated_hours_max, completion_percentage }) =>
                  ({ status, estimated_hours_min, estimated_hours_max, completion_percentage }))}
              />
              <SelectField
                key={goal.target_readiness}
                name="target"
                field="target_readiness"
                label={t("target")}
                defaultValue="current"
                options={[...new Set([0.5, 0.6, 0.7, 0.8, 0.9, goal.target_readiness])]
                  .sort((a, b) => a - b)
                  .map((value) => ({ value: value === goal.target_readiness ? "current" : String(value * 100), label: targetLabel(value) }))}
              />
              <GoalChoices key={`choices-${goal.updated_at}`} goal={goal} />
              <SubmitButton variant="outline" className="justify-self-start">
                <Save aria-hidden /> {common("save")}
              </SubmitButton>
            </ActionForm>
            <div className="flex flex-wrap gap-2 border-t border-line pt-4">
              {goal.status === "active" ? (
                <ActionButton action={setGoalStatus} fields={{ ...fields, status: "paused" }} variant="outline" size="sm" success={t("paused")}>
                  <Pause aria-hidden /> {t("pause")}
                </ActionButton>
              ) : (
                <ActionButton action={setGoalStatus} fields={{ ...fields, status: "active" }} variant="outline" size="sm" success={t("resumed")}>
                  <Play aria-hidden /> {t("resume")}
                </ActionButton>
              )}
              {goal.status === "active" || goal.status === "paused" ? (
                <ActionButton
                  action={setGoalStatus}
                  fields={{ ...fields, status: "achieved" }}
                  variant="outline"
                  size="sm"
                  confirm={{ title: t("achieve"), description: t("achieveBody"), label: t("achieve") }}
                >
                  <Trophy aria-hidden /> {t("achieve")}
                </ActionButton>
              ) : null}
              <ActionButton
                action={deleteGoal}
                fields={fields}
                variant="danger-ghost"
                size="sm"
                confirm={{ title: t("delete"), description: t("deleteBody"), label: t("delete"), tone: "danger" }}
              >
                <Trash2 aria-hidden /> {t("delete")}
              </ActionButton>
            </div>
          </Section>
        </div>
      </div>
    </>
  );
}
