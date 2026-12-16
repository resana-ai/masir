"""Thirty roles with the skills they need, as an editorial starting point. Run by hand, never on startup:

    python scripts/seed_roles.py

Market shares are not seeded: they are counted from real postings by ``masir_api.workers.jobs``.
"""

import asyncio
from typing import Any

from sqlalchemy import select

from masir_api.database import close_db, session_scope
from masir_api.models import Role, RoleSkillRequirement, Skill

ROLES_DATA: list[dict[str, Any]] = [
    {
        "slug": "frontend-developer",
        "title_fa": "توسعه‌دهنده فرانت‌اند (React / Next.js)",
        "title_en": "Frontend Developer (React / Next.js)",
        "category": "software_engineering",
        "level": "mid",
        "isco_code": "2512",
        "description_fa": "پیاده‌سازی واسط‌های کاربری تعاملی، بهینه‌سازی بارگذاری صفحات و پیاده‌سازی رندرینگ کلاینت و سرور.",
        "description_en": "Building reactive user interfaces, optimizing Core Web Vitals and SSR/CSR with Next.js and TypeScript.",
        "skills": [
            {"name_fa": "جاوااسکریپت و تایپ‌اسکریپت", "name_en": "JavaScript & TypeScript", "importance": "essential", "min_level": 3},
            {"name_fa": "ری‌اکت (React 19)", "name_en": "React 19 & State Management", "importance": "essential", "min_level": 3},
            {"name_fa": "تلویند سی‌اس‌اس و ریسپانسیو", "name_en": "Tailwind CSS & Responsive Layouts", "importance": "essential", "min_level": 2},
            {"name_fa": "نکست‌جی‌اس (Next.js)", "name_en": "Next.js App Router & SSR", "importance": "essential", "min_level": 2},
            {"name_fa": "تست‌نویسی فرانت‌اند", "name_en": "Testing (Vitest, Playwright)", "importance": "bonus", "min_level": 2},
        ]
    },
    {
        "slug": "backend-python-developer",
        "title_fa": "توسعه‌دهنده بک‌اند (Python / FastAPI)",
        "title_en": "Backend Developer (Python / FastAPI)",
        "category": "software_engineering",
        "level": "mid",
        "isco_code": "2512",
        "description_fa": "طراحی و توسعه وب‌سرویس‌های مقیاس‌پذیر، مدیریت پایگاه‌های داده رابطه‌ای و ناهمگام، و کشینگ.",
        "description_en": "Designing high-throughput asynchronous REST APIs, relational databases and distributed caching.",
        "skills": [
            {"name_fa": "پایتون و Asyncio", "name_en": "Python & Asyncio", "importance": "essential", "min_level": 3},
            {"name_fa": "فست‌ای‌پی‌آی (FastAPI)", "name_en": "FastAPI & Pydantic", "importance": "essential", "min_level": 3},
            {"name_fa": "پایگاه داده پستگرس‌کیوال", "name_en": "PostgreSQL & SQLAlchemy", "importance": "essential", "min_level": 2},
            {"name_fa": "داکر و استقرار کانتینری", "name_en": "Docker & Compose", "importance": "essential", "min_level": 2},
            {"name_fa": "ردیس / والکی (Redis/Valkey)", "name_en": "Valkey / Redis Caching", "importance": "bonus", "min_level": 2},
        ]
    },
    {
        "slug": "data-analyst",
        "title_fa": "تحلیل‌گر داده (Data Analyst)",
        "title_en": "Data Analyst (SQL / Python / BI)",
        "category": "data_ai",
        "level": "junior",
        "isco_code": "2511",
        "description_fa": "استخراج بینش‌های کسب‌وکاری، تمیزسازی داده‌ها، تصویرسازی و ساخت داشبوردهای تحلیلی.",
        "description_en": "Transforming raw data into actionable decision-making dashboards, statistical testing, and ETL cleaning.",
        "skills": [
            {"name_fa": "کوئری‌های پیشرفته SQL", "name_en": "Advanced SQL & CTEs", "importance": "essential", "min_level": 3},
            {"name_fa": "پانداس و پاکسازی داده", "name_en": "Pandas & Data Wrangling", "importance": "essential", "min_level": 2},
            {"name_fa": "ابزارهای هوش تجاری (PowerBI/Metabase)", "name_en": "PowerBI & Metabase", "importance": "essential", "min_level": 2},
            {"name_fa": "آمار کاربردی و تست A/B", "name_en": "Applied Statistics & A/B Testing", "importance": "bonus", "min_level": 2},
        ]
    },
    {
        "slug": "devops-engineer",
        "title_fa": "مهندس دواپس و زیرساخت ابری",
        "title_en": "DevOps & Cloud Engineer",
        "category": "infrastructure",
        "level": "mid",
        "isco_code": "2519",
        "description_fa": "خودکارسازی خطوط تحویل پیوسته، مدیریت کانتینرها، و پایش دسترسی‌پذیری سرویس‌ها.",
        "description_en": "Automating continuous delivery pipelines, orchestration, infrastructure-as-code, and observability.",
        "skills": [
            {"name_fa": "لینوکس و شل اسکریپتینگ", "name_en": "Linux Systems & Bash", "importance": "essential", "min_level": 3},
            {"name_fa": "کوبرنتیز (Kubernetes)", "name_en": "Kubernetes & Helm", "importance": "essential", "min_level": 2},
            {"name_fa": "خطوط CI/CD", "name_en": "CI/CD (GitLab, GitHub Actions)", "importance": "essential", "min_level": 3},
            {"name_fa": "زیرساخت به عنوان کد (Terraform)", "name_en": "Terraform / Ansible", "importance": "bonus", "min_level": 2},
        ]
    },
    {
        "slug": "product-manager",
        "title_fa": "مدیر محصول (Product Manager)",
        "title_en": "Product Manager",
        "category": "product_management",
        "level": "mid",
        "isco_code": "2431",
        "description_fa": "کشف نیازهای کاربران، اولویت‌بندی نیازمندی‌ها، تعریف OKR و هدایت تیم‌های چندتخصصی.",
        "description_en": "Leading user discovery, backlog grooming, outcome-based roadmapping, and cross-functional alignment.",
        "skills": [
            {"name_fa": "طراحی نقشه راه محصول و اولویت‌بندی", "name_en": "Product Roadmapping & Prioritization", "importance": "essential", "min_level": 3},
            {"name_fa": "تحلیل متریک‌های محصول و سنجه‌ها", "name_en": "Product Analytics & Funnels", "importance": "essential", "min_level": 2},
            {"name_fa": "مصاحبه با کاربر و تست کاربردپذیری", "name_en": "User Interviews & Discovery", "importance": "essential", "min_level": 2},
        ]
    },
    {
        "slug": "ui-ux-designer",
        "title_fa": "طراح رابط و تجربه کاربری (UI/UX)",
        "title_en": "UI/UX Product Designer",
        "category": "design",
        "level": "junior",
        "isco_code": "2166",
        "description_fa": "طراحی دیزاین سیستم، وایرفریم‌ها، پروتوتایپ‌های تعاملی و تست‌های دسترس‌پذیری.",
        "description_en": "Creating design systems, component libraries, interaction prototypes, and accessible user flows in Figma.",
        "skills": [
            {"name_fa": "فیگما و دیزاین سیستم‌ها", "name_en": "Figma & Design Systems", "importance": "essential", "min_level": 3},
            {"name_fa": "اصول دسترس‌پذیری (WCAG AA)", "name_en": "Accessibility Standards (WCAG)", "importance": "essential", "min_level": 2},
            {"name_fa": "پروتوتایپ و تست تعاملی", "name_en": "Prototyping & Usability Testing", "importance": "essential", "min_level": 2},
        ]
    },
    {
        "slug": "ml-engineer",
        "title_fa": "مهندس یادگیری ماشین (ML Engineer)",
        "title_en": "Machine Learning Engineer",
        "category": "data_ai",
        "level": "mid",
        "isco_code": "2512",
        "description_fa": "پیاده‌سازی و استقرار مدل‌های یادگیری عمیق، پردازش زبان طبیعی و بهینه‌سازی اینفرانس.",
        "description_en": "Developing and deploying production ML models, fine-tuning LLMs, inference optimization, and MLOps.",
        "skills": [
            {"name_fa": "پایتون و PyTorch", "name_en": "Python & PyTorch", "importance": "essential", "min_level": 3},
            {"name_fa": "استقرار مدل و MLOps", "name_en": "Model Serving & MLOps", "importance": "essential", "min_level": 2},
            {"name_fa": "پردازش زبان طبیعی (NLP)", "name_en": "NLP & Vector Databases", "importance": "bonus", "min_level": 2},
        ]
    },
    {
        "slug": "qa-automation-engineer",
        "title_fa": "مهندس تضمین کیفیت و تست خودکار (QA)",
        "title_en": "QA Automation Engineer",
        "category": "software_engineering",
        "level": "junior",
        "isco_code": "2519",
        "description_fa": "طراحی سناریوهای آزمون E2E، اعتبارسنجی APIها و خودکارسازی فرآیند تست نرم‌افزار.",
        "description_en": "Writing automated end-to-end integration test suites, API contracts, and regression pipelines.",
        "skills": [
            {"name_fa": "پلی‌رایت و سلنیوم", "name_en": "Playwright & E2E Testing", "importance": "essential", "min_level": 2},
            {"name_fa": "تست وب‌سرویس و Postman", "name_en": "API Testing & Automation", "importance": "essential", "min_level": 2},
            {"name_fa": "تست بار و عملکرد (k6)", "name_en": "Performance Testing (k6)", "importance": "bonus", "min_level": 1},
        ]
    },
    {
        "slug": "flutter-developer",
        "title_fa": "توسعه‌دهنده اپلیکیشن موبایل (Flutter)",
        "title_en": "Mobile App Developer (Flutter)",
        "category": "mobile_development",
        "level": "mid",
        "isco_code": "2514",
        "description_fa": "توسعه برنامه‌های کراس‌پلتفرم نیتیو برای اندروید و iOS با فریم‌ورک فلاتر.",
        "description_en": "Building responsive cross-platform native applications using Flutter, Dart, and Bloc architecture.",
        "skills": [
            {"name_fa": "دارت و فلاتر (Flutter & Dart)", "name_en": "Dart & Flutter Framework", "importance": "essential", "min_level": 3},
            {"name_fa": "مدیریت وضعیت با Bloc/Riverpod", "name_en": "State Management (Bloc/Riverpod)", "importance": "essential", "min_level": 3},
            {"name_fa": "اتصال به REST API و کش آفلاین", "name_en": "REST APIs & Offline Storage", "importance": "essential", "min_level": 2},
        ]
    },
    {
        "slug": "cybersecurity-analyst",
        "title_fa": "کارشناس امنیت سایبری و ارزیابی نفوذ",
        "title_en": "Cybersecurity & SOC Analyst",
        "category": "security",
        "level": "junior",
        "isco_code": "2529",
        "description_fa": "شناسایی آسیب‌پذیری‌های وب، مانیتورینگ رخدادهای امنیتی و رعایت الزامات OWASP.",
        "description_en": "Vulnerability scanning, web application security (OWASP Top 10), incident monitoring and triage.",
        "skills": [
            {"name_fa": "مفاهیم امنیت وب و OWASP", "name_en": "Web Security & OWASP Top 10", "importance": "essential", "min_level": 2},
            {"name_fa": "شبکه و پروتکل‌های امن", "name_en": "Network Protocols & Hardening", "importance": "essential", "min_level": 2},
            {"name_fa": "اسکریپت‌نویسی امنیت با پایتون", "name_en": "Security Scripting with Python", "importance": "bonus", "min_level": 2},
        ]
    },
    {
        "slug": "blockchain-smart-contracts",
        "title_fa": "توسعه‌دهنده قراردادهای هوشمند (Solidity / Web3)",
        "title_en": "Smart Contracts & Web3 Developer",
        "category": "software_engineering",
        "level": "mid",
        "isco_code": "2512",
        "description_fa": "طراحی پروتکل‌های غیرمتمرکز، نگارش قراردادهای سالیدیتی و بهینه‌سازی گس.",
        "description_en": "Writing audited smart contracts in Solidity, gas optimization, and Web3 integration.",
        # Deliberately sample size < 30 to test statistical disclosure badge!
        "skills": [
            {"name_fa": "سالیدیتی و ماشین مجازی اتریوم", "name_en": "Solidity & EVM Mechanics", "importance": "essential", "min_level": 3},
            {"name_fa": "تست و امنیت قراردادها (Hardhat)", "name_en": "Hardhat & Contract Testing", "importance": "essential", "min_level": 2},
        ]
    },
    {
        "slug": "golang-systems-developer",
        "title_fa": "توسعه‌دهنده بک‌اند و سیستم با Go (Golang)",
        "title_en": "Golang Backend & Systems Engineer",
        "category": "software_engineering",
        "level": "senior",
        "isco_code": "2512",
        "description_fa": "معماری میکروسرویس‌های پرسرعت با مدیریت همروندی Goroutines و کانال‌ها.",
        "description_en": "High-performance microservices architectures leveraging Go concurrency primitives and gRPC.",
        "skills": [
            {"name_fa": "زبان Go و Goroutines", "name_en": "Go Language & Concurrency", "importance": "essential", "min_level": 3},
            {"name_fa": "وب‌سرویس‌های gRPC و Protobuf", "name_en": "gRPC & Protocol Buffers", "importance": "essential", "min_level": 3},
            {"name_fa": "پایگاه‌های داده NoSQL و کش", "name_en": "Distributed Systems & NoSQL", "importance": "essential", "min_level": 2},
        ]
    },
    # 18 additional high-demand roles to reach 30 complete roles
    {
        "slug": "scrum-master",
        "title_fa": "اسکرام مستر و مربی چابک (Agile Coach)",
        "title_en": "Scrum Master & Agile Coach",
        "category": "product_management",
        "level": "mid",
        "isco_code": "2421",
        "description_fa": "تسهیل رویدادهای اسکرام، رفع موانع تیم و ارتقای فرهنگ چابک در سازمان.",
        "description_en": "Facilitating Scrum ceremonies, removing impediments, and mentoring cross-functional agility.",
        "skills": [
            {"name_fa": "تسهیل‌گری اسکرام و کانبان", "name_en": "Scrum & Kanban Facilitation", "importance": "essential", "min_level": 3},
            {"name_fa": "مدیریت جیرا و معیارهای تحویل", "name_en": "Jira & Velocity Tracking", "importance": "essential", "min_level": 2},
        ]
    },
    {
        "slug": "technical-writer",
        "title_fa": "نویسنده فنی و مستندسازی نرم‌افزار",
        "title_en": "Technical Writer & Documentation Specialist",
        "category": "content_operations",
        "level": "junior",
        "isco_code": "2641",
        "description_fa": "تهیه مستندات APIها، راهنماهای کاربری و ساخت پورتال‌های مستندسازی با Markdown.",
        "description_en": "Authoring developer docs, OpenAPI references, and clear technical guides.",
        # Sample size < 30
        "skills": [
            {"name_fa": "مستندسازی API و OpenAPI", "name_en": "API Documentation & OpenAPI", "importance": "essential", "min_level": 2},
            {"name_fa": "مارک‌داون و ابزارهای Docs-as-Code", "name_en": "Markdown & Docs-as-Code", "importance": "essential", "min_level": 2},
        ]
    },
    {
        "slug": "bi-developer",
        "title_fa": "توسعه‌دهنده هوش تجاری (BI Developer)",
        "title_en": "Business Intelligence (BI) Developer",
        "category": "data_ai",
        "level": "mid",
        "isco_code": "2511",
        "description_fa": "طراحی انباره‌های داده (Data Warehouse)، مدل‌سازی بعدی و گزارش‌های تحلیلی.",
        "description_en": "Dimensional data modeling, building SSIS/ETL pipelines, and enterprise executive reports.",
        "skills": [
            {"name_fa": "مدل‌سازی داده و Star Schema", "name_en": "Dimensional Modeling & Star Schema", "importance": "essential", "min_level": 3},
            {"name_fa": "خطوط انتقال داده (ETL Pipelines)", "name_en": "ETL Engineering", "importance": "essential", "min_level": 2},
        ]
    },
    {
        "slug": "ios-developer-swift",
        "title_fa": "توسعه‌دهنده نیتیو iOS (Swift / SwiftUI)",
        "title_en": "Native iOS Developer (Swift / SwiftUI)",
        "category": "mobile_development",
        "level": "mid",
        "isco_code": "2514",
        "description_fa": "توسعه نرم‌افزارهای نیتیو اپل با زبان سوییفت و رعایت رهنمودهای اپ‌استور.",
        "description_en": "Building modern iOS applications using Swift, SwiftUI, and Combine.",
        "skills": [
            {"name_fa": "سوییفت و SwiftUI", "name_en": "Swift & SwiftUI", "importance": "essential", "min_level": 3},
            {"name_fa": "معماری MVVM و Combine", "name_en": "MVVM Architecture & Combine", "importance": "essential", "min_level": 2},
        ]
    },
    {
        "slug": "android-developer-kotlin",
        "title_fa": "توسعه‌دهنده نیتیو اندروید (Kotlin / Jetpack Compose)",
        "title_en": "Native Android Developer (Kotlin)",
        "category": "mobile_development",
        "level": "mid",
        "isco_code": "2514",
        "description_fa": "پیاده‌سازی واسط‌های کاربری مدرن با Jetpack Compose و کاتلین کوروتینز.",
        "description_en": "Modern Android app development with Kotlin, Jetpack Compose, Coroutines, and Flow.",
        "skills": [
            {"name_fa": "کاتلین و کوروتینز", "name_en": "Kotlin & Coroutines", "importance": "essential", "min_level": 3},
            {"name_fa": "جت‌پک کامپوز (Jetpack Compose)", "name_en": "Jetpack Compose UI", "importance": "essential", "min_level": 2},
        ]
    },
    {
        "slug": "cloud-security-architect",
        "title_fa": "معمار امنیت ابری و کنترل دسترسی",
        "title_en": "Cloud Security Architect",
        "category": "security",
        "level": "senior",
        "isco_code": "2529",
        "description_fa": "طراحی سیاست‌های اعتماد صفر (Zero Trust)، مدیریت کلیدها و امنیت زیرساخت ابری.",
        "description_en": "Zero-trust architectures, IAM governance, secret management, and compliance controls.",
        # Sample size < 30
        "skills": [
            {"name_fa": "امنیت ابر و معماری Zero Trust", "name_en": "Zero-Trust Cloud Architecture", "importance": "essential", "min_level": 3},
            {"name_fa": "مدیریت دسترسی و IAM", "name_en": "IAM Governance & Policies", "importance": "essential", "min_level": 3},
        ]
    },
    {
        "slug": "seo-growth-specialist",
        "title_fa": "کارشناس ارشد سئو فنی و رشد دیجیتال",
        "title_en": "Technical SEO & Growth Specialist",
        "category": "marketing",
        "level": "mid",
        "isco_code": "2431",
        "description_fa": "بهینه‌سازی فنی وب‌سایت‌ها، تحلیل داده‌های سرچ کنسول و تدوین استراتژی محتوا.",
        "description_en": "Technical SEO audits, Core Web Vitals optimization, Search Console analytics, and schema markup.",
        "skills": [
            {"name_fa": "سئو فنی و بهینه‌سازی سرعت سایت", "name_en": "Technical SEO & CWV", "importance": "essential", "min_level": 3},
            {"name_fa": "گوگل سرچ کنسول و آنالیتیکس", "name_en": "Search Console & GA4", "importance": "essential", "min_level": 2},
        ]
    },
    {
        "slug": "nlp-engineer",
        "title_fa": "مهندس پردازش زبان طبیعی فارسی و مدل‌های زبانی",
        "title_en": "Persian NLP & LLM Engineer",
        "category": "data_ai",
        "level": "senior",
        "isco_code": "2512",
        "description_fa": "تیونینگ مدل‌های زبانی بزرگ، ساخت پایپ‌لاین‌های RAG و پردازش متن زبان فارسی.",
        "description_en": "Fine-tuning LLMs, building production RAG pipelines, tokenizers, and Persian corpus linguistics.",
        "skills": [
            {"name_fa": "پایپ‌لاین‌های RAG و وکتور دیتابیس", "name_en": "RAG Architectures & Vector DBs", "importance": "essential", "min_level": 3},
            {"name_fa": "پردازش متن و ترنسفورمرها (HuggingFace)", "name_en": "Transformers & Tokenization", "importance": "essential", "min_level": 3},
        ]
    },
    {
        "slug": "embedded-systems-c",
        "title_fa": "مهندس سیستم‌های نهفته و اینترنت اشیاء (C/C++)",
        "title_en": "Embedded Systems & IoT Engineer (C/C++)",
        "category": "hardware_iot",
        "level": "mid",
        "isco_code": "2152",
        "description_fa": "برنامه‌نویسی میکروکنترلرها، پروتکل‌های ارتباطی سخت‌افزاری و سیستم‌های بی‌درنگ RTOS.",
        "description_en": "Firmware engineering, microcontrollers (STM32, ESP32), RTOS scheduling, and hardware buses.",
        "skills": [
            {"name_fa": "زبان C برای میکروکنترلرها", "name_en": "Embedded C & Firmware", "importance": "essential", "min_level": 3},
            {"name_fa": "پروتکل‌های سخت‌افزاری (SPI, I2C, UART)", "name_en": "Hardware Protocols (SPI, I2C)", "importance": "essential", "min_level": 2},
        ]
    },
    {
        "slug": "data-engineer",
        "title_fa": "مهندس کلان‌داده و پایپ‌لاین داده (Data Engineer)",
        "title_en": "Big Data & Pipeline Engineer",
        "category": "data_ai",
        "level": "mid",
        "isco_code": "2511",
        "description_fa": "طراحی خطوط انتقال داده، پردازش استریم و توزیع‌شده با ابزارهای آپاچی.",
        "description_en": "Building scalable ETL/ELT pipelines, streaming transformations, Apache Kafka, and Spark.",
        "skills": [
            {"name_fa": "آپاچی اسپارک و پای‌اسپارک (PySpark)", "name_en": "Apache Spark & PySpark", "importance": "essential", "min_level": 3},
            {"name_fa": "آپاچی کافکا (Kafka)", "name_en": "Apache Kafka & Event Streams", "importance": "essential", "min_level": 2},
        ]
    },
    {
        "slug": "site-reliability-engineer",
        "title_fa": "مهندس قابلیت اطمینان سایت (SRE)",
        "title_en": "Site Reliability Engineer (SRE)",
        "category": "infrastructure",
        "level": "senior",
        "isco_code": "2519",
        "description_fa": "مدیریت خطاهای سیستم، تعیین SLA/SLO، بهینه‌سازی ظرفیت و پاسخ‌دهی به حوادث.",
        "description_en": "SLO/SLA management, capacity planning, chaos engineering, and incident response automation.",
        "skills": [
            {"name_fa": "پایش و هشدار (Prometheus/Grafana)", "name_en": "Observability & Alerting", "importance": "essential", "min_level": 3},
            {"name_fa": "مدیریت بحران و تحلیل ریشه‌ای (RCA)", "name_en": "Incident Response & RCA", "importance": "essential", "min_level": 3},
        ]
    },
    {
        "slug": "database-administrator-dba",
        "title_fa": "مدیر ارشد پایگاه داده (PostgreSQL DBA)",
        "title_en": "Database Administrator (PostgreSQL DBA)",
        "category": "infrastructure",
        "level": "senior",
        "isco_code": "2521",
        "description_fa": "تنظیم کارایی کوئری‌ها، مدیریت پشتیبان‌گیری، رپلیکیشن و پایداری کلاسترهای پایگاه داده.",
        "description_en": "PostgreSQL performance tuning, WAL replication, disaster recovery, and indexing optimization.",
        "skills": [
            {"name_fa": "تیونینگ و ایندکس‌گذاری دیتابیس", "name_en": "Query Tuning & Indexing", "importance": "essential", "min_level": 4},
            {"name_fa": "رپلیکیشن و پشتیبان‌گیری پیشرفته", "name_en": "High Availability & Replication", "importance": "essential", "min_level": 3},
        ]
    },
    {
        "slug": "graphic-brand-designer",
        "title_fa": "طراح هویت بصری و گرافیک برند",
        "title_en": "Brand Identity & Graphic Designer",
        "category": "design",
        "level": "junior",
        "isco_code": "2166",
        "description_fa": "خلق کتابچه هویت بصری، نشان‌واره‌ها و محتوای تصویری تبلیغاتی استاندارد.",
        "description_en": "Designing brand guidelines, typography systems, vector illustrations, and digital assets.",
        "skills": [
            {"name_fa": "ایلاستریتور و فوتوشاپ", "name_en": "Adobe Illustrator & Photoshop", "importance": "essential", "min_level": 3},
            {"name_fa": "تایپوگرافی فارسی و طراحی لوگو", "name_en": "Persian Typography & Identity", "importance": "essential", "min_level": 2},
        ]
    },
    {
        "slug": "content-strategist",
        "title_fa": "استراتژیست محتوا و کپی‌رایتر تخصصی",
        "title_en": "Content Strategist & Copywriter",
        "category": "marketing",
        "level": "junior",
        "isco_code": "2642",
        "description_fa": "تدوین تقویم محتوایی، لحن برند و نگارش متون بازاریابی جذب مخاطب.",
        "description_en": "Content roadmap architecture, brand tone of voice, editorial guidelines, and high-converting copy.",
        "skills": [
            {"name_fa": "کپی‌رایتینگ و نگارش خلاقانه", "name_en": "Copywriting & Storytelling", "importance": "essential", "min_level": 3},
            {"name_fa": "تقویم محتوا و بازاریابی ورودی", "name_en": "Inbound Marketing & Calendar", "importance": "essential", "min_level": 2},
        ]
    },
    {
        "slug": "software-architect",
        "title_fa": "معمار ارشد نرم‌افزار (Software Architect)",
        "title_en": "Lead Software Architect",
        "category": "software_engineering",
        "level": "senior",
        "isco_code": "2512",
        "description_fa": "تصمیم‌گیری‌های کلان معماری سیستم، الگوهای توزیع‌شده و استانداردهای کدنویسی سازمانی.",
        "description_en": "Enterprise system design, modular DDD boundaries, event-driven integration, and governance.",
        "skills": [
            {"name_fa": "طراحی معماری توزیع‌شده و DDD", "name_en": "Distributed Design & DDD", "importance": "essential", "min_level": 4},
            {"name_fa": "الگوهای رویدادمحور (Event-Driven)", "name_en": "Event-Driven Architecture", "importance": "essential", "min_level": 3},
        ]
    },
    {
        "slug": "react-native-developer",
        "title_fa": "توسعه‌دهنده اپلیکیشن با React Native",
        "title_en": "React Native Mobile Developer",
        "category": "mobile_development",
        "level": "mid",
        "isco_code": "2514",
        "description_fa": "توسعه برنامه‌های موبایل با جاوااسکریپت و تایپ‌اسکریپت و ماژول‌های پل نیتیو.",
        "description_en": "Cross-platform mobile applications using React Native, Expo, and native bridge integrations.",
        "skills": [
            {"name_fa": "ری‌اکت نیتیو و اکسپو (Expo)", "name_en": "React Native & Expo Ecosystem", "importance": "essential", "min_level": 3},
            {"name_fa": "بهینه‌سازی کارایی رندر موبایل", "name_en": "Mobile Performance Optimization", "importance": "essential", "min_level": 2},
        ]
    },
    {
        "slug": "quantum-computing-researcher",
        "title_fa": "پژوهشگر محاسبات کوانتومی و الگوریتم‌ها",
        "title_en": "Quantum Computing Algorithm Researcher",
        "category": "data_ai",
        "level": "senior",
        "isco_code": "2120",
        "description_fa": "مدل‌سازی مدارهای کوانتومی با Qiskit و بررسی الگوریتم‌های شبیه‌سازی.",
        "description_en": "Designing quantum circuit simulations, Qiskit implementations, and complexity research.",
        # Sample size < 30
        "skills": [
            {"name_fa": "شبیه‌سازی کوانتومی با Qiskit", "name_en": "Quantum Circuits & Qiskit", "importance": "essential", "min_level": 3},
        ]
    },
    {
        "slug": "crm-marketing-automation",
        "title_fa": "کارشناس اتوماسیون بازاریابی و CRM",
        "title_en": "Marketing Automation & CRM Specialist",
        "category": "marketing",
        "level": "junior",
        "isco_code": "2431",
        "description_fa": "سگمنتیشن کاربران، طراحی سفر مشتری و اجرای کمپین‌های وفادارسازی.",
        "description_en": "Customer journey mapping, automated email/SMS workflows, retention loops, and analytics.",
        "skills": [
            {"name_fa": "اتوماسیون سفر مشتری و سگمنتیشن", "name_en": "Customer Segmentation & Journeys", "importance": "essential", "min_level": 2},
            {"name_fa": "ابزارهای پوش و پیامک (چابک/وبینار)", "name_en": "Push Notification & SMS Tooling", "importance": "essential", "min_level": 2},
        ]
    }
]

