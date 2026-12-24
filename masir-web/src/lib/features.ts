import { BookOpen, CalendarDays, FileCheck2, Puzzle, Signpost, Target, Users } from "lucide-react";

export function features(fa: boolean) {
  return [
    {
      href: "/roles",
      Icon: Signpost,
      device: "campus" as const,
      label: fa ? "شغل‌ها" : "Job roles",
      instructions: fa
        ? "شغل‌ها را با نام، سطح یا دسته پیدا کنید. در صفحهٔ هر شغل می‌بینید چه مهارت‌هایی لازم است و چند درصد آگهی‌ها هر کدام را خواسته‌اند. اگر آگهی کافی نداشته باشیم، همین را می‌نویسیم و عددی نشان نمی‌دهیم."
        : "Find a role by name, level or category. Its page lists the skills it asks for and the share of job posts that ask for each. When there are too few posts the page says so and shows no number.",
    },
    {
      href: "/goals",
      Icon: Target,
      device: "goal" as const,
      label: fa ? "هدف‌های من" : "My goals",
      instructions: fa
        ? "شغل هدف را انتخاب کنید، بگویید هر مهارت را چقدر بلدید و در هفته چند ساعت وقت دارید. مسیر نشان می‌دهد چقدر آماده‌اید و چه مهارت‌هایی کم دارید."
        : "Set a target role, rate your skills and say how many hours a week you have. Masir shows how much of the role your skills cover and lists the gaps.",
    },
    {
      href: "/evidence",
      Icon: FileCheck2,
      device: "certificate" as const,
      label: fa ? "شواهد مهارت‌ها" : "Skill evidence",
      instructions: fa
        ? "با نام پروژه، مهارت و منبع جستجو کنید. پیوند کار خودتان را تغییر دهید. برای تغییر نشان به محصول صادرکننده بروید."
        : "Find work by project, skill and source. Correct a project link here. Visit the issuer to change a badge.",
    },
    {
      href: "/skills",
      Icon: Puzzle,
      device: "controls" as const,
      label: fa ? "مهارت‌های من" : "My skills",
      instructions: fa
        ? "برای هر مهارت جمله‌ای را انتخاب کنید که دربارهٔ شما درست است. مهارت‌های پروفایل رسانا هم پیشنهاد می‌شود، اما تا سطحش را نگویید ثبت نمی‌شود."
        : "For each skill choose the statement that is true for you. Skills from your Resana profile are suggested, and are only recorded once you rate them.",
    },
    {
      href: "/week",
      Icon: CalendarDays,
      device: "calendar" as const,
      label: fa ? "برنامهٔ هفته" : "Weekly plan",
      instructions: fa
        ? "هفته از شنبه شروع می‌شود. کارهای انجام‌شده را علامت بزنید، هفتهٔ شلوغ را سبک کنید و آخر هفته بگویید چطور گذشت."
        : "The week starts on Saturday. Tick what you finished, lighten a busy week and say at the end how it went.",
    },
    {
      href: "/resources",
      Icon: BookOpen,
      device: "learning" as const,
      label: fa ? "منابع یادگیری" : "Learning resources",
      instructions: fa
        ? "دوره‌ها را با سایت، قیمت، مدت و سطح فیلتر کنید و تا سه دوره را با هم مقایسه کنید. هر دوره را می‌توانید شروع کنید، ذخیره کنید یا به یک گام از نقشهٔ راه اضافه کنید."
        : "Narrow courses by site, price, length and level, and put up to three side by side. Start a course, save it or add it to a step of your roadmap.",
    },
    {
      href: "/cohorts",
      Icon: Users,
      device: "people" as const,
      label: fa ? "گروه‌ها" : "Cohorts",
      instructions: fa
        ? "با کد سازمان یا دانشگاه عضو یک گروه شوید. سازمان فقط آمار گروه‌های ده نفر به بالا را می‌بیند و برای دیدن پیشرفت خود شما باید جداگانه اجازه بدهید."
        : "Join a cohort with a code from your organisation or university. It sees totals of ten or more people. Seeing your own progress needs your separate consent.",
    },
  ] as const;
}
