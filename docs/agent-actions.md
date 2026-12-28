# What the assistant can do in Masir

Printed by `python -m masir_api.mcp.actions` from `masir-api/src/masir_api/mcp/actions.py`; do not edit it here.

- `read` looks. `write` changes only the person's own plan and lists and can be undone. Core's policy can ask first.
- `outward` reaches somebody else or cannot be taken back: an assistant waits until the person agrees in Resana.
- `critical`: the tool does nothing. It answers with the page and what to fill in, and the person does it there.
- Assistant `ours`: only Resana's own assistant, never an outside app. `link`: it answers like `critical`.

| Action of the API | Tool | Class | Assistant | Page |
|---|---|---|---|---|
| `GET /goals` | `search_records` | read | ours | `/goals` |
| `GET /roles` | `list_roles` | read | acts | `/roles` |
| `GET /roles/{slug}` | `get_role` | read | acts | `/roles/{slug}` |
| `GET /roles/{role_id}/market` | `get_market_demand` | read | | |
| `GET /roles/{role_id}/openings` | `list_role_openings` | read | acts | `/roles/{role_id}` |
| `GET /goals` | `list_goals` | read | acts | `/goals` |
| `POST /goals` | `create_career_plan` | write | | |
| `GET /goals/milestone-offer` | none: only the address behind a button of the milestone page | | | |
| `GET /goals/compare` | `compare_career_paths` | read | acts | `/compare` |
| `GET /goals/{goal_id}` | `get_goal` | read | acts | `/goals/{goal_id}` |
| `PATCH /goals/{goal_id}` | `update_goal` | write | acts | `/goals/{goal_id}` |
| `DELETE /goals/{goal_id}` | `delete_goal` | critical | link | `/goals/{goal_id}` |
| `GET /goals/{goal_id}/gaps` | `get_skill_gaps` | read | | |
| `GET /goals/{goal_id}/opportunities` | `get_goal_opportunities` | read | acts | `/goals/{goal_id}` |
| `GET /goals/{goal_id}/readiness` | `get_readiness` | read | | |
| `GET /goals/{goal_id}/readiness/history` | `get_readiness_history` | read | acts | `/goals/{goal_id}` |
| `GET /me/readiness` | `get_readiness` | read | acts | `/goals` |
| `GET /skills` | `search_skills` | read | acts | `/skills` |
| `GET /skills/{skill_id}/assessment` | `get_skill_levels` | read | acts | `/skills` |
| `GET /me/skills` | `list_my_skills` | read | acts | `/skills` |
| `POST /me/skills` | `rate_my_skills` | write | ours | `/skills` |
| `DELETE /me/skills/{skill_id}` | `remove_my_skill` | write | ours | `/skills` |
| `POST /me/skills/import-profile` | `suggest_skills_from_profile` | read | ours | `/skills` |
| `POST /roadmaps` | `make_roadmap` | write | acts | `/goals/{goal_id}/roadmaps` |
| `GET /jobs/{job_id}` | `get_roadmap_job` | read | acts | `/goals` |
| `POST /jobs/{job_id}/cancel` | `cancel_roadmap_job` | write | acts | `/goals` |
| `GET /roadmaps` | `list_roadmaps` | read | acts | `/goals` |
| `GET /roadmaps/{roadmap_id}` | `get_roadmap` | read | acts | `/roadmaps/{roadmap_id}` |
| `POST /roadmaps/{roadmap_id}/activate` | `activate_roadmap` | outward | link | `/roadmaps/{roadmap_id}` |
| `PUT /roadmaps/{roadmap_id}/milestones/{milestone_id}` | `update_milestone` | write | ours | `/roadmaps/{roadmap_id}/{milestone_id}` |
| `PUT /practice-projects/{project_id}` | `save_project_work` | write | ours | `/roadmaps/{roadmap_id}` |
| `POST /roadmaps/{roadmap_id}/milestones/swap` | `move_milestone` | write | ours | `/roadmaps/{roadmap_id}` |
| `POST /roadmaps/{roadmap_id}/milestones/{milestone_id}/complete` | `complete_milestone` | outward | ours | `/roadmaps/{roadmap_id}/{milestone_id}` |
| `GET /labour-market` | `get_labour_market` | read | acts | `/roles` |
| `GET /course-sources` | `list_course_sites` | read | acts | `/resources` |
| `GET /exercises` | `find_exercises` | read | | |
| `GET /milestones/{milestone_id}/exercises` | `list_step_exercises` | read | acts | `/goals` |
| `POST /milestones/{milestone_id}/exercises` | `add_step_exercise` | write | ours | `/goals` |
| `PATCH /milestones/{milestone_id}/exercises/{exercise_id}` | `mark_step_exercise` | write | ours | `/goals` |
| `DELETE /milestones/{milestone_id}/exercises/{exercise_id}` | `remove_step_exercise` | write | ours | `/goals` |
| `GET /milestones/{milestone_id}/courses` | `list_step_courses` | read | acts | `/goals` |
| `POST /milestones/{milestone_id}/courses` | `add_course_to_plan` | write | | |
| `DELETE /milestones/{milestone_id}/courses/{resource_id}` | `remove_course_from_step` | write | ours | `/roadmaps/{roadmap_id}/{milestone_id}` |
| `GET /weekly-plans/adaptive-review` | `check_plan_pace` | read | acts | `/week` |
| `GET /weekly-plans/{year}/{week}` | `get_next_steps` | read | | |
| `POST /weekly-plans/{year}/{week}/tasks` | `add_weekly_task` | write | ours | `/week` |
| `PATCH /weekly-plans/{year}/{week}/tasks/{task_id}` | none: arranging the days of a week by hand, on /week | | | |
| `POST /weekly-plans/{year}/{week}/tasks/{task_id}/next-week` | none: one press beside the task, on /week | | | |
| `DELETE /weekly-plans/{year}/{week}/tasks/{task_id}` | `remove_weekly_task` | write | ours | `/week` |
| `POST /weekly-plans/{year}/{week}/tasks/{task_id}/complete` | `log_progress` | write | | |
| `POST /weekly-plans/{year}/{week}/busy` | `log_progress` | write | | |
| `GET /goals/{goal_id}/busy-periods` | `list_busy_weeks` | read | acts | `/week` |
| `POST /weekly-plans/{year}/{week}/reflection` | `reflect_on_week` | write | link | `/week` |
| `POST /me/calendar-feed` | none: a private address that works as a key: shown on /reminders only | | | |
| `GET /me/calendar.ics` | none: raw file: downloaded on /reminders | | | |
| `DELETE /me/calendar-feed` | `turn_off_calendar_link` | critical | link | `/reminders` |
| `GET /calendar/feed/{token}.ics` | none: read by calendar apps with the private address | | | |
| `GET /goals/{goal_id}/plan-changes` | `list_plan_changes` | read | link | `/week/changes?goal={goal_id}` |
| `POST /goals/{goal_id}/plan-changes/calendar` | none: raw file: the person picks the calendar file on /week/changes | | | |
| `POST /plan-changes/{change_id}/decision` | `decide_plan_change` | outward | link | `/week/changes` |
| `GET /resources` | `find_courses` | read | | |
| `GET /resources/compare` | `compare_courses` | read | | |
| `GET /me/resources` | `list_saved_courses` | read | acts | `/saved` |
| `GET /resources/{resource_id}` | `get_course` | read | acts | `/resources/{course_id}` |
| `GET /resources/{resource_id}/alternatives` | `find_course_alternatives` | read | acts | `/resources/{course_id}` |
| `POST /resources/{resource_id}/report-broken` | `report_broken_course` | outward | link | `/resources/{course_id}` |
| `POST /resources/{resource_id}/save` | `save_course` | write | ours | `/resources/{course_id}` |
| `POST /resources/{resource_id}/rate` | `rate_course` | outward | link | `/resources/{course_id}` |
| `GET /me/library` | `list_my_library` | read | ours | `/saved?view=own` |
| `GET /me/library/searches` | none: names for addresses of the course page; find_courses searches | | | |
| `POST /me/library/searches` | none: names for addresses of the course page; find_courses searches | | | |
| `DELETE /me/library/searches/{search_id}` | none: names for addresses of the course page; find_courses searches | | | |
| `POST /me/library` | `add_library_item` | write | ours | `/saved?view=own` |
| `POST /me/library/start` | `start_course` | write | ours | `/saved?view=own` |
| `POST /me/library/read-link` | `read_course_link` | read | ours | `/saved?view=own` |
| `GET /me/library/{item_id}` | `get_library_item` | read | ours | `/saved/{item_id}` |
| `PATCH /me/library/{item_id}` | `update_library_item` | write | ours | `/saved/{item_id}` |
| `DELETE /me/library/{item_id}` | `remove_library_item` | critical | link | `/saved/{item_id}` |
| `GET /me/cards` | `list_due_cards` | read | ours | `/review` |
| `GET /me/library/{item_id}/cards` | `list_item_cards` | read | ours | `/saved/{item_id}` |
| `POST /me/library/{item_id}/cards` | `add_card` | write | ours | `/saved/{item_id}` |
| `POST /me/library/{item_id}/cards/draft` | `draft_cards` | read | ours | `/saved/{item_id}` |
| `POST /me/cards/{card_id}/answer` | `answer_card` | write | ours | `/review` |
| `DELETE /me/cards/{card_id}` | `remove_card` | critical | link | `/review` |
| `GET /me/months/{year}/{month}` | `get_month_review` | read | link | `/month?m={year}-{month}` |
| `POST /me/months/{year}/{month}/share` | `share_month` | critical | link | `/month?m={year}-{month}` |
| `DELETE /me/months/{year}/{month}/share` | `stop_sharing_month` | outward | link | `/month?m={year}-{month}` |
| `GET /shared-months/{token}` | none: a public page opened with the secret in its link | | | |
| `GET /me/study-groups` | `list_study_groups` | read | ours | `/study-groups` |
| `POST /me/study-groups` | `create_study_group` | critical | link | `/study-groups` |
| `POST /me/study-groups/join` | `join_study_group` | critical | link | `/study-groups` |
| `POST /me/study-groups/{group_id}/code` | `renew_study_group_code` | critical | link | `/study-groups` |
| `POST /me/study-groups/{group_id}/topics` | `add_group_topic` | outward | ours | `/study-groups` |
| `DELETE /me/study-groups/{group_id}/topics/{topic_id}` | `remove_group_topic` | outward | ours | `/study-groups` |
| `DELETE /me/study-groups/{group_id}/membership` | `leave_study_group` | outward | ours | `/study-groups` |
| `GET /org/cohorts` | `list_organization_cohorts` | read | ours | `/programs` |
| `POST /org/cohorts` | `create_cohort` | critical | link | `/programs` |
| `POST /org/cohorts/{cohort_id}/close` | `close_cohort` | critical | link | `/programs/{cohort_id}` |
| `GET /org/cohorts/{cohort_id}/analytics` | `get_cohort_progress` | read | ours | `/programs/{cohort_id}` |
| `GET /org/cohorts/{cohort_id}/members` | `list_cohort_members` | read | ours | `/programs/{cohort_id}` |
| `POST /org/join` | `join_cohort` | critical | link | `/cohorts` |
| `GET /me/cohorts` | `list_my_cohorts` | read | link | `/cohorts` |
| `GET /me/cohorts/{cohort_id}/sharing-preview` | none: private consent preview for the member on /cohorts | | | |
| `PATCH /me/cohorts/{cohort_id}` | `change_cohort_sharing` | critical | link | `/cohorts` |
| `DELETE /me/cohorts/{cohort_id}` | `leave_cohort` | outward | link | `/cohorts` |
| `GET /me/settings/notifications` | `get_reminder_settings` | read | ours | `/reminders` |
| `PUT /me/settings/notifications` | `update_reminder_settings` | write | ours | `/reminders` |
| `POST /me/settings/notifications/pause` | `update_reminder_settings` | write | | |
| `POST /me/settings/notifications/resume` | `update_reminder_settings` | write | | |
| `GET /me/connections` | `list_connections` | read | link | `/account` |
| `PUT /me/connections/{kind}` | `set_connection` | critical | link | `/account` |
| `GET /me/evidence` | `list_skill_evidence` | read | | |
| `GET /me/evidence/history` | `list_skill_evidence` | read | link | `/evidence` |
| `PUT /me/evidence/{entry_id}/link` | none: Only the owner can correct a project URL on /evidence after checking its current version. | | | |
| `GET /me` | `get_my_account` | read | link | `/account` |
| `GET /me/subscription` | `get_my_plan` | read | acts | `/account` |
| `GET /me/quota` | `get_my_limits` | read | acts | `/account` |
| `GET /me/export` | `export_my_data` | critical | link | `/account` |
| `DELETE /me` | `delete_my_data` | critical | link | `/account` |
| `GET /ops/reports/broken-links` | none: work of Resana staff: a member of staff does it on /staff | | | |
| `POST /ops/reports/broken-links/{report_id}/resolve` | none: work of Resana staff: a member of staff does it on /staff | | | |
| `GET /ops/audits/counterfactual` | none: work of Resana staff: a member of staff does it on /staff | | | |
| `POST /ops/audits/run` | none: work of Resana staff: a member of staff does it on /staff | | | |
| `POST /ops/demand/{role_id}/recompute` | none: work of Resana staff: a member of staff does it on /staff | | | |
| `GET /ops/sources` | none: work of Resana staff: a member of staff does it on /staff | | | |
| `PUT /ops/sources/{key}` | none: work of Resana staff: a member of staff does it on /staff | | | |
