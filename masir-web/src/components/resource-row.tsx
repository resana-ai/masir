import { Badge } from "@resana/ui/badge";
import { Banknote, Book, CalendarCheck2, ChartNoAxesColumnIncreasing, Clock, ExternalLink, FileText, Languages, type LucideIcon, MonitorPlay, MousePointerClick, Star, UserRound } from "lucide-react";
import { getLocale, getTranslations } from "next-intl/server";
import type { ReactNode } from "react";
import { formatter } from "@/lib/format";
import { inLocale } from "@/lib/names";
import type { Resource } from "@/lib/types";
import { AppLink } from "./app-link";
import { Fact } from "./fact";
import { OriginIcon } from "./origin-icon";

const FORMAT: Record<Resource["format"], LucideIcon> = { video: MonitorPlay, text: FileText, interactive: MousePointerClick, book: Book };

/** What a resource costs in plain words; an unknown price is said to be unknown. */
export async function Price({ resource }: { resource: Pick<Resource, "is_free" | "price_toman" | "price_usd"> }) {
  const t = await getTranslations("resources");
  const f = formatter(await getLocale());
  if (resource.is_free) return t("free");
  if (resource.price_toman != null) return f.toman(resource.price_toman);
  if (resource.price_usd != null) return t("usd", { price: f.number(resource.price_usd) });
  return t("priceUnknown");
}

/** How long it takes, as its site says. */
export async function Length({ resource }: { resource: Pick<Resource, "duration_hours" | "duration_minutes"> }) {
  const t = await getTranslations("resources");
  const f = formatter(await getLocale());
  const minutes = resource.duration_minutes;
  if (minutes != null && minutes < 60) return t("minutes", { n: f.number(minutes) });
  if (resource.duration_hours) return t("hours", { n: f.number(resource.duration_hours) });
  return t("lengthUnknown");
}

/** One resource in a list: what it is, where it comes from and whether it opens from Iran. */
export async function ResourceRow({ resource, actions }: { resource: Resource; actions?: ReactNode }) {
  const t = await getTranslations("resources");
  const f = formatter(await getLocale());
  const Format = FORMAT[resource.format] ?? FileText;
  return (
    <li className="flex flex-wrap items-center gap-x-5 gap-y-3 p-4 sm:px-6">
      <OriginIcon from={[resource.source, resource.url]} icon={<Format aria-hidden />} />
      <div className="min-w-0 flex-1 basis-72">
        <AppLink href={`/resources/${resource.id}`} className="font-medium hover:underline hover:underline-offset-4">
          <bdi>{resource.title}</bdi>
        </AppLink>
        <p className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-sm text-muted">
          {resource.provider_name ? <bdi>{inLocale(f.locale).provider(resource)}</bdi> : null}
          {resource.teacher ? <Fact icon={UserRound}><bdi>{resource.teacher}</bdi></Fact> : null}
          <Fact icon={Format}>{t(`format.${resource.format}`)}</Fact>
          <Fact icon={Languages}>{t(`language.${resource.language}`)}</Fact>
          {resource.level ? <Fact icon={ChartNoAxesColumnIncreasing}>{t(`level.${resource.level}`)}</Fact> : null}
          {resource.duration_hours ? (
            <Fact icon={Clock}>
              <Length resource={resource} />
            </Fact>
          ) : null}
          <Fact icon={Banknote}>
            <Price resource={resource} />
          </Fact>
          {resource.source_rating != null && resource.source_ratings_count ? (
            <Fact icon={Star}>{t("ratedThere", { rating: f.digits(resource.source_rating.toFixed(1)), n: f.number(resource.source_ratings_count) })}</Fact>
          ) : null}
          {resource.source && resource.last_checked ? <Fact icon={CalendarCheck2}>{t("readOn", { date: f.date(resource.last_checked) })}</Fact> : null}
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        {resource.community_rating != null && resource.ratings_count ? (
          <span className="text-sm text-muted">{t("rated", { rating: f.digits(resource.community_rating.toFixed(1)), n: f.number(resource.ratings_count) })}</span>
        ) : null}
        {resource.is_affiliate ? <Badge tone="outline">{t("affiliate")}</Badge> : null}
        {resource.status === "active" ? null : <Badge tone="danger">{t(`state.${resource.status}`)}</Badge>}
        {resource.access_label === "limited" || resource.access_label === "fx_payment" ? <Badge tone="outline">{t(`access.${resource.access_label}`)}</Badge> : null}
        {actions}
      </div>
    </li>
  );
}

/** Opens the resource itself, on its own site. */
export async function OpenResource({ url, label }: { url: string; label?: string }) {
  const t = await getTranslations("resources");
  return (
    <a href={url} target="_blank" rel="noopener noreferrer nofollow" className="inline-flex items-center gap-2 text-sm font-medium underline underline-offset-4">
      {label ?? t("open")}
      <ExternalLink aria-hidden className="size-4" />
    </a>
  );
}
