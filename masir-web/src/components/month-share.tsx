"use client";

import { CheckboxField } from "@resana/ui/checkbox";
import { EyeOff, Share2 } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";
import { getPathname } from "@/i18n/navigation";
import { shareMonth, stopSharingMonth } from "@/lib/mutations";
import { ActionButton, ActionForm, SubmitButton } from "./action-form";
import { AreaField, TextField } from "./form-field";

const PARTS = ["milestones", "finished", "readiness", "tasks"] as const;

/** The person chooses what the page shows. Its link is shown once; a new link ends the old one. */
export function MonthShare({ year, month, shared, name }: { year: number; month: number; shared: string | null; name: string }) {
  const t = useTranslations("month");
  const locale = useLocale();
  const [link, setLink] = useState<string>();
  const fields = { year: String(year), month: String(month) };
  return (
    <div className="grid gap-5">
      {link ? (
        <div className="grid gap-2">
          <p className="text-sm">{t("linkOnce")}</p>
          <code dir="ltr" className="break-all rounded-field border border-line p-3 text-xs">
            {link}
          </code>
        </div>
      ) : null}
      {shared ? (
        <div className="grid justify-items-start gap-2">
          <p className="text-sm text-muted">{shared}</p>
          <ActionButton action={stopSharingMonth} fields={fields} variant="outline" size="sm" success={t("stopped")} confirm={{ title: t("stop"), description: t("stopBody"), label: t("stop") }}>
            <EyeOff aria-hidden /> {t("stop")}
          </ActionButton>
        </div>
      ) : null}
      <ActionForm
        action={shareMonth}
        success={t("shared")}
        onSuccess={({ data }) => setLink(data ? `${window.location.origin}${getPathname({ href: `/shared/${data.token}` as "/", locale })}` : undefined)}
        className="grid gap-4"
      >
        <input type="hidden" name="year" value={year} />
        <input type="hidden" name="month" value={month} />
        <fieldset className="grid gap-3">
          <legend className="mb-3 text-sm font-medium">{t("parts")}</legend>
          {PARTS.map((part) => (
            <CheckboxField key={part} name="parts" value={part} defaultChecked={part !== "tasks"} label={t(part)} />
          ))}
        </fieldset>
        <TextField name="name" label={t("name")} hint={t("nameHint")} maxLength={80} defaultValue={name} />
        <AreaField name="note" label={t("note")} rows={3} maxLength={1000} dir="auto" />
        <SubmitButton variant="outline" className="justify-self-start">
          <Share2 aria-hidden /> {shared ? t("shareAgain") : t("share")}
        </SubmitButton>
      </ActionForm>
    </div>
  );
}
