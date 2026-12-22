import { Button } from "@resana/ui/button";
import { AppLink } from "@/components/app-link";
import { Card } from "@resana/ui/card";
import { EmptyState } from "@resana/ui/empty-state";
import { PageHeader } from "@resana/ui/page-header";
import { SectionTitle } from "@resana/ui/section-title";
import { FileInput, Plus, Save, Trash2 } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { ActionButton, ActionForm, SubmitButton } from "@/components/action-form";
import { FilterBar } from "@/components/filter-bar";
import { TextField } from "@/components/form-field";
import { LevelField, LevelMark } from "@/components/level-field";
import { param } from "@/components/pager";
import { Disclosure, Section } from "@/components/parts";
import { ProductFigure } from "@/components/product-figure";
import { ProfileImport } from "@/components/profile-import";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { formatter } from "@/lib/format";
import { rateSkill, removeSkill } from "@/lib/mutations";
import { inLocale } from "@/lib/names";
import { LEVELS } from "@/lib/options";
import { pageLocale, type PageProps, titled } from "@/lib/page";
import { statementsOf } from "@/lib/statements";

export const generateMetadata = titled("skills");

export default async function SkillsPage({ params, searchParams }: PageProps) {
  const locale = await pageLocale(params);
  const q = param(await searchParams, "q")?.trim().slice(0, 200);
  const evidence = await getTranslations("evidence");
  const t = await getTranslations("skills");
  const levelText = await getTranslations("levels");
  const common = await getTranslations("common");
  const f = formatter(locale);
  const say = inLocale(locale);
  const client = await api();
  const [mine, found] = await Promise.all([
    client.GET("/api/v1/me/skills").then(unwrap),
    q ? client.GET("/api/v1/skills", { params: { query: { q, limit: 8 } } }).then(unwrap) : null,
  ]);
  const skills = mine.user_skills.toSorted((a, b) => b.level - a.level || say.skill(a).localeCompare(say.skill(b), locale));
  const levels = new Map(skills.map((skill) => [skill.skill_id, skill.level]));
  const statements = await statementsOf([...skills.map((skill) => skill.skill_id), ...(found?.results ?? []).map((skill) => skill.id)], locale);
  const plain = LEVELS.map((level) => levelText(`s${level}`));
  const form = (skill_id: string, level?: number, url?: string | null) => (
    <ActionForm action={rateSkill} success={common("saved")} className="grid gap-3">
      <input type="hidden" name="skill_id" value={skill_id} />
      <LevelField name="level" label={t("level")} statements={statements.get(skill_id) ?? plain} defaultValue={level} required />
      <TextField name="evidence_url" type="url" dir="ltr" label={t("evidence")} hint={t("evidenceHint")} placeholder="https://" defaultValue={url ?? undefined} />
      <SubmitButton variant="outline" className="justify-self-start">
        <Save aria-hidden /> {common("save")}
      </SubmitButton>
    </ActionForm>
  );
  return (
    <>
      <div className="workspace-intro section-intro">
        <PageHeader title={t("title")} description={t("description")}
          actions={<Button variant="outline" asChild><AppLink href="/evidence">{evidence("open")}</AppLink></Button>} />
        <ProductFigure panel scene="skills" />
      </div>
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
        <section className="grid gap-3">
          <SectionTitle className="font-semibold">{t("mine", { n: f.number(mine.total_skills) })}</SectionTitle>
          {skills.length ? (
            skills.map((skill) => (
              <Disclosure
                key={skill.id}
                title={
                  <span className="flex min-w-0 flex-1 flex-wrap items-center gap-x-4 gap-y-1">
                    <span className="min-w-36 flex-1">{say.skill(skill)}</span>
                    <LevelMark level={skill.level} />
                  </span>
                }
              >
                {form(skill.skill_id, skill.level, skill.evidence_url)}
                <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-3">
                  <span className="text-xs text-muted">{t("rated", { date: f.date(skill.assessed_at) })}</span>
                  <ActionButton
                    action={removeSkill}
                    fields={{ skill_id: skill.skill_id }}
                    variant="danger-ghost"
                    size="sm"
                    success={t("removed")}
                    confirm={{ title: t("remove"), description: t("removeBody", { skill: say.skill(skill) }), label: t("remove"), tone: "danger" }}
                  >
                    <Trash2 aria-hidden /> {t("remove")}
                  </ActionButton>
                </div>
              </Disclosure>
            ))
          ) : (
            <Card>
              <EmptyState art="spark" product={BRAND_ID} locale={f.locale} title={t("empty")} description={t("emptyBody")} />
            </Card>
          )}
        </section>
        <div className="grid gap-5">
          <Section icon={Plus} title={t("add")} description={t("addBody")}>
            <FilterBar search={t("search")} />
            {found ? (
              found.results.length ? (
                <div className="grid gap-3">
                  {found.results.map((skill) => (
                    <Disclosure
                      key={skill.id}
                      title={
                        <span className="flex flex-1 items-center justify-between gap-3">
                          {say.name(skill)}
                          {levels.has(skill.id) ? <LevelMark level={levels.get(skill.id) ?? 0} /> : null}
                        </span>
                      }
                    >
                      {form(skill.id, levels.get(skill.id), skills.find((row) => row.skill_id === skill.id)?.evidence_url)}
                    </Disclosure>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-muted">{t("notFound", { q: q ?? "" })}</p>
              )
            ) : null}
          </Section>
          <Section icon={FileInput} title={t("import")} description={t("importBody")}>
            <ProfileImport statements={plain} />
          </Section>
        </div>
      </div>
    </>
  );
}
