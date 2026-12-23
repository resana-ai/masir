"use client";

import { useLocale, useTranslations } from "next-intl";
import { type ReactNode, useId, useState } from "react";
import { formatter } from "@/lib/format";
import { LEVELS } from "@/lib/options";

/** One skill, five levels: a short name on each button and the full statement of the chosen one below. */
export function LevelField({
  name,
  label,
  note,
  statements,
  defaultValue,
  required = false,
}: {
  name: string;
  label: ReactNode;
  note?: ReactNode;
  statements: readonly string[];
  defaultValue?: number;
  required?: boolean;
}) {
  const t = useTranslations("levels");
  const f = formatter(useLocale());
  const id = useId();
  const [chosen, setChosen] = useState(defaultValue);
  return (
    <fieldset className="grid min-w-0 gap-2" aria-describedby={`${id}-statement`}>
      <legend className="mb-2 flex w-full flex-wrap items-center justify-between gap-2 text-sm">
        <span className="font-medium">{label}</span>
        {note ? <span className="text-xs text-muted">{note}</span> : null}
      </legend>
      <div className="grid grid-cols-5 gap-1.5">
        {LEVELS.map((level) => (
          <label
            key={level}
            className="relative grid min-h-12 cursor-pointer place-items-center content-center gap-0.5 rounded-control border border-line-strong px-1 py-1.5 text-center text-xs hover:bg-surface-2 has-checked:border-fg has-checked:bg-fg has-checked:text-bg has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ring"
          >
            <input
              type="radio"
              name={name}
              value={level}
              required={required}
              defaultChecked={defaultValue === level}
              onChange={() => setChosen(level)}
              className="absolute inset-0 cursor-pointer opacity-0"
            />
            <b className="text-sm">{f.number(level)}</b>
            {t(`l${level}`)}
          </label>
        ))}
      </div>
      <p id={`${id}-statement`} aria-live="polite" className="min-h-10 text-xs leading-5 text-muted">
        {chosen === undefined ? t("choose") : statements[chosen]}
      </p>
    </fieldset>
  );
}

/** A level out of four for lists: equal bars, a triangle under the level a role needs, and the same in words. */
export function LevelMark({ level, needed }: { level: number; needed?: number }) {
  const t = useTranslations("levels");
  const f = formatter(useLocale());
  const text = needed === undefined ? t("mark", { level: f.number(level), name: t(`l${level}` as "l0") }) : t("markOf", { level: f.number(level), needed: f.number(needed) });
  return (
    <span role="img" aria-label={text} title={text} className="inline-flex shrink-0 items-center gap-2.5">
      <span aria-hidden className={`grid shrink-0 grid-cols-4 gap-1 ${needed === undefined ? "max-sm:hidden" : ""}`}>
        {[1, 2, 3, 4].map((step) => (
          <span key={step} className="grid justify-items-center gap-0.5">
            <i className={`h-2.5 w-5 rounded-sm border ${step <= level ? "border-fg bg-fg" : "border-muted"}`} />
            {needed === undefined ? null : (
              <svg viewBox="0 0 8 5" className={`h-1.5 w-2 fill-current ${step === needed ? "" : "invisible"}`}>
                <path d="M4 0 8 5H0Z" />
              </svg>
            )}
          </span>
        ))}
      </span>
      <span aria-hidden className="min-w-12 whitespace-nowrap text-xs font-medium tabular-nums">
        {t("short", { n: f.number(level), of: f.number(needed ?? 4) })}
      </span>
    </span>
  );
}
