import { ArrowLeft, CalendarDays, Plus, Puzzle, Route, Signpost } from "lucide-react";
import { Link } from "@/i18n/navigation";

export function ProductGuide({ fa }: { fa: boolean }) {
  const steps = [
    {
      Icon: Signpost,
      title: fa ? "شغل هدفتان را انتخاب کنید" : "Choose a target role",
      description: fa
        ? "برای هر شغل می‌بینید چه مهارت‌هایی و در چه سطحی لازم است. اینکه هر مهارت در چند درصد آگهی‌ها آمده، فقط وقتی نشان داده می‌شود که آگهی کافی داشته باشیم."
        : "See the required and optional skills for a role. When enough job postings are available, you can also see how often employers ask for each skill.",
    },
    {
      Icon: Puzzle,
      title: fa ? "بگویید هر مهارت را چقدر بلدید" : "Rate your skills",
      description: fa
        ? "برای هر مهارت یکی از پنج جملهٔ «می‌توانم…» را انتخاب کنید. مسیر مهارت‌هایی را که کم دارید به ترتیب اهمیت می‌چیند و دلیل هر کدام را می‌نویسد."
        : "Pick the statement that best describes what you can do. Masir ranks the skills you need to practise and explains each recommendation.",
    },
    {
      Icon: Route,
      title: fa ? "نقشهٔ راه بسازید" : "Make a roadmap",
      description: fa
        ? "هر گام بعد از پیش‌نیازهایش می‌آید و منبع و پروژهٔ تمرینی دارد. می‌توانید ترتیب، عنوان و زمان گام‌ها را عوض کنید."
        : "Each milestone includes learning resources and a practice project. Start with the prerequisites, then adjust the order and time estimates to suit you.",
    },
    {
      Icon: CalendarDays,
      title: fa ? "هفته‌به‌هفته پیش بروید" : "Go week by week",
      description: fa
        ? "کارهای هر هفته به اندازهٔ وقت شماست. هفتهٔ امتحان یا سفر را سبک کنید تا بقیهٔ برنامه جلو برود."
        : "Each week holds as much as your hours allow. Lighten an exam or travel week and the plan moves with it.",
    },
  ];
  return (
    <section className="product-guide" aria-labelledby="guide-title">
      <div>
        <h2 id="guide-title">{fa ? "از شغلی که می‌خواهید تا برنامهٔ هفته" : "How Masir builds your plan"}</h2>
        <p>
          {fa
            ? "شغل‌ها و منابع را بدون ورود می‌بینید. برای انتخاب هدف با حساب رسانا وارد شوید."
            : "Roles and resources are open to everybody. Sign in with Resana to set a goal."}
        </p>
        <Link href="/roles">
          {fa ? "دیدن شغل‌ها" : "See the roles"}
          <ArrowLeft aria-hidden className="size-5 ltr:rotate-180" />
        </Link>
      </div>
      <div>
        {steps.map(({ Icon, title, description }, index) => (
          <details key={title} open={index === 0}>
            <summary>
              <Icon aria-hidden />
              {title}
              <Plus aria-hidden />
            </summary>
            <p>{description}</p>
          </details>
        ))}
      </div>
    </section>
  );
}
