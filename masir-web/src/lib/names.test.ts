import { expect, it } from "vitest";
import { inLocale } from "./names";

it("picks the language of the page", () => {
  const all = {
    provider_name: "مکتب", provider_name_en: "Maktab",
    skill_name_fa: "پایتون", skill_name_en: "Python", name_fa: "الف", name_en: "A", title_fa: "ب", title_en: "B",
    role_title_fa: "پ", role_title_en: "C", description_fa: "ت", description_en: "D", statement_fa: "ث", statement_en: "E",
    outcome_statement_fa: "ج", outcome_statement_en: "F",
  };
  const read = (locale: string) => Object.values(inLocale(locale)).map((pick) => (pick as (item: typeof all) => string)(all));
  expect(read("fa")).toEqual(["مکتب", "پایتون", "الف", "ب", "پ", "ت", "ث", "ج"]);
  expect(inLocale("en").provider({ provider_name: "مکتب", provider_name_en: null })).toBe("مکتب");
  expect(read("en")).toEqual(["Maktab", "Python", "A", "B", "C", "D", "E", "F"]);
});
