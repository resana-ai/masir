import { Badge } from "@resana/ui/badge";
import { SectionTitle } from "@resana/ui/section-title";
import { Check, Code2, Plus, RotateCcw, Trash2 } from "lucide-react";
import { getTranslations } from "next-intl/server";
import type { ReactNode } from "react";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { formatter } from "@/lib/format";
import { addExercise, markExercise, removeExercise } from "@/lib/mutations";
import type { Exercise, Milestone } from "@/lib/types";
import { ActionButton } from "./action-form";
import { Section } from "./parts";
import { OpenResource } from "./resource-row";

const SUGGESTED = 4;

/** An exercise by its name and level; its text is only on its own site. */
export async function ExerciseRow({ exercise, locale, note, children }: { exercise: Exercise; locale: string; note?: ReactNode; children?: ReactNode }) {
  const t = await getTranslations("practice");
  const f = formatter(locale);
  return (
    <li className="flex flex-wrap items-center justify-between gap-x-5 gap-y-2 py-3 first:pt-0 last:pb-0">
      <div className="min-w-0 flex-1 basis-56">
        <p className="flex flex-wrap items-center gap-2 text-sm font-medium">
          <bdi>{exercise.title}</bdi>
          {exercise.level ? <Badge tone="outline">{t(`level.${exercise.level}`)}</Badge> : null}
        </p>
        <p className="mt-0.5 flex flex-wrap gap-x-3 text-sm text-muted">
          <span>{t(`source.${exercise.source}` as never)}</span>
          {exercise.solved != null ? <span>{t("solved", { n: f.number(exercise.solved) })}</span> : null}
          <span>{t("readOn", { date: f.date(exercise.read_at) })}</span>
          {note}
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        {children}
        <OpenResource url={exercise.url} label={t("open")} />
      </div>
    </li>
  );
}

/** The exercises a person chose for a step, and some more for the skills of that step. */
export async function PracticeOf({ roadmap, milestone, open, locale }: { roadmap: string; milestone: Milestone; open: boolean; locale: string }) {
  const t = await getTranslations("practice");
  const f = formatter(locale);
  const client = await api();
  const path = { milestone_id: milestone.id };
  const [chosen, found] = await Promise.all([
    client.GET("/api/v1/milestones/{milestone_id}/exercises", { params: { path } }).then(unwrap),
    open && milestone.skill_ids.length
      ? client.GET("/api/v1/exercises", { params: { query: { skill_id: milestone.skill_ids, page_size: 12 } } }).then(unwrap)
      : null,
  ]);
  const have = new Set(chosen.map((one) => one.exercise.id));
  const more = (found?.exercises ?? []).filter((one) => !have.has(one.id)).slice(0, SUGGESTED);
  if (!chosen.length && !more.length) return null;
  const fields = (exercise: Exercise) => ({ roadmap_id: roadmap, milestone_id: milestone.id, exercise_id: exercise.id });
  return (
    <Section icon={Code2} title={t("title")} description={t("body")}>
      {chosen.length ? (
        <ul className="divide-y divide-line">
          {chosen.map(({ exercise, done_at }) => (
            <ExerciseRow key={exercise.id} exercise={exercise} locale={locale} note={done_at ? <span>{t("doneOn", { date: f.date(done_at) })}</span> : null}>
              <ActionButton action={markExercise} fields={{ ...fields(exercise), done: String(!done_at) }} variant="outline" size="sm" success={done_at ? t("undone") : t("doneSaved")}>
                {done_at ? <RotateCcw aria-hidden /> : <Check aria-hidden />}
                {done_at ? t("undo") : t("done")}
              </ActionButton>
              <ActionButton action={removeExercise} fields={fields(exercise)} variant="ghost" size="icon" aria-label={t("remove", { title: exercise.title })} success={t("removed")}>
                <Trash2 aria-hidden />
              </ActionButton>
            </ExerciseRow>
          ))}
        </ul>
      ) : null}
      {more.length ? (
        <div>
          <SectionTitle as="h3" className="mb-3 text-sm font-medium">{t("suggested")}</SectionTitle>
          <ul className="divide-y divide-line">
            {more.map((exercise) => (
              <ExerciseRow key={exercise.id} exercise={exercise} locale={locale}>
                <ActionButton action={addExercise} fields={fields(exercise)} variant="outline" size="sm" aria-label={t("addThis", { title: exercise.title })} success={t("added")}>
                  <Plus aria-hidden /> {t("add")}
                </ActionButton>
              </ExerciseRow>
            ))}
          </ul>
        </div>
      ) : null}
    </Section>
  );
}
