import { BarList } from "@resana/ui/chart";
import { PageHeader } from "@resana/ui/page-header";
import { Gauge, Scale } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { Section } from "@/components/parts";
import { ProductFigure } from "@/components/product-figure";
import { formatter } from "@/lib/format";
import { LEVELS, MARKET_DAYS, MARKET_FLOOR, PRIVACY_FLOOR, WEIGHTS } from "@/lib/options";
import { pageLocale, type PageProps, titled } from "@/lib/page";

export const generateMetadata = titled("method");

/** How every number in Masir is made, with the thresholds the code itself uses. */
export default async function MethodologyPage({ params }: PageProps) {
  const locale = await pageLocale(params);
  const t = await getTranslations("method");
  const levels = await getTranslations("levels");
  const f = formatter(locale);
  return (
    <>
      <div className="workspace-intro section-intro">
        <PageHeader title={t("title")} description={t("description")} />
        <ProductFigure panel scene="goals" />
      </div>
      <div className="grid items-start gap-5 lg:grid-cols-2">
        <Section title={t("readiness")}>
          <p className="text-sm leading-7 text-muted">{t("readinessBody")}</p>
          <p className="text-sm font-medium leading-7">{t("notAPromise")}</p>
        </Section>
        <Section title={t("market")}>
          <p className="text-sm leading-7 text-muted">{t("marketBody", { days: f.number(MARKET_DAYS), floor: f.number(MARKET_FLOOR) })}</p>
        </Section>
        <Section icon={Scale} title={t("ranking")} description={t("rankingBody")}>
          <BarList
            caption={t("ranking")}
            max={0.35}
            data={Object.entries(WEIGHTS).map(([key, value]) => ({
              label: t(`weight.${key as keyof typeof WEIGHTS}`),
              value,
              display: f.percent(value),
            }))}
          />
        </Section>
        <Section icon={Gauge} title={t("levels")} description={t("levelsBody")}>
          <ol className="grid gap-3 text-sm">
            {LEVELS.map((level) => (
              <li key={level} className="grid grid-cols-[2rem_1fr] gap-2">
                <b className="grid size-7 place-items-center rounded-full bg-surface-2">{f.number(level)}</b>
                <span className="leading-7">
                  <b>{levels(`l${level}`)}</b>
                  <span className="block text-muted">{levels(`s${level}`)}</span>
                </span>
              </li>
            ))}
          </ol>
        </Section>
        <Section title={t("roadmap")}>
          <p className="text-sm leading-7 text-muted">{t("roadmapBody")}</p>
        </Section>
        <Section title={t("privacy")}>
          <p className="text-sm leading-7 text-muted">{t("privacyBody", { floor: f.number(PRIVACY_FLOOR) })}</p>
        </Section>
      </div>
    </>
  );
}
