/** The Persian or English one of a pair the API sends, by the page's language. */
export const inLocale = (locale: string) => {
  const fa = locale === "fa";
  return {
    provider: (item: { provider_name?: string | null; provider_name_en?: string | null }) => (fa ? item.provider_name : (item.provider_name_en ?? item.provider_name)),
    skill: (item: { skill_name_fa: string; skill_name_en: string }) => (fa ? item.skill_name_fa : item.skill_name_en),
    name: (item: { name_fa: string; name_en: string }) => (fa ? item.name_fa : item.name_en),
    title: (item: { title_fa: string; title_en: string }) => (fa ? item.title_fa : item.title_en),
    role: (item: { role_title_fa: string; role_title_en: string }) => (fa ? item.role_title_fa : item.role_title_en),
    description: (item: { description_fa: string; description_en: string }) => (fa ? item.description_fa : item.description_en),
    statement: (item: { statement_fa: string; statement_en: string }) => (fa ? item.statement_fa : item.statement_en),
    outcome: (item: { outcome_statement_fa: string; outcome_statement_en: string }) =>
      fa ? item.outcome_statement_fa : item.outcome_statement_en,
  };
};
