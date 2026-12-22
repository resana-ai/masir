import { PageHeader } from "@resana/ui/page-header";
import { getTranslations } from "next-intl/server";
import type { ReactNode } from "react";
import { AppLink } from "@/components/app-link";
import { ProductFigure } from "@/components/product-figure";
import type { SceneName } from "@/components/scenes";
import { Status } from "@/components/status";
import { ViewTabs } from "@/components/view-tabs";
import { inLocale } from "@/lib/names";
import type { Goal } from "@/lib/types";

/** The head every page of a goal shares: its role, its state and its three views. */
export async function GoalHead({ goal, locale, view, scene, actions }: { goal: Goal; locale: string; view: "overview" | "gaps" | "roadmaps"; scene: SceneName; actions?: ReactNode }) {
  const t = await getTranslations("goal");
  const goals = await getTranslations("goals");
  const role = inLocale(locale).role(goal);
  return (
    <>
      <div className="workspace-intro section-intro">
        <PageHeader
          title={role}
          description={t(`about.${view}`)}
          breadcrumbs={[{ label: goals("title"), href: "/goals" }, { label: role }]}
          renderLink={(crumb, children) => <AppLink href={crumb.href}>{children}</AppLink>}
          meta={<Status value={goal.status} />}
          actions={actions}
        />
        <ProductFigure panel scene={scene} />
      </div>
      <ViewTabs
        label={role}
        current={view}
        items={[
          { value: "overview", label: t("overview"), href: `/goals/${goal.id}` },
          { value: "gaps", label: t("gaps"), href: `/goals/${goal.id}/gaps` },
          { value: "roadmaps", label: t("roadmaps"), href: `/goals/${goal.id}/roadmaps` },
        ]}
      />
    </>
  );
}
