import { Card } from "@resana/ui/card";
import { EmptyState } from "@resana/ui/empty-state";
import { PageHeader } from "@resana/ui/page-header";
import { CalendarPlus, KeyRound, LogIn, LogOut, Plus, UsersRound, X } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { ActionButton, ActionForm, SubmitButton } from "@/components/action-form";
import { DateField, TextField } from "@/components/form-field";
import { GroupCodes, NewStudyGroup, RenewCode } from "@/components/group-code";
import { Disclosure, Section } from "@/components/parts";
import { OpenResource } from "@/components/resource-row";
import { api } from "@/lib/api/client";
import { unwrap } from "@/lib/api/server";
import { BRAND_ID } from "@/lib/constants";
import { formatter } from "@/lib/format";
import { addTask, addTopic, joinStudyGroup, leaveStudyGroup, removeTopic } from "@/lib/mutations";
import { pageLocale, titled } from "@/lib/page";
import { thisWeek, weekOf } from "@/lib/week";

export const generateMetadata = titled("study");

/** People who learn together share a plan here. Nobody sees what another one finished. */
export default async function StudyGroupsPage({ params }: { params: Promise<{ locale: string }> }) {
  const locale = await pageLocale(params);
  const t = await getTranslations("study");
  const f = formatter(locale);
  const client = await api();
  const [groups, { goals }] = await Promise.all([client.GET("/api/v1/me/study-groups").then(unwrap), client.GET("/api/v1/goals").then(unwrap)]);
  const goal = goals.find((one) => one.status === "active");
  const now = thisWeek();
  return (
    <GroupCodes organizers={groups.filter((group) => group.organiser).map((group) => group.id)}>
      <PageHeader title={t("title")} description={t("description")} />
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
        <div className="grid gap-5 max-lg:order-2">
          {groups.length ? (
            groups.map((group) => (
              <Section icon={UsersRound}
                key={group.id}
                title={<bdi>{group.name}</bdi>}
                description={t("members", { n: f.number(group.members), all: f.number(group.capacity) })}
                actions={
                  <ActionButton
                    action={leaveStudyGroup}
                    fields={{ group_id: group.id }}
                    variant="danger-ghost"
                    size="sm"
                    success={t("left")}
                    confirm={{ title: t("leave"), description: group.members > 1 ? t("leaveBody") : t("leaveLast"), label: t("leave"), tone: "danger" }}
                  >
                    <LogOut aria-hidden /> {t("leave")}
                  </ActionButton>
                }
              >
                {group.topics.length ? (
                  <ul className="divide-y divide-line">
                    {group.topics.map((topic) => {
                      const week = weekOf(topic.due_on);
                      const open = goal && (week.year > now.year || (week.year === now.year && week.week >= now.week));
                      return (
                        <li key={topic.id} className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0">
                          <span className="grid min-w-0 gap-1">
                            <bdi className="font-medium">{topic.title}</bdi>
                            <span className="text-sm text-muted">{t("until", { date: f.date(topic.due_on) })}</span>
                          </span>
                          <span className="flex flex-wrap items-center gap-2">
                            {topic.url ? <OpenResource url={topic.url} /> : null}
                            {open ? (
                              <ActionButton
                                action={addTask}
                                fields={{ year: String(week.year), week: String(week.week), goal_id: goal.id, title: topic.title, estimated_hours: "1" }}
                                variant="outline"
                                size="sm"
                                success={t("inMyWeek")}
                              >
                                <CalendarPlus aria-hidden /> {t("toMyWeek")}
                              </ActionButton>
                            ) : null}
                            <ActionButton
                              action={removeTopic}
                              fields={{ group_id: group.id, topic_id: topic.id }}
                              variant="ghost"
                              size="icon"
                              aria-label={t("removeTopic", { title: topic.title })}
                              success={t("topicRemoved")}
                            >
                              <X aria-hidden />
                            </ActionButton>
                          </span>
                        </li>
                      );
                    })}
                  </ul>
                ) : (
                  <p className="text-sm text-muted">{t("noTopics")}</p>
                )}
                <Disclosure title={t("addTopic")}>
                  <ActionForm action={addTopic} success={t("topicAdded")} reset className="grid gap-4 sm:grid-cols-2">
                    <input type="hidden" name="group_id" value={group.id} />
                    <TextField name="title" label={t("topic")} required minLength={2} maxLength={200} />
                    <DateField name="due_on" label={t("day")} />
                    <TextField name="url" type="url" dir="ltr" label={t("url")} hint={t("optional")} placeholder="https://" maxLength={1000} className="sm:col-span-2" />
                    <SubmitButton variant="outline" className="justify-self-start">
                      <Plus aria-hidden /> {t("addTopic")}
                    </SubmitButton>
                  </ActionForm>
                </Disclosure>
                {group.organiser ? <RenewCode group={group.id} /> : null}
              </Section>
            ))
          ) : (
            <Card>
              <EmptyState art="people" product={BRAND_ID} locale={f.locale} title={t("empty")} description={t("emptyBody")} />
            </Card>
          )}
        </div>
        <div className="grid gap-5">
          <Section icon={KeyRound} title={t("join")}>
            <ActionForm action={joinStudyGroup} success={t("joined")} reset className="grid gap-3">
              <TextField name="code" label={t("code")} required dir="ltr" minLength={4} maxLength={40} autoComplete="off" />
              <SubmitButton variant="outline" className="justify-self-start">
                <LogIn aria-hidden /> {t("joinButton")}
              </SubmitButton>
            </ActionForm>
          </Section>
          <Section icon={Plus} title={t("new")} description={t("newBody")}>
            <NewStudyGroup />
          </Section>
        </div>
      </div>
    </GroupCodes>
  );
}
