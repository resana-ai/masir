"use client";

import { ArrowUpRight, ChevronDown, Sparkles } from "lucide-react";
import { useId, useState, useSyncExternalStore } from "react";
import type { copilotContext } from "@/lib/copilot";

type Context = ReturnType<typeof copilotContext>;
type Lang = "en" | "fa";

export const playbooks = [
  {
    id: "masir_next",
    en: "Show my next learning steps",
    fa: "قدم‌های بعدی یادگیری من",
    steps: [{ en: "Masir · My next learning steps", fa: "مسیر · قدم‌های بعدی یادگیری من" }],
  },
  {
    id: "career_plan",
    en: "Review my plan and find a mentor",
    fa: "مرور برنامه و پیدا کردن منتور",
    steps: [
      { en: "Masir · My next learning steps", fa: "مسیر · قدم‌های بعدی یادگیری من" },
      { en: "Tajrobe · Mentors for this job", fa: "تجربه · منتورهای این شغل" },
    ],
  },
  {
    id: "masir_library",
    en: "Review my reading progress",
    fa: "مرور پیشرفت مطالعه",
    steps: [
      {
        en: "Masir · Library totals and progress for up to 20 recent books and courses",
        fa: "مسیر · آمار کتابخانه و پیشرفت مطالعهٔ حداکثر ۲۰ کتاب و دورهٔ اخیر",
      },
    ],
  },
] as const;

export const libraryNotice = {
  en: "This report covers your whole personal library. Notes and links stay in Masir. No AI model is used.",
  fa: "این گزارش کل کتابخانهٔ شخصی شما را پوشش می‌دهد. یادداشت‌ها و پیوندها در مسیر می‌مانند. از مدل هوش مصنوعی استفاده نمی‌شود.",
};

export function reviewUrl(context: NonNullable<Context>, lang: Lang, plan: (typeof playbooks)[number]) {
  const url = new URL(context.url);
  url.search = new URLSearchParams({ org: context.org, lang, playbook: plan.id }).toString();
  return url.href;
}

const subscribeHydration = () => () => undefined;

/** Selection only prepares a link. The user reviews inputs and starts the run inside Core. */
export function CopilotReview({ context, locale }: { context: Context; locale: string }) {
  const ready = useSyncExternalStore(subscribeHydration, () => true, () => false);
  const previewId = useId();
  const windowId = useId();
  const [selected, setSelected] = useState<string>(playbooks[0].id);
  if (!context) return null;
  const lang = locale === "fa" ? "fa" : "en";
  const fa = lang === "fa";
  const plan = playbooks.find((item) => item.id === selected) ?? playbooks[0];
  return (
    <section aria-label={fa ? "دستیار رسانا" : "Resana Copilot"} className="copilot-review">
      <div className="review-controls">
        <strong>
          <Sparkles aria-hidden />
          {fa ? "دستیار رسانا" : "Resana Copilot"}
        </strong>
        <div className="review-choice">
          <span aria-hidden className="review-selection">{plan[lang]}</span>
          <ChevronDown aria-hidden />
          <select
            aria-label={fa ? "انتخاب کار" : "Choose a workflow"}
            aria-describedby={previewId}
            disabled={!ready}
            value={plan.id}
            onChange={(event) => setSelected(event.target.value)}
          >
            {playbooks.map((entry) => (
              <option key={entry.id} value={entry.id}>
                {entry[lang]}
              </option>
            ))}
          </select>
        </div>
      </div>
      <div id={previewId} aria-live="polite" aria-atomic="true" className="review-details">
        <ol>
          {plan.steps.map((step, i) => (
            <li key={step.en}>
              <b aria-hidden>{(i + 1).toLocaleString(fa ? "fa-IR" : "en")}</b>
              {step[lang]}
            </li>
          ))}
        </ol>
        <span>
          {plan.id === "career_plan" && (fa ? "عنوان شغلی را در رسانا وارد کنید. " : "Enter the role in Resana. ")}
          {plan.id === "masir_library" && libraryNotice[lang] + " "}
          {fa ? "فقط با تأیید شما در رسانا شروع می‌شود" : "Starts only when you confirm in Resana."}
        </span>
      </div>
      <a href={reviewUrl(context, lang, plan)} target="_blank" rel="noopener noreferrer" aria-describedby={windowId}>
        {fa ? "بررسی در رسانا" : "Review in Resana"}
        <ArrowUpRight aria-hidden />
      </a>
      <span className="sr-only" id={windowId}>
        {fa ? "در زبانهٔ تازه باز می‌شود." : "Opens in a new tab."}
      </span>
    </section>
  );
}
