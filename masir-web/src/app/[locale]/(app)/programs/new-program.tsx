"use client";

import { Alert } from "@resana/ui/alert";
import { CopyButton } from "@resana/ui/copy-button";
import { Plus } from "lucide-react";
import { useTranslations } from "next-intl";
import { useState } from "react";
import { ActionForm, SubmitButton } from "@/components/action-form";
import { SelectField, TextField } from "@/components/form-field";
import { createCohort } from "@/lib/mutations";

/** Makes a cohort. Its join code comes back once and cannot be read again, so it stays here until the page is left. */
export function NewProgram({ roles, capacity, days, origin }: { roles: { value: string; label: string }[]; capacity: string; days: string; origin: string }) {
  const t = useTranslations("programs");
  const [made, setMade] = useState<{ name: string; join_code: string }>();
  return (
    <div className="grid gap-5">
      {made ? (
        <Alert tone="success" title={t("made", { name: made.name })}>
          <p>{t("madeBody")}</p>
          <p className="mt-3 flex flex-wrap items-center gap-3">
            <code dir="ltr" className="rounded-md bg-surface-2 px-3 py-2 text-base font-semibold tracking-wider">
              {made.join_code}
            </code>
            <CopyButton text={made.join_code} label={t("copyCode")} />
            <CopyButton text={`${origin}/join/${made.join_code}`} label={t("copyLink")} />
          </p>
        </Alert>
      ) : null}
      <ActionForm action={createCohort} onSuccess={({ data }) => setMade(data)} reset className="grid gap-4">
        <TextField name="name" label={t("name")} required minLength={2} maxLength={200} placeholder={t("namePlaceholder")} />
        <SelectField name="role_id" label={t("role")} hint={t("roleHint")} options={roles} />
        <div className="grid grid-cols-2 gap-3">
          <TextField name="capacity" label={t("capacity")} inputMode="numeric" required defaultValue={capacity} />
          <TextField name="valid_days" label={t("days")} inputMode="numeric" required defaultValue={days} />
        </div>
        <SubmitButton className="justify-self-start"><Plus aria-hidden /> {t("create")}</SubmitButton>
      </ActionForm>
    </div>
  );
}
