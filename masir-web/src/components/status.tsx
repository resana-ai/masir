import { Badge, type BadgeTone } from "@resana/ui/badge";
import { useTranslations } from "next-intl";

const TONES: Record<string, BadgeTone> = {
  active: "product",
  in_progress: "info",
  completed: "success",
  achieved: "success",
  paused: "warning",
  pending: "warning",
  busy: "warning",
  draft: "warning",
  broken: "danger",
  failed: "danger",
  stopped: "danger",
  ok: "success",
  partial: "info",
};

/** A status as a badge with its Persian or English label; waiting is a warning, an ending is neutral. */
export function Status({ value }: { value: string }) {
  const t = useTranslations("status");
  return (
    <Badge tone={TONES[value] ?? "neutral"} dot>
      {t.has(value) ? t(value) : value}
    </Badge>
  );
}
