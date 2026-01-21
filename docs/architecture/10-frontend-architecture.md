# 10. Frontend Architecture

## 10.1 Project Structure

```
frontend/src/
├── app/                          # Next.js App Router
│   ├── layout.tsx
│   ├── page.tsx                  # Chat (home)
│   ├── upload/page.tsx
│   ├── kpis/page.tsx
│   └── data/page.tsx
├── components/
│   ├── ui/                       # Shadcn primitives
│   ├── chat/                     # Chat components
│   ├── upload/                   # Upload components
│   ├── kpi/                      # KPI components
│   ├── traceability/             # Audit trail
│   └── charts/                   # Visualizations
├── hooks/                        # Custom React hooks
├── services/                     # API client layer
├── lib/                          # Utilities
├── types/                        # TypeScript types
└── styles/globals.css
```

## 10.2 State Management

- **Server state:** TanStack Query for API data caching
- **UI state:** React useState for local state
- **No global store needed:** App is API-driven

## 10.3 API Client Pattern

```typescript
// services/api-client.ts
class ApiClient {
  async get<T>(path: string, options?: RequestOptions): Promise<T>;
  async post<T>(path: string, body: unknown): Promise<T>;
  async upload<T>(path: string, file: File): Promise<T>;
  streamSSE(path: string, body: unknown, onChunk: (data: string) => void): () => void;
}

export const apiClient = new ApiClient(API_BASE_URL);
```

---
