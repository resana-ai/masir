import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

/** One short fact about a record with its sign. */
export function Fact({ icon: Icon, children }: { icon: LucideIcon; children: ReactNode }) {
  return (
    <span className="inline-flex min-w-0 items-center gap-1.5">
      <Icon aria-hidden className="size-4 shrink-0" />
      <span className="min-w-0">{children}</span>
    </span>
  );
}
