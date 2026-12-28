# Masir · AI agents

[Introduction](index.md) · [Features](features.md) · **AI agents** · [Interfaces](interfaces.md) · [Deployment](deployment.md) · [فارسی](../fa/agents.md)

Choose one target role and rate the skills you already use. Reserve two short sessions for a specific gap. Finish a milestone, record the evidence and revise the next week when your schedule changes.

<p align="center"><img src="../figures/ai.svg" alt="Request, assistant and review" width="496"></p>

## Try this request

> Review my Masir library. Suggest two 25-minute practice sessions using resources I already saved. Leave the roadmap unchanged until I choose.

Open Copilot and check the active account, product and workspace. Choose a record you can inspect yourself. If several records match, identify the intended one before continuing.

![Masir](../../images/assistant-guide.png)

## Review my reading progress

```mermaid
sequenceDiagram
    actor Person
    participant Run as Workflow
    participant P0 as Masir
    Person->>Run: masir_library
    Note over Person,Run: Check account, permissions and inputs
    Run->>P0: list_my_library
    P0-->>Run: Result or request for review
    Run-->>Person: Inspect the record and any outstanding decision
```

The diagram follows the published workflow definition. A free-form model request can choose a different route. Read the inputs and tool order below before starting.

Check that the milestone reflects work you completed. A course in the library is a resource. Mark progress only when the activity is done and preserve the evidence you would show a mentor.

Choose an exercise you can finish this week. Link the artifact to its milestone. Compare any AI rewrite with your original reflection and undo unsupported changes before saving.

## Registered workflows

### Review my reading progress

`masir_library` · `resana.talent_copilot` · Tool sequence

**Inputs** —

1. `masir.list_my_library`

### Show my next learning steps

`masir_next` · `resana.talent_copilot` · Tool sequence

**Inputs** —

1. `masir.get_next_steps`

### Review my plan and find a mentor

`career_plan` · `resana.talent_copilot` · Tool sequence

**Inputs** `job`

1. `masir.get_next_steps`
2. `tajrobe.find_mentors`

## Access and effects

<p align="center"><img src="../figures/access.svg" alt="Consent, scopes and restrictions" width="496"></p>

The list below describes registered tools. Product installation, consent, delegated scopes and the current role determine what a particular assistant can use. Direct product access and assistant access are checked separately.

`critical` × 15 · `outward` × 10 · `read` × 51 · `write` × 25

For a proposed change, compare the destination, contents, subject and effect with the source. Decline a stale proposal. After approval, open the resulting record in the product. For external actions, check the separate delivery or acceptance receipt.

[Interface and permission inventory](interfaces.md)

## Connect a model in Core

Configure inference on the Core service. Supply the credential through the server's secret manager. Keep it out of the browser, repository, image and logs. Free routes depend on provider capacity and the models currently in its catalogue.

```dotenv
CORE_AI_FREE_MODELS_ONLY=true
CORE_AI_OPENROUTER_DATA_COLLECTION=deny
CORE_AI_TRACE_CONTENT=false
```

For OpenRouter, provide `CORE_AI_OPENROUTER_API_KEY` on the server. Use a synthetic record and inspect the selected route, usage, cost, result and run identifier. A guided workflow may complete entirely through tools. Look for the actual inference receipt to confirm a model call.

## When a run stops

| Symptom | Next check |
| --- | --- |
| Tool unavailable | Check installation, account, scope and consent in that order. |
| Waiting for a decision | Inspect the revision, the eligible reviewer and required votes. |
| Incomplete model response | Keep the original draft. Inspect the finish reason and route capacity. |
| Unknown outcome after retry | Read the run history and target record before submitting another change. |

Verify the API can reload a saved goal and the jobs worker can process scheduled learning tasks. Compare milestone dates with the user’s time zone before rescheduling a reminder.

[Introduction](index.md) · [Features](features.md) · **AI agents** · [Interfaces](interfaces.md) · [Deployment](deployment.md)
