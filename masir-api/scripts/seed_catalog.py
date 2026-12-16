"""Starter catalogue: free official guides, and the Persian pages of ``catalog_fa.py``. Run by hand, never on startup:

    python scripts/seed_catalog.py

Every address was opened when it was added. No editor has reviewed these yet, so they have no quality score, and
nobody has tried them from inside Iran, so they are all labelled ``unchecked`` until somebody does.
"""

import asyncio
from collections.abc import Iterator
from typing import Any

from catalog_fa import CHECKED, PERSIAN, PROVIDERS
from sqlalchemy import select

from masir_api.database import close_db, session_scope
from masir_api.models import LearningResource, ResourceProvider, ResourceSkillTag, Skill

# provider: (website, [(title, address, format, level, [English skill names])])
CATALOG: dict[str, tuple[str, list[tuple[str, str, str, str, list[str]]]]] = {
    "MDN Web Docs": (
        "https://developer.mozilla.org",
        [
            ("JavaScript Guide", "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide", "text", "beginner", ["JavaScript & TypeScript"]),
            ("Accessibility", "https://developer.mozilla.org/en-US/docs/Web/Accessibility", "text", "beginner", ["Accessibility Standards (WCAG)"]),
            ("Web performance", "https://developer.mozilla.org/en-US/docs/Web/Performance", "text", "intermediate", ["Technical SEO & CWV"]),
        ],
    ),
    "TypeScript": (
        "https://www.typescriptlang.org",
        [("The TypeScript Handbook", "https://www.typescriptlang.org/docs/handbook/intro.html", "text", "intermediate", ["JavaScript & TypeScript"])],
    ),
    "React": (
        "https://react.dev",
        [
            ("Quick Start", "https://react.dev/learn", "interactive", "beginner", ["React 19 & State Management"]),
            ("Managing State", "https://react.dev/learn/managing-state", "interactive", "intermediate", ["React 19 & State Management"]),
        ],
    ),
    "Next.js": (
        "https://nextjs.org",
        [("Learn Next.js", "https://nextjs.org/learn", "interactive", "beginner", ["Next.js App Router & SSR"])],
    ),
    "Tailwind CSS": (
        "https://tailwindcss.com",
        [("Responsive design", "https://tailwindcss.com/docs/responsive-design", "text", "beginner", ["Tailwind CSS & Responsive Layouts"])],
    ),
    "Playwright": (
        "https://playwright.dev",
        [("Writing tests", "https://playwright.dev/docs/writing-tests", "text", "beginner", ["Testing (Vitest, Playwright)", "Playwright & E2E Testing", "API Testing & Automation"])],
    ),
    "Python": (
        "https://www.python.org",
        [
            ("The Python Tutorial", "https://docs.python.org/3/tutorial/", "text", "beginner", ["Python & Asyncio", "Python & PyTorch", "Security Scripting with Python"]),
            ("asyncio", "https://docs.python.org/3/library/asyncio.html", "text", "intermediate", ["Python & Asyncio"]),
        ],
    ),
    "FastAPI": (
        "https://fastapi.tiangolo.com",
        [
            ("Tutorial - User Guide", "https://fastapi.tiangolo.com/tutorial/", "text", "beginner", ["FastAPI & Pydantic", "API Documentation & OpenAPI"]),
        ],
    ),
    "PostgreSQL": (
        "https://www.postgresql.org",
        [
            ("PostgreSQL Tutorial", "https://www.postgresql.org/docs/current/tutorial.html", "text", "beginner", ["PostgreSQL & SQLAlchemy", "Advanced SQL & CTEs"]),
            ("WITH Queries", "https://www.postgresql.org/docs/current/queries-with.html", "text", "intermediate", ["Advanced SQL & CTEs"]),
            ("Performance Tips", "https://www.postgresql.org/docs/current/performance-tips.html", "text", "advanced", ["Query Tuning & Indexing"]),
            ("High Availability, Load Balancing, and Replication", "https://www.postgresql.org/docs/current/high-availability.html", "text", "advanced", ["High Availability & Replication"]),
        ],
    ),
    "Docker": (
        "https://www.docker.com",
        [("Get started", "https://docs.docker.com/get-started/", "text", "beginner", ["Docker & Compose"])],
    ),
    "Kubernetes": (
        "https://kubernetes.io",
        [("Kubernetes Basics", "https://kubernetes.io/docs/tutorials/kubernetes-basics/", "text", "beginner", ["Kubernetes & Helm"])],
    ),
    "Valkey": (
        "https://valkey.io",
        [("Valkey topics", "https://valkey.io/topics/", "text", "intermediate", ["Valkey / Redis Caching"])],
    ),
    "Go": (
        "https://go.dev",
        [
            ("A Tour of Go", "https://go.dev/tour/", "interactive", "beginner", ["Go Language & Concurrency"]),
            ("Effective Go", "https://go.dev/doc/effective_go", "text", "intermediate", ["Go Language & Concurrency"]),
        ],
    ),
    "gRPC": (
        "https://grpc.io",
        [("Introduction to gRPC", "https://grpc.io/docs/what-is-grpc/introduction/", "text", "beginner", ["gRPC & Protocol Buffers"])],
    ),
    "Apache Kafka": (
        "https://kafka.apache.org",
        [("Apache Kafka Quickstart", "https://kafka.apache.org/quickstart", "text", "beginner", ["Apache Kafka & Event Streams", "Event-Driven Architecture"])],
    ),
    "Apache Spark": (
        "https://spark.apache.org",
        [("Getting Started with PySpark", "https://spark.apache.org/docs/latest/api/python/getting_started/index.html", "text", "beginner", ["Apache Spark & PySpark"])],
    ),
    "pandas": (
        "https://pandas.pydata.org",
        [("Getting started tutorials", "https://pandas.pydata.org/docs/getting_started/intro_tutorials/index.html", "text", "beginner", ["Pandas & Data Wrangling"])],
    ),
    "PyTorch": (
        "https://pytorch.org",
        [("Learn the Basics", "https://docs.pytorch.org/tutorials/beginner/basics/intro.html", "text", "beginner", ["Python & PyTorch"])],
    ),
    "Hugging Face": (
        "https://huggingface.co",
        [("LLM Course", "https://huggingface.co/learn/llm-course/chapter1/1", "text", "intermediate", ["Transformers & Tokenization", "NLP & Vector Databases"])],
    ),
    "MLflow": (
        "https://mlflow.org",
        [("MLflow documentation", "https://mlflow.org/docs/latest/", "text", "intermediate", ["Model Serving & MLOps"])],
    ),
    "Android Developers": (
        "https://developer.android.com",
        [
            ("Android Basics with Compose", "https://developer.android.com/courses/android-basics-compose/course", "interactive", "beginner", ["Jetpack Compose UI", "Kotlin & Coroutines"]),
        ],
    ),
    "Kotlin": (
        "https://kotlinlang.org",
        [("Coroutines guide", "https://kotlinlang.org/docs/coroutines-guide.html", "text", "intermediate", ["Kotlin & Coroutines"])],
    ),
    "Apple Developer": (
        "https://developer.apple.com",
        [("SwiftUI Tutorials", "https://developer.apple.com/tutorials/swiftui", "interactive", "beginner", ["Swift & SwiftUI"])],
    ),
    "Flutter": (
        "https://flutter.dev",
        [
            ("Flutter documentation", "https://docs.flutter.dev/", "text", "beginner", ["Dart & Flutter Framework"]),
            ("State management", "https://docs.flutter.dev/data-and-backend/state-mgmt/intro", "text", "intermediate", ["State Management (Bloc/Riverpod)"]),
        ],
    ),
    "React Native": (
        "https://reactnative.dev",
        [("Introduction", "https://reactnative.dev/docs/getting-started", "interactive", "beginner", ["React Native & Expo Ecosystem"])],
    ),
    "OWASP": (
        "https://owasp.org",
        [("OWASP Top Ten", "https://owasp.org/www-project-top-ten/", "text", "beginner", ["Web Security & OWASP Top 10"])],
    ),
    "Google SRE": (
        "https://sre.google",
        [
            ("Site Reliability Engineering", "https://sre.google/sre-book/table-of-contents/", "book", "intermediate", ["Observability & Alerting", "Incident Response & RCA"]),
        ],
    ),
    "GitHub Docs": (
        "https://docs.github.com",
        [("Understanding GitHub Actions", "https://docs.github.com/en/actions", "text", "beginner", ["CI/CD (GitLab, GitHub Actions)"])],
    ),
    "HashiCorp": (
        "https://developer.hashicorp.com",
        [("Terraform tutorials", "https://developer.hashicorp.com/terraform/tutorials", "text", "beginner", ["Terraform / Ansible"])],
    ),
    "Grafana k6": (
        "https://k6.io",
        [("Get started with k6", "https://grafana.com/docs/k6/latest/get-started/", "text", "beginner", ["Performance Testing (k6)"])],
    ),
    "Figma": (
        "https://www.figma.com",
        [("Figma Learn", "https://help.figma.com/hc/en-us", "text", "beginner", ["Figma & Design Systems"])],
    ),
    "Scrum Guides": (
        "https://scrumguides.org",
        [("The Scrum Guide", "https://scrumguides.org/scrum-guide.html", "text", "beginner", ["Scrum & Kanban Facilitation"])],
    ),
    "Google Search Central": (
        "https://developers.google.com/search",
        [("SEO Starter Guide", "https://developers.google.com/search/docs/fundamentals/seo-starter-guide", "text", "beginner", ["Technical SEO & CWV", "Search Console & GA4"])],
    ),
    "Solidity": (
        "https://soliditylang.org",
        [("Introduction to Smart Contracts", "https://docs.soliditylang.org/en/latest/introduction-to-smart-contracts.html", "text", "beginner", ["Solidity & EVM Mechanics"])],
    ),
    "Write the Docs": (
        "https://www.writethedocs.org",
        [("Docs as Code", "https://www.writethedocs.org/guide/docs-as-code/", "text", "beginner", ["Markdown & Docs-as-Code"])],
    ),
    "OpenAPI Initiative": (
        "https://www.openapis.org",
        [("Getting Started with OpenAPI", "https://learn.openapis.org/", "text", "beginner", ["API Documentation & OpenAPI"])],
    ),
}


