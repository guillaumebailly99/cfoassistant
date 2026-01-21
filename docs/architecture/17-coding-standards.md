# 17. Coding Standards

## 17.1 Critical Rules

| Rule | Description |
|------|-------------|
| **Type Safety** | All functions typed, no `any` |
| **API via Pydantic** | All schemas as Pydantic models |
| **Repository Pattern** | No direct DB access in routes/services |
| **Environment via Config** | Use `settings`, not `os.environ` |
| **Structured Logging** | Use logger with context, no `print()` |
| **Parameterized SQL** | Never concatenate user input |

## 17.2 Naming Conventions

| Element | Frontend | Backend |
|---------|----------|---------|
| Components | PascalCase | - |
| Functions | camelCase | snake_case |
| Files | kebab-case | snake_case |
| API Routes | - | kebab-case URLs |
| DB Tables | - | snake_case |

---
