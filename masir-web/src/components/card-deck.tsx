"use client";

import { Badge } from "@resana/ui/badge";
import { Button } from "@resana/ui/button";
import { Card } from "@resana/ui/card";
import { Check, Eye, RotateCcw } from "lucide-react";
import { useTranslations } from "next-intl";
import { useState } from "react";
import { answerCard } from "@/lib/mutations";
import type { Card as ReviewCard } from "@/lib/types";
import { ActionButton } from "./action-form";
import { AppLink } from "./app-link";

/** One card at a time: think, look, and say whether you knew it. */
export function CardDeck({ card, left }: { card: ReviewCard; left: string }) {
  const t = useTranslations("cards");
  const [open, setOpen] = useState(false);
  const fields = { card_id: card.id };
  return (
    <Card className="mx-auto grid w-full max-w-2xl gap-6 p-6 sm:p-8">
      <div className="flex items-center justify-between gap-3 text-xs text-muted">
        <span>{left}</span>
        {card.made_by === "ai" ? <Badge tone="outline">{t("ai")}</Badge> : null}
      </div>
      <h2 className="text-lg font-medium leading-8" dir="auto">
        {card.question}
      </h2>
      {open ? (
        <>
          <div aria-live="polite" className="grid gap-3 border-t border-line pt-5">
            <p className="whitespace-pre-line leading-8" dir="auto">
              {card.answer}
            </p>
            {card.quote ? (
              <p className="text-sm leading-6 text-muted">
                {t("from")} <q dir="auto">{card.quote}</q>
              </p>
            ) : null}
            <AppLink href={`/saved/${card.item_id}`} className="justify-self-start text-sm underline underline-offset-4">
              {t("openNotes")}
            </AppLink>
          </div>
          <div className="flex flex-wrap gap-3">
            <ActionButton action={answerCard} fields={{ ...fields, known: "true" }}>
              <Check aria-hidden /> {t("knew")}
            </ActionButton>
            <ActionButton action={answerCard} fields={{ ...fields, known: "false" }} variant="outline">
              <RotateCcw aria-hidden /> {t("again")}
            </ActionButton>
          </div>
        </>
      ) : (
        <Button variant="outline" className="justify-self-start" onClick={() => setOpen(true)}>
          <Eye aria-hidden /> {t("show")}
        </Button>
      )}
    </Card>
  );
}
