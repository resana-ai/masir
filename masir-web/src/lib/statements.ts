import "server-only";
import { api } from "./api/client";
import { unwrap } from "./api/server";
import { inLocale } from "./names";

/** The five "I can…" statements of each skill, by skill id, in the page's language. */
export async function statementsOf(skills: readonly string[], locale: string): Promise<Map<string, string[]>> {
  const client = await api();
  const say = inLocale(locale);
  const all = await Promise.all(
    [...new Set(skills)].map(async (skill_id) => {
      const info = unwrap(await client.GET("/api/v1/skills/{skill_id}/assessment", { params: { path: { skill_id } } }));
      const ordered = [...info.statements].sort((a, b) => a.level - b.level);
      return [skill_id, ordered.map(say.statement)] as const;
    }),
  );
  return new Map(all);
}