# skill: what should come before it
PREREQUISITES: dict[str, list[str]] = {
    "React 19 & State Management": ["JavaScript & TypeScript"],
    "Next.js App Router & SSR": ["React 19 & State Management"],
    "Testing (Vitest, Playwright)": ["JavaScript & TypeScript"],
    "FastAPI & Pydantic": ["Python & Asyncio"],
    "PostgreSQL & SQLAlchemy": ["Python & Asyncio"],
    "Kubernetes & Helm": ["Docker & Compose"],
    "Docker & Compose": ["Linux Systems & Bash"],
    "Query Tuning & Indexing": ["Advanced SQL & CTEs"],
    "Dimensional Modeling & Star Schema": ["Advanced SQL & CTEs"],
    "Transformers & Tokenization": ["Python & PyTorch"],
    "Jetpack Compose UI": ["Kotlin & Coroutines"],
    "MVVM Architecture & Combine": ["Swift & SwiftUI"],
    "State Management (Bloc/Riverpod)": ["Dart & Flutter Framework"],
    "Hardhat & Contract Testing": ["Solidity & EVM Mechanics"],
}


async def seed() -> int:
    added = 0
    async with session_scope() as session:
        skills = {skill.name_en: skill for skill in (await session.scalars(select(Skill))).all()}
        for data in ROLES_DATA:
            if await session.scalar(select(Role.id).where(Role.slug == data["slug"])):
                continue
            role = Role(**{key: value for key, value in data.items() if key != "skills"})
            for need in data["skills"]:
                skill = skills.get(need["name_en"])
                if skill is None:
                    skill = Skill(name_fa=need["name_fa"], name_en=need["name_en"], category=data["category"])
                    skills[need["name_en"]] = skill
                    session.add(skill)
                    await session.flush()
                role.skill_requirements.append(
                    RoleSkillRequirement(
                        skill_id=skill.id,
                        skill_name_fa=need["name_fa"],
                        skill_name_en=need["name_en"],
                        importance=need["importance"],
                        min_level=need["min_level"],
                    )
                )
            session.add(role)
            added += 1
        for name, before in PREREQUISITES.items():
            if name in skills and not skills[name].prerequisite_skill_ids:
                skills[name].prerequisite_skill_ids = [str(skills[b].id) for b in before if b in skills]
        await session.commit()
    return added


async def main() -> None:
    print(f"{await seed()} roles added")
    await close_db()


if __name__ == "__main__":
    asyncio.run(main())
