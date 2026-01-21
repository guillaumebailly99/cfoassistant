# Brainstorming Session Results

**Session Date:** January 5, 2026  
**Facilitator:** Business Analyst Mary (📊)  
**Project:** CFO Assistant — Financial Data Platform

---

## Executive Summary

**Topic:** CFO Assistant Platform — a tool that ingests messy financial data from multiple sources (SAP, Excel, FEC files), normalizes it into a unified model, and enables natural-language Q&A with AI-powered explanations and predictions.

**Session Goals:** Define the architecture, data model, and MVP scope for a tool that gives CFOs instant access to financial figures with full traceability and intelligent explanations.

**Techniques Used:** First Principles Thinking (focused ideation on roadmap and architecture)

**Total Ideas Generated:** 40+ design decisions across data model, architecture, and tech stack

### Key Themes Identified

- **Core Value = "Snap of Fingers" Moment**: CFO in a meeting gets instant answers + explanation
- **Trust Through Traceability**: Every number must be auditable back to source
- **Hybrid Intelligence**: LLM understands and explains, Engine calculates reliably
- **MVP-First Approach**: Start with FEC files, single entity, French PCG
- **Explanation is the Differentiator**: Not just "what" but "why" numbers changed

---

## The Problem Being Solved

> *"Financial data quality in companies is sparse, scattered across SAP exports, Excel files, FEC, etc. CFOs need a single source of truth that can answer 'why is margin down while revenue is up?' — automatically."*

### Current Pain Points

| Pain | Impact |
|------|--------|
| Data scattered across systems | Hours to find a single number |
| Manual consolidation in Excel | Error-prone, time-consuming |
| No traceability | CFO can't verify where numbers come from |
| No explanations | Numbers without context are useless |
| Dependency on teams | CFO must ask analysts, wait for answers |

### Target User

**Primary:** CFO / Finance Director  
**Secondary:** Financial Controllers, FP&A Analysts

---

## Technique Sessions

### First Principles Thinking — Core Value

**Question:** What is the absolute minimum a CFO needs to get value?

**Answer:** The "Snap of Fingers" moment:
- CFO is in a client meeting
- Gets asked about a number
- In seconds: has the answer AND the explanation AND the traceability
- No more waiting for teams to dig through data

### First Principles Thinking — Data Foundation

**Question:** What data must exist for instant answers to work?

**Answers:**

| Building Block | Purpose |
|----------------|---------|
| Data already ingested | Numbers exist somewhere queryable |
| Natural language interface | CFO asks in plain French/English |
| Source traceability | Know where every number came from |
| Explanation engine | Not just "12%" but "because X, Y, Z" |

**Hardest Challenges Identified:**
1. **Data Ingestion & Unified Model** — diverse formats → one coherent structure
2. **NL → Data Intelligence** — interpreting intent, mapping to right data

---

## Data Model Design

### Data Source Priority

| Priority | Data Type | Why |
|----------|-----------|-----|
| 🥇 MVP | **FEC / General Ledger** | Most granular — all journal entries |
| 🥈 Derived | P&L, Balance Sheet, Cash Flow | Aggregations built from ledger |
| 🥉 Later | Budget vs. Actual | Comparison layer |
| 🏅 Future | Operational metrics | Business driver connections |

### Core Dimensions for Queries

| Dimension | Detail | Query Pattern |
|-----------|--------|---------------|
| Date / Period | P&L → ranges; Balance → point-in-time | "Q3 revenue" vs "Balance Dec 31" |
| Account Number | Linked to Plan Comptable Général (PCG) | "All 607xxx accounts" |
| Operation Detail | Journal entry label/description | For drill-down |
| Debit / Credit | The amounts | Core of every calculation |

### MVP Scope Decisions

| Included | Deferred |
|----------|----------|
| Single entity | Multi-entity / Consolidation |
| French PCG | International chart of accounts |
| Core FEC fields | Cost centers / Analytic axes |
| Basic aggregates | Complex conditional formulas |

### Data Model Schema

```
SOURCE_FILES                    OPERATIONS (heart of system)
─────────────                   ─────────────────────────────
• file_id                       • operation_id (EcritureNum)
• filename                      • source_file_id (FK)
• source_type (fec, sap...)     • journal_code
• period (2026-01)              • journal_label
• version (v1, v2...)           • operation_date
• imported_at                   • account_number
• imported_by                   • account_label
• status (active/archived)      • aux_account_number
                                • aux_account_label
ACCOUNTS (PCG reference)        • document_ref
────────────────────            • document_date
• account_number                • operation_label
• account_label                 • debit
• account_class (6, 7...)       • credit
• account_type                  • currency
                                • amount_currency

OPERATION_HISTORY (audit trail)
───────────────────────────────
• history_id
• operation_id
• previous_debit
• previous_credit
• changed_at
• source_file_id (which version caused change)
```

---

## Versioning & Traceability System

### Versioning Rule

| Principle | Behavior |
|-----------|----------|
| **New version = Truth** | V2 completely replaces V1. No review gates. |
| **History = Background** | Old versions preserved silently. Always auditable. |
| **Trust the source** | New file from accountant = new truth |

