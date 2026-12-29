<!--
SOURCE OF TRUTH: resana-pack/docs/rules/shared-ai-architecture.md (local-only, not on GitHub)
This file is a snapshot copied into this repository for self-containment.
DO NOT EDIT in this repository. Changes must go to the canonical copy in resana-pack,
then be re-copied into every product repo.

Synced from canonical: 2026-11-13
Next required sync check: end of Q1 2027

On re-sync, commit with:
    docs(shared-ai): sync shared-ai-architecture.md from resana-pack (<date>)

PR checklist includes: "If this PR changes shared-ai-architecture.md in
any other product repo, verify this repo is in sync."
-->

# Resana Shared AI Architecture

> This document is authoritative for how Resana services talk to AI. Where it conflicts with `engineering-handbook.md` §4 or §6.8, this document wins. Every service's `docs/rules/build-and-run-guide.md` links here for cross-cutting AI content instead of re-describing it.

---

## 1. Principles

- **AI-first:** Every Resana service is AI-first. Each service independently integrates AI in whatever way fits its domain (e.g., LangChain, LangGraph, PydanticAI, plain OpenAI SDK, HTTPX, custom orchestration). No single AI underlay framework is mandated across products.
- **No central AI product:** There is no "Resana AI Gateway product". Core does not sit in the AI request path. `resana.modules.ai` — if it exists at all — is not a proxy that other products call for AI.
- **One shared LiteLLM gateway:** A single shared LiteLLM deployment serves as the one and only AI gateway. Every service reaches LiteLLM directly using an OpenAI-compatible client.
- **Two chained gateways:** LiteLLM sits on top of 9router:
  $$\text{Service (OpenAI client)} \longrightarrow \text{LiteLLM} \longrightarrow \text{9router} \longrightarrow \text{Model Backends}$$
  Two chained gateways form the entire shared AI substrate.
- **Services own their AI lifecycle:** Prompts, agent logic, MCP tools, eval suites, PII handling, task-specific retries, and simple-mode fallbacks are owned and executed by each individual service. There is no shared prompt registry, no shared MCP aggregator, and no shared eval harness.
- **No third-party model keys in services:** Because services speak the OpenAI protocol to LiteLLM, no service ever holds a third-party model key (OpenAI, Anthropic, Gemini, etc.). Services hold only LiteLLM-issued virtual keys.
- **Autonomous agent framework choice:** Each product is free to select its own agent framework. No product is required to route AI through another product.

---

## 2. Request Path

```mermaid
flowchart LR
    subgraph Services ["Resana Services (AI-First)"]
        SA["Service A<br/>(OpenAI client)"]
        SB["Service B<br/>(OpenAI client)"]
        SN["Service N<br/>(OpenAI client)"]
    end

    subgraph Substrate ["Shared AI Substrate"]
        LLM["LiteLLM Gateway<br/>(Shared Deployment)"]
        NR["9router<br/>(Internal Routing Layer)"]
    end

    subgraph Backends ["Model Backends"]
        VLLM["In-Country vLLM / TEI<br/>(Qwen, Dorna, BGE-M3, etc.)"]
        EXT["Proxied External Models<br/>(OpenAI, Anthropic, etc.)"]
    end

    SA --> LLM
    SB --> LLM
    SN --> LLM
    LLM --> NR
    NR --> VLLM
    NR --> EXT
```

### Hop-by-Hop Breakdown

1. **Service Side:**
   Services interact via standard OpenAI-compatible client libraries. Connection coordinates are loaded exclusively from runtime environment variables (`LITELLM_BASE_URL` and `LITELLM_API_KEY`). Services do not know or care about upstream provider endpoints.

2. **LiteLLM (Shared Gateway):**
   A centralized deployment that acts as the primary API surface for all internal services. It holds upstream credentials, manages client-level virtual keys, enforces per-product quotas and rate limits, performs caching, handles retry logic, and standardizes all calls to the OpenAI wire protocol.

