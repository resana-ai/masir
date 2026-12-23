"use client";

import { IsoFigure, type IsoStep } from "@resana/ui/iso";
import { renderScene, VIEW } from "@resana/ui/iso/engine";
import {
  ArrowLeft, Bell, Bookmark, BookOpen, CalendarDays, ChartColumn, Clock, Flag, FolderCode, KeyRound, ListChecks, MessageSquare, Moon, Puzzle, Route,
  ShieldCheck, Signpost, Star, Target, UserRound, Users,
} from "lucide-react";
import { useLocale } from "next-intl";
import type { ComponentProps } from "react";
import { Link, usePathname } from "@/i18n/navigation";
import { type SceneName, scenes } from "./scenes";

type Text = readonly [en: string, fa: string];
type Entry = { id: string; icon: IsoStep["icon"]; label: Text; description: Text; href: string };

const entries: Record<SceneName, readonly Entry[]> = {
  home: [
    { id: "goal", icon: Flag, label: ["Target role", "شغل هدف"], description: ["Choose the job you want to be ready for.", "شغلی را انتخاب کنید که می‌خواهید برایش آماده شوید."], href: "/roles" },
    { id: "skills", icon: Puzzle, label: ["My skills", "مهارت‌های من"], description: ["Compare your current skills with the requirements for this role.", "مهارت‌های فعلی‌تان را با نیازهای این شغل مقایسه کنید."], href: "/skills" },
    { id: "path", icon: Route, label: ["Roadmap", "نقشهٔ راه"], description: ["Explore learning resources and a practice project for each milestone.", "برای هر گام منابع یادگیری و یک پروژهٔ تمرینی ببینید."], href: "/goals" },
    { id: "week", icon: CalendarDays, label: ["This week", "برنامهٔ هفته"], description: ["Choose how many hours to practise in the week starting Saturday.", "مشخص کنید از شنبه چند ساعت برای تمرین وقت دارید."], href: "/week" },
  ],
  roles: [
    { id: "roles", icon: Signpost, label: ["My goals", "هدف‌های من"], description: ["", ""], href: "/goals" },
    { id: "needs", icon: ListChecks, label: ["My skills", "مهارت‌های من"], description: ["", ""], href: "/skills" },
    { id: "market", icon: ChartColumn, label: ["How do we calculate?", "چطور حساب می‌کنیم؟"], description: ["", ""], href: "/methodology" },
    { id: "you", icon: UserRound, label: ["My account", "حساب من"], description: ["", ""], href: "/account" },
  ],
  goals: [
    { id: "target", icon: Target, label: ["Choose a role", "انتخاب شغل"], description: ["", ""], href: "/roles" },
    { id: "ready", icon: Puzzle, label: ["My skills", "مهارت‌های من"], description: ["", ""], href: "/skills" },
    { id: "hours", icon: Clock, label: ["This week", "برنامهٔ هفته"], description: ["", ""], href: "/week" },
    { id: "next", icon: BookOpen, label: ["Learning resources", "منابع یادگیری"], description: ["", ""], href: "/resources" },
  ],
  skills: [
    { id: "mine", icon: Puzzle, label: ["My goals", "هدف‌های من"], description: ["", ""], href: "/goals" },
    { id: "missing", icon: BookOpen, label: ["Learning resources", "منابع یادگیری"], description: ["", ""], href: "/resources" },
    { id: "proof", icon: ShieldCheck, label: ["Skill evidence", "شواهد مهارت‌ها"], description: ["Review projects and update links.", "پروژه‌ها را ببینید و پیوندها را اصلاح کنید."], href: "/evidence" },
    { id: "level", icon: Signpost, label: ["Job roles", "شغل‌ها"], description: ["", ""], href: "/roles" },
  ],
  roadmap: [
    { id: "stops", icon: CalendarDays, label: ["This week", "برنامهٔ هفته"], description: ["", ""], href: "/week" },
    { id: "books", icon: Bookmark, label: ["Saved resources", "منابع ذخیره‌شده"], description: ["", ""], href: "/saved" },
    { id: "project", icon: FolderCode, label: ["My skills", "مهارت‌های من"], description: ["", ""], href: "/skills" },
    { id: "finish", icon: Flag, label: ["My goals", "هدف‌های من"], description: ["", ""], href: "/goals" },
  ],
  week: [
    { id: "days", icon: Route, label: ["My goals", "هدف‌های من"], description: ["", ""], href: "/goals" },
    { id: "busy", icon: Bell, label: ["Reminders", "یادآوری‌ها"], description: ["", ""], href: "/reminders" },
    { id: "review", icon: BookOpen, label: ["Learning resources", "منابع یادگیری"], description: ["", ""], href: "/resources" },
  ],
  library: [
    { id: "shelf", icon: BookOpen, label: ["All resources", "همهٔ منابع"], description: ["", ""], href: "/resources" },
    { id: "rating", icon: Star, label: ["Where does the order come from?", "ترتیب منابع از کجا می‌آید؟"], description: ["", ""], href: "/methodology" },
    { id: "saved", icon: Bookmark, label: ["Saved", "ذخیره‌شده‌ها"], description: ["", ""], href: "/saved" },
    { id: "learn", icon: CalendarDays, label: ["This week", "برنامهٔ هفته"], description: ["", ""], href: "/week" },
  ],
  cohorts: [
    { id: "people", icon: Users, label: ["My cohorts", "گروه‌های من"], description: ["", ""], href: "/cohorts#my-cohorts" },
    { id: "code", icon: KeyRound, label: ["Join with a code", "عضویت با کد"], description: ["", ""], href: "/cohorts#join-cohort" },
    { id: "totals", icon: Target, label: ["My goals", "هدف‌های من"], description: ["", ""], href: "/goals" },
    { id: "private", icon: ShieldCheck, label: ["My information", "اطلاعات من"], description: ["", ""], href: "/account" },
  ],
  reminders: [
    { id: "bell", icon: Bell, label: ["This week", "برنامهٔ هفته"], description: ["", ""], href: "/week" },
    { id: "quiet", icon: Moon, label: ["My account", "حساب من"], description: ["", ""], href: "/account" },
    { id: "calendar", icon: CalendarDays, label: ["My goals", "هدف‌های من"], description: ["", ""], href: "/goals" },
    { id: "message", icon: MessageSquare, label: ["My cohorts", "گروه‌های من"], description: ["", ""], href: "/cohorts" },
  ],
};

