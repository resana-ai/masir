import { Badge } from "@resana/ui/badge";
import { CheckboxField } from "@resana/ui/checkbox";
import { Hammer, Save } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { formatter } from "@/lib/format";
import { saveProject } from "@/lib/mutations";
import type { Project } from "@/lib/types";
import { ActionForm, SubmitButton } from "./action-form";
import { SelectField, TextField } from "./form-field";
import { Section } from "./parts";
import { OpenResource } from "./resource-row";
import { Status } from "./status";

export const CRITERIA = ["works", "explained", "checked", "shown"] as const;
const ANSWERS = ["0", "1", "2"] as const;

/** The brief of a project, its steps, and the person's own check of the result. It is a view of their own, not a mark. */
export async function ProjectWork({ project, open, locale }: { project: Project; open: boolean; locale: string }) {
  const t = await getTranslations("project");
  const common = await getTranslations("common");
  const f = formatter(locale);
  const steps = project.deliverables ?? [];
  const done = steps.filter((step) => step.completed).length;
  return (
    <Section icon={Hammer}
      title={<bdi>{project.title}</bdi>}
      description={t("hours", { n: f.number(project.estimated_hours) })}
      actions={<Status value={project.status} />}
    >
      <p className="text-sm leading-7" dir="auto">
        {f.digits(project.brief)}
      </p>
      <p className="whitespace-pre-line text-sm leading-7 text-muted" dir="auto">
        {f.digits(project.detailed_requirements)}
      </p>
      {open ? (
        <ActionForm action={saveProject} success={common("saved")} className="grid gap-5 border-t border-line pt-5">
          <input type="hidden" name="project_id" value={project.id} />
          {steps.length ? (
            <fieldset className="grid gap-3">
              <legend className="mb-3 text-sm font-medium">{t("steps", { done: f.number(done), all: f.number(steps.length) })}</legend>
              {steps.map((step) => (
                <CheckboxField key={step.id} name={`step_${step.id}`} defaultChecked={step.completed} label={<span dir="auto">{f.digits(step.item)}</span>} />
              ))}
            </fieldset>
          ) : null}
          <fieldset className="grid gap-4 sm:grid-cols-2">
            <legend className="mb-1 text-sm font-medium">{t("check")}</legend>
            <p className="text-xs leading-5 text-muted sm:col-span-2">{t("checkBody")}</p>
            {CRITERIA.map((name) => (
              <SelectField
                key={name}
                name={`check_${name}`}
                label={t(`criterion.${name}`)}
                defaultValue={String(project.self_check[name] ?? 0)}
                options={ANSWERS.map((value) => ({ value, label: t(`answer.${value}`) }))}
              />
            ))}
          </fieldset>
          <TextField name="result_url" type="url" dir="ltr" label={t("result")} hint={t("resultHint")} placeholder="https://" maxLength={1000} defaultValue={project.result_url ?? ""} />
          <SubmitButton variant="outline" className="justify-self-start">
            <Save aria-hidden /> {common("save")}
          </SubmitButton>
        </ActionForm>
      ) : (
        <>
          {steps.length ? (
            <ul className="grid list-disc gap-1.5 ps-5 text-sm">
              {steps.map((step) => (
                <li key={step.id}>
                  <span dir="auto">{f.digits(step.item)}</span> {step.completed ? <Badge tone="outline">{t("done")}</Badge> : null}
                </li>
              ))}
            </ul>
          ) : null}
          {project.result_url ? <OpenResource url={project.result_url} label={t("seeResult")} /> : null}
        </>
      )}
    </Section>
  );
}
