# Masir · Interfaces

[Introduction](index.md) · [Features](features.md) · [AI agents](agents.md) · **Interfaces** · [Deployment](deployment.md) · [فارسی](../fa/interfaces.md)

Use Tajrobe to find a mentor for a specific gap. Completed work can inform a Vitrin fact after you check the wording and evidence.

<p align="center"><img src="../figures/connections.svg" alt="Service handoff and event delivery" width="496"></p>

Use the service base URL and audience-bound token for the target environment. Substitute identifiers from an authorized record. Inspect parameters, request fields and response types in the interactive reference before sending a request.

[Interactive reference](../../../masir-web/public/reference/index.html) · [Connections](../../explore.html?lang=en#connections) · [Filter tools](../../explore.html?lang=en#tools)

## Declared scopes

A dash means the public entry does not assert that flag. Verify effective permissions for the current session.

| Scope | Purpose | Assistant | Staff only |
| --- | --- | --- | --- |
| `masir.roles:read` | Read roles and market demand | Yes | — |
| `masir.goals:read` | Read your goals, gaps and roadmaps | Yes | — |
| `masir.goals:write` | Create plans and log progress | Yes | — |
| `masir.resources:write` | Rate and report learning resources | Yes | — |
| `masir.settings:write` | Change reminders and data settings | Yes | — |
| `masir.org:read` | See cohort progress of your organization | Yes | — |
| `masir.ops:read` | See resource reports and audits | — | Yes |
| `masir.ops:write` | Resolve reports and run audits | — | Yes |

## MCP tools

<p align="center"><img src="../figures/tools.svg" alt="Workflow, tools and verification" width="496"></p>

Each row names a tool and its declared class. Read the tool policy and approval steps before a change.

| Tool | Class | Activation indicated in the reference |
| --- | --- | --- |
| `masir.change_cohort_sharing` | `critical` | No |
| `masir.close_cohort` | `critical` | No |
| `masir.create_cohort` | `critical` | No |
| `masir.create_study_group` | `critical` | No |
| `masir.delete_goal` | `critical` | No |
| `masir.delete_my_data` | `critical` | No |
| `masir.export_my_data` | `critical` | No |
| `masir.join_cohort` | `critical` | No |
| `masir.join_study_group` | `critical` | No |
| `masir.remove_card` | `critical` | No |
| `masir.remove_library_item` | `critical` | No |
| `masir.renew_study_group_code` | `critical` | No |
| `masir.set_connection` | `critical` | No |
| `masir.share_month` | `critical` | No |
| `masir.turn_off_calendar_link` | `critical` | No |
| `masir.activate_roadmap` | `outward` | No |
| `masir.add_group_topic` | `outward` | No |
| `masir.complete_milestone` | `outward` | No |
| `masir.decide_plan_change` | `outward` | No |
| `masir.leave_cohort` | `outward` | No |
| `masir.leave_study_group` | `outward` | No |
| `masir.rate_course` | `outward` | No |
| `masir.remove_group_topic` | `outward` | No |
| `masir.report_broken_course` | `outward` | No |
| `masir.stop_sharing_month` | `outward` | No |
| `masir.check_plan_pace` | `read` | No |
| `masir.compare_career_paths` | `read` | No |
| `masir.compare_courses` | `read` | No |
| `masir.draft_cards` | `read` | No |
| `masir.find_course_alternatives` | `read` | No |
| `masir.find_courses` | `read` | No |
| `masir.find_exercises` | `read` | No |
| `masir.get_cohort_progress` | `read` | No |
| `masir.get_course` | `read` | No |
| `masir.get_goal` | `read` | No |
| `masir.get_goal_opportunities` | `read` | No |
| `masir.get_labour_market` | `read` | No |
| `masir.get_library_item` | `read` | No |
| `masir.get_market_demand` | `read` | No |
| `masir.get_month_review` | `read` | No |
| `masir.get_my_account` | `read` | No |
| `masir.get_my_limits` | `read` | No |
| `masir.get_my_plan` | `read` | No |
| `masir.get_next_steps` | `read` | No |
| `masir.get_readiness` | `read` | No |
| `masir.get_readiness_history` | `read` | No |
| `masir.get_reminder_settings` | `read` | No |
| `masir.get_roadmap` | `read` | No |
| `masir.get_roadmap_job` | `read` | No |
| `masir.get_role` | `read` | No |
| `masir.get_skill_gaps` | `read` | No |
| `masir.get_skill_levels` | `read` | No |
| `masir.list_busy_weeks` | `read` | No |
| `masir.list_cohort_members` | `read` | No |
| `masir.list_connections` | `read` | No |
| `masir.list_course_sites` | `read` | No |
| `masir.list_due_cards` | `read` | No |
| `masir.list_goals` | `read` | No |
| `masir.list_item_cards` | `read` | No |
| `masir.list_my_cohorts` | `read` | No |
| `masir.list_my_library` | `read` | No |
| `masir.list_my_skills` | `read` | No |
| `masir.list_organization_cohorts` | `read` | No |
| `masir.list_plan_changes` | `read` | No |
| `masir.list_roadmaps` | `read` | No |
| `masir.list_role_openings` | `read` | No |
| `masir.list_roles` | `read` | No |
| `masir.list_saved_courses` | `read` | No |
| `masir.list_skill_evidence` | `read` | No |
| `masir.list_step_courses` | `read` | No |
| `masir.list_step_exercises` | `read` | No |
| `masir.list_study_groups` | `read` | No |
| `masir.read_course_link` | `read` | No |
| `masir.search_records` | `read` | No |
| `masir.search_skills` | `read` | No |
| `masir.suggest_skills_from_profile` | `read` | No |
| `masir.add_card` | `write` | No |
| `masir.add_course_to_plan` | `write` | No |
| `masir.add_library_item` | `write` | No |
| `masir.add_step_exercise` | `write` | No |
| `masir.add_weekly_task` | `write` | No |
| `masir.answer_card` | `write` | No |
| `masir.cancel_roadmap_job` | `write` | No |
| `masir.create_career_plan` | `write` | No |
| `masir.log_progress` | `write` | No |
| `masir.make_roadmap` | `write` | No |
| `masir.mark_step_exercise` | `write` | No |
| `masir.move_milestone` | `write` | No |
| `masir.rate_my_skills` | `write` | No |
| `masir.reflect_on_week` | `write` | No |
| `masir.remove_course_from_step` | `write` | No |
| `masir.remove_my_skill` | `write` | No |
| `masir.remove_step_exercise` | `write` | No |
| `masir.remove_weekly_task` | `write` | No |
| `masir.save_course` | `write` | No |
| `masir.save_project_work` | `write` | No |
| `masir.start_course` | `write` | No |
| `masir.update_goal` | `write` | No |
| `masir.update_library_item` | `write` | No |
| `masir.update_milestone` | `write` | No |
| `masir.update_reminder_settings` | `write` | No |

## Events

| Direction | Published contract names |
| --- | --- |
| Publishes | `masir.roadmap.created`, `masir.milestone.completed`, `masir.goal.readiness_reached` |
| Consumes | `core.dsr.requested`, `core.user.deleted`, `core.consent.revoked`, `core.entitlement.changed`, `tavan.badge.issued`, `tavan.badge.revoked`, `tajrobe.session.completed`, `sohbat.practice.completed`, `jaryan.alert.matched` |
| Webhooks | — |

Match the event identifier to the receiving record before replaying a delivery. Confirm the connection separately for this installation.

## HTTP operations

| Method | Path | Operation |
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

[Introduction](index.md) · [Features](features.md) · [AI agents](agents.md) · **Interfaces** · [Deployment](deployment.md)
