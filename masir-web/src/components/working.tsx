"use client";

import { useTranslations } from "next-intl";
import { useFormStatus } from "react-dom";

/** Says that slow work goes on. Inside a form it follows the form; elsewhere `on` tells it. Screen readers hear it too. */
export function Working({ on }: { on?: boolean }) {
  const t = useTranslations("common");
  const { pending } = useFormStatus();
  return (
    <p role="status" className="text-sm leading-6 text-muted empty:hidden">
      {(on ?? pending) ? t("working") : null}
    </p>
  );
}
