<p align="center"><img src="masir-web/public/reference/mark.svg" alt="Masir" width="64" height="64"></p>

<h1 align="center">Masir</h1>

<p align="center"><strong>Make progress toward a role, one week at a time</strong></p>

Tell Masir which role you want and how many hours you have this week. The assistant helps identify a skill to practice, break it into tasks and adjust the plan as you record what you can now do.

<p align="center">
<a href="docs/guide/en/features.md"><img src="docs/guide/badges/features.svg" alt="18 Guides" height="28"></a>
<a href="docs/guide/en/interfaces.md#http-operations"><img src="docs/guide/badges/interfaces.svg" alt="127 API" height="28"></a>
<a href="docs/guide/en/agents.md#registered-workflows"><img src="docs/guide/badges/agents.svg" alt="3 Workflows" height="28"></a>
<a href="docs/guide/en/interfaces.md#mcp-tools"><img src="docs/guide/badges/tools.svg" alt="101 MCP tools" height="28"></a>
<a href="docs/guide/en/deployment.md#deploy-kubernetes"><img src="docs/guide/badges/kubernetes.svg" alt="5 Workloads" height="28"></a>
</p>

<p align="center">
<a href="DEVELOPMENT.md"><img src="docs/guide/badges/python.svg" alt="Python" height="28"></a>
<a href="docs/guide/en/interfaces.md"><img src="docs/guide/badges/fastapi.svg" alt="FastAPI" height="28"></a>
<a href="docs/architecture/system.json"><img src="docs/guide/badges/postgres.svg" alt="PostgreSQL" height="28"></a>
<a href="docs/guide/en/index.md"><img src="docs/guide/badges/web.svg" alt="Next.js" height="28"></a>
</p>

<p align="center">
<a href="docs/guide/en/index.md">Start here</a> · <a href="docs/guide/en/features.md">Features</a> · <a href="docs/guide/en/agents.md">AI agents</a> · <a href="docs/guide/en/deployment.md#deploy-kubernetes">Kubernetes</a> · <a href="docs/guide/en/deployment.md#deploy-infrastructure">OpenTofu &amp; Terraform</a> · <a href="docs/guide/en/interfaces.md">API and MCP</a> · <a href="docs/explore.html">Interactive manual (open from checkout)</a>
</p>

<p align="center">
<a href="docs/guide/en/features.md">
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/images/journey.png">
  <img src="docs/images/journey.gif" alt="Masir workflow. Set a target role → Make and start a roadmap → Finish a milestone" width="100%">
</picture>
</a>
</p>

