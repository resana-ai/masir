"use client";

import { Alert } from "@resana/ui/alert";
import { FileInput, Save } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";
import { formatter } from "@/lib/format";
import { importSkills, rateSkill } from "@/lib/mutations";
import { inLocale } from "@/lib/names";
import type { SkillSuggestion } from "@/lib/types";
import { ActionForm, SubmitButton } from "./action-form";
import { LevelField } from "./level-field";
import { Disclosure } from "./parts";

/** Skill names from the person's Resana profile. They are only suggestions until the person rates them. */
export function ProfileImport({ statements }: { statements: readonly string[] }) {
  const t = useTranslations("skills");
  const common = useTranslations("common");
  const locale = useLocale();
  const f = formatter(locale);
  const say = inLocale(locale);
  const [found, setFound] = useState<{ suggestions: SkillSuggestion[]; unmatched: string[] }>();
  return (
    <div className="grid gap-4">
      <ActionForm action={importSkills} onSuccess={({ data }) => data && setFound(data)}>
        <SubmitButton variant="outline"><FileInput aria-hidden /> {t("importNow")}</SubmitButton>
      </ActionForm>
      {found ? (
        <div className="grid gap-3" aria-live="polite">
          {found.suggestions.map((skill) => (
            <Disclosure key={skill.skill_id} title={say.skill(skill)}>
              <ActionForm action={rateSkill} success={common("saved")} className="grid gap-3">
                <input type="hidden" name="skill_id" value={skill.skill_id} />
                <LevelField name="level" label={t("level")} statements={statements} required />
                <SubmitButton variant="outline" className="justify-self-start">
                  <Save aria-hidden /> {common("save")}
                </SubmitButton>
              </ActionForm>
            </Disclosure>
          ))}
          {found.suggestions.length ? null : <Alert tone="info">{t("importNone")}</Alert>}
          {found.unmatched.length ? <p className="text-sm text-muted">{t("unmatched", { list: f.list(found.unmatched) })}</p> : null}
        </div>
      ) : null}
    </div>
  );
}
