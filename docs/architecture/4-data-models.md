# 4. Data Models

## 4.1 SourceFile

**Purpose:** Tracks every imported FEC file with full provenance metadata for audit trail.

```typescript
interface SourceFile {
  file_id: string;
  filename: string;
  source_type: 'FEC' | 'SAP' | 'EXCEL';
  period: string;
  version: number;
  imported_at: string;
  imported_by: string;
  status: 'pending' | 'success' | 'failed' | 'superseded';
  operations_count: number;
}
```

## 4.2 Operation

**Purpose:** A single journal entry (écriture comptable) from an FEC file.

```typescript
interface Operation {
  operation_id: string;
  source_file_id: string;
  journal_code: string;
  journal_label: string;
  operation_date: string;
  account_number: string;
  account_label: string;
  aux_account_number?: string;
  aux_account_label?: string;
  document_ref: string;
  document_date: string;
  operation_label: string;
  debit: number;
  credit: number;
  currency: string;
  amount_currency?: number;
}
```

## 4.3 Account

**Purpose:** French PCG (Plan Comptable Général) reference data.

```typescript
interface Account {
  account_number: string;
  account_label: string;
  account_class: 1 | 2 | 3 | 4 | 5 | 6 | 7;
  account_type: 'asset' | 'liability' | 'equity' | 'expense' | 'revenue';
}
```

## 4.4 OperationHistory

**Purpose:** Audit trail tracking changes when new file versions are imported.

```typescript
interface OperationHistory {
  history_id: string;
  operation_id: string;
  previous_debit: number;
  previous_credit: number;
  changed_at: string;
  source_file_id: string;
}
```

## 4.5 AggregateDefinition

**Purpose:** Configuration for management KPIs (loaded from JSON config).

```typescript
interface AggregateDefinition {
  code: string;
  name: string;
  formula: 'SUM' | 'CALC';
  accounts?: string[];
  expression?: string;
}
```

## 4.6 AggregateResult

**Purpose:** Calculated aggregate value returned from API queries.

```typescript
interface AggregateResult {
  code: string;
  name: string;
  value: number;
  period: string;
  currency: string;
  accounts_matched: number;
  source_files: string[];
  calculated_at: string;
}
```

## 4.7 ChatMessage

**Purpose:** A message in the conversation thread.

```typescript
interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  tool_calls?: ToolCall[];
  data_tables?: DataTable[];
  visualizations?: Visualization[];
}
```

## 4.8 Data Model Diagram

```mermaid
erDiagram
    SourceFile ||--o{ Operation : contains
    SourceFile ||--o{ OperationHistory : triggers
    Account ||--o{ Operation : categorizes
    Operation ||--o{ OperationHistory : tracks

    SourceFile {
        string file_id PK
        string filename
        string source_type
        string period
        int version
        datetime imported_at
        string status
    }

    Operation {
        string operation_id PK
        string source_file_id FK
        string journal_code
        date operation_date
        string account_number FK
        decimal debit
        decimal credit
    }

    Account {
        string account_number PK
        string account_label
        int account_class
        string account_type
    }

    OperationHistory {
        string history_id PK
        string operation_id FK
        decimal previous_debit
        decimal previous_credit
        datetime changed_at
        string source_file_id FK
    }
```

---
