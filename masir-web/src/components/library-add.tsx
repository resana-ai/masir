"use client";

import { Button } from "@resana/ui/button";
import { toast } from "@resana/ui/toast";
import { Plus, Search } from "lucide-react";
import { useTranslations } from "next-intl";
import { useRef, useState } from "react";
import { useFormStatus } from "react-dom";
import { addLibraryItem, readLink } from "@/lib/mutations";
import type { LinkFacts } from "@/lib/types";
import { ActionForm, SubmitButton } from "./action-form";
import { AppLink } from "./app-link";
import { TextField } from "./form-field";
import { LibraryFields } from "./library-fields";

function Suggestion({ details, apply, keep }: { details: LinkFacts; apply: () => void; keep: () => void }) {
  const t = useTranslations("saved");
  const { pending } = useFormStatus();
  return (
    <div className="grid gap-2 rounded-card border border-line p-3 text-sm sm:col-span-2" aria-live="polite">
      <p>{t("replaceDetails")}</p>
      {details.title ? <bdi>{details.title}</bdi> : null}
      {details.author ? <bdi>{details.author}</bdi> : null}
      <bdi dir="ltr" className="break-all">{details.url}</bdi>
      <div className="flex flex-wrap gap-2">
        <Button type="button" variant="outline" disabled={pending} onClick={keep}>{t("keepDetails")}</Button>
        <Button type="button" disabled={pending} onClick={apply}>{t("useDetails")}</Button>
      </div>
    </div>
  );
}

/** Adds a book or course by hand, or from what its own page says; the person sees and corrects it before saving. */
export function LibraryAdd() {
  const t = useTranslations("saved");
  const [editor, setEditor] = useState<{ version: number; found?: LinkFacts }>({ version: 0 });
  const [proposal, setProposal] = useState<LinkFacts>();
  const edited = useRef(false);
  const found = editor.found;
  const protect = () => { edited.current = true; };
  const replace = (details?: LinkFacts) => {
    edited.current = false;
    setEditor(current => ({ version: current.version + 1, found: details }));
    if (details) {
      setProposal(undefined);
      toast({ title: t("linkRead"), tone: "success" });
    }
  };
  return (
    <>
      <ActionForm action={readLink} onClearDraft={({ data }) => {
        if (!data) return;
        if (edited.current) setProposal(data);
        else replace(data);
      }} className="flex flex-wrap items-end gap-3 border-b border-line pb-5">
        <TextField name="url" type="url" dir="ltr" required label={t("link")} hint={t("linkHint")} placeholder="https://" maxLength={1000} className="min-w-0 flex-1 basis-72" onChange={() => setProposal(undefined)} />
        <SubmitButton variant="outline"><Search aria-hidden /> {t("linkButton")}</SubmitButton>
      </ActionForm>
      {found?.already ? (
        <p className="text-sm">
          <AppLink href={`/resources/${found.already}`} className="font-medium underline underline-offset-4">
            {t("inCatalogue")}
          </AppLink>
        </p>
      ) : null}
      <div className="contents" onChangeCapture={protect} onSubmitCapture={protect}>
        <ActionForm key={editor.version} action={addLibraryItem} success={t("added")} reset onClearDraft={() => replace()} className="grid gap-4 sm:grid-cols-2">
          {proposal ? <Suggestion details={proposal} apply={() => replace(proposal)} keep={() => setProposal(undefined)} /> : null}
          <LibraryFields item={found ? { title: found.title ?? "", author: found.author, format: found.format ?? "video", url: found.url } : undefined} />
          <SubmitButton className="justify-self-start sm:col-span-2"><Plus aria-hidden /> {t("addButton")}</SubmitButton>
        </ActionForm>
      </div>
    </>
  );
}
