import { Badge } from "@resana/ui/badge";
import { PageHeader } from "@resana/ui/page-header";
import { Award, Layers, NotebookPen, Save, Trash2 } from "lucide-react";
import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { ActionButton, ActionForm, SubmitButton } from "@/components/action-form";
import { AppLink } from "@/components/app-link";
import { CardMaker } from "@/components/card-maker";
import { AreaField, SelectField, TextField } from "@/components/form-field";
import { LibraryFields } from "@/components/library-fields";
import { VitrinOffer } from "@/components/opportunities";
import { Disclosure, Section } from "@/components/parts";
import { OpenResource } from "@/components/resource-row";
import { api } from "@/lib/api/client";
import { masirAIEnabled } from "@/lib/copilot";
import { unwrap } from "@/lib/api/server";
import { formatter } from "@/lib/format";
import { removeCard, removeLibraryItem, saveCertificate, saveLibraryNotes, updateLibraryItem } from "@/lib/mutations";
import { pageLocale, type RecordProps, recordId } from "@/lib/page";

const STEPS = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100];

export async function generateMetadata({ params }: RecordProps): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "saved" });
  return { title: t("own") };
}

/** Something of the person's own library: how far they are and what they noted. */
export default async function LibraryItemPage({ params }: RecordProps) {
  const locale = await pageLocale(params);
  const item_id = await recordId(params);
  const t = await getTranslations("saved");
  const common = await getTranslations("common");
  const resources = await getTranslations("resources");
  const f = formatter(locale);
  const client = await api();
  const path = { params: { path: { item_id } } };
  const [item, cards] = await Promise.all([client.GET("/api/v1/me/library/{item_id}", path).then(unwrap), client.GET("/api/v1/me/library/{item_id}/cards", path).then(unwrap)]);
  const c = await getTranslations("cards");
  const steps = STEPS.includes(item.progress) ? STEPS : [...STEPS, item.progress].sort((a, b) => a - b);
  return (
    <>
      <PageHeader
        breadcrumbs={[{ label: t("own"), href: "/saved?view=own" }, { label: <bdi>{item.title}</bdi> }]}
        renderLink={(crumb, children) => <AppLink href={crumb.href}>{children}</AppLink>}
        title={<bdi>{item.title}</bdi>}
        description={[item.author, resources(`format.${item.format}`)].filter(Boolean).join(" · ")}
        actions={item.url ? <OpenResource url={item.url} /> : undefined}
      />
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
        <div className="grid gap-5">
        <Section icon={NotebookPen} title={t("notes")} description={t("notesBody")}>
          <ActionForm action={saveLibraryNotes} success={common("saved")} className="grid gap-4">
            <input type="hidden" name="item_id" value={item.id} />
            <SelectField
              name="progress"
              label={t("progress")}
              defaultValue={String(item.progress)}
              options={steps.map((n) => ({ value: String(n), label: f.percent(n / 100) }))}
              className="max-w-44"
            />
            <AreaField name="notes" label={t("notes")} rows={12} maxLength={20_000} dir="auto" defaultValue={item.notes ?? ""} />
            <SubmitButton className="justify-self-start"><Save aria-hidden /> {common("save")}</SubmitButton>
          </ActionForm>
        </Section>
        <Section icon={Layers} title={c("ofItem")} description={c("ofItemBody")}>
          {cards.length ? (
            <ul className="divide-y divide-line">
              {cards.map((card) => (
                <li key={card.id} className="flex items-start justify-between gap-4 py-3 first:pt-0">
                  <div className="grid min-w-0 gap-1 text-sm leading-6">
                    <span className="font-medium" dir="auto">
                      {card.question}
                    </span>
                    <span className="text-muted" dir="auto">
                      {card.answer}
                    </span>
                    <span className="flex flex-wrap items-center gap-2 text-xs text-muted">
                      {c("due", { date: f.date(card.due_on) })}
                      {card.made_by === "ai" ? <Badge tone="outline">{c("ai")}</Badge> : null}
                    </span>
                  </div>
                  <ActionButton action={removeCard} fields={{ card_id: card.id }} variant="ghost" size="icon" aria-label={c("remove", { question: card.question })} success={c("removed")}>
                    <Trash2 aria-hidden />
                  </ActionButton>
                </li>
              ))}
            </ul>
          ) : null}
          <CardMaker item={item.id} drafts={masirAIEnabled() ? Array.from(item.notes?.trim() ?? "").length >= 40 : null} />
        </Section>
        </div>
        <div className="grid gap-4">
          {item.progress === 100 ? (
            <Section icon={Award} title={t("certificate")} description={t("certificateBody")}>
              <ActionForm action={saveCertificate} success={common("saved")} className="grid gap-3">
                <input type="hidden" name="item_id" value={item.id} />
                <TextField name="certificate_url" type="url" dir="ltr" label={t("certificateUrl")} placeholder="https://" maxLength={1000} defaultValue={item.certificate_url ?? ""} />
                <SubmitButton variant="outline" className="justify-self-start">
                  <Save aria-hidden /> {common("save")}
                </SubmitButton>
              </ActionForm>
              {item.certificate_url ? (
                <>
                  <OpenResource url={item.certificate_url} label={t("certificateOpen")} />
                  <Suspense fallback={null}>
                    <VitrinOffer certificate={{ name: item.title, teacher: item.author }} />
                  </Suspense>
                </>
              ) : null}
            </Section>
          ) : null}
          {item.resource_id ? (
            <p className="text-sm">
              <AppLink href={`/resources/${item.resource_id}`} className="font-medium underline underline-offset-4">
                {t("inCatalogue")}
              </AppLink>
            </p>
          ) : null}
          <Disclosure title={t("editItem")}>
            <ActionForm action={updateLibraryItem} success={common("saved")} className="grid gap-4">
              <input type="hidden" name="item_id" value={item.id} />
              <LibraryFields item={item} />
              <SubmitButton variant="outline" className="justify-self-start">
                <Save aria-hidden /> {common("save")}
              </SubmitButton>
            </ActionForm>
          </Disclosure>
          <ActionButton
            action={removeLibraryItem}
            fields={{ item_id: item.id }}
            variant="outline"
            className="justify-self-start"
            confirm={{ title: t("removeItem"), description: t("removeItemBody"), label: t("removeItem"), tone: "danger" }}
          >
            <Trash2 aria-hidden /> {t("removeItem")}
          </ActionButton>
        </div>
      </div>
    </>
  );
}
