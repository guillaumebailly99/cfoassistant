# 12. Unified Project Structure

```
cfo-assistant/
├── .github/workflows/            # CI/CD
│   ├── ci.yaml
│   └── deploy.yaml
├── frontend/                     # Next.js application
├── backend/                      # Python FastAPI
├── config/                       # Shared configuration
│   ├── mappings/                 # Column mappings
│   │   ├── fec_standard.json
│   │   └── fec_sage.json
│   └── aggregates/
│       └── default.json          # KPI definitions
├── data/                         # Local storage (gitignored)
│   ├── cfo_assistant.duckdb
│   └── uploads/
├── docs/
│   ├── prd.md
│   └── architecture.md
├── scripts/                      # Utility scripts
├── docker-compose.yaml
├── docker-compose.prod.yaml
├── .env.example
├── .gitignore
└── README.md
```

---