### File-Based Versioning Logic

- Files matched by naming convention: `FEC_2026_01_v1`, `FEC_2026_01_v2`
- Same prefix = same period, different version
- Operation-level tracking via FEC operation ID (`EcritureNum`)

### Traceability UX

| Layer | What CFO Sees |
|-------|---------------|
| **Surface** | The current number — clean, fast |
| **On Click** | Audit trail: all versions, timestamps, source files, who imported |

---

## Column Mapping System

### Design Decision

**Approach:** Simple JSON config file per source type (not AI-assisted for MVP)

### Config Structure

```json
{
  "mapping_name": "FEC_Standard",
  "columns": {
    "journal_code": "JournalCode",
    "journal_label": "JournalLib",
    "operation_id": "EcritureNum",
    "operation_date": "EcritureDate",
    "account_number": "CompteNum",
    "account_label": "CompteLib",
    "aux_account_number": "CompAuxNum",
    "aux_account_label": "CompAuxLib",
    "document_ref": "PieceRef",
    "document_date": "PieceDate",
    "operation_label": "EcritureLib",
    "debit": "Debit",
    "credit": "Credit",
    "currency": "DeviseCode",
    "amount_currency": "MontantDevise"
  }
}
```

### File Organization

```
config/
└── mappings/
    ├── fec_standard.json
    ├── fec_sage.json
    ├── fec_sap.json
    └── excel_balance.json
```

---

## Management Aggregates System

### Design Decision

**Approach:** JSON config with formulas, account patterns, references between aggregates

### Config Structure

```json
{
  "aggregates": [
    {
      "name": "Chiffre d'Affaires",
      "code": "CA",
      "formula": "SUM",
      "accounts": ["701%", "702%", "707%"]
    },
    {
      "name": "Achats Consommés",
      "code": "ACHATS",
      "formula": "SUM",
      "accounts": ["601%", "602%", "607%"]
    },
    {
      "name": "Marge Brute",
      "code": "MB",
      "formula": "CALC",
      "expression": "CA - ACHATS"
    }
  ]
}
```

### Rules

- `SUM` → sum all matching accounts
- `CALC` → arithmetic on other aggregate codes
- `%` → wildcard for account patterns

---

## Natural Language Interface Design

### Question Types Supported

| Type | Example | Priority |
|------|---------|----------|
| Point Query | "What was revenue in Q3?" | ✅ MVP |
| Breakdown | "Show revenue by account type" | ✅ MVP |
| Comparison | "Q3 vs Q3 last year" | ✅ MVP |
| **Explanation** | "WHY did margin decrease?" | ✅ MVP (differentiator) |
| Forecast | "What will cash look like?" | 🔜 Phase 2 |

### Hybrid Architecture

```
CFO Question
     │
     ▼
┌─────────────────────────────────────┐
│           LLM LAYER                 │
│  • Understands question             │
│  • Knows data inventory             │
│  • Knows aggregate definitions      │
│  • Generates tool calls             │
└─────────────────────────────────────┘
     │
     ▼  Tool calls: get_aggregate("MB", "Q4")
┌─────────────────────────────────────┐
│       CALCULATION ENGINE            │
│  • Executes queries (deterministic) │
│  • Calculates aggregates            │
│  • Returns structured results       │
└─────────────────────────────────────┘
     │
     ▼  Returns: {marge_q4: 1.2M, ...}
┌─────────────────────────────────────┐
│        LLM LAYER (again)            │
│  • Analyzes results                 │
│  • Identifies drivers               │
│  • Generates explanation            │
│  • Suggests visualizations          │
└─────────────────────────────────────┘
     │
     ▼
Response with explanation + tables + charts
```

### LLM Tools Available

| Tool | Purpose |
|------|---------|
| `get_aggregate(code, period)` | Get an aggregate value |
| `compare_periods(code, p1, p2)` | Compare two periods |
| `breakdown_aggregate(code, period)` | Show components |
| `get_account_detail(pattern, period)` | Raw account data |
| `get_operations(filters)` | Drill to transactions |

### LLM Behavior Rules

| Rule | Behavior |
|------|----------|
| **Clarify first** | Ask clarifying questions before fetching data |
| **Data-aware** | Know what periods/granularity are available |
| **Honest limitations** | Say "I don't have this data" when true |
| **Conservative** | Don't assume — confirm with CFO |

---

