"use client";

import { FeatureMenu } from "@/components/feature-menu";
import type { copilotContext } from "@/lib/copilot";
import { AssistantLauncher, launcherHref, useAssistantLauncher } from "./assistant-launcher";
import { AppShell, type NavSection } from "@resana/ui/app-shell";
import { Avatar } from "@resana/ui/avatar";
import { Button } from "@resana/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@resana/ui/dropdown-menu";
import { LocaleSwitcher } from "@resana/ui/locale-switcher";
import { ThemeToggle } from "@resana/ui/theme";
import { Bell, Bookmark, BookOpen, Building2, CalendarCheck, CalendarDays, Code2, FileCheck2, LogOut, Layers, Puzzle, Signpost, Target, UserRound, Users, UsersRound, Wrench } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import type { ComponentProps, ReactNode } from "react";
import {
  CommandField,
  CommandPalette,
  copilotLabel,
} from "@/components/command-palette";
import { Link, usePathname, useRouter } from "@/i18n/navigation";

function ShellLink({ href, ...props }: Omit<ComponentProps<typeof Link>, "href"> & { href: string }) {
  return <Link href={href as ComponentProps<typeof Link>["href"]} {...props} />;
}

export interface ShellAccess {
  /** The person administers the chosen organisation: its cohorts. */
  admin: boolean;
  /** Masir staff: broken links, ranking audits and market data. */
  staff: boolean;
}

/** One shell for learners, organisations and staff; sections appear by what the person may do. */
export function Shell({
  brand,
  drawerBrand,
  userName,
  access,
  copilot = null,
  copilotBase = null,
  children,
}: {
  brand: ReactNode;
  drawerBrand?: ReactNode;
  userName: string;
  access: ShellAccess;
  /** Core's copilot when Masir runs with Resana Core; the command menu then also asks Resana Copilot. */
  copilot?: ReturnType<typeof copilotContext>;
  copilotBase?: string | null;
  children: ReactNode;
}) {
  const t = useTranslations("shell");
  const locale = useLocale();
  const pathname = usePathname();
  const entry = copilot ?? (copilotBase ? { url: copilotBase, signedIn: true } : null);
  const assistant = useAssistantLauncher(copilot?.org);
  const router = useRouter();
  const nav: NavSection[] = [
    {
      title: t("explore"),
      items: [
        { href: "/roles", label: t("roles"), icon: <Signpost /> },
        { href: "/resources", label: t("resources"), icon: <BookOpen /> },
        { href: "/practice", label: t("practice"), icon: <Code2 /> },
      ],
    },
    {
      title: t("mine"),
      items: [
        { href: "/goals", label: t("goals"), icon: <Target /> },
        { href: "/week", label: t("week"), icon: <CalendarDays /> },
        { href: "/month", label: t("month"), icon: <CalendarCheck /> },
        { href: "/review", label: t("review"), icon: <Layers /> },
        { href: "/skills", label: t("skills"), icon: <Puzzle /> },
        { href: "/evidence", label: t("evidence"), icon: <FileCheck2 /> },
        { href: "/saved", label: t("saved"), icon: <Bookmark /> },
      ],
    },
    {
      title: t("together"),
      items: [
        { href: "/study-groups", label: t("study"), icon: <UsersRound /> },
        { href: "/cohorts", label: t("cohorts"), icon: <Users /> },
        ...(access.admin ? [{ href: "/programs", label: t("programs"), icon: <Building2 /> }] : []),
      ],
    },
    {
      title: t("settings"),
      items: [
        { href: "/reminders", label: t("reminders"), icon: <Bell /> },
        { href: "/account", label: t("account"), icon: <UserRound /> },
      ],
    },
  ];
  if (access.staff) {
    nav.push({ title: t("staff"), items: [{ href: "/staff", label: t("desk"), icon: <Wrench /> }] });
  }
  const pages = nav.flatMap((section) => section.items.map((item) => ({ href: item.href, label: item.label })));
  return (
    <>
      <AppShell
        brand={brand}
        drawerBrand={drawerBrand}
        nav={nav}
        pathname={pathname}
        linkComponent={ShellLink}
        navLabel={t("navigation")}
        topbarStart={<CommandField locale={locale} copilot={Boolean(copilot)} product="masir" pathname={pathname} />}
        copilot={
          entry
            ? {
                href: launcherHref(entry, locale, pathname),
                label: copilotLabel(locale),
                onOpen: assistant.open,
              }
            : undefined
        }
        topbarEnd={
          <>
            <CommandField locale={locale} copilot={Boolean(copilot)} compact />
            <FeatureMenu />
            <LocaleSwitcher
              options={[
                { locale: "fa", href: pathname === "/" ? "/" : pathname },
                { locale: "en", href: `/en${pathname === "/" ? "" : pathname}` },
              ]}
            />
            <ThemeToggle />
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="icon">
                  <span className="sr-only">{t("account")}</span>
                  <span aria-hidden>
                    <Avatar name={userName} size="sm" />
                  </span>
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent collisionPadding={8} className="max-w-[min(22rem,calc(100vw-1.5rem))]">
                <DropdownMenuLabel dir="auto" className="whitespace-normal wrap-anywhere">{userName}</DropdownMenuLabel>
                <DropdownMenuSeparator />
                <form action="/api/auth/logout" method="post">
                  <DropdownMenuItem asChild>
                    <button type="submit" className="min-h-[44px] w-full">
                      <LogOut /> {t("signOut")}
                    </button>
                  </DropdownMenuItem>
                </form>
              </DropdownMenuContent>
            </DropdownMenu>
          </>
        }
      >
        {children}
      </AppShell>
      {entry ? <AssistantLauncher {...assistant} context={entry} locale={locale} pathname={pathname} /> : null}
      <CommandPalette
        url={copilot?.url ?? null}
        org={copilot?.org ?? null}
        product="masir"
        pathname={pathname}
        locale={locale}
        links={pages}
        onNavigate={(href) => router.push(href as Parameters<typeof router.push>[0])}
      />
    </>
  );
}
