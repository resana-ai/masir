"use client";

import { Badge } from "@resana/ui/badge";
import { Button } from "@resana/ui/button";
import { Plus, Sparkles, X } from "lucide-react";
import { useTranslations } from "next-intl";
import { unstable_rethrow } from "next/navigation";
import { useEffect, useId, useRef, useState, useTransition } from "react";
import { useFormStatus } from "react-dom";
import { addCard, draftCards } from "@/lib/mutations";
import type { CardDraft } from "@/lib/types";
import { ActionForm, SubmitButton } from "./action-form";
import { AreaField, TextField } from "./form-field";
import { Working } from "./working";

function DraftActions({ dismiss }: { dismiss: () => void }) {
  const { pending } = useFormStatus();
  const t = useTranslations("cards");
  return (
    <div className="flex flex-wrap items-center gap-2">
      <SubmitButton size="sm">
        <Plus aria-hidden /> {t("keep")}
      </SubmitButton>
      <Button type="button" size="sm" variant="ghost" disabled={pending} onClick={dismiss}>
        <X aria-hidden /> {t("dismissDraft")}
      </Button>
    </div>
  );
}

/** Cards by hand, or drafts by AI from this item's notes. A draft is stored only when the person keeps it. */
export function CardMaker(props: { item: string; drafts: boolean | null }) {
  return <ItemCards key={props.item} {...props} />;
}

function ItemCards({ item, drafts: canDraft }: { item: string; drafts: boolean | null }) {
  const t = useTranslations("cards");
  const [drafts, setDrafts] = useState<CardDraft[]>();
  const [pending, start] = useTransition();
  const [failure, setFailure] = useState<"draftUnavailable" | "draftLimit" | "draftNeedsNotes" | "draftDenied">();
  const waiting = pending && drafts === undefined;
  const region = useId();
  const suggestions = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const manual = useRef<HTMLInputElement>(null);
  const returnTo = useRef<number | null>(null);

  useEffect(() => {
    const index = returnTo.current;
    returnTo.current = null;
    // A slow result should never move the cursor away from a card being typed by hand.
    if (document.activeElement !== trigger.current && !(index !== null && document.activeElement === document.body)) return;
    const fields = suggestions.current?.querySelectorAll<HTMLInputElement>("input[name=question]");
    if (fields?.length) fields[Math.max(0, Math.min(index ?? 0, fields.length - 1))]?.focus();
    else if (index !== null) trigger.current?.focus();
  }, [drafts]);

  function generate() {
    if (pending || drafts?.length || !canDraft) return;
    setFailure(undefined);
    setDrafts(undefined);
    start(async () => {
      const form = new FormData();
      form.set("item_id", item);
      try {
        const result = await draftCards(form);
        if (result.ok) {
          setDrafts(result.data ?? []);
          return;
        }
        const { status } = result.error;
        if (status === 409) setFailure("draftNeedsNotes");
        else if (status === 429) setFailure("draftLimit");
        else if (status === 403 || status === 404) setFailure("draftDenied");
        else setFailure("draftUnavailable");
      } catch (error) {
        unstable_rethrow(error);
        setFailure("draftUnavailable");
      }
    });
  }

  // Two different questions can cite the same line. Keep the other form and any edits intact.
  function remove(draft: CardDraft) {
    returnTo.current = drafts?.indexOf(draft) ?? null;
    setDrafts((all) => {
      const remaining = all?.filter((one) => one !== draft);
      return remaining?.length ? remaining : undefined;
    });
  }
  return (
    <div className="grid gap-5">
      {canDraft ? (
        <div className="grid justify-items-start gap-2">
          <Button
            ref={trigger}
            type="button"
            variant="outline"
            onClick={generate}
            aria-controls={region}
            aria-describedby={region + "-notice"}
            aria-disabled={pending || Boolean(drafts?.length)}
            aria-busy={waiting}
          >
            <Sparkles aria-hidden /> {t("draft")}
          </Button>
          <p id={region + "-notice"} className="text-xs leading-5 text-muted">{drafts?.length ? t("reviewDrafts") : t("draftBody")}</p>
          <Working on={waiting} />
          {failure && !pending ? (
            <div className="grid justify-items-start gap-2 rounded-card border border-line p-3 text-sm">
              <p role="alert">{t(failure)}</p>
              {failure !== "draftDenied" ? <Button variant="secondary" onClick={() => manual.current?.focus()}>{t("writeMyOwn")}</Button> : null}
            </div>
          ) : null}
        </div>
      ) : canDraft === false ? (
        <p className="text-xs leading-5 text-muted">{t("draftNeedsNotes")}</p>
      ) : null}
      <div ref={suggestions} id={region} aria-live="polite" className="grid gap-4">
        {canDraft && drafts && !drafts.length ? <p className="text-sm text-muted">{t("draftNone")}</p> : null}
        {canDraft && drafts?.map((draft) => (
          <ActionForm key={JSON.stringify([draft.quote, draft.question])} action={addCard} success={t("kept")} onClearDraft={() => remove(draft)} className="grid gap-3 rounded-card border border-line p-4">
            <input type="hidden" name="item_id" value={item} />
            <input type="hidden" name="made_by" value="ai" />
            <input type="hidden" name="quote" value={draft.quote} />
            <Badge tone="outline" className="justify-self-start">
              {t("ai")}
            </Badge>
            <TextField name="question" label={t("question")} defaultValue={draft.question} required maxLength={300} dir="auto" />
            <AreaField name="answer" label={t("answer")} defaultValue={draft.answer} required maxLength={600} rows={2} dir="auto" />
            <p className="text-xs leading-5 text-muted">
              {t("from")} <q dir="auto">{draft.quote}</q>
            </p>
            <DraftActions dismiss={() => remove(draft)} />
          </ActionForm>
        ))}
      </div>
      <ActionForm action={addCard} success={t("added")} reset className="grid gap-3 border-t border-line pt-5">
        <input type="hidden" name="item_id" value={item} />
        <TextField ref={manual} name="question" label={t("question")} required maxLength={300} dir="auto" />
        <AreaField name="answer" label={t("answer")} required maxLength={600} rows={2} dir="auto" />
        <SubmitButton variant="outline" className="justify-self-start">
          <Plus aria-hidden /> {t("add")}
        </SubmitButton>
      </ActionForm>
    </div>
  );
}