/** The scene of a section. Its pieces answer to the pointer; its buttons lead to the pages they show. */
const evidenceSteps: Entry[] = [
  { id: "mine", icon: Puzzle, label: ["Rate a skill", "ارزیابی مهارت"], description: ["Update your level.", "سطح مهارت خود را به‌روز کنید."], href: "/skills" },
  { id: "missing", icon: FolderCode, label: ["My projects", "پروژه‌های من"], description: ["Find completed milestones.", "گام‌های تمام‌شده را پیدا کنید."], href: "/evidence?source=milestone" },
  { id: "proof", icon: ShieldCheck, label: ["Connections", "اتصال‌ها"], description: ["Manage evidence sources.", "منابع شواهد را مدیریت کنید."], href: "/account" },
  { id: "level", icon: CalendarDays, label: ["Monthly report", "گزارش ماهانه"], description: ["Check shared work.", "کارهای به‌اشتراک‌گذاشته را ببینید."], href: "/month" },
];

export function ProductFigure({ panel = false, scene = "home", evidence = false }: { panel?: boolean; scene?: SceneName; evidence?: boolean }) {
  const fa = useLocale() === "fa";
  const here = usePathname();
  const pick = (text: Text) => text[fa ? 1 : 0];
  return (
    <IsoFigure
      scene={scenes[scene]}
      size={panel ? "panel" : "hero"}
      label={fa ? "تصویر تعاملی" : "Interactive picture"}
      steps={(scene === "skills" && evidence ? evidenceSteps : entries[scene]).map((entry) => ({
        ...entry,
        label: pick(entry.label),
        description: pick(entry.description),
      }))}
      renderLink={(step) => {
        const content = (
          <>
            <step.icon aria-hidden className="size-4" />
            {step.label}
            <ArrowLeft aria-hidden className="size-4 ltr:rotate-180" />
          </>
        );
        // A native fragment preserves current filters and unsaved fields.
        return step.href?.startsWith(`${here}#`) ? (
          <a className="product-step" href={step.href.slice(here.length)}>{content}</a>
        ) : (
          <Link className="product-step" href={step.href as ComponentProps<typeof Link>["href"]}>{content}</Link>
        );
      }}
    />
  );
}

/** The same scene as a still picture. */
export function ProductScene({ className = "", scene = "home" }: { className?: string; scene?: SceneName }) {
  return <svg aria-hidden className={`iso-scene ${className}`} viewBox={`0 0 ${VIEW[0]} ${VIEW[1]}`} dangerouslySetInnerHTML={{ __html: renderScene(scenes[scene]) }} />;
}