## Full System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        CFO ASSISTANT                                 │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  FRONTEND / UI                                                       │
│  ├── Chat Interface (Q&A with CFO)                                  │
│  ├── Data Visualization (tables, charts)                            │
│  ├── Traceability Panel (click to see history)                      │
│  └── File Upload (import FEC, etc.)                                 │
│                                                                      │
│  API LAYER                                                           │
│  ├── /chat, /query                                                  │
│  ├── /upload, /mappings                                             │
│  ├── /aggregates, /operations                                       │
│  └── /history, /export                                              │
│                                                                      │
│  CORE ENGINES                                                        │
│  ├── LLM Layer (context, tools, response generation)                │
│  ├── Calculation Engine (queries, aggregates, comparisons)          │
│  └── Ingestion Engine (parser, mapper, versioning)                  │
│                                                                      │
│  DATA LAYER                                                          │
│  ├── Operations (journal entries)                                   │
│  ├── Accounts (PCG reference)                                       │
│  ├── Source Files (import metadata)                                 │
│  └── History (audit trail)                                          │
│                                                                      │
│  CONFIG LAYER                                                        │
│  ├── mappings/*.json (column mappings)                              │
│  ├── aggregates/*.json (management aggregates)                      │
│  └── company.json (context)                                         │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Tech Stack (Final)

| Layer | Technology | Why |
|-------|------------|-----|
| **Frontend** | Next.js + Tailwind + Shadcn/ui | Fast dev, great DX, beautiful UI |
| **Data Viz** | Recharts | Simple, React-native charts |
| **Backend** | Python + FastAPI | Modern, async, great LLM integration |
| **Validation** | Pydantic | Data integrity for financial data |
| **Database** | DuckDB | Fast analytics, columnar, perfect for aggregations |
| **LLM** | OpenAI GPT-4o | Reliable, good function calling |
| **Config** | JSON files | Simple, version-controllable |
| **File Storage** | Local filesystem (MVP) → S3 (later) | Start simple |

---

## Idea Categorization

### Immediate Opportunities

**1. FEC Ingestion + Basic Queries**
- Import FEC files with column mapping
- Store in DuckDB with full schema
- Basic queries: "What was revenue in January?"
- **Why immediate:** Foundation for everything else

**2. Traceability System**
- Version tracking on import
- Click-to-audit UI
- **Why immediate:** Builds CFO trust from day one

**3. Management Aggregates**
- JSON config for custom KPIs
- Calculate CA, MB, EBITDA from accounts
- **Why immediate:** CFOs need their own metrics, not just standard

### Future Innovations

**1. AI-Assisted Column Mapping**
- LLM auto-detects column mappings
- User confirms or adjusts
- **Timeline:** Phase 2

**2. Budget vs. Actual Comparison**
- Import budget files
- Compare to actuals with variance analysis
- **Timeline:** After core MVP stable

**3. Multi-Entity Consolidation**
- Multiple companies in one instance
- Elimination entries, currency conversion
- **Timeline:** Phase 3

### Moonshots

**1. Interactive Business Planning**
- CFO brainstorms with AI
- AI challenges assumptions with historical data
- Collaborative scenario modeling
- **Potential:** Transform how CFOs plan

**2. Predictive Analytics**
- Forecast cash flow, revenue, margins
- Based on historical patterns
- **Potential:** Proactive, not just reactive

---

## Action Planning

### Top 3 Priority Ideas

#### #1 Priority: FEC Ingestion + DuckDB Storage

- **Rationale:** Without data, nothing else works
- **Next steps:**
  1. Define FEC parser in Python
  2. Create DuckDB schema
  3. Build column mapping loader
  4. Test with sample FEC file
- **Resources:** Python, DuckDB, sample FEC
- **Timeline:** Week 1-2

#### #2 Priority: Management Aggregates Engine

- **Rationale:** CFOs need their own KPIs, not just raw data
- **Next steps:**
  1. Design aggregate JSON schema
  2. Build aggregate calculator
  3. Create French PCG reference data
  4. Test with CA, MB, EBITDA
- **Resources:** Accounting knowledge, Python
- **Timeline:** Week 2-3

#### #3 Priority: Chat Interface with Explanation

- **Rationale:** This is the core UX — the "snap of fingers" moment
- **Next steps:**
  1. Set up OpenAI function calling
  2. Define LLM tools (get_aggregate, compare, etc.)
  3. Build FastAPI chat endpoint
  4. Create Next.js chat UI
- **Resources:** OpenAI API, Next.js
- **Timeline:** Week 3-4

---

## Reflection & Follow-up

### What Worked Well

- First Principles approach forced clarity on core value
- Breaking down "hardest problems" first
- MVP scoping decisions (single entity, FEC only, etc.)
- Hybrid architecture separates concerns cleanly

### Areas for Further Exploration

- **UI/UX Design:** Detailed wireframes for chat + traceability
- **Security:** Authentication, data isolation for multi-tenant
- **Performance:** Query optimization for large FEC files
- **Testing:** How to validate financial calculations

### Recommended Follow-up Techniques

- **Mind Mapping:** Visualize UI flows and user journeys
- **Resource Constraints:** "Build MVP in 2 weeks" exercise
- **Role Playing:** Act as CFO to test conversation flows

### Questions That Emerged

- How large are typical FEC files? Performance implications?
- Should the system support multiple fiscal years in parallel?
- How to handle accounting corrections vs. true changes?
- What's the approval flow for imported data?

### Next Session Planning

- **Suggested topics:** UI wireframing, detailed API spec, test data strategy
- **Recommended timeframe:** 1-2 weeks after initial development starts
- **Preparation needed:** Sample FEC files, list of common CFO questions

---

*Session facilitated using the BMAD-METHOD™ brainstorming framework*

