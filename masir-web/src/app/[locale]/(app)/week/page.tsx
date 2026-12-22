import { Alert } from "@resana/ui/alert";
import { Badge } from "@resana/ui/badge";
import { Button } from "@resana/ui/button";
import { Card } from "@resana/ui/card";
import { CheckboxField } from "@resana/ui/checkbox";
import { EmptyState } from "@resana/ui/empty-state";
import { PageHeader } from "@resana/ui/page-header";
import { Progress } from "@resana/ui/progress";
import { CalendarArrowDown, CalendarCheck2, CalendarCog, CalendarDays, CalendarX2, Check, ChevronLeft, ChevronRight, Clock, ExternalLink, ListChecks, NotebookPen, Plus, Route, Save, Signpost, SkipForward, Star, Trash2 } from "lucide-react";
import { getTranslations } from "next-intl/server";
import type { ReactNode } from "react";
import { ActionButton, ActionForm, SubmitButton } from "@/components/action-form";
import { AppLink } from "@/components/app-link";
import { AreaField, DateField, SelectField, TextField } from "@/components/form-field";
import { param } from "@/components/pager";
import { Disclosure, Section } from "@/components/parts";
import { ProductFigure } from "@/components/product-figure";
import { Status } from "@/components/status";
import { ViewTabs } from "@/components/view-tabs";
import { WorkspaceRefineFor } from "@/components/workspace-refine-for";
import { api } from "@/lib/api/client";
import { optional, unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { formatter } from "@/lib/format";
import { addTask, arrangeTask, finishTask, moveTask, reflect, removeTask, setBusy, updateGoal } from "@/lib/mutations";
import { inLocale } from "@/lib/names";
import { BUSY_REASONS, CAPACITIES, DIFFICULTIES, WEEKDAYS, WEEKS_AHEAD } from "@/lib/options";
import { pageLocale, type PageProps, rightNow, titled } from "@/lib/page";
import type { Resource, Task } from "@/lib/types";
import { readWeek, shift, thisWeek, type Week, weeksBetween, weekStart } from "@/lib/week";

export const generateMetadata = titled("week");

export default async function WeekPage({ params, searchParams }: PageProps) {
  const locale = await pageLocale(params);
  const sp = await searchParams;
  const t = await getTranslations("week");
  const common = await getTranslations("common");
  const days = await getTranslations("reminders");
  const f = formatter(locale);
  const say = inLocale(locale);
  const client = await api();
  const { goals } = unwrap(await client.GET("/api/v1/goals"));
  const open = goals.filter((one) => one.status === "active" || one.status === "paused");
  const goal = open.find((one) => one.id === param(sp, "goal")) ?? open[0];

  const head = (
    <div className="workspace-intro section-intro">
      <PageHeader title={t("title")} description={goal ? t("description", { role: say.role(goal) }) : t("intro")} />
      <ProductFigure panel scene="week" />
    </div>
  );
  if (!goal) {
    return (
      <>
        {head}
        <Card>
          <EmptyState
            art="calendar"
            product={BRAND_ID}
            locale={f.locale}
            title={t("noGoal")}
            description={t("noGoalBody")}
            actions={
              <Button asChild>
                <AppLink href="/roles"><Signpost aria-hidden /> {t("chooseRole")}</AppLink>
              </Button>
            }
          />
        </Card>
      </>
    );
  }

  const current = thisWeek(new Date(rightNow()));
  const asked = readWeek(param(sp, "year"), param(sp, "week")) ?? current;
  const week = weeksBetween(current, asked) > WEEKS_AHEAD ? current : asked;
  const offset = weeksBetween(current, week);
  const link = (to: Week) => `/week?goal=${goal.id}&year=${to.year}&week=${to.week}`;
  const query = { goal_id: goal.id };
  const [plan, busy, review, roadmaps, library] = await Promise.all([
    client.GET("/api/v1/weekly-plans/{year}/{week}", { params: { path: week, query } }).then(optional),
    client.GET("/api/v1/goals/{goal_id}/busy-periods", { params: { path: { goal_id: goal.id } } }).then(unwrap),
    offset === 0 ? client.GET("/api/v1/weekly-plans/adaptive-review", { params: { query } }).then(unwrap) : null,
    client.GET("/api/v1/roadmaps", { params: { query } }).then(unwrap),
    offset >= 0 ? client.GET("/api/v1/me/library").then(unwrap) : [],
  ]);
  const roadmap = roadmaps.find((one) => one.status === "active");
  // what is open first, by day, and within a day what matters most
  const tasks = [...(plan?.tasks ?? [])].sort(
    (a, b) => Number(a.status !== "pending") - Number(b.status !== "pending") || (a.day ?? 7) - (b.day ?? 7) || Number(b.important) - Number(a.important),
  );
  const others = new Map<string, Resource[]>(
    await Promise.all(
      tasks.flatMap(({ id, status, resource_id }) =>
        status === "pending" && resource_id
          ? [
              client
                .GET("/api/v1/resources/{resource_id}/alternatives", { params: { path: { resource_id } } })
                .then((found) => [id, optional(found) ?? []] as const),
            ]
          : [],
      ),
    ),
  );
  const hidden = (
    <>
      <input type="hidden" name="year" value={week.year} />
      <input type="hidden" name="week" value={week.week} />
      <input type="hidden" name="goal_id" value={goal.id} />
    </>
  );
  const share = plan && plan.target_hours > 0 ? Math.min(1, plan.completed_hours / plan.target_hours) : 0;
  return (
    <>
      {head}
      {open.length > 1 ? (
        <ViewTabs label={t("goals")} current={goal.id} items={open.map((one) => ({ value: one.id, label: say.role(one), href: `/week?goal=${one.id}` }))} />
      ) : null}
      <nav aria-label={t("weeks")} className="mb-5 flex flex-wrap items-center gap-2">
        <Button asChild variant="outline" size="icon">
          <AppLink href={link(shift(week, -1))} aria-label={t("previous")}>
            <ChevronRight aria-hidden className="ltr:rotate-180" />
          </AppLink>
        </Button>
        <p className="min-w-44 px-2 text-center text-sm">
          <b className="block">{t("number", { week: f.number(week.week), year: f.digits(week.year) })}</b>
          <span className="text-muted">{t("from", { date: f.day(`${weekStart(week)}T12:00:00Z`) })}</span>
        </p>
        {offset < WEEKS_AHEAD ? (
          <Button asChild variant="outline" size="icon">
            <AppLink href={link(shift(week, 1))} aria-label={t("following")}>
              <ChevronLeft aria-hidden className="ltr:rotate-180" />
            </AppLink>
          </Button>
        ) : null}
        {offset !== 0 ? (
          <Button asChild variant="ghost" size="sm">
            <AppLink href={`/week?goal=${goal.id}`}><CalendarCheck2 aria-hidden /> {t("today")}</AppLink>
          </Button>
        ) : null}
        <Button asChild variant="outline" size="sm" className="ms-auto">
          <AppLink href={`/week/changes?goal=${goal.id}`}>
            <CalendarCog aria-hidden /> {t("adapt")}
          </AppLink>
        </Button>
      </nav>
      {plan === null ? (
        <Card>
          <EmptyState art="calendar" product={BRAND_ID} locale={f.locale} title={t("never")} description={t("neverBody")} />
        </Card>
      ) : (
        <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
          <div className="grid gap-5">
            {review?.should_replan ? (
              <Alert tone="warning" title={t("lighten")}>
                <p>
                  {(review.consecutive_low_weeks ?? 0) > 0
                    ? t("lowWeeks", { n: f.number(review.consecutive_low_weeks ?? 0) })
                    : t("hardWeeks", { n: f.number(review.hard_reflection_count ?? 0) })}
                </p>
                {review.suggested_capacity_hours && review.suggested_capacity_hours < goal.weekly_hours ? (
                  <ActionForm action={updateGoal} success={common("saved")} className="mt-3">
                    <input type="hidden" name="goal_id" value={goal.id} />
                    <input type="hidden" name="weekly_hours" value={review.suggested_capacity_hours} />
                    <input type="hidden" name="target" value={Math.round(goal.target_readiness * 100)} />
                    <SubmitButton variant="outline" size="sm">
                      <Clock aria-hidden /> {t("useHours", { n: f.number(review.suggested_capacity_hours) })}
                    </SubmitButton>
                  </ActionForm>
                ) : null}
              </Alert>
            ) : null}
            {plan.suggested_busy ? (
              <Alert tone="info" title={say.name(plan.suggested_busy)}>
                <p>{t("suggested", { share: f.percent(plan.suggested_busy.suggested_capacity / 100) })}</p>
                <ActionForm action={setBusy} success={t("busyDone")} className="mt-3">
                  {hidden}
                  <input type="hidden" name="capacity_percentage" value={plan.suggested_busy.suggested_capacity} />
                  <input type="hidden" name="reason" value={plan.suggested_busy.reason} />
                  <SubmitButton variant="outline" size="sm">
                    <Check aria-hidden /> {t("acceptBusy")}
                  </SubmitButton>
                </ActionForm>
              </Alert>
            ) : null}
            <Section icon={ListChecks} title={t("tasks")} actions={<Status value={plan.status} />}>
              <Progress
                value={share * 100}
                label={t("hours")}
                valueText={t("hoursOf", { done: f.number(plan.completed_hours), all: f.number(plan.target_hours) })}
              />
              {tasks.length ? (
                <ul className="-mx-5 -mb-5 divide-y divide-line border-t border-line sm:-mx-6 sm:-mb-6">
                  {tasks.map((task) => (
                    <TaskItem key={task.id} task={task} week={{ year: String(week.year), week: String(week.week) }} hidden={hidden} alternatives={others.get(task.id) ?? []} locale={locale} />
                  ))}
                </ul>
              ) : (
                <div className="grid gap-3 text-sm leading-6 text-muted">
                  <p>
                    {plan.capacity_percentage === 0 ? t("dayOff") : goal.status === "paused" ? t("pausedGoal") : roadmap ? t("noTasks") : t("noRoadmap")}
                  </p>
                  {roadmap || goal.status === "paused" ? null : (
                    <Button asChild variant="outline" className="justify-self-start">
                      <AppLink href={`/goals/${goal.id}/roadmaps`}><Route aria-hidden /> {t("toRoadmaps")}</AppLink>
                    </Button>
                  )}
                </div>
              )}
            </Section>
          </div>
          <div className="grid gap-4">
            {offset <= 0 ? (
              <Section icon={NotebookPen} title={t("reflection")} description={t("reflectionBody")}>
                <ActionForm action={reflect} success={common("saved")} className="grid gap-4">
                  {hidden}
                  <SelectField
                    name="reflection_difficulty"
                    label={t("difficulty")}
                    defaultValue={plan.reflection_difficulty ?? "normal"}
                    options={DIFFICULTIES.map((value) => ({ value, label: t(`difficulties.${value}`) }))}
                  />
                  <AreaField name="reflection_note" label={t("note")} rows={3} maxLength={2000} defaultValue={plan.reflection_note ?? ""} />
                  <WorkspaceRefineFor
                    target="reflection_note"
                    product={BRAND_ID}
                    surface="week.reflection"
                    locale={f.locale}
                    field={t("note")}
                    facts={{ done: (plan.tasks ?? []).filter((task) => task.status === "completed").map((task) => task.title) }}
                    actions={["clearer", "shorten", "fix"]}
                  />
                  <SubmitButton variant="outline" className="justify-self-start">
                    <Save aria-hidden /> {common("save")}
                  </SubmitButton>
                </ActionForm>
              </Section>
            ) : null}
            {offset >= 0 ? (
              <Disclosure title={t("addTask")} description={t("addTaskBody")}>
                <ActionForm action={addTask} success={t("taskAdded")} reset className="grid gap-4">
                  {hidden}
                  {library.length ? (
                    <SelectField
                      name="library_item_id"
                      label={t("fromLibrary")}
                      options={[{ value: "", label: t("notFromLibrary") }, ...library.filter((item) => item.progress < 100).map((item) => ({ value: item.id, label: item.title }))]}
                    />
                  ) : null}
                  <TextField name="title" label={t("taskTitle")} hint={library.length ? t("taskTitleHint") : undefined} required={!library.length} maxLength={255} />
                  <SelectField
                    name="estimated_hours"
                    label={t("taskHours")}
                    defaultValue="1"
                    options={[0.5, 1, 1.5, 2, 3, 4, 6, 8].map((n) => ({ value: String(n), label: t("estimate", { n: f.number(n) }) }))}
                  />
                  <SelectField name="day" label={t("day")} options={dayOptions(t, days)} />
                  <TextField name="url" type="url" dir="ltr" label={t("taskUrl")} hint={t("taskUrlHint")} placeholder="https://" maxLength={1000} />
                  <CheckboxField name="important" label={t("important")} />
                  <SubmitButton variant="outline" className="justify-self-start">
                    <Plus aria-hidden /> {t("addTaskButton")}
                  </SubmitButton>
                </ActionForm>
              </Disclosure>
            ) : null}
            {offset >= 0 ? (
              <Disclosure title={t("busy")} description={t("busyBody")}>
                <ActionForm action={setBusy} success={t("busyDone")} className="grid gap-4">
                  {hidden}
                  <SelectField name="reason" label={t("reason")} options={BUSY_REASONS.map((value) => ({ value, label: t(`reasons.${value}`) }))} />
                  <SelectField
                    name="capacity_percentage"
                    label={t("capacity")}
                    defaultValue="50"
                    options={CAPACITIES.map((value) => ({ value: String(value), label: value ? f.percent(value / 100) : t("none") }))}
                  />
                  <DateField name="start_date" label={t("start")} hint={t("datesHint")} />
                  <DateField name="end_date" label={t("end")} />
                  <SubmitButton variant="outline" className="justify-self-start">
                    <CalendarX2 aria-hidden /> {t("setBusy")}
                  </SubmitButton>
                </ActionForm>
              </Disclosure>
            ) : null}
            {busy.length ? (
              <Section title={t("busyPeriods")}>
                <ul className="grid gap-3 text-sm">
                  {busy.map((period) => {
                    const reason = `reasons.${period.reason}` as never;
                    return (
                      <li key={period.id} className="flex flex-wrap items-center justify-between gap-2">
                        <span>{t("fromTo", { from: f.date(period.start_date), to: f.date(period.end_date) })}</span>
                        <span className="text-muted">
                          {t.has(reason) ? t(reason) : period.reason} · {period.capacity_percentage ? f.percent(period.capacity_percentage / 100) : t("none")}
                        </span>
                      </li>
                    );
                  })}
                </ul>
              </Section>
            ) : null}
          </div>
        </div>
      )}
    </>
  );
}

type Say<T extends "week" | "reminders"> = Awaited<ReturnType<typeof getTranslations<T>>>;

const dayOptions = (t: Say<"week">, days: Say<"reminders">) => [{ value: "", label: t("anyDay") }, ...WEEKDAYS.map((day) => ({ value: String(day), label: days(`days.${day}`) }))];

async function TaskItem({ task, week, hidden, alternatives, locale }: { task: Task; week: Record<"year" | "week", string>; hidden: ReactNode; alternatives: Resource[]; locale: string }) {
  const t = await getTranslations("week");
  const f = formatter(locale);
  const days = await getTranslations("reminders");
  const done = task.status === "completed" || task.status === "alternative";
  const title = <bdi className={done ? "text-muted line-through" : "font-medium"}>{task.title}</bdi>;
  const which = (
    <>
      {hidden}
      <input type="hidden" name="task_id" value={task.id} />
    </>
  );
  return (
    <li className="grid gap-3 p-5 sm:px-6">
      <div className="flex flex-wrap items-start gap-3">
        <div className="min-w-0 flex-1 basis-56">
          {task.resource_id || task.library_item_id ? (
            <AppLink href={task.resource_id ? `/resources/${task.resource_id}` : `/saved/${task.library_item_id}`} className="hover:underline hover:underline-offset-4">
              {title}
            </AppLink>
          ) : (
            title
          )}
          {task.description ? (
            <p className="mt-1 text-sm leading-6 text-muted" dir="auto">
              {f.digits(task.description)}
            </p>
          ) : null}
          <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-muted">
            <span>{task.actual_minutes ? t("minutes", { n: f.number(task.actual_minutes) }) : t("estimate", { n: f.number(task.estimated_hours) })}</span>
            {task.day != null ? <Badge tone="outline">{days(`days.${task.day as 0}`)}</Badge> : null}
            {task.important ? (
              <span className="inline-flex items-center gap-1 text-text">
                <Star aria-hidden className="size-3.5 fill-current" /> {t("important")}
              </span>
            ) : null}
            {task.url && /^https?:\/\//.test(task.url) ? (
              <a href={task.url} target="_blank" rel="noopener noreferrer nofollow" className="inline-flex items-center gap-1 underline underline-offset-4">
                <ExternalLink aria-hidden className="size-3.5" /> {t("openTask")}
              </a>
            ) : null}
            {task.is_own ? <Badge tone="outline">{t("ownTask")}</Badge> : null}
            {task.is_carried_over ? <Badge tone="outline">{t("carried")}</Badge> : null}
          </p>
          {task.note ? (
            <p className="mt-1 text-sm" dir="auto">
              {task.note}
            </p>
          ) : null}
        </div>
        {task.status === "pending" ? (
          <ActionForm action={finishTask} success={t("done")}>
            {which}
            <SubmitButton size="sm" aria-label={t("finishTask", { title: task.title })}>
              <Check aria-hidden /> {t("finish")}
            </SubmitButton>
          </ActionForm>
        ) : (
          <span className="inline-flex items-center gap-2 text-sm text-muted">
            {done ? <Check aria-hidden className="size-4" /> : <SkipForward aria-hidden className="size-4 rtl:rotate-180" />}
            {t(`task.${task.status}`)}
          </span>
        )}
      </div>
      {task.status === "pending" ? (
        <details className="text-sm">
          <summary className="w-fit cursor-pointer text-muted underline-offset-4 hover:underline">{t("more")}</summary>
          <div className="mt-3 grid gap-5 rounded-card border border-line p-4">
            <ActionForm action={arrangeTask} success={t("arranged")} className="flex flex-wrap items-end gap-4">
              {which}
              <SelectField name="day" label={t("day")} defaultValue={task.day == null ? "" : String(task.day)} options={dayOptions(t, days)} className="min-w-40" />
              <CheckboxField name="important" defaultChecked={task.important} label={t("important")} />
              <SubmitButton variant="outline"><CalendarDays aria-hidden /> {t("arrange")}</SubmitButton>
            </ActionForm>
            <ActionForm action={finishTask} success={t("done")} className="grid gap-3 sm:grid-cols-[8rem_1fr_auto] sm:items-end">
              {which}
              <TextField name="actual_minutes" label={t("spent")} inputMode="numeric" />
              <TextField name="note" label={t("taskNote")} maxLength={500} />
              <SubmitButton variant="outline"><Check aria-hidden /> {t("finishWith")}</SubmitButton>
            </ActionForm>
            {alternatives.length ? (
              <ActionForm action={finishTask} success={t("done")} className="grid gap-3 sm:grid-cols-[1fr_auto] sm:items-end">
                {which}
                <input type="hidden" name="status" value="alternative" />
                <SelectField name="alternative_resource_id" label={t("instead")} options={alternatives.map((one) => ({ value: one.id, label: one.title }))} />
                <SubmitButton variant="outline"><Check aria-hidden /> {t("finishOther")}</SubmitButton>
              </ActionForm>
            ) : null}
            {task.is_own ? (
              <ActionButton action={removeTask} fields={{ ...week, task_id: task.id }} success={t("taskRemoved")} variant="ghost" size="sm" className="justify-self-start">
                <Trash2 aria-hidden /> {t("removeTask")}
              </ActionButton>
            ) : null}
            <ActionButton action={moveTask} fields={{ ...week, task_id: task.id }} success={t("moved")} variant="ghost" size="sm" className="justify-self-start">
              <CalendarArrowDown aria-hidden /> {t("move")}
            </ActionButton>
            <ActionForm action={finishTask} success={t("skipped")}>
              {which}
              <input type="hidden" name="status" value="skipped" />
              <SubmitButton variant="ghost" size="sm">
                <SkipForward aria-hidden className="rtl:rotate-180" /> {t("skip")}
              </SubmitButton>
            </ActionForm>
          </div>
        </details>
      ) : null}
    </li>
  );
}
