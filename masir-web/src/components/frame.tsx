import { getLocale, getTranslations } from "next-intl/server";
import { connection } from "next/server";
import { Suspense, type ReactNode } from "react";
import { copilotContext, copilotUrl } from "@/lib/copilot";
import type { Me } from "@/lib/session";
import { AppLink } from "./app-link";
import { PublicActions } from "./public-actions";
import { Brand } from "./brand";
import { FeatureMenu } from "./feature-menu";
import { Shell } from "./shell";

export function PersonShell({ me, children }: { me: Me; children: ReactNode }) {
  const org = me.orgs.find((o) => o.id === me.org_id);
  return (
    <Shell
      brand={<Brand org={org?.name} />}
      drawerBrand={<Brand org={org?.name} />}
      userName={me.name}
      access={{ admin: me.is_org_admin, staff: me.is_staff }}
      copilot={copilotContext(me.org_id, me.orgs)}
      copilotBase={copilotUrl()}
    >
      {children}
    </Shell>
  );
}

// Resolve Core at request time. Sign-in, language and theme remain usable during streaming.
async function ConnectedActions(props: { path: string; locale: string; label: string; short: string }) {
  await connection();
  return <PublicActions {...props} url={copilotUrl()} />;
}

/** The header of pages that need no account. */
export async function PublicHeader({ path = "" }: { path?: string }) {
  const [t, locale] = await Promise.all([getTranslations("common"), getLocale()]);
  const actions = { path, locale, label: t("signIn"), short: t("signInShort") };
  return (
    <header className="landing-top">
      <AppLink href="/" className="flex min-w-0 items-center gap-3">
        <Brand />
      </AppLink>
      <FeatureMenu />
      <div className="flex shrink-0 items-center gap-1 sm:gap-2">
        <Suspense fallback={<PublicActions {...actions} url={null} />}>
          <ConnectedActions {...actions} />
        </Suspense>
      </div>
    </header>
  );
}
