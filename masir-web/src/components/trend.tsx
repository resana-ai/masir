import { formatter } from "@/lib/format";

/** Readiness over time as a stepped line with the target; one point is a fact, not a line. */
export function Trend({ points, target, label, empty, locale }: { points: { at: string; value: number }[]; target: number; label: string; empty: string; locale: string }) {
  const f = formatter(locale);
  const last = points.at(-1);
  const first = points[0];
  if (!first || !last || points.length < 2) return <p className="text-sm text-muted">{empty}</p>;
  const [start, end] = [Date.parse(first.at), Date.parse(last.at)];
  const x = (at: string) => 8 + ((Date.parse(at) - start) / Math.max(1, end - start)) * 584;
  const y = (value: number) => 112 - value;
  const line = points.map((point, i) => (i ? `H${x(point.at).toFixed(1)}V${y(point.value).toFixed(1)}` : `M${x(point.at).toFixed(1)} ${y(point.value).toFixed(1)}`)).join("");
  return (
    <figure className="grid gap-2" dir="ltr">
      <svg viewBox="0 0 600 120" className="h-32 w-full" preserveAspectRatio="none" role="img" aria-label={`${label}: ${f.percent(first.value / 100)} → ${f.percent(last.value / 100)}`}>
        <path d={`M8 ${y(target)}H592`} stroke="var(--muted)" strokeDasharray="4 5" vectorEffect="non-scaling-stroke" />
        <path d={`${line}V112H8Z`} fill="var(--surface-2)" />
        <path d={line} fill="none" stroke="var(--fg)" strokeWidth="2" vectorEffect="non-scaling-stroke" />
      </svg>
      <figcaption className="flex justify-between text-xs text-muted" dir={locale === "fa" ? "rtl" : "ltr"} style={{ flexDirection: locale === "fa" ? "row-reverse" : undefined }}>
        <span>{f.date(first.at)}</span>
        <span>{label}</span>
        <span>{f.date(last.at)}</span>
      </figcaption>
    </figure>
  );
}
