import { Button } from "@resana/ui/button";
import { PageHeader } from "@resana/ui/page-header";
import { ChevronDown, ExternalLink, FileCheck2, FolderGit2, Link2, Search } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { ActionForm, SubmitButton } from "@/components/action-form";
import { AppLink } from "@/components/app-link";
import { SelectField, TextField } from "@/components/form-field";
import { choice, pageOf, Pager, param } from "@/components/pager";
import { ProductFigure } from "@/components/product-figure";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { formatter } from "@/lib/format";
import { replaceProjectLink } from "@/lib/mutations";
import { inLocale } from "@/lib/names";
import { pageLocale, type PageProps, titled } from "@/lib/page";

export const generateMetadata = titled("evidence");

const sources = ["milestone", "tavan_badge", "tajrobe_session", "sohbat_practice", "jaryan_match"] as const;

export default async function EvidencePage({ params, searchParams }: PageProps) {
  const locale = await pageLocale(params);
  const filters = await searchParams;
  const t = await getTranslations("evidence");
  const common = await getTranslations("common");
  const account = await getTranslations("account");
  const f = formatter(locale);
  const say = inLocale(locale);
  const q = param(filters, "q")?.trim().slice(0, 160) || undefined;
  const id = param(filters, "skill_id");
  const source = choice(filters, "source", sources);
  const skill_id = id && /^[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}$/i.test(id) ? id.toLowerCase() : undefined;
  const page = pageOf(filters);
  const client = await api();
  const result = await client.GET("/api/v1/me/evidence/history", {
    params: { query: { page, q, skill_id, source, limit: 12 } },
  }).then(unwrap);
  const invalid = Boolean((param(filters, "source") && !source) ||
    (id && !result.skills.some((skill) => skill.id === skill_id)));
  const filtered = Boolean(q || id || source || page > 1);
  const reset = <Button variant="outline" asChild><AppLink href="/evidence">{t("reset")}</AppLink></Button>;
  return (
    <>
      <div className="workspace-intro section-intro">
        <PageHeader title={t("title")} description={t("description")}
          actions={<Button variant="outline" asChild><AppLink href="/skills">{t("back")}</AppLink></Button>} />
        <ProductFigure panel scene="skills" evidence />
      </div>
      <form method="get" role="search" key={JSON.stringify([q, skill_id, source])}
        className="grid min-w-0 items-end gap-3 border-b border-line pb-5 sm:grid-cols-2 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)_minmax(0,1.25fr)_auto]">
        <TextField type="search" name="q" label={t("search")} maxLength={160} defaultValue={q} autoComplete="off" />
        <SelectField name="skill_id" label={t("labelSkill")} defaultValue={skill_id} className="min-w-0" options={[
          { value: "", label: t("skill") }, ...result.skills.map((skill) => ({ value: skill.id, label: say.name(skill) })),
        ]} />
        <SelectField name="source" label={t("labelSource")} defaultValue={source} className="min-w-0" options={[
          { value: "", label: t("source") }, ...sources.map((item) => ({ value: item, label: account(`source.${item}`) })),
        ]} />
        <Button type="submit" className="min-h-11"><Search aria-hidden />{common("search")}</Button>
      </form>
      {invalid || !result.items.length ? (
        <section className="grid justify-items-start gap-3 py-8">
          <FileCheck2 aria-hidden className="size-6" />
          <h2 className="font-semibold">{invalid ? t("invalid") : filtered ? t("none") : t("empty")}</h2>
          {filtered ? reset : (
            <>
              <p className="text-sm text-muted">{t("start")}</p>
              <Button variant="outline" asChild><AppLink href="/account">{t("connections")}</AppLink></Button>
            </>
          )}
        </section>
      ) : (
        <>
          <div className="flex flex-wrap items-center justify-between gap-3 py-4">
            <h2 className="text-sm font-medium" aria-live="polite">{result.total === 1 ? t("single") : t("count", { n: f.number(result.total) })}</h2>
            {filtered ? reset : null}
          </div>
          <ul className="divide-y divide-line border-y border-line">
            {result.items.map((item) => {
              const provider = account(`source.${item.source}`);
              const title = item.title ?? provider;
              const name = item.skill_name_en && item.skill_name_fa
                ? say.skill({ skill_name_fa: item.skill_name_fa, skill_name_en: item.skill_name_en }) : null;
              return (
                <li key={item.id} className="grid min-w-0 gap-3 py-5 sm:grid-cols-[minmax(0,1fr)_auto]" data-evidence={item.source}>
                  <div className="flex min-w-0 items-start gap-3">
                    {item.editable ? <FolderGit2 aria-hidden className="mt-1 size-5 shrink-0" /> : <FileCheck2 aria-hidden className="mt-1 size-5 shrink-0" />}
                    <div className="grid min-w-0 gap-1.5 text-sm">
                      <h3 dir="auto" className="text-base font-semibold [overflow-wrap:anywhere]">{title}</h3>
                      {name ? <p dir="auto">{item.level ? account("levelOf", { skill: name, level: f.number(item.level) }) : name}</p> : null}
                      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted">
                        {item.title ? <span>{provider}</span> : null}
                        <time dateTime={item.received_at}>{f.dateTime(item.received_at)}</time>
                        {item.updated_at ? <time dateTime={item.updated_at}>{t("changed", { date: f.dateTime(item.updated_at) })}</time> : null}
                        {item.version ? <span>{t("version", { n: f.number(item.version) })}</span> : null}
                      </div>
                    </div>
                  </div>
                  <div className="flex flex-wrap items-start gap-2">
                    {item.url ? (
                      <Button asChild variant="outline" size="sm" className="min-h-11">
                        <a href={item.url} rel="noreferrer" target="_blank" aria-label={`${t("visit")} · ${title}`}>
                          <ExternalLink aria-hidden />{t("visit")}
                        </a>
                      </Button>
                    ) : null}
                  </div>
                  {item.editable && item.version ? (
                    <details className="group min-w-0 sm:col-span-2 sm:ms-8" key={item.version}>
                      <summary className="flex min-h-11 w-fit cursor-pointer list-none items-center gap-2 text-sm font-medium">
                        <Link2 aria-hidden className="size-4" />{item.url ? t("edit") : t("add")}
                        <ChevronDown aria-hidden className="size-4 group-open:rotate-180" />
                      </summary>
                      <ActionForm action={replaceProjectLink} success={t("saved")} className="grid max-w-2xl gap-3 py-3">
                        <input type="hidden" name="entry_id" value={item.id} />
                        <input type="hidden" name="version" value={item.version} />
                        <TextField type="url" name="url" label={t("url")} dir="ltr" defaultValue={item.url ?? ""} maxLength={500} required autoComplete="off" placeholder="https://" />
                        <p className="text-sm leading-6 text-muted">{t("note")} <AppLink href="/month" className="underline underline-offset-4">{t("shares")}</AppLink></p>
                        <SubmitButton className="min-h-11 justify-self-start">{t("save")}</SubmitButton>
                      </ActionForm>
                    </details>
                  ) : null}
                </li>
              );
            })}
          </ul>
          <Pager path="/evidence" params={{ q, skill_id, source }} page={page} pages={Math.ceil(result.total / result.limit)} />
        </>
      )}
    </>
  );
}
