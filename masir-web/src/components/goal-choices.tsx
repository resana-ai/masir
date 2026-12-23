import { CheckboxField } from "@resana/ui/checkbox";
import { getLocale, getTranslations } from "next-intl/server";
import { formatter } from "@/lib/format";
import { FORMATS } from "@/lib/options";
import type { Goal } from "@/lib/types";
import { AreaField, DateField, SelectField, TextField } from "./form-field";

/** Why a goal matters, by when, and which courses are offered for its steps. */
export async function GoalChoices({ goal }: { goal?: Pick<Goal, "reason" | "ready_by" | "learning"> }) {
  const t = await getTranslations("choices");
  const resources = await getTranslations("resources");
  const f = formatter(await getLocale());
  const likes = goal?.learning;
  return (
    <>
      <AreaField name="reason" label={t("reason")} hint={t("reasonHint")} rows={2} maxLength={300} dir="auto" defaultValue={goal?.reason ?? ""} />
      {!goal ? <DateField name="ready_by" label={t("readyBy")} hint={t("readyByHint")} /> : null}
      <div className="grid gap-4 sm:grid-cols-2">
        <SelectField
          name="language"
          label={t("language")}
          defaultValue={likes?.language ?? ""}
          options={[{ value: "", label: resources("anyLanguage") }, ...(["fa", "en"] as const).map((value) => ({ value, label: resources(`language.${value}`) }))]}
        />
        <TextField name="max_price" label={t("price")} hint={t("priceHint")} inputMode="numeric" defaultValue={likes?.max_price == null ? "" : f.number(likes.max_price)} />
      </div>
      <fieldset className="grid gap-3">
        <legend className="mb-1 text-sm font-medium">{t("formats")}</legend>
        <p className="text-sm text-muted">{t("formatsHint")}</p>
        <div className="grid grid-cols-2 gap-3">
          {FORMATS.map((value) => (
            <CheckboxField key={value} name="formats" value={value} defaultChecked={likes?.formats?.includes(value) ?? false} label={resources(`format.${value}`)} />
          ))}
        </div>
      </fieldset>
    </>
  );
}
