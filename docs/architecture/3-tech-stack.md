# 3. Tech Stack

This is the **DEFINITIVE technology selection** for CFO Assistant. All development must use these exact technologies and versions.

| Category | Technology | Version | Purpose | Rationale |
|----------|------------|---------|---------|-----------|
| **Frontend Language** | TypeScript | 5.3+ | Type-safe frontend development | Catch errors at compile time, better DX |
| **Frontend Framework** | Next.js | 14.x (App Router) | React framework with SSR | PRD specifies; fast dev, great DX, SSR capability |
| **UI Component Library** | Shadcn/ui | latest | Accessible, customizable components | PRD specifies; beautiful, copy-paste components |
| **CSS Framework** | Tailwind CSS | 3.4+ | Utility-first styling | PRD specifies; rapid styling, consistent design |
| **Charts** | Recharts | 2.x | Data visualization | PRD specifies; React-native, simple API |
| **State Management** | React Query (TanStack) | 5.x | Server state + cache | Perfect for API-heavy app; handles loading/error states |
| **Backend Language** | Python | 3.11+ | Backend logic, data processing | PRD specifies; strong data ecosystem |
| **Backend Framework** | FastAPI | 0.109+ | Async REST API | PRD specifies; modern, excellent OpenAPI docs |
| **Data Validation** | Pydantic | 2.x | Request/response validation | PRD specifies; critical for financial data integrity |
| **Database** | DuckDB | 0.10+ | Analytical queries, embedded | PRD specifies; fast columnar analytics, no server |
| **LLM Provider** | OpenAI | GPT-4o | Natural language interface | PRD specifies; reliable function calling |
| **LLM SDK** | openai-python | 1.x | OpenAI API client | Official SDK, async support |
| **File Storage** | Local filesystem | - | FEC file storage | MVP simplicity; S3 migration path clear |
| **Authentication** | None (MVP) | - | Single-user assumption | PRD Section 4.4: auth deferred |
| **Frontend Testing** | Vitest + RTL | 1.x / 14.x | Component & unit tests | PRD specifies; fast, React Testing Library |
| **Backend Testing** | pytest | 8.x | API & unit tests | PRD specifies; Python standard |
| **E2E Testing** | Playwright | 1.x | Critical user journeys | Modern, reliable, cross-browser |
| **Build Tool (FE)** | Next.js built-in | - | Frontend bundling | Integrated with Next.js |
| **Package Manager (FE)** | pnpm | 8.x | Fast, efficient deps | Disk efficient, strict |
| **Package Manager (BE)** | Poetry | 1.7+ | Python dependency management | Lock files, virtual envs |
| **Containerization** | Docker | 24+ | Dev environment, deployment | Reproducible environments |
| **Container Orchestration** | Docker Compose | 2.x | Multi-service local dev | Simple multi-container setup |
| **Linting (FE)** | ESLint + Prettier | 8.x / 3.x | Code quality | Industry standard |
| **Linting (BE)** | Ruff | 0.2+ | Python linting + formatting | Fast, replaces flake8/black |
| **API Documentation** | OpenAPI (auto) | 3.1 | API spec generation | FastAPI generates automatically |

---
