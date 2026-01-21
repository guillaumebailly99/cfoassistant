# 20. Appendix

## 20.1 Configuration Files

**config/aggregates/default.json:**
```json
{
  "aggregates": [
    {"code": "CA", "name": "Chiffre d'Affaires", "formula": "SUM", "accounts": ["70%", "71%", "72%"]},
    {"code": "ACHATS", "name": "Achats Consommés", "formula": "SUM", "accounts": ["60%"], "sign": -1},
    {"code": "MB", "name": "Marge Brute", "formula": "CALC", "expression": "CA + ACHATS"},
    {"code": "PERSONNEL", "name": "Charges de Personnel", "formula": "SUM", "accounts": ["64%"], "sign": -1},
    {"code": "EBITDA", "name": "EBITDA", "formula": "CALC", "expression": "MB + PERSONNEL"}
  ]
}
```

## 20.2 PRD Traceability

| PRD Requirement | Architecture Section |
|-----------------|---------------------|
| FR1-FR4 (Data Ingestion) | Sections 4, 6, 9 |
| FR5-FR8 (Versioning) | Sections 4.4, 9 |
| FR9-FR11 (Aggregates) | Sections 4.5, 6, Appendix |
| FR12-FR16 (Chat) | Sections 6, 7, 8 |
| FR17-FR18 (Explanation) | Section 8.2 |
| FR19-FR21 (UI) | Section 10 |
| NFR1-NFR2 (Performance) | Section 15.2 |
| NFR3 (Deterministic) | Section 2.5 |
| NFR9 (Config) | Section 12, Appendix |

---

*Document generated: January 6, 2026*  
*Architecture Version: 1.0*  
*Status: Ready for Development*