def rows() -> Iterator[tuple[str, str, dict[str, Any], list[str]]]:
    """(provider, its website, the resource's fields, English skill names)"""
    for name, (website, resources) in CATALOG.items():
        for title, url, format_, level, taught in resources:
            yield name, website, {"title": title, "url": url, "language": "en", "format": format_, "level": level, "price_usd": 0}, taught
    for title, url, level, hours, price, taught in PERSIAN:
        name, website, format_ = PROVIDERS[url.split("/")[2]]
        fields = {"title": title, "url": url, "language": "fa", "format": format_, "level": level}
        yield name, website, {**fields, "duration_hours": hours, "price_toman": price, "last_checked": CHECKED}, taught


async def seed() -> int:
    added = 0
    async with session_scope() as session:
        skills = {skill.name_en: skill.id for skill in (await session.scalars(select(Skill))).all()}
        for name, website, fields, taught in rows():
            if await session.scalar(select(LearningResource.id).where(LearningResource.url == fields["url"])):
                continue
            provider = await session.scalar(select(ResourceProvider).where(ResourceProvider.name == name))
            if provider is None:
                provider = ResourceProvider(name=name, website_url=website, affiliate_program=False)
                session.add(provider)
                await session.flush()
            session.add(
                LearningResource(
                    provider_id=provider.id,
                    access_label="unchecked",
                    is_affiliate=False,
                    skill_tags=[ResourceSkillTag(skill_id=skills[s], relevance_score=1.0) for s in taught if s in skills],
                    **fields,
                )
            )
            added += 1
        await session.commit()
    return added


async def main() -> None:
    print(f"{await seed()} resources added")
    await close_db()


if __name__ == "__main__":
    asyncio.run(main())
