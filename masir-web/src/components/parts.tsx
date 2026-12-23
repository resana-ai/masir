import { Card } from "@resana/ui/card";
import { cn } from "@resana/ui/cn";
import { SectionTitle } from "@resana/ui/section-title";
import { ChevronDown, type LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

export function Section({
  icon: Icon,
  title,
  description,
  actions,
  className,
  children,
}: {
  /** Drawn before the heading; the words say everything. */
  icon?: LucideIcon;
  title: ReactNode;
  description?: ReactNode;
  actions?: ReactNode;
  className?: string;
  children?: ReactNode;
}) {
  return (
    <Card className={cn("grid content-start gap-4 p-5 sm:p-6", className)}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <SectionTitle icon={Icon ? <Icon aria-hidden /> : undefined} className="font-semibold">{title}</SectionTitle>
          {description ? <p className="mt-1 text-sm text-muted">{description}</p> : null}
        </div>
        {actions}
      </div>
      {children}
    </Card>
  );
}

/** A secondary action that opens in place; works before any script has loaded. */
export function Disclosure({ title, description, children }: { title: ReactNode; description?: ReactNode; children: ReactNode }) {
  return (
    <details className="group rounded-card border border-line bg-surface">
      <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between gap-3 px-5 py-3 text-sm font-medium [&::-webkit-details-marker]:hidden">
        {title}
        <ChevronDown aria-hidden className="size-4 shrink-0 text-muted transition-transform group-open:rotate-180" />
      </summary>
      <div className="grid gap-4 border-t border-line p-5">
        {description ? <p className="text-sm text-muted">{description}</p> : null}
        {children}
      </div>
    </details>
  );
}

export function Facts({ items }: { items: [label: ReactNode, value: ReactNode][] }) {
  return (
    <dl className="grid gap-3 text-sm sm:grid-cols-2">
      {items.map(([label, value], index) => (
        <div key={index} className="min-w-0">
          <dt className="text-muted">{label}</dt>
          <dd className="mt-0.5 break-words font-medium">{value}</dd>
        </div>
      ))}
    </dl>
  );
}
