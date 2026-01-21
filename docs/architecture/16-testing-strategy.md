# 16. Testing Strategy

## 16.1 Test Pyramid

| Level | Tools | Coverage |
|-------|-------|----------|
| Unit | pytest, Vitest + RTL | 80%+ |
| Integration | pytest + test DB, Vitest + MSW | 60%+ |
| E2E | Playwright | Critical paths |

## 16.2 Test Commands

```bash
# Backend
poetry run pytest
poetry run pytest --cov=app

# Frontend
pnpm test
pnpm test:coverage
pnpm test:e2e
```

---
