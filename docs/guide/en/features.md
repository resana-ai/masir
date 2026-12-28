# Masir · Features

[Introduction](index.md) · **Features** · [AI agents](agents.md) · [Interfaces](interfaces.md) · [Deployment](deployment.md) · [فارسی](../fa/features.md)

Choose one target role and rate the skills you already use. Reserve two short sessions for a specific gap. Finish a milestone, record the evidence and revise the next week when your schedule changes.

<p align="center"><img src="../figures/features.svg" alt="First task, feature index and AI assistant" width="496"></p>

| Guide | Before you start |
| --- | --- |
| [Set a target role](features.md#topic-choose-goal) | Anyone, from Job roles. |
| [Rate your skills](features.md#topic-rate-skills) | Anyone, from Skills. |
| [See which skills you are missing](features.md#topic-read-gap) | The owner of a goal, from Goals, Skill gap. |
| [Make and start a roadmap](features.md#topic-make-roadmap) | The owner of an active goal, from Goals, Roadmap. |
| [Finish a milestone](features.md#topic-finish-milestone) | The owner of an active roadmap, from the roadmap. |
| [Follow a weekly plan](features.md#topic-weekly-plan) | The owner of an active roadmap, from Weekly plan. |
| [Lighten a busy week](features.md#topic-busy-week) | The owner of a goal, from Weekly plan, Busy week. |
| [Fit the plan to your time](features.md#topic-adapt-plan) | Owner of a goal, from Weekly plan and then Suggestions. |
| [Find learning resources](features.md#topic-find-resources) | Anyone, from Learning resources. |
| [Compare courses side by side](features.md#topic-compare-courses) | Anyone, from Learning resources. |
| [Keep your own books and courses](features.md#topic-own-library) | Anyone signed in, from Saved. |
| [Remember with review cards](features.md#topic-review-cards) | Anyone signed in, from Review cards. |
| [Join a cohort](features.md#topic-join-cohort) | A student or employee with a code, from My cohorts. |
| [Learn with a study group](features.md#topic-study-group) | Anyone signed in, from Study groups. |
| [Run a cohort](features.md#topic-run-cohort) | An admin of an organisation that installed Masir, from Manage cohorts. |
| [Set reminders and calendar](features.md#topic-set-reminders) | Anyone signed in, from Reminders. |
| [Do it by asking Copilot](features.md#topic-ask-assistant) | Anyone signed in to Resana, from Copilot. |
| [Your data](features.md#topic-your-data) | Anyone signed in, from Account. |

![Masir](../../images/workspace.png)

Masir records goals, learning items and milestones. Check the evidence for a completed step. A study group topic has its own participants and approval.

<a id="topic-choose-goal"></a>

## Set a target role

<p align="center"><img src="../figures/guide-choose-goal.svg" alt="Set a target role" width="496"></p>

Anyone, from Job roles.

### Steps

1. Search or filter the roles and open one to see its skills and levels.
2. Choose Make this my goal, say how many hours a week you have (2 to 40) and how ready you want to be, and rate your skills.

### Worked example

Nika can study eight hours each week. She selects Data Analyst, sets a readiness target of 80% and rates her current SQL skills.

Open the goal and compare current readiness with the 80% target. If a familiar skill shows zero, check whether Nika has rated it yet.

### Check the result

The goal opens with your readiness. A skill you left out counts as level 0. The free plan has one active goal; pause it to start another.

> **Field note**
>
> If you can’t start a second goal on the free plan, pause your current goal first. You can keep its history.

### Related API operations and tools

- [`GET /api/v1/roles/{slug}`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Froles%2F%7Bslug%7D)
- [`POST /api/v1/goals`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Fgoals)
- [`GET /api/v1/goals/{goal_id}/readiness`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fgoals%2F%7Bgoal_id%7D%2Freadiness)
- [`masir.get_role`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.get_role)
- [`masir.get_readiness`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.get_readiness)

[Interactive chapter](../../explore.html?lang=en#guide/choose-goal) · [All features](features.md)

<a id="topic-rate-skills"></a>

## Rate your skills

<p align="center"><img src="../figures/guide-rate-skills.svg" alt="Rate your skills" width="496"></p>

Anyone, from Skills.

### Steps

1. Search for a skill, read the five statements and choose the one that fits.
2. You can add a link to your work or bring skill names from your Resana profile.

### Worked example

Kian imports Python from his Resana profile. He can write a short script independently, so he compares that experience with the five statements before choosing a level.

Find Python in My skills and check the chosen level. If it appears only among suggestions, complete the rating before checking progress.

### Check the result

Readiness for every goal is calculated again. Names from the profile are only suggestions until you give them a level.

> **Field note**
>
> If an imported skill still shows level zero, open it and choose the statement that matches what you can do independently.

### Related API operations and tools

- [`POST /api/v1/me/skills/import-profile`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Fme%2Fskills%2Fimport-profile)
- [`GET /api/v1/skills/{skill_id}/assessment`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fskills%2F%7Bskill_id%7D%2Fassessment)
- [`POST /api/v1/me/skills`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Fme%2Fskills)
- [`masir.get_skill_levels`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.get_skill_levels)
- [`masir.rate_my_skills`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=write+masir.rate_my_skills)

[Interactive chapter](../../explore.html?lang=en#guide/rate-skills) · [All features](features.md)

<a id="topic-read-gap"></a>

## See which skills you are missing

<p align="center"><img src="../figures/guide-read-gap.svg" alt="See which skills you are missing" width="496"></p>

The owner of a goal, from Goals, Skill gap.

### Steps

1. See essential skills first, then those that are a plus.
2. Open a skill to read why it matters, change your level or find resources.

### Worked example

Nika’s analyst goal lists a reporting skill as essential. She opens the row to compare her current level with the level required to build dashboards.

If there are no market figures yet, use the skill requirement to decide what to practice. The missing figure says nothing about how often employers ask for it.

### Check the result

Job post figures appear only when at least 30 job posts of the last 180 days were counted. Otherwise it says No figures yet.

> **Field note**
>
> If a skill has no market figures, check the role’s required level instead. Too few recent postings can leave the chart empty.

### Related API operations and tools

- [`GET /api/v1/goals/{goal_id}/gaps`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fgoals%2F%7Bgoal_id%7D%2Fgaps)
- [`GET /api/v1/roles/{role_id}/market`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Froles%2F%7Brole_id%7D%2Fmarket)
- [`masir.get_skill_gaps`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.get_skill_gaps)
- [`masir.get_market_demand`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.get_market_demand)

[Interactive chapter](../../explore.html?lang=en#guide/read-gap) · [All features](features.md)

<a id="topic-make-roadmap"></a>

## Make and start a roadmap

<p align="center"><img src="../figures/guide-make-roadmap.svg" alt="Make and start a roadmap" width="496"></p>

The owner of an active goal, from Goals, Roadmap.

### Steps

1. Choose the language, a limit on weeks and practice projects.
2. You may ask AI to reword the milestones.
3. When the draft is ready, change the order or wording and start it.

### Worked example

Arman has six weeks before a frontend interview. He requests a roadmap with English material and a practice project, then reads the order of the milestones.

Check where the project fits among its prerequisites before starting. If another roadmap is active for this goal, decide whether to set that one aside.

### Check the result

AI does not change skills, resources or timing. The first roadmap of a goal is free; later ones count towards the monthly number in your plan. When you start a new one, the previous one is set aside.

> **Field note**
>
> If a reworded milestone still takes too long, review your weekly hours and week limit before starting the plan.

### Related API operations and tools

- [`POST /api/v1/roadmaps`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Froadmaps)
- [`GET /api/v1/roadmaps/{roadmap_id}`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Froadmaps%2F%7Broadmap_id%7D)
- [`POST /api/v1/roadmaps/{roadmap_id}/activate`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Froadmaps%2F%7Broadmap_id%7D%2Factivate)
- [`masir.make_roadmap`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=write+masir.make_roadmap)
- [`masir.get_roadmap`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.get_roadmap)

[Interactive chapter](../../explore.html?lang=en#guide/make-roadmap) · [All features](features.md)

<a id="topic-finish-milestone"></a>

## Finish a milestone

<p align="center"><img src="../figures/guide-finish-milestone.svg" alt="Finish a milestone" width="496"></p>

The owner of an active roadmap, from the roadmap.

### Steps

1. Open the milestone, use its resources and project, then mark it as done.
2. A link to your project is optional.

### Worked example

Mina completes a prototype for a booking form. She records the project, checks that its prerequisite is complete and marks the prototyping milestone done.

Reopen the roadmap and check the milestone and the new skill level. If she marked the wrong step, reopen it and review the resulting level change.

### Check the result

Milestones it depends on must be finished or skipped first. Its skills reach the level the role needs. Reopening it takes that back.

> **Field note**
>
> If the completion button is unavailable, inspect earlier milestones for an unfinished prerequisite. A missing project link alone won’t block you.

### Related API operations and tools

- [`PUT /api/v1/practice-projects/{project_id}`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=put+%2Fapi%2Fv1%2Fpractice-projects%2F%7Bproject_id%7D)
- [`POST /api/v1/roadmaps/{roadmap_id}/milestones/{milestone_id}/complete`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Froadmaps%2F%7Broadmap_id%7D%2Fmilestones%2F%7Bmilestone_id%7D%2Fcomplete)
- [`GET /api/v1/me/skills`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fme%2Fskills)
- [`masir.save_project_work`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=write+masir.save_project_work)
- [`masir.complete_milestone`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=outward+masir.complete_milestone)

[Interactive chapter](../../explore.html?lang=en#guide/finish-milestone) · [All features](features.md)

<a id="topic-weekly-plan"></a>

## Follow a weekly plan

<p align="center"><img src="../figures/guide-weekly-plan.svg" alt="Follow a weekly plan" width="496"></p>

The owner of an active roadmap, from Weekly plan.

### Steps

1. The week starts on Saturday.
2. Mark tasks as done, add the minutes you spent, use another resource or skip.
3. Move up to eight weeks ahead, and review the week at its end.

### Worked example

Sam schedules a one-hour SQL exercise for Sunday. It takes 75 minutes, and he still needs to practice grouping the results.

Record 75 minutes on the completed task. Add grouping as its own task so the original time stays accurate.

### Check the result

Tasks fit your weekly hours. Up to three unfinished tasks move to the next week. After hard or slow weeks Masir suggests fewer hours.

> **Field note**
>
> If a task seems missing on Saturday, check the previous week. Only three unfinished tasks can carry over.

### Related API operations and tools

- [`POST /api/v1/weekly-plans/{year}/{week}/tasks`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Fweekly-plans%2F%7Byear%7D%2F%7Bweek%7D%2Ftasks)
- [`POST /api/v1/weekly-plans/{year}/{week}/tasks/{task_id}/complete`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Fweekly-plans%2F%7Byear%7D%2F%7Bweek%7D%2Ftasks%2F%7Btask_id%7D%2Fcomplete)
- [`GET /api/v1/weekly-plans/{year}/{week}`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fweekly-plans%2F%7Byear%7D%2F%7Bweek%7D)
- [`masir.add_weekly_task`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=write+masir.add_weekly_task)
- [`masir.log_progress`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=write+masir.log_progress)

[Interactive chapter](../../explore.html?lang=en#guide/weekly-plan) · [All features](features.md)

<a id="topic-busy-week"></a>

## Lighten a busy week

<p align="center"><img src="../figures/guide-busy-week.svg" alt="Lighten a busy week" width="496"></p>

The owner of a goal, from Weekly plan, Busy week.

### Steps

1. Choose the reason and how much time you have: none, 25% or 50%.
2. Leave the dates empty for one week or give a period of at most 12 weeks.

### Worked example

During exams, Tara can spare only two of her usual eight study hours. She marks the exam week busy and chooses 25% capacity.

Compare the lighter week with the rest of the plan. Check the adjusted end date before agreeing to a new project deadline.

### Check the result

You get fewer tasks and the roadmap’s end date moves. Your progress stays.

> **Field note**
>
> If the lighter schedule ended too soon, check the dates you selected. Leaving them blank limits the change to one week.

### Related API operations and tools

- [`POST /api/v1/weekly-plans/{year}/{week}/busy`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Fweekly-plans%2F%7Byear%7D%2F%7Bweek%7D%2Fbusy)
- [`GET /api/v1/goals/{goal_id}/busy-periods`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fgoals%2F%7Bgoal_id%7D%2Fbusy-periods)
- [`masir.list_busy_weeks`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.list_busy_weeks)

[Interactive chapter](../../explore.html?lang=en#guide/busy-week) · [All features](features.md)

<a id="topic-adapt-plan"></a>

## Fit the plan to your time

<p align="center"><img src="../figures/guide-adapt-plan.svg" alt="Fit the plan to your time" width="496"></p>

Owner of a goal, from Weekly plan and then Suggestions.

### Steps

1. Read what is suggested from your past weeks, public holidays and your calendar.
2. Accept or decline each one.

### Worked example

Two weeks of late shifts leave Kian behind on practice. Masir suggests reducing the time set aside for the next week. Kian reviews that change against his new rota.

If the shorter week fits, accept that suggestion and check the new weekly target. Leave unrelated suggestions undecided until Kian has reviewed them.

### Check the result

Nothing changes until you accept. An accepted suggestion can move the end of the plan.

> **Field note**
>
> If your schedule still looks the same, open Suggestions and check whether the change is waiting for your decision. Review the new end date before accepting.

### Related API operations and tools

- [`GET /api/v1/weekly-plans/adaptive-review`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fweekly-plans%2Fadaptive-review)
- [`GET /api/v1/goals/{goal_id}/plan-changes`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fgoals%2F%7Bgoal_id%7D%2Fplan-changes)
- [`POST /api/v1/plan-changes/{change_id}/decision`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Fplan-changes%2F%7Bchange_id%7D%2Fdecision)
- [`masir.list_plan_changes`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.list_plan_changes)
- [`masir.decide_plan_change`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=outward+masir.decide_plan_change)

[Interactive chapter](../../explore.html?lang=en#guide/adapt-plan) · [All features](features.md)

<a id="topic-find-resources"></a>

## Find learning resources

<p align="center"><img src="../figures/guide-find-resources.svg" alt="Find learning resources" width="496"></p>

Anyone, from Learning resources.

### Steps

1. Filter by language, format, level, access from Iran and price.
2. Sign in to save, rate or report a broken link.

### Worked example

Leila wants a free written introduction to accessibility she can read on the train. She filters by topic, text format and price, then saves a suitable guide.

Find that guide under saved courses. If the original page fails to open, report that link and check the alternatives for the same topic.

### Check the result

Courses that Resana earns from are marked, and that has no effect on the order. Your plan sets how many you can save.

> **Field note**
>
> If a skill has no results, try removing the format filter first. You can keep your language and price preferences.

### Related API operations and tools

- [`GET /api/v1/resources`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fresources)
- [`POST /api/v1/resources/{resource_id}/save`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Fresources%2F%7Bresource_id%7D%2Fsave)
- [`GET /api/v1/me/resources`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fme%2Fresources)
- [`masir.find_courses`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.find_courses)
- [`masir.save_course`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=write+masir.save_course)

[Interactive chapter](../../explore.html?lang=en#guide/find-resources) · [All features](features.md)

<a id="topic-compare-courses"></a>

## Compare courses side by side

<p align="center"><img src="../figures/guide-compare-courses.svg" alt="Compare courses side by side" width="496"></p>

Anyone, from Learning resources.

### Steps

1. Press Compare on two or three courses.
2. The table shows site, price, length, level and rating; you can show only the lines that differ.

### Worked example

Nika selects two Python courses and turns on the view that shows only differences. One is shorter and the other has no stated price.

Compare the duration and the date each page was read. Check the missing price with the course site before treating it as a free option.

### Check the result

Prices and ratings come from the day the course page was read, and that date is shown. A price the site does not state is written as not stated.

> **Field note**
>
> If the same course costs more on the provider’s site, check the date beside its price. A missing price doesn’t mean the course is free.

### Related API operations and tools

- [`GET /api/v1/resources/compare`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fresources%2Fcompare)
- [`GET /api/v1/resources/{resource_id}`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fresources%2F%7Bresource_id%7D)
- [`masir.compare_courses`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.compare_courses)
- [`masir.get_course`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.get_course)

[Interactive chapter](../../explore.html?lang=en#guide/compare-courses) · [All features](features.md)

<a id="topic-own-library"></a>

## Keep your own books and courses

<p align="center"><img src="../figures/guide-own-library.svg" alt="Keep your own books and courses" width="496"></p>

Anyone signed in, from Saved.

### Steps

1. Add a book, course or article, or paste the address of a course page to fill in the form.
2. Record your progress and notes, and put it in a week.

### Worked example

Arman adds a database book to his library. After the chapter on indexes he sets progress to 30% and notes a query he wants to try.

Reopen the book to check the note and progress, then add it to this week for the query exercise.

### Check the result

Only you see your library. A certificate goes nowhere by itself; you add it to your resume in Vitrin.

> **Field note**
>
> If a course link fills in the wrong title, correct it in the form before adding your notes. This helps you choose the right item for your week.

### Related API operations and tools

- [`POST /api/v1/me/library`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Fme%2Flibrary)
- [`PATCH /api/v1/me/library/{item_id}`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=patch+%2Fapi%2Fv1%2Fme%2Flibrary%2F%7Bitem_id%7D)
- [`POST /api/v1/weekly-plans/{year}/{week}/tasks`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Fweekly-plans%2F%7Byear%7D%2F%7Bweek%7D%2Ftasks)
- [`masir.add_library_item`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=write+masir.add_library_item)
- [`masir.update_library_item`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=write+masir.update_library_item)

[Interactive chapter](../../explore.html?lang=en#guide/own-library) · [All features](features.md)

<a id="topic-review-cards"></a>

## Remember with review cards

<p align="center"><img src="../figures/guide-review-cards.svg" alt="Remember with review cards" width="496"></p>

Anyone signed in, from Review cards.

### Steps

1. Make cards from the notes of a book or course, yourself or from a draft by AI that you check.
2. Each day, answer the cards that are due.

### Worked example

From her database notes Nika makes a card asking which SQL clause filters grouped results. She checks that the answer is HAVING before adding it.

Answer the card when it comes due and record whether you knew it. A correct first review should schedule the next one for the following day.

### Check the result

A card you know comes back after 1, 3, 7, 16 and 35 days. A draft becomes a card only when you add it.

> **Field note**
>
> If a suggested card doesn’t appear in review, return to the draft and check that you added it. Saved cards appear when they are due.

### Related API operations and tools

- [`POST /api/v1/me/library/{item_id}/cards`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Fme%2Flibrary%2F%7Bitem_id%7D%2Fcards)
- [`GET /api/v1/me/cards`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fme%2Fcards)
- [`POST /api/v1/me/cards/{card_id}/answer`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Fme%2Fcards%2F%7Bcard_id%7D%2Fanswer)
- [`masir.add_card`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=write+masir.add_card)
- [`masir.answer_card`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=write+masir.answer_card)

[Interactive chapter](../../explore.html?lang=en#guide/review-cards) · [All features](features.md)

<a id="topic-join-cohort"></a>

## Join a cohort

<p align="center"><img src="../figures/guide-join-cohort.svg" alt="Join a cohort" width="496"></p>

A student or employee with a code, from My cohorts.

### Steps

1. Enter the code or open the invitation link.
2. Decide whether to show your own progress and join.

### Worked example

Sam enters the invitation code for his employer’s analyst cohort. He wants to participate while keeping individual progress private, so he leaves sharing off.

After joining, open the sharing preview. Check what the organization can see before deciding whether to share any more information.

### Check the result

Without consent the organisation only sees totals for ten or more people. You can change your choice or leave at any time.

> **Field note**
>
> If your coordinator can’t see your progress, check your personal sharing choice. You can stay in the cohort without sharing individual details.

### Related API operations and tools

- [`POST /api/v1/org/join`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Forg%2Fjoin)
- [`GET /api/v1/me/cohorts/{cohort_id}/sharing-preview`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fme%2Fcohorts%2F%7Bcohort_id%7D%2Fsharing-preview)
- [`PATCH /api/v1/me/cohorts/{cohort_id}`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=patch+%2Fapi%2Fv1%2Fme%2Fcohorts%2F%7Bcohort_id%7D)
- [`masir.list_my_cohorts`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.list_my_cohorts)
- [`masir.change_cohort_sharing`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=critical+masir.change_cohort_sharing)

[Interactive chapter](../../explore.html?lang=en#guide/join-cohort) · [All features](features.md)

<a id="topic-study-group"></a>

## Learn with a study group

<p align="center"><img src="../figures/guide-study-group.svg" alt="Learn with a study group" width="496"></p>

Anyone signed in, from Study groups.

### Steps

1. Make a group of up to 20 people and send them the code, or join with a code.
2. Everybody can add topics to the shared plan and put one in their own week.

### Worked example

Three friends form a study group for SQL interviews. Leila adds joins as a topic and schedules practice for Monday in her own week.

The topic should appear on the group plan. Check Monday on Leila’s personal plan to find the task and record her own progress there.

### Check the result

Nobody sees another member's progress. The code is shown once; when the last member leaves, the group and its plan are deleted.

> **Field note**
>
> If the group’s topic is missing from your weekly plan, open the shared plan and add that topic to your own week.

### Related API operations and tools

- [`POST /api/v1/me/study-groups`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Fme%2Fstudy-groups)
- [`POST /api/v1/me/study-groups/{group_id}/topics`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Fme%2Fstudy-groups%2F%7Bgroup_id%7D%2Ftopics)
- [`POST /api/v1/weekly-plans/{year}/{week}/tasks`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Fweekly-plans%2F%7Byear%7D%2F%7Bweek%7D%2Ftasks)
- [`masir.create_study_group`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=critical+masir.create_study_group)
- [`masir.add_group_topic`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=outward+masir.add_group_topic)

[Interactive chapter](../../explore.html?lang=en#guide/study-group) · [All features](features.md)

<a id="topic-run-cohort"></a>

## Run a cohort

<p align="center"><img src="../figures/guide-run-cohort.svg" alt="Run a cohort" width="496"></p>

An admin of an organisation that installed Masir, from Manage cohorts.

### Steps

1. Create a cohort with a target role, places and a period.
2. Copy the code or invitation link and send it to the members.

### Worked example

A training lead creates an analyst cohort with 15 places. Nine members have an active goal, and the lead wants to see the group’s progress.

Check how many members have an active goal. Totals become available at ten qualifying members. A hidden subgroup with fewer than five people does not mean zero progress.

### Check the result

The code is shown once. Totals need ten members with an active goal; groups under five are hidden. Closing a cohort stops new members.

> **Field note**
>
> If a cohort has ten members but no totals, check how many have active goals. Invites alone don’t count.

### Related API operations and tools

- [`POST /api/v1/org/cohorts`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Forg%2Fcohorts)
- [`GET /api/v1/org/cohorts/{cohort_id}/analytics`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Forg%2Fcohorts%2F%7Bcohort_id%7D%2Fanalytics)
- [`masir.create_cohort`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=critical+masir.create_cohort)
- [`masir.get_cohort_progress`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.get_cohort_progress)

[Interactive chapter](../../explore.html?lang=en#guide/run-cohort) · [All features](features.md)

<a id="topic-set-reminders"></a>

## Set reminders and calendar

<p align="center"><img src="../figures/guide-set-reminders.svg" alt="Set reminders and calendar" width="496"></p>

Anyone signed in, from Reminders.

### Steps

1. Choose the channel, days, times and quiet hours, or pause everything.
2. Make a private calendar link to see the plan in your calendar app.

### Worked example

Mina studies on Sunday and Tuesday evenings. She sets an earlier reminder on those days and quiet hours for the rest of the night.

Reopen the settings and check that both reminders fall outside quiet hours. If notifications are paused, decide whether to resume them.

### Check the result

The calendar link is shown once; a new one replaces it. After unanswered messages Masir writes once a month.

> **Field note**
>
> If a calendar stops syncing after you create a new link, replace the address in your calendar app. Avoid posting either address in a group chat.

### Related API operations and tools

- [`GET /api/v1/me/settings/notifications`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fme%2Fsettings%2Fnotifications)
- [`PUT /api/v1/me/settings/notifications`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=put+%2Fapi%2Fv1%2Fme%2Fsettings%2Fnotifications)
- [`masir.get_reminder_settings`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.get_reminder_settings)
- [`masir.update_reminder_settings`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=write+masir.update_reminder_settings)

[Interactive chapter](../../explore.html?lang=en#guide/set-reminders) · [All features](features.md)

<a id="topic-ask-assistant"></a>

## Do it by asking Copilot

<p align="center"><img src="../figures/guide-ask-assistant.svg" alt="Do it by asking Copilot" width="496"></p>

Anyone signed in to Resana, from Copilot.

### Steps

1. Write what you want, for example: add this book to my library, or mark today's task as done.
2. Copilot uses Masir with your own permissions.

### Worked example

Kian asks Copilot to add a book called Practical Data Models to his private library. He supplies the author and checks the proposed entry.

Look for the title and author in the library after the action finishes. If the reply was interrupted, check the list before asking again.

### Check the result

Before a change that matters, Copilot asks for your yes. For the few things it may not do itself, it gives you the link to the page.

> **Field note**
>
> If two books have similar titles, ask for the title and author first. Check both before asking Copilot to update progress.

### Related API operations and tools

- [`POST /api/v1/me/library`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=post+%2Fapi%2Fv1%2Fme%2Flibrary)
- [`GET /api/v1/me/library`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fme%2Flibrary)
- [`masir.add_library_item`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=write+masir.add_library_item)
- [`masir.list_my_library`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.list_my_library)

[Interactive chapter](../../explore.html?lang=en#guide/ask-assistant) · [All features](features.md)

<a id="topic-your-data"></a>

## Your data

<p align="center"><img src="../figures/guide-your-data.svg" alt="Your data" width="496"></p>

Anyone signed in, from Account.

### Steps

1. Connect or disconnect other Resana products, see what they sent, download your data or delete it.

### Worked example

Tara sees a skill record from Tavan and wants a copy before disconnecting that product. She downloads her Masir data and checks the evidence entry.

Disconnect Tavan only if she wants its imported evidence removed. Reopen Connections to confirm the change and check the remaining sources.

### Check the result

Deleting happens at once and cannot be undone. Your Resana account stays. Disconnecting removes what came from that product.

> **Field note**
>
> If you want to keep a copy of information from another product, download your data before disconnecting it.

### Related API operations and tools

- [`GET /api/v1/me/export`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fme%2Fexport)
- [`GET /api/v1/me/connections`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=get+%2Fapi%2Fv1%2Fme%2Fconnections)
- [`PUT /api/v1/me/connections/{kind}`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=api&item=put+%2Fapi%2Fv1%2Fme%2Fconnections%2F%7Bkind%7D)
- [`masir.list_connections`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.list_connections)
- [`masir.list_skill_evidence`](../../../masir-web/public/reference/index.html?lang=en&product=masir&section=tools&item=read+masir.list_skill_evidence)

[Interactive chapter](../../explore.html?lang=en#guide/your-data) · [All features](features.md)

[Introduction](index.md) · **Features** · [AI agents](agents.md) · [Interfaces](interfaces.md) · [Deployment](deployment.md)
