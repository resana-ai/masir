"use client";

import { Button } from "@resana/ui/button";
import { LocaleSwitcher } from "@resana/ui/locale-switcher";
import { ThemeToggle } from "@resana/ui/theme";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { usePathname } from "@/i18n/navigation";
import { publicDestination } from "@/lib/public-destination";
import { PublicAssistant } from "./assistant-launcher";

type Options = { path: string; locale: string; url: string | null; label: string; short: string };

function Controls({ path, locale, url, label, short, destination }: Options & { destination: string }) {
  return (
    <>
      {url && <PublicAssistant url={url} locale={locale} section={path.split("/")[1] ?? ""} />}
      <LocaleSwitcher
        options={[
          { locale: "fa", href: path || "/" },
          { locale: "en", href: path && path !== "/" ? "/en" + path : "/en" },
        ]}
      />
      <ThemeToggle />
      <Button asChild size="sm" variant="outline">
        <a href={"/api/auth/login?returnTo=" + encodeURIComponent(destination)} aria-label={label}>
          <span className="sm:hidden">{short}</span>
          <span className="hidden sm:inline">{label}</span>
        </a>
      </Button>
    </>
  );
}

function CurrentPage(props: Options) {
  const path = usePathname() || "/";
  const query = useSearchParams();
  return <Controls {...props} path={path} destination={publicDestination(props.locale, path, query)} />;
}

export function PublicActions(props: Options) {
  const fallback = <Controls {...props} destination={publicDestination(props.locale, props.path, [])} />;
  return <Suspense fallback={fallback}><CurrentPage {...props} /></Suspense>;
}
