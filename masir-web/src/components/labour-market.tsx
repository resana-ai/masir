import { Table, TBody, TD, TH, THead, TR } from "@resana/ui/table";
import { Landmark } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { formatter } from "@/lib/format";
import { Section } from "./parts";

/** Iran's official rates for everybody aged 15 and over, with the quarter and the day they were read; nothing until then. */
export async function LabourMarket({ locale }: { locale: string }) {
  const { quarters, read_at, source_url } = unwrap(await (await api()).GET("/api/v1/labour-market"));
  if (!quarters.length) return null;
  const t = await getTranslations("labour");
  const f = formatter(locale);
  return (
    <Section icon={Landmark} title={t("title")} description={t("body")}>
      <Table aria-label={t("title")}>
        <THead>
          <TR>
            <TH>{t("period")}</TH>
            <TH>{t("unemployment")}</TH>
            <TH>{t("participation")}</TH>
          </TR>
        </THead>
        <TBody>
          {quarters.slice(0, 4).map((one) => (
            <TR key={`${one.year}-${one.quarter}`}>
              <TD mobileLabel={t("period")}>{t("quarter", { n: f.number(one.quarter), year: f.digits(one.year) })}</TD>
              <TD mobileLabel={t("unemployment")} className="tabular-nums">{f.percent(one.unemployment / 100, 1)}</TD>
              <TD mobileLabel={t("participation")} className="tabular-nums">{f.percent(one.participation / 100, 1)}</TD>
            </TR>
          ))}
        </TBody>
      </Table>
      <p className="text-xs leading-5 text-muted">
        {t("source", { date: f.date(read_at) })}{" "}
        <a href={source_url} target="_blank" rel="noopener noreferrer" className="underline underline-offset-4">
          ILOSTAT
        </a>
      </p>
    </Section>
  );
}