3. **9router (Underlay Routing Layer):**
   Internal routing layer directly underneath LiteLLM that fronts all model backends.
   - *What is known:* LiteLLM dispatches requests to 9router; 9router handles the low-level delivery to the backing inference engines and model endpoints.
   - *What is TBD / not yet documented:* Routing policies, high-availability guarantees, failover mechanisms, quota propagation, and egress topology for Iran network restrictions (see [Decision Log #D2](#7-decision-log-open)).

4. **Model Backends:**
   Includes self-hosted in-country inference instances (e.g., vLLM or TEI running Qwen, Dorna-Llama3, BGE-M3, etc.) and any approved external/proxied models. The exact target mapping and model catalog live in the [Decision Log](#7-decision-log-open).

---

## 3. What is Shared vs. Per-Service

| Concern | Shared (LiteLLM / 9router) | Per-Service |
|---|:---:|:---:|
| **Model access endpoint** | ✔ | |
| **Third-party model keys** | ✔ *(held by LiteLLM)* | |
| **Routing / caching / quota enforcement** | ✔ | |
| **Iran-restriction egress** | **TBD** *(see D2)* | |
| **Prompt definitions and templates** | | ✔ |
| **Agent framework choice** *(LangGraph, PydanticAI, etc.)* | | ✔ |
| **MCP server implementation** *(mounted at `/mcp`)* | | ✔ |
| **Eval suite** *(`prompts/`, `golden.jsonl`, `eval.py`)* | | ✔ |
| **PII masking rules and execution** | | ✔ |
| **Simple-mode heuristic fallback** | | ✔ |
| **Task-specific timeouts and retries** | | ✔ |

---

## 4. Client Conventions Every Service MUST Follow

1. **Use OpenAI-Compatible Clients:**
   Services must use standard OpenAI-compatible client libraries (e.g., `openai` Python SDK, `httpx`, `langchain-openai`, `pydantic-ai` with OpenAI provider).
2. **Read Base URL and API Key from Environment:**
   ```bash
   LITELLM_BASE_URL=https://litellm.internal.resana.ai/v1
   LITELLM_API_KEY=sk-resana-virtual-key-xxxx
   ```
   Always prefer the `LITELLM_*` naming convention. If a third-party framework strictly requires `OPENAI_*` variables, alias them in the service configuration and document it in the service's own `build-and-run-guide.md`.
3. **Never Hardcode Provider Model Names:**
   Do not hardcode specific vendor model identifiers (e.g., `gpt-4o-2024-08-06`, `claude-3-5-sonnet-20241022`) in application source code. Services must use LiteLLM aliases:
   - `chat-default` (general balanced text generation)
   - `chat-fast` (low-latency generation / fallback)
   - `embed-default` (semantic embedding)
   - `rerank-default` (document reranking)
   *(If specific aliases are not yet deployed in LiteLLM, mark as TBD and file an issue; see [D3](#7-decision-log-open)).*
4. **Mandatory Fallback Path for Every Call Site:**
   Every AI invocation must have a documented fallback mechanism (heuristic algorithm, deterministic rule, cached state, simple mode, or non-fatal graceful degradation). Document this fallback in the service's `build-and-run-guide.md`.
5. **No Direct Third-Party Egress:**
   Calling provider endpoints directly (such as `api.openai.com`, `api.anthropic.com`, or `generativelanguage.googleapis.com`) is strictly prohibited. All requests must route through `LITELLM_BASE_URL`.

---

## 5. Environment Variables (Every Service)

Every Resana service integrating AI must declare and consume these standard environment variables:

| Variable | Purpose | Required |
|---|---|:---:|
| `LITELLM_BASE_URL` | Base URL of the shared LiteLLM OpenAI-compatible endpoint | **Yes** |
| `LITELLM_API_KEY` | LiteLLM-issued virtual key for authentication and quota attribution | **Yes** |
| `LITELLM_TIMEOUT_SECONDS` | Client-side per-request timeout (e.g., `8` seconds) | **Yes** |
| `LITELLM_MAX_RETRIES` | Client-side retry count for transient network or 5xx failures | **Yes** |
| `AI_SIMPLE_FALLBACK` | Boolean (`true`/`false`) toggling non-AI degradation when gateway is unavailable | **Yes** |

---

## 6. Per-Service AI Capabilities (Catalog)

The 17 canonical Resana products (from `engineering-handbook.md` §2.2) and Core, with their respective domain-specific AI responsibilities:

| Suite | Product | Core AI Responsibility |
|---|---|---|
| **Talent (Job Seeker)** | **Jaryan** | Job ad deduplication, job title/skill normalization, ad content parsing, match scoring. |
| | **Vitrin** | Fact-locked CV tailoring, ATS compatibility scoring, bilingual CV localization. |
| | **Separ** | Employment contract clause analysis, risk classification, labor rights legal assistance. |
| | **Jooya** | Autonomous job hunting agent, tailored application drafting, candidate approval flows. |
| | **Masir** | Career trajectory modeling, skill gap diagnostics, dynamic weekly learning roadmaps. |
| | **Tajrobe** | Mentor-mentee matching, mentorship session prep briefings, topic recommendations. |
| **Hire (Employer)** | **Kadr** | Evidence-based resume screening, candidate scorecard synthesis, automated ATS pipeline actions. |
| | **Niroo** | Conversational recruiter for SMBs, job description drafting, chat-driven candidate shortlisting. |
| | **Fori** | High-volume frontline hiring conversational agent, automated SMS/chat screening, shift scheduling. |
| | **Moaref** | Referral candidate relevance matching, social referral copy generation, fraud detection. |
| | **Pazira** | Onboarding document information extraction, personalized 90-day onboarding checklists, policy Q&A. |
| | **Ahanroba** | Autonomous talent sourcing agent, personalized outreach drafting, candidate engagement CRM. |
| **Shared** | **Shafaf** | Review sentiment/topic extraction, salary benchmark normalization, anomaly detection. |
| | **Tavan** | Assessment question generation, automated open-ended answer grading, coding sandbox evaluation. |
| | **Tik** | Verification document OCR validation, identity cross-referencing, reference check summarization. |
| | **Sohbat** | Conversational voice/video interview bot, speech evaluation, structured interview analysis. |
| | **Vaght** | Natural language schedule negotiation, smart rescheduling, calendar conflict resolution. |
| **Core** | **resana-backend** | Platform marketplace matching algorithms, global search vectorization, security analytics. |
| | **resana-frontend** | Conversational UI helpers, localized client-side assistance, accessibility enhancements. |

---

## 7. Decision Log (Open)

These items require explicit architectural decisions by their respective owners:

| # | Decision | Owner | Status | Details |
|---|---|---|:---:|---|
| **D1** | Model sizes & alias mappings | AI Platform | **Open** | Sizing for primary LLMs (Qwen 2.5 7B vs 72B, Dorna-Llama3, BGE-M3) and mapping them to standard LiteLLM aliases. |
| **D2** | 9router behavior & resilience | AI Platform + Security | **Open** | Documenting 9router routing policies, failover mechanics, quota propagation, and Iran-restriction egress topology. |
| **D3** | LiteLLM aliases standardization | AI Platform | **Open** | Formalizing canonical alias naming (`chat-default`, `chat-fast`, `embed-default`, `rerank-default`) across environments. |
| **D4** | PII masking layer | Security | **Open** | Determining whether PII masking occurs strictly per-service, inside LiteLLM, or at the 9router boundary. |
| **D5** | GPU pool sizing per model role | Infra | **Open** | Sizing GPU nodes for in-country vLLM workloads vs external egress allocations. |
| **D6** | Per-product quota enforcement | AI Platform | **Open** | Verifying if LiteLLM attributes usage via `X-Resana-Product` headers or dedicated virtual keys per product. |

---

## 8. Anti-Patterns to Watch for in Each Service

During code reviews and CI audits, flag the following anti-patterns:

| ID | Anti-Pattern | Where to Check | Remediation |
|---|---|---|---|
| **SAI-01** | Service holds direct OpenAI/Anthropic/Gemini API keys | Service `.env`, Helm values, Vault | Remove key; replace with `LITELLM_API_KEY`. |
| **SAI-02** | Service hardcodes vendor model names (e.g. `gpt-4o`) | Service codebase | Use canonical LiteLLM alias (`chat-default`, etc.). |
| **SAI-03** | Service directly contacts external provider endpoints | Service HTTP clients, egress logs | Route all calls to `LITELLM_BASE_URL`. |
| **SAI-04** | Service lacks fallback logic when LiteLLM is unavailable | Service call sites | Implement `AI_SIMPLE_FALLBACK` heuristic logic. |
| **SAI-05** | Service missing `prompts/` evaluation suite | Service repository | Add versioned prompt files, `golden.jsonl`, and `eval.py`. |
| **SAI-06** | Service does not expose its own MCP server at `/mcp` | `apps/api/main.py` | Mount FastMCP server directly on `/mcp`. |
| **SAI-07** | Shared prompt registry or central eval harness created | Repositories / Core | Move prompts and evals into individual service repositories. |

---

## 9. What This Document is NOT

- **Not a model catalog:** Exact model versions and hosting details belong in the [Decision Log (#D1)](#7-decision-log-open).
- **Not a prompt registry:** Prompts and evaluation data are owned independently by each product repo in `prompts/`.
- **Not a PII policy:** PII masking rules and compliance requirements are specified under [D4](#7-decision-log-open).
- **Not an Iran-resilience spec:** Infrastructure resilience strategies for Iran network constraints are tracked under [D2](#7-decision-log-open).
- **Not a 9router spec:** Low-level 9router configuration and internals are managed by the AI Platform team under [D2](#7-decision-log-open).

---

## 10. References

- `docs/engineering-handbook.md` §2.2: Canonical product list and suite taxonomy.
- `docs/engineering-handbook.md` §6.9: Per-service MCP server mounting at `/mcp`.
- `docs/engineering-handbook.md` §9.8: Per-service versioned prompts and CI eval suites (`prompts/`, `golden.jsonl`, `eval.py`).
- Each service's `docs/rules/build-and-run-guide.md`: Links to this document for cross-cutting AI architecture and documents product-specific AI integration.
