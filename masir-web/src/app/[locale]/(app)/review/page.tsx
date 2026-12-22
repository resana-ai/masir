import { Library } from "lucide-react";
import { Button } from "@resana/ui/button";
import { EmptyState } from "@resana/ui/empty-state";
import { PageHeader } from "@resana/ui/page-header";
import { getTranslations } from "next-intl/server";
import { AppLink } from "@/components/app-link";
import { CardDeck } from "@/components/card-deck";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { formatter } from "@/lib/format";
import { pageLocale, titled } from "@/lib/page";

export const generateMetadata = titled("cards");

/** Today's review cards, one after the other. */
export default async function ReviewPage({ params }: { params: Promise<{ locale: string }> }) {
  const locale = await pageLocale(params);
  const t = await getTranslations("cards");
  const f = formatter(locale);
  const { due, total, next_on } = unwrap(await (await api()).GET("/api/v1/me/cards"));
  const [card] = due;
  return (
    <>
      <PageHeader title={t("title")} description={t("description")} />
      {card ? (
        <CardDeck key={`${card.id}-${card.reviewed_at}`} card={card} left={t("left", { n: f.number(due.length) })} />
      ) : (
        <EmptyState
          art="document"
          product={BRAND_ID}
          locale={f.locale}
          title={total ? t("allDone") : t("empty")}
          description={total ? t("nextOn", { date: f.date(next_on) }) : t("emptyBody")}
          actions={
            <Button asChild variant="outline">
              <AppLink href="/saved?view=own"><Library aria-hidden /> {t("library")}</AppLink>
            </Button>
          }
        />
      )}
    </>
  );
}
