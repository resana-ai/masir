# مسیر · رابط‌ها

[معرفی](index.md) · [امکانات](features.md) · [دستیار و عامل‌ها](agents.md) · **رابط‌ها** · [راه‌اندازی](deployment.md) · [English](../en/interfaces.md)

برای یک فاصلهٔ مشخص در تجربه راهنما پیدا کنید. پس از بررسی متن و شواهد، کار تکمیل‌شده را به سوابق ویترین اضافه کنید.

<p align="center"><img src="../figures/connections.svg" alt="اتصال و تبادل رویداد" width="496"></p>

برای هر درخواست از نشانی سرویس همان محیط و توکن مختص مخاطب آن استفاده کنید. الگوی مسیر را با شناسهٔ پروندهٔ مجاز پر کنید. روش، پارامترها و پاسخ را در مرجع تعاملی بخوانید.

[مرجع تعاملی](../../../masir-web/public/reference/index.html) · [اتصال‌ها](../../explore.html?lang=fa#connections) · [فیلتر ابزارها](../../explore.html?lang=fa#tools)

## دامنه‌های دسترسی

خط تیره یعنی این ویژگی در شرح عمومی آن دامنه ثبت نشده است. مجوز مؤثر را در نشست جاری بررسی کنید.

| دامنه | کاربرد | دستیار | فقط کارکنان |
| --- | --- | --- | --- |
| `masir.roles:read` | دیدن شغل‌ها و آمار بازار کار | بله | — |
| `masir.goals:read` | دیدن هدف‌ها، مهارت‌های کم و نقشه‌های راه شما | بله | — |
| `masir.goals:write` | ساخت برنامه و ثبت پیشرفت | بله | — |
| `masir.resources:write` | امتیاز دادن به منابع یادگیری و گزارش لینک خراب | بله | — |
| `masir.settings:write` | تغییر یادآوری‌ها و تنظیمات اطلاعات شما | بله | — |
| `masir.org:read` | دیدن پیشرفت گروه‌های سازمان | بله | — |
| `masir.ops:read` | دیدن گزارش لینک‌ها و بررسی ترتیب منابع | — | بله |
| `masir.ops:write` | رسیدگی به گزارش‌ها و بررسی ترتیب منابع | — | بله |

## ابزارهای MCP

<p align="center"><img src="../figures/tools.svg" alt="گردش کار و ابزارها" width="496"></p>

ردیف‌ها کلاس هر ابزار را نشان می‌دهند. برای هر تغییر ابتدا سیاست همان ابزار و مراحل تأیید را بخوانید.

| ابزار | نوع | نیاز به فعال‌سازی در مرجع |
| --- | --- | --- |
| `masir.change_cohort_sharing` | `critical` | خیر |
| `masir.close_cohort` | `critical` | خیر |
| `masir.create_cohort` | `critical` | خیر |
| `masir.create_study_group` | `critical` | خیر |
| `masir.delete_goal` | `critical` | خیر |
| `masir.delete_my_data` | `critical` | خیر |
| `masir.export_my_data` | `critical` | خیر |
| `masir.join_cohort` | `critical` | خیر |
| `masir.join_study_group` | `critical` | خیر |
| `masir.remove_card` | `critical` | خیر |
| `masir.remove_library_item` | `critical` | خیر |
| `masir.renew_study_group_code` | `critical` | خیر |
| `masir.set_connection` | `critical` | خیر |
| `masir.share_month` | `critical` | خیر |
| `masir.turn_off_calendar_link` | `critical` | خیر |
| `masir.activate_roadmap` | `outward` | خیر |
| `masir.add_group_topic` | `outward` | خیر |
| `masir.complete_milestone` | `outward` | خیر |
| `masir.decide_plan_change` | `outward` | خیر |
| `masir.leave_cohort` | `outward` | خیر |
| `masir.leave_study_group` | `outward` | خیر |
| `masir.rate_course` | `outward` | خیر |
| `masir.remove_group_topic` | `outward` | خیر |
| `masir.report_broken_course` | `outward` | خیر |
| `masir.stop_sharing_month` | `outward` | خیر |
| `masir.check_plan_pace` | `read` | خیر |
| `masir.compare_career_paths` | `read` | خیر |
| `masir.compare_courses` | `read` | خیر |
| `masir.draft_cards` | `read` | خیر |
| `masir.find_course_alternatives` | `read` | خیر |
| `masir.find_courses` | `read` | خیر |
| `masir.find_exercises` | `read` | خیر |
| `masir.get_cohort_progress` | `read` | خیر |
| `masir.get_course` | `read` | خیر |
| `masir.get_goal` | `read` | خیر |
| `masir.get_goal_opportunities` | `read` | خیر |
| `masir.get_labour_market` | `read` | خیر |
| `masir.get_library_item` | `read` | خیر |
| `masir.get_market_demand` | `read` | خیر |
| `masir.get_month_review` | `read` | خیر |
| `masir.get_my_account` | `read` | خیر |
| `masir.get_my_limits` | `read` | خیر |
| `masir.get_my_plan` | `read` | خیر |
| `masir.get_next_steps` | `read` | خیر |
| `masir.get_readiness` | `read` | خیر |
| `masir.get_readiness_history` | `read` | خیر |
| `masir.get_reminder_settings` | `read` | خیر |
| `masir.get_roadmap` | `read` | خیر |
| `masir.get_roadmap_job` | `read` | خیر |
| `masir.get_role` | `read` | خیر |
| `masir.get_skill_gaps` | `read` | خیر |
| `masir.get_skill_levels` | `read` | خیر |
| `masir.list_busy_weeks` | `read` | خیر |
| `masir.list_cohort_members` | `read` | خیر |
| `masir.list_connections` | `read` | خیر |
| `masir.list_course_sites` | `read` | خیر |
| `masir.list_due_cards` | `read` | خیر |
| `masir.list_goals` | `read` | خیر |
| `masir.list_item_cards` | `read` | خیر |
| `masir.list_my_cohorts` | `read` | خیر |
| `masir.list_my_library` | `read` | خیر |
| `masir.list_my_skills` | `read` | خیر |
| `masir.list_organization_cohorts` | `read` | خیر |
| `masir.list_plan_changes` | `read` | خیر |
| `masir.list_roadmaps` | `read` | خیر |
| `masir.list_role_openings` | `read` | خیر |
| `masir.list_roles` | `read` | خیر |
| `masir.list_saved_courses` | `read` | خیر |
| `masir.list_skill_evidence` | `read` | خیر |
| `masir.list_step_courses` | `read` | خیر |
| `masir.list_step_exercises` | `read` | خیر |
| `masir.list_study_groups` | `read` | خیر |
| `masir.read_course_link` | `read` | خیر |
| `masir.search_records` | `read` | خیر |
| `masir.search_skills` | `read` | خیر |
| `masir.suggest_skills_from_profile` | `read` | خیر |
| `masir.add_card` | `write` | خیر |
| `masir.add_course_to_plan` | `write` | خیر |
| `masir.add_library_item` | `write` | خیر |
| `masir.add_step_exercise` | `write` | خیر |
| `masir.add_weekly_task` | `write` | خیر |
| `masir.answer_card` | `write` | خیر |
| `masir.cancel_roadmap_job` | `write` | خیر |
| `masir.create_career_plan` | `write` | خیر |
| `masir.log_progress` | `write` | خیر |
| `masir.make_roadmap` | `write` | خیر |
| `masir.mark_step_exercise` | `write` | خیر |
| `masir.move_milestone` | `write` | خیر |
| `masir.rate_my_skills` | `write` | خیر |
| `masir.reflect_on_week` | `write` | خیر |
| `masir.remove_course_from_step` | `write` | خیر |
| `masir.remove_my_skill` | `write` | خیر |
| `masir.remove_step_exercise` | `write` | خیر |
| `masir.remove_weekly_task` | `write` | خیر |
| `masir.save_course` | `write` | خیر |
| `masir.save_project_work` | `write` | خیر |
| `masir.start_course` | `write` | خیر |
| `masir.update_goal` | `write` | خیر |
| `masir.update_library_item` | `write` | خیر |
| `masir.update_milestone` | `write` | خیر |
| `masir.update_reminder_settings` | `write` | خیر |

## رویدادها

| مسیر | نام‌های ثبت‌شده |
| --- | --- |
| انتشار | `masir.roadmap.created`, `masir.milestone.completed`, `masir.goal.readiness_reached` |
| مصرف | `core.dsr.requested`, `core.user.deleted`, `core.consent.revoked`, `core.entitlement.changed`, `tavan.badge.issued`, `tavan.badge.revoked`, `tajrobe.session.completed`, `sohbat.practice.completed`, `jaryan.alert.matched` |
| وب‌هوک | — |

پیش از تکرار تحویل، شناسهٔ رویداد و وضعیت مقصد را با هم ببینید. مشخصات یک رویداد به معنای وجود اتصال فعال در محیط شما نیست.

## عملیات HTTP

| روش | مسیر | عنوان در قرارداد |
| --- | --- | --- |
| `GET` | `/` | Root |
| `GET` | `/api/v1/calendar/feed/{token}.ics` | Get Calendar Feed |
| `GET` | `/api/v1/course-sources` | Course Sources |
| `GET` | `/api/v1/exercises` | List Exercises |
| `GET` | `/api/v1/goals` | List Goals |
| `POST` | `/api/v1/goals` | Create Goal |
| `GET` | `/api/v1/goals/compare` | Compare Paths |
| `GET` | `/api/v1/goals/milestone-offer` | Get Milestone Offer |
| `DELETE` | `/api/v1/goals/{goal_id}` | Delete Goal |
| `GET` | `/api/v1/goals/{goal_id}` | Get Goal |
| `PATCH` | `/api/v1/goals/{goal_id}` | Update Goal |
| `GET` | `/api/v1/goals/{goal_id}/busy-periods` | List Busy Periods |
| `GET` | `/api/v1/goals/{goal_id}/gaps` | Get Goal Gaps |
| `GET` | `/api/v1/goals/{goal_id}/opportunities` | Get Goal Opportunities |
| `GET` | `/api/v1/goals/{goal_id}/plan-changes` | List Plan Changes |
| `POST` | `/api/v1/goals/{goal_id}/plan-changes/calendar` | Check Calendar |
| `GET` | `/api/v1/goals/{goal_id}/readiness` | Get Goal Readiness |
| `GET` | `/api/v1/goals/{goal_id}/readiness/history` | Get Goal Readiness History |
| `GET` | `/api/v1/jobs/{job_id}` | Get Job |
| `POST` | `/api/v1/jobs/{job_id}/cancel` | Cancel Job |
| `GET` | `/api/v1/labour-market` | Labour Market |
| `DELETE` | `/api/v1/me` | Delete My Data |
| `GET` | `/api/v1/me` | Get Me |
| `DELETE` | `/api/v1/me/calendar-feed` | Revoke Calendar Feed |
| `POST` | `/api/v1/me/calendar-feed` | Create Calendar Feed |
| `GET` | `/api/v1/me/calendar.ics` | Download Calendar |
| `GET` | `/api/v1/me/cards` | List Due Cards |
| `DELETE` | `/api/v1/me/cards/{card_id}` | Remove Card |
| `POST` | `/api/v1/me/cards/{card_id}/answer` | Answer Card |
| `GET` | `/api/v1/me/cohorts` | List My Cohorts |
| `DELETE` | `/api/v1/me/cohorts/{cohort_id}` | Leave Cohort |
| `PATCH` | `/api/v1/me/cohorts/{cohort_id}` | Change Sharing |
| `GET` | `/api/v1/me/cohorts/{cohort_id}/sharing-preview` | Preview Sharing |
| `GET` | `/api/v1/me/connections` | List Connections |
| `PUT` | `/api/v1/me/connections/{kind}` | Set Connection |
| `GET` | `/api/v1/me/evidence` | List Evidence |
| `GET` | `/api/v1/me/evidence/history` | Evidence History |
| `PUT` | `/api/v1/me/evidence/{entry_id}/link` | Replace Evidence Link |
| `GET` | `/api/v1/me/export` | Export My Data |
| `GET` | `/api/v1/me/library` | List Library |
| `POST` | `/api/v1/me/library` | Add Library Item |
| `POST` | `/api/v1/me/library/read-link` | Read Link |
| `GET` | `/api/v1/me/library/searches` | List Course Searches |
| `POST` | `/api/v1/me/library/searches` | Keep Course Search |
| `DELETE` | `/api/v1/me/library/searches/{search_id}` | Forget Course Search |
| `POST` | `/api/v1/me/library/start` | Start Course |
| `DELETE` | `/api/v1/me/library/{item_id}` | Remove Library Item |
| `GET` | `/api/v1/me/library/{item_id}` | Get Library Item |
| `PATCH` | `/api/v1/me/library/{item_id}` | Update Library Item |
| `GET` | `/api/v1/me/library/{item_id}/cards` | List Item Cards |
| `POST` | `/api/v1/me/library/{item_id}/cards` | Add Card |
| `POST` | `/api/v1/me/library/{item_id}/cards/draft` | Draft Cards |
| `GET` | `/api/v1/me/months/{year}/{month}` | Get Month |
| `DELETE` | `/api/v1/me/months/{year}/{month}/share` | Stop Sharing Month |
| `POST` | `/api/v1/me/months/{year}/{month}/share` | Share Month |
| `GET` | `/api/v1/me/quota` | Get My Quota |
| `GET` | `/api/v1/me/readiness` | Get My Readiness |
| `GET` | `/api/v1/me/resources` | List Saved Resources |
| `GET` | `/api/v1/me/settings/notifications` | Get Notification Settings |
| `PUT` | `/api/v1/me/settings/notifications` | Update Notification Settings |
| `POST` | `/api/v1/me/settings/notifications/pause` | Pause Notifications |
| `POST` | `/api/v1/me/settings/notifications/resume` | Resume Notifications |
| `GET` | `/api/v1/me/skills` | List My Skills |
| `POST` | `/api/v1/me/skills` | Submit My Skills |
| `POST` | `/api/v1/me/skills/import-profile` | Import From Profile |
| `DELETE` | `/api/v1/me/skills/{skill_id}` | Delete My Skill |
| `GET` | `/api/v1/me/study-groups` | List Study Groups |
| `POST` | `/api/v1/me/study-groups` | Create Study Group |
| `POST` | `/api/v1/me/study-groups/join` | Join Study Group |
| `POST` | `/api/v1/me/study-groups/{group_id}/code` | Renew Study Group Code |
| `DELETE` | `/api/v1/me/study-groups/{group_id}/membership` | Leave Study Group |
| `POST` | `/api/v1/me/study-groups/{group_id}/topics` | Add Topic |
| `DELETE` | `/api/v1/me/study-groups/{group_id}/topics/{topic_id}` | Remove Topic |
| `GET` | `/api/v1/me/subscription` | Get My Plan |
| `GET` | `/api/v1/milestones/{milestone_id}/courses` | Course Options |
| `POST` | `/api/v1/milestones/{milestone_id}/courses` | Choose Course |
| `DELETE` | `/api/v1/milestones/{milestone_id}/courses/{resource_id}` | Take Course Out |
| `GET` | `/api/v1/milestones/{milestone_id}/exercises` | List Practice |
| `POST` | `/api/v1/milestones/{milestone_id}/exercises` | Add Practice |
| `DELETE` | `/api/v1/milestones/{milestone_id}/exercises/{exercise_id}` | Remove Practice |
| `PATCH` | `/api/v1/milestones/{milestone_id}/exercises/{exercise_id}` | Mark Practice |
| `GET` | `/api/v1/ops/audits/counterfactual` | List Counterfactual Audits |
| `POST` | `/api/v1/ops/audits/run` | Run Counterfactual Audit |
| `POST` | `/api/v1/ops/demand/{role_id}/recompute` | Recompute Demand |
| `GET` | `/api/v1/ops/reports/broken-links` | List Broken Link Reports |
| `POST` | `/api/v1/ops/reports/broken-links/{report_id}/resolve` | Resolve Broken Link Report |
| `GET` | `/api/v1/ops/sources` | List Course Sources |
| `PUT` | `/api/v1/ops/sources/{key}` | Switch Course Source |
| `GET` | `/api/v1/org/cohorts` | List Cohorts |
| `POST` | `/api/v1/org/cohorts` | Create Cohort |
| `GET` | `/api/v1/org/cohorts/{cohort_id}/analytics` | Get Cohort Analytics |
| `POST` | `/api/v1/org/cohorts/{cohort_id}/close` | Close Cohort |
| `GET` | `/api/v1/org/cohorts/{cohort_id}/members` | List Sharing Members |
| `POST` | `/api/v1/org/join` | Join Cohort |
| `POST` | `/api/v1/plan-changes/{change_id}/decision` | Decide Plan Change |
| `PUT` | `/api/v1/practice-projects/{project_id}` | Save Project |
| `GET` | `/api/v1/resources` | List Resources |
| `GET` | `/api/v1/resources/compare` | Compare Resources |
| `GET` | `/api/v1/resources/{resource_id}` | Get Resource |
| `GET` | `/api/v1/resources/{resource_id}/alternatives` | Get Alternatives |
| `POST` | `/api/v1/resources/{resource_id}/rate` | Rate Resource |
| `POST` | `/api/v1/resources/{resource_id}/report-broken` | Report Broken Resource |
| `POST` | `/api/v1/resources/{resource_id}/save` | Save Resource |
| `GET` | `/api/v1/roadmaps` | List Roadmaps |
| `POST` | `/api/v1/roadmaps` | Create Roadmap |
| `GET` | `/api/v1/roadmaps/{roadmap_id}` | Get Roadmap |
| `POST` | `/api/v1/roadmaps/{roadmap_id}/activate` | Activate Roadmap |
| `POST` | `/api/v1/roadmaps/{roadmap_id}/milestones/swap` | Swap Milestones |
| `PUT` | `/api/v1/roadmaps/{roadmap_id}/milestones/{milestone_id}` | Update Milestone |
| `POST` | `/api/v1/roadmaps/{roadmap_id}/milestones/{milestone_id}/complete` | Complete Milestone |
| `GET` | `/api/v1/roles` | Get Roles |
| `GET` | `/api/v1/roles/{role_id}/market` | Get Role Market Demand |
| `GET` | `/api/v1/roles/{role_id}/openings` | Get Role Openings |
| `GET` | `/api/v1/roles/{slug}` | Get Role |
| `GET` | `/api/v1/shared-months/{token}` | Get Shared Month |
| `GET` | `/api/v1/skills` | Autocomplete Skills |
| `GET` | `/api/v1/skills/{skill_id}/assessment` | Get Skill Assessment |
| `GET` | `/api/v1/weekly-plans/adaptive-review` | Check Adaptive Review |
| `GET` | `/api/v1/weekly-plans/{year}/{week}` | Get Weekly Plan |
| `POST` | `/api/v1/weekly-plans/{year}/{week}/busy` | Mark Week Busy |
| `POST` | `/api/v1/weekly-plans/{year}/{week}/reflection` | Record Week Reflection |
| `POST` | `/api/v1/weekly-plans/{year}/{week}/tasks` | Add Own Task |
| `DELETE` | `/api/v1/weekly-plans/{year}/{week}/tasks/{task_id}` | Remove Own Task |
| `PATCH` | `/api/v1/weekly-plans/{year}/{week}/tasks/{task_id}` | Arrange Task |
| `POST` | `/api/v1/weekly-plans/{year}/{week}/tasks/{task_id}/complete` | Complete Weekly Task |
| `POST` | `/api/v1/weekly-plans/{year}/{week}/tasks/{task_id}/next-week` | Move Task To Next Week |
| `GET` | `/health` | Health |

[معرفی](index.md) · [امکانات](features.md) · [دستیار و عامل‌ها](agents.md) · **رابط‌ها** · [راه‌اندازی](deployment.md)