**1** [Set a target role](docs/guide/en/features.md#topic-choose-goal) · **2** [Make and start a roadmap](docs/guide/en/features.md#topic-make-roadmap) · **3** [Finish a milestone](docs/guide/en/features.md#topic-finish-milestone)

### Inside Masir

Build a week of practice around the skill you need next. Choose a target role, see the skills you are missing and follow a weekly learning roadmap.

[![Masir home in dark mode](docs/images/resana-dark.png)](docs/guide/en/index.md)

## Start with a real task

### Turn one skill gap into a week of practice

Choose one target role and rate the skills you already use. Reserve two short sessions for a specific gap. Finish a milestone, record the evidence and revise the next week when your schedule changes.

**[Check how much of the eight-hour study plan is complete before starting the SQL exercise.](docs/guide/en/features.md#topic-weekly-plan)**

![Check how much of the eight-hour study plan is complete before starting the SQL exercise.](docs/images/workspace.png)

### Follow the workflow

<p align="center"><img src="docs/guide/figures/guide-choose-goal.svg" alt="Set a target role" width="624"></p>

| Step | Guide | How to check your work |
| --- | --- | --- |
| 1 | [Set a target role](docs/guide/en/features.md#topic-choose-goal) | Check the readiness estimate. A missing skill starts at level zero. |
| 2 | [Make and start a roadmap](docs/guide/en/features.md#topic-make-roadmap) | Read the order of milestones and the time commitment before starting the plan. |
| 3 | [Finish a milestone](docs/guide/en/features.md#topic-finish-milestone) | Finish or skip each prerequisite, then check the change in the skill level. |

**[Compare the 67% readiness estimate for Data Analyst with the 85% target.](docs/guide/en/features.md#topic-choose-goal)**

![Compare the 67% readiness estimate for Data Analyst with the 85% target.](docs/images/workflow.png)

> [!TIP]
> **The milestone has a concrete piece of evidence.** Choose an exercise you can finish this week. Link the artifact to its milestone. Compare any AI rewrite with your original reflection and undo unsupported changes before saving.

**[Rate the skills behind the goal and use the gaps to choose the next exercise.](docs/guide/en/features.md#topic-rate-skills)**

![Rate the skills behind the goal and use the gaps to choose the next exercise.](docs/images/detail.png)

### Turn a saved lesson into a question you can answer

Add a book or course you already use. Save a question in your own words and return to it when a review is due. Reveal the answer, compare it with what you remembered and reopen the original notes for context.

**[Track progress across a book, a video and other resources in your library.](docs/guide/en/features.md#topic-own-library)**

![Track progress across a book, a video and other resources in your library.](docs/images/page.png)

## AI agents and human review

<p>
<a href="docs/guide/en/agents.md"><img src="docs/guide/badges/copilot.svg" alt="AI assistant" height="28"></a>
<a href="docs/guide/en/agents.md#access-and-effects"><img src="docs/guide/badges/permissions.svg" alt="Permissions" height="28"></a>
</p>

Open Copilot in the relevant account. Try this request against a record you can inspect.

<p align="center"><img src="docs/guide/figures/ai.svg" alt="Request, assistant and review in Masir" width="624"></p>

> [!NOTE]
> Review my Masir library. Suggest two 25-minute practice sessions using resources I already saved. Leave the roadmap unchanged until I choose.

Choose **Review my reading progress** in the workflow guide. The registered agent is `resana.talent_copilot`. This sequence uses registered tools. Check that the milestone reflects work you completed. A course in the library is a resource. Mark progress only when the activity is done and preserve the evidence you would show a mentor.

<details>
<summary>Trace the agent’s tool calls</summary>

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

</details>

> [!IMPORTANT]
> Check the active account and workspace before confirming a proposal. If a tool stops at a permission or approval step, inspect the saved record before retrying.

[![The Masir AI guide and example request](docs/images/assistant-guide.png)](docs/guide/en/agents.md)

> [!CAUTION]
> An AI estimate can overstate progress. Attach an example of the work and compare it with the milestone criteria before recording mastery.

**[Reveal a review card’s answer and return to the original notes.](docs/guide/en/features.md#topic-review-cards)**

![Reveal a review card’s answer and return to the original notes.](docs/images/context.png)

## System design

Masir records goals, learning items and milestones. Check the evidence for a completed step. A study group topic has its own participants and approval. Use Tajrobe to find a mentor for a specific gap. Completed work can inform a Vitrin fact after you check the wording and evidence.

[![Masir system architecture, components and data flow](docs/images/system-design.png)](docs/images/system-design.svg)

Open the [architecture explorer](docs/architecture/explore.html) in your checkout. Select a service to follow the request, trace a Copilot review or change replica counts to see how Kubernetes resource requests change.

[Open the vector diagram](docs/images/system-design.svg) · [Diagram source](docs/architecture/system.py) · [Components and data paths](docs/architecture/system.json) · [Rendering instructions](docs/architecture/render.md)

<details>
<summary>Trace an individual request</summary>

```mermaid
flowchart LR
  U["Learner"] --> W["Target role"]
  W --> P["Masir API"]
  P --> C["Weekly milestone"]
  C --> S[("A saved learning plan")]
  U -. "Connected workflow" .-> A["Resana Copilot"]
  A --> G["Core identity and tool policy"]
  G --> P
  A -. "Optional inference" .-> M["Model router"]
  S --> V["Learning plan"]
```

</details>

**127 documented HTTP operations** · **101 MCP tools** · **3 guided workflows** · **18 feature guides**

Use the [interface inventory](docs/guide/en/interfaces.md) to identify the operation and its product. The [interactive reference](masir-web/public/reference/index.html) includes the exported request and response definitions. A registered tool still needs the relevant user's access and an enabled product.

## Install with Docker

<p>
<a href="docs/guide/en/deployment.md#deploy-docker"><img src="docs/guide/badges/docker.svg" alt="Docker Compose" height="28"></a>
</p>

Run these commands in a checkout of this repository with Docker, Compose v2 and Make available. Start Core before Compose. Its default network is resana-core_default. If your Core project has another name, set RESANA_NETWORK to the existing network. The web session secret is required. Use the service credential issued for masir-api.

```bash
set -eu
test -f .env || cp .env.example .env
make dev
```

Open [the development site](http://localhost:3350). Reserve the published host ports `3350`, `9350` when running the complete development stack. Use the same Compose project when reading the logs.

```bash
docker compose ps
docker compose logs --tail=60 web masir-api jobs
```

[Deployment guide](docs/guide/en/deployment.md) · [First workflow](docs/guide/en/features.md) · [Developer setup](DEVELOPMENT.md)

## Kubernetes and Helm

<p>
<a href="docs/guide/en/deployment.md#deploy-kubernetes"><img src="docs/guide/badges/helm.svg" alt="Helm" height="28"></a>
</p>

<p align="center"><img src="docs/guide/figures/kubernetes.svg" alt="Masir Helm chart and 5 workloads" width="624"></p>

The [masir chart](deploy/helm/masir/Chart.yaml) describes 5 application components. Inspect its [values](deploy/helm/masir/values.yaml) and render a preview before selecting an environment.

```bash
set -eu
umask 077
chart=deploy/helm/masir
helm lint "$chart"
preview=$(mktemp)
helm template masir "$chart" --namespace resana > "$preview"
grep '^kind:' "$preview" | sort | uniq -c
printf 'Review %s locally\n' "$preview"
```

| Chart key | Enabled | Replicas | CPU request | Memory request | Autoscaling |
| --- | --- | --- | --- | --- | --- |
| `components.web` | Yes | 2 | 100m | 192Mi | HPA 2–10 |
| `components.api` | Yes | 2 | 200m | 256Mi | HPA 2–10 |
| `components.relay` | Yes | 1 | 100m | 192Mi | Off |
| `components.consumer` | Yes | 1 | 100m | 192Mi | Off |
| `components.jobs` | Yes | 1 | 100m | 192Mi | Off |

At the chart minimum, 7 application pods request 0.9 CPU cores and 1,472 MiB of RAM. [Compare replica counts](docs/explore.html?lang=en#kubernetes) in the downloaded guide and export the estimate as JSON.

The table shows requests per replica and the chart’s autoscaling range. A dash means the value is unspecified. KEDA workloads require its operator and event sources.

> [!WARNING]
> Allow capacity for data services, system pods and overlapping replicas during a rollout. Keep cluster credentials and production values out of the checkout.

Verify the API can reload a saved goal and the jobs worker can process scheduled learning tasks. Compare milestone dates with the user’s time zone before rescheduling a reminder.

## Ansible release checks

<p>
<a href="docs/guide/en/deployment.md#deploy-ansible"><img src="docs/guide/badges/ansible.svg" alt="Ansible" height="28"></a>
</p>

Use [the release playbook](deploy/ansible/release.yml) from the product checkout. The initial check leaves the cluster unchanged. Prepare an absolute, private values file for your target environment.

```bash
python3.13 -m venv .release-venv
. .release-venv/bin/activate
python -m pip install ansible==13.8.0
ansible-galaxy collection list kubernetes.core
helm version --short
ansible-playbook -i localhost, deploy/ansible/release.yml --check
```

[Review values, rollout and recovery](docs/guide/en/deployment.md) before enabling an install. Choose a single owner for a release. Check the existing state before switching tools.

## OpenTofu, Terraform and GitOps

<p>
<a href="docs/guide/en/deployment.md#deploy-infrastructure"><img src="docs/guide/badges/tofu.svg" alt="OpenTofu" height="28"></a>
<a href="deploy/cloud/preview/main.tf"><img src="docs/guide/badges/terraform.svg" alt="Terraform" height="28"></a>
<a href="docs/guide/en/deployment.md#deploy-vagrant"><img src="docs/guide/badges/vagrant.svg" alt="Vagrant" height="28"></a>
<a href="docs/guide/en/deployment.md#deploy-flux"><img src="docs/guide/badges/flux.svg" alt="Flux GitOps" height="28"></a>
</p>

<p align="center"><img src="docs/guide/figures/infrastructure.svg" alt="OpenTofu, Helm and Terraform" width="624"></p>

Compare a local render of the masir chart with the Helm provider. Install Python 3.10+, Helm 3 and one of the two supported engines. Pick one command and set the preview Kubernetes version to match your target.

```bash
python3 deploy/cloud/run.py preview tofu --kube-version 1.35.0
python3 deploy/cloud/run.py preview terraform --kube-version 1.35.0
```

The sample chart renders **28 Kubernetes objects** without test hooks. Open the [OpenTofu guide](docs/explore.html?lang=en&engine=tofu#infrastructure) or [Terraform guide](docs/explore.html?lang=en&engine=terraform#infrastructure) in the checkout to compare the JSON counts, then review the plan with the release owner.

| Path | What it does |
| --- | --- |
| [OpenTofu and Terraform](deploy/cloud/preview/main.tf) | Compare resources by kind with a provider plan. The preview has no writable release. |
| [Remote state](deploy/cloud/release/main.tf) | Prepare a separate stage, review the Kubernetes namespace and lock state before applying a plan. |
| [Vagrant lab](deploy/cloud/Vagrantfile) | Package the chart at HEAD. Compare both engines in an isolated Ubuntu or Debian guest. |
| [Flux GitOps](deploy/cloud/run.py) | Generate a suspended HelmRelease for a reviewed Git source and a namespace-scoped values Secret. |

### Verify a release from GitHub and GHCR

<p>
<a href="docs/releases.md"><img src="docs/guide/badges/ghcr.svg" alt="GHCR" height="28"></a>
<a href=".github/workflows/release.yml"><img src="docs/guide/badges/signatures.svg" alt="Signatures" height="28"></a>
</p>

[Download the release package](https://github.com/resana-ai/masir/releases) · [Browse GitHub Packages](https://github.com/orgs/resana-ai/packages)

Before rolling out Masir, match the signed container images to the Helm chart and Git commit. The [release guide](docs/releases.md) lists the image paths, checksums and verification commands.

[Follow the release, VM and GitOps instructions](docs/guide/en/deployment.md) · [Explore the interactive guide](docs/explore.html#infrastructure)

## Explore the guides

[![Masir interactive manual in dark mode](docs/images/manual-dark.png)](docs/explore.html)

Open `docs/explore.html` from the checkout in your browser. Select a numbered part of the illustration, search for a feature with **Ctrl+K** and follow its links to the relevant API and agent tools. The Markdown editions work directly in the repository.

[English guides](docs/guide/en/index.md) · [Workflow steps](docs/guide/en/agents.md) · [API inventory](docs/guide/en/interfaces.md)

[Docker Compose](docs/guide/en/deployment.md#deploy-docker) · [Helm](docs/guide/en/deployment.md#deploy-kubernetes) · [Ansible](docs/guide/en/deployment.md#deploy-ansible) · [OpenTofu and Terraform](docs/guide/en/deployment.md#deploy-infrastructure) · [Vagrant](docs/guide/en/deployment.md#deploy-vagrant) · [Flux](docs/guide/en/deployment.md#deploy-flux)
