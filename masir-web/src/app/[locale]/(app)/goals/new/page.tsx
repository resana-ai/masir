import { Alert } from "@resana/ui/alert";
import { Button } from "@resana/ui/button";
import { PageHeader } from "@resana/ui/page-header";
import { Plus, Puzzle, Target } from "lucide-react";
import { redirect } from "next/navigation";
import { getTranslations } from "next-intl/server";
import { ActionForm, SubmitButton } from "@/components/action-form";
import { AppLink } from "@/components/app-link";
import { SelectField, TextField } from "@/components/form-field";
import { GoalChoices } from "@/components/goal-choices";
import { LevelField } from "@/components/level-field";
import { param } from "@/components/pager";
import { Disclosure, Section } from "@/components/parts";
import { getPathname } from "@/i18n/navigation";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { formatter } from "@/lib/format";
import { createGoal } from "@/lib/mutations";
import { inLocale } from "@/lib/names";
import { pageLocale, type PageProps, titled } from "@/lib/page";
import { statementsOf } from "@/lib/statements";

export const generateMetadata = titled("newGoal");

export default async function NewGoalPage({ params, searchParams }: PageProps) {
  const locale = await pageLocale(params);
  const slug = param(await searchParams, "role") ?? "";
  if (!/^[a-z0-9-]{1,100}$/.test(slug)) redirect(getPathname({ href: "/roles", locale }));
  const t = await getTranslations("newGoal");
  const choices = await getTranslations("choices");
  const roleText = await getTranslations("role");
  const f = formatter(locale);
  const say = inLocale(locale);
  const client = await api();
  const [role, known, goals] = await Promise.all([
    client.GET("/api/v1/roles/{slug}", { params: { path: { slug } } }).then(unwrap),
    client.GET("/api/v1/me/skills").then(unwrap),
    client.GET("/api/v1/goals").then(unwrap),
  ]);
  const needs = role.skill_requirements ?? [];
  const statements = await statementsOf(needs.map((need) => need.skill_id), locale);
  const levels = new Map(known.user_skills.map((skill) => [skill.skill_id, skill.level]));
  return (
    <div className="mx-auto max-w-4xl">
      <PageHeader
        title={t("title")}
        description={t("description", { role: say.title(role) })}
        breadcrumbs={[{ label: say.title(role), href: `/roles/${role.slug}` }, { label: t("title") }]}
        renderLink={(crumb, children) => <AppLink href={crumb.href}>{children}</AppLink>}
      />
      {goals.can_create_more ? (
        <ActionForm action={createGoal} className="grid gap-5">
          <input type="hidden" name="role_id" value={role.id} />
          <Section title={t("plan")}>
            <div className="grid gap-4 sm:grid-cols-2">
              <TextField name="weekly_hours" label={t("hours")} hint={t("hoursHint")} inputMode="numeric" required defaultValue={f.digits(10)} />
              <SelectField
                name="target"
                field="target_readiness"
                label={t("target")}
                hint={t("targetHint")}
                defaultValue="70"
                options={[50, 60, 70, 80, 90].map((value) => ({ value: String(value), label: f.percent(value / 100) }))}
              />
            </div>
          </Section>
          <Disclosure title={choices("title")} description={choices("body")}>
            <GoalChoices />
          </Disclosure>
          <Section icon={Puzzle} title={t("skills")} description={t("skillsBody")}>
            <div className="grid gap-6">
              {needs.map((need) => (
                <LevelField
                  key={need.skill_id}
                  name={`level_${need.skill_id}`}
                  label={say.skill(need)}
                  note={t("needed", { importance: roleText(need.importance), level: f.number(need.min_level ?? 1) })}
                  statements={statements.get(need.skill_id) ?? []}
                  defaultValue={levels.get(need.skill_id)}
                />
              ))}
            </div>
          </Section>
          <div className="flex flex-wrap items-center gap-4">
            <SubmitButton size="lg"><Plus aria-hidden /> {t("create")}</SubmitButton>
            <p className="text-sm text-muted">{t("later")}</p>
          </div>
        </ActionForm>
      ) : (
        <Alert
          tone="warning"
          title={t("full")}
          action={
            <Button asChild size="sm" variant="outline">
              <AppLink href="/goals"><Target aria-hidden /> {t("goals")}</AppLink>
            </Button>
          }
        >
          {t("fullBody")}
        </Alert>
      )}
    </div>
  );
}
