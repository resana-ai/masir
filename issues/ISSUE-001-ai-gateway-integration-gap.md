# ISSUE-001: SAI-01 + SAI-02: masir-planner has dead openai/anthropic dependencies and no LiteLLM client; roadmap/role suggestions use string heuristics

**Status**: Closed  
**Severity**: HIGH  
**Domain**: Shared AI Integration / Architecture  
**Tags**: `SAI-01`, `SAI-02`, `SAI-04`, `SAI-05`  
**Impacted Components**: `masir-planner`, `masir-api`, `pyproject.toml`, `masir-planner/pyproject.toml`  

---

## 1. Description & Summary

Per the authoritative **Resana Shared AI Architecture** ([docs/rules/shared-ai-architecture.md](../docs/rules/shared-ai-architecture.md)):
> *"A single shared LiteLLM deployment serves as the one and only AI gateway. Every service reaches LiteLLM directly using an OpenAI-compatible client... No service ever holds a third-party model key (OpenAI, Anthropic, Gemini, etc.). Services hold only LiteLLM-issued virtual keys."*

All AI capabilities across both the **Talent suite** (Masir, Jaryan, Vitrin, Separ, Jooya, Tajrobe) and the **Hire suite** (Kadr, Niroo, Fori, Moaref, Pazira, Ahanroba) connect to the shared LiteLLM gateway (`LITELLM_BASE_URL`, `LITELLM_API_KEY`) over the standard OpenAI wire protocol.

Examination of the `masir` repository reveals key architectural gaps violating **SAI-01**, **SAI-02**, **SAI-04**, and **SAI-05**:

1. **Dead Provider Dependencies (SAI-01 / SAI-02)**: `masir-planner/pyproject.toml` and root `pyproject.toml` declare direct vendor SDK dependencies (`openai>=1.40.0` and `anthropic>=0.34.0`). Services must not maintain vendor-specific SDK dependencies or anticipate external vendor keys.
2. **Missing LiteLLM Client**: Neither `masir-planner` nor `masir-api` instantiates an OpenAI-compatible client (using `openai` SDK or `httpx`) pointing to `LITELLM_BASE_URL` with `LITELLM_API_KEY`.
3. **Static Heuristics Instead of LLM Synthesis**: Milestone roadmap synthesis (`roadmap_builder.py`) and role suggestion (`role_suggester.py`) currently fall back to hardcoded string concatenation rather than calling the LiteLLM gateway using canonical alias `chat-default`.
4. **Missing Prompts & Eval Suite (SAI-05)**: The required root `prompts/` directory, containing versioned templates, `golden.jsonl` test datasets, and `eval.py` evaluation assertions, is completely absent.

---

## 2. Root Cause Analysis

- **Initial Scaffolding Drift**: Vendor SDK stubs (`openai`, `anthropic`) were added during early project scaffolding before the shared LiteLLM architecture was established. Neither SDK is actually imported or utilized in application code.
- **Incomplete Spec Implementation**: `specs/001-masir-mvp/spec.md` Section 7 specified milestone outcome and brief synthesis via LLM prompts (`planner.suggest_roles.v1`, `planner.compose_roadmap.v1`). In practice, `roadmap_builder.py` simply interpolates strings (`f"گام {sequence_order + 1}: تسلط بر {', '.join(skill_names_fa)}"`) without invoking any LLM synthesis.
- **Missing Gateway Client Configuration**: `masir-planner` does not parse or inject `LITELLM_BASE_URL`, `LITELLM_API_KEY`, or `AI_SIMPLE_FALLBACK` into its runtime container or engine settings.

---

## 3. Evidence from Codebase

### Dead Provider Dependencies in `masir-planner/pyproject.toml`:
```toml
# masir-planner/pyproject.toml (lines 22-23)
dependencies = [
    ...
    "openai>=1.40.0",
    "anthropic>=0.34.0",
]
```

### Static Heuristic Roadmap Synthesis in `roadmap_builder.py`:
```python
# masir-planner/src/planner/engine/roadmap_builder.py (lines 229-234)
title = f"گام {sequence_order + 1}: تسلط بر {', '.join(skill_names_fa)}" if preferred_language == "fa" else f"Step {sequence_order + 1}: Mastering {', '.join(skill_names_en)}"
description = (
    f"در این گام، مهارت‌های {' و '.join(skill_names_fa)} را به شکل کاربردی فرا خواهید گرفت."
    if preferred_language == "fa"
    else f"In this step, you will acquire practical proficiency in {' and '.join(skill_names_en)}."
)
```

---

## 4. Impact

1. **Rigid Milestone Generation**: Candidate roadmaps lack contextual descriptions and personalized project briefs that adapt to candidate backgrounds and goals.
2. **Architectural Inconsistency (SAI-01/02)**: Retaining dead `anthropic` and direct vendor references confuses runtime configuration and risk audits.
3. **Missing Automated Quality Gate (SAI-05)**: Without a local `prompts/` directory and `eval.py`, CI cannot detect regressions in generated milestone quality or verify constitutional constraints (zero hallucinated learning resources).

---

## 5. Recommended Remediation

1. **Clean Up Provider Dependencies**:
   - Removed `anthropic` and `openai` vendor SDKs from root `pyproject.toml` and `masir-planner/pyproject.toml`.
2. **Implement OpenAI-Compatible LiteLLM Client**:
   - Implemented `LiteLLMClient` in `planner.integrations.litellm_client` communicating over OpenAI wire protocol via `httpx`.
   - Reads `LITELLM_BASE_URL`, `LITELLM_API_KEY`, `LITELLM_TIMEOUT_SECONDS`, `LITELLM_MAX_RETRIES`, `LITELLM_CHAT_MODEL`, `AI_SIMPLE_FALLBACK` from environment with sensible placeholders.
   - Wired milestone synthesis into `RoadmapBuilder` with automatic fallback.
3. **Establish `prompts/` Directory & CI Eval (SAI-05)**:
   - Added `prompts/planner.compose_roadmap/`, `prompts/planner.suggest_roles/`, `prompts/planner.project_brief/`, and `prompts/planner.replan_message/` with versioned templates, system prompts, and schemas.
   - Added `prompts/golden.jsonl` benchmark fixtures and `prompts/eval.py` constitutional verification suite.
4. **Wire Simple-Mode Fallback (SAI-04)**:
   - Configured `RoadmapBuilder` to seamlessly degrade to deterministic template generation whenever LiteLLM is unavailable, times out, or when `AI_SIMPLE_FALLBACK=true`.

---

## 6. Resolution Summary

- **Resolved In**: Group 1 implementation (LiteLLM Integration).
- **Status**: **CLOSED**
- **Verification**: `prompts/eval.py` passes 100% (4/4 tests). `test_litellm_integration.py` passes 5/5 tests. Full pytest suite passes 208/208 tests.

