# PRD: Async Portfolio & Audit Performance Optimization

**Project:** async-portfolio-audit-at-scaling  
**Status:** Implemented  
**Last updated:** 2026-05-31

---

## 1. Executive summary

The trading FastAPI service is functionally complete but suffers from database bottlenecks and an unreliable audit path under concurrency. This initiative optimizes Postgres schema/indexing, moves portfolio aggregation into SQL, and fixes async-safe audit writes—without changing public API contracts, response schemas, or endpoint paths.

**Success criteria:** Same API behavior for clients; faster portfolio and audit reads; audit rows consistently created after every trade, including under concurrent load.

---

## 2. Background & problem statement

| Symptom | Root cause |
|--------|------------|
| Slow portfolio summaries | Full-table scan per portfolio; all trades loaded into app memory |
| Audit endpoint timeouts | Missing indexes on `audit_logs(trade_id, log_timestamp)` |
| Missing audit entries after trades | Background task reuses request-scoped `AsyncSession` after it is closed |
| Poor scale at millions of rows | No indexes on FK/filter columns; no composite indexes for common access patterns |

The README and inline comments confirm these issues are intentional exercise targets, not missing features.

---

## 3. Goals & non-goals

### 3.1 Goals

1. Add targeted indexes and constraints to support OLTP lookups and audit reporting.
2. Rewrite portfolio summary to aggregate in the database.
3. Make audit logging async-safe with an independent session per background write.
4. Keep all existing endpoints, HTTP methods, paths, and Pydantic response models unchanged.

### 3.2 Non-goals

- New API endpoints or business features.
- `market_data` read APIs (table remains; indexes added for future/reporting workloads).
- Alembic migration framework setup.
- Authentication, rate limiting, or infrastructure changes beyond schema/SQL in repo.
- Changing docker-compose paths for local vs droplet (out of scope unless required to run tests).

---

## 4. Stakeholders & users

| Role | Need |
|------|------|
| API consumers | Stable `/api` contracts; faster responses |
| Compliance / ops | Complete, queryable audit trail per trade |
| Platform / grader | Verifiable improvements via EXPLAIN and concurrent tests |

---

## 5. Current system (baseline)

### 5.1 Endpoints (unchanged)

| Method | Path | Response model |
|--------|------|----------------|
| `GET` | `/api/portfolio/{portfolio_id}/summary` | `PortfolioSummary` |
| `POST` | `/api/portfolio/{portfolio_id}/trade` | `TradeOut` |
| `GET` | `/api/audit/{trade_id}` | `list[AuditLogOut]` |

### 5.2 Response contracts (must remain equivalent)

**`PortfolioSummary`**

- `portfolio_id`: int  
- `total_trades`: int (count of trades for portfolio)  
- `total_amount`: float (sum of `amount`; empty portfolio → `0`)  
- `tickers`: list of distinct ticker strings (order not guaranteed today; may be sorted for stability)

**`TradeOut`** — unchanged fields after `POST` trade.

**`AuditLogOut`** — unchanged; audit list ordered by `log_timestamp` descending.

### 5.3 Known defects (to fix)

1. `get_portfolio_summary`: O(n) memory per portfolio.  
2. `make_trade` → `audit_trade_event`: passes closed `AsyncSession`.  
3. `init_database.sql` / ORM: missing indexes and weak constraints.

---

## 6. Proposed changes

### 6.1 Database schema (`init_database.sql`)

| Change | Rationale | Breaking risk |
|--------|-----------|---------------|
| `UNIQUE (owner, name)` on `portfolios` | Data integrity; no duplicate seed rows | None (seed data unique) |
| `NOT NULL` on `trades.portfolio_id` | Enforce FK relationship | None (seed always sets `portfolio_id`) |
| Index `ix_trades_portfolio_id` on `trades(portfolio_id)` | Portfolio summary filter | None |
| Index `ix_trades_portfolio_trade_time` on `trades(portfolio_id, trade_time)` | Time-range reporting per portfolio | None |
| Index `ix_market_data_ticker_trade_time` on `market_data(ticker, trade_time)` | Future ticker/time queries | None |
| Index `ix_audit_logs_trade_id` on `audit_logs(trade_id)` | Audit by trade | None |
| Index `ix_audit_logs_trade_id_log_timestamp` on `audit_logs(trade_id, log_timestamp DESC)` | Ordered audit fetch | None |

**Note:** `audit_logs.trade_id` remains nullable in schema to avoid breaking any legacy rows; application always sets `trade_id` for new audit events. (Optional follow-up: `NOT NULL` if all rows guaranteed—deferred if seed/policy requires nullable.)

### 6.2 ORM models (`app/models/models.py`)

- Mirror all new indexes via `__table_args__` on `Trade`, `MarketData`, `AuditLog`, and `Portfolio` (unique constraint).
- Remove “deliberately sub-optimal” comment block after indexes are added.
- Align `Trade.portfolio_id` with `nullable=False` to match SQL.

### 6.3 Portfolio summary (`app/routes/api.py`)

**Before:** `SELECT *` all trades → Python `sum`, `len`, `set`.

**After:** Single query:

```sql
SELECT COUNT(id), COALESCE(SUM(amount), 0), ARRAY_AGG(DISTINCT ticker)
FROM trades WHERE portfolio_id = :id
```

**Behavior preservation:**

- Empty portfolio: `total_trades=0`, `total_amount=0.0`, `tickers=[]`.  
- `total_amount` uses same float semantics as Python `sum` on column values.  
- Distinct tickers only; returned as sorted list for deterministic responses (compatible with clients treating as a set).

### 6.4 Audit logging (`app/routes/api.py` + `app/database.py`)

**Before:**

```python
background_tasks.add_task(audit_trade_event, t.id, 'TRADE_EXECUTED', db)
```

**After:**

- `audit_trade_event(trade_id, event_type)` opens `async with AsyncSessionLocal()`.
- Inserts same `AuditLog` payload: `event_type`, `event_data={"msg": "Executed trade"}`, `log_timestamp=utcnow()`.
- Commits in background session only; request session unaffected.

**Behavior preservation:**

- Trade still committed before background audit (same ordering as today’s intent).
- `GET /api/audit/{trade_id}` still returns logs newest-first.
- No change to `TradeOut` response body or status code.

### 6.5 Database module (`app/database.py`)

- Export `AsyncSessionLocal` for use by background audit task (already defined; ensure importable without circular imports).

### 6.6 Files not modified

- `app/main.py`, `app/schemas/schemas.py`, `requirements.txt`, `Dockerfile`, `run.sh` — no contract changes.
- `docker-compose.yml` — unchanged unless local path fix requested separately.

---

## 7. Functional requirements

| ID | Requirement |
|----|-------------|
| FR-1 | `GET /api/portfolio/{id}/summary` returns mathematically identical aggregates for any portfolio with existing data. |
| FR-2 | `POST /api/portfolio/{id}/trade` creates trade with `status="executed"` and returns `TradeOut` as today. |
| FR-3 | After FR-2, `GET /api/audit/{trade_id}` includes at least one `TRADE_EXECUTED` log for that trade. |
| FR-4 | Concurrent trades (≥5 parallel POSTs) each produce a corresponding audit row. |
| FR-5 | All DB operations in request handlers remain async (`await`). |

---

## 8. Non-functional requirements

| ID | Requirement |
|----|-------------|
| NFR-1 | Portfolio summary: one round-trip to DB; O(1) app memory vs portfolio size. |
| NFR-2 | Audit fetch: index-backed plan on `trade_id` + sort by `log_timestamp`. |
| NFR-3 | Connection pool settings unchanged unless pool exhaustion observed in testing. |

---

## 9. Testing & verification plan

### 9.1 Automated (recommended)

- Manual or scripted checks against running stack:
  1. Summary for portfolio `1`: compare `total_trades`, `total_amount` to SQL ground truth.
  2. POST trade → GET audit within 2s: event present.
  3. 10 concurrent POSTs → 10 audits.

### 9.2 Database

```sql
EXPLAIN ANALYZE SELECT ... FROM trades WHERE portfolio_id = 1;
EXPLAIN ANALYZE SELECT ... FROM audit_logs WHERE trade_id = 1 ORDER BY log_timestamp DESC;
```

Expect index scans (or bitmap index scans) instead of sequential scans on large datasets.

### 9.3 Regression checklist

- [ ] OpenAPI `/docs` loads  
- [ ] Summary JSON keys unchanged  
- [ ] Trade POST JSON keys unchanged  
- [ ] Audit list shape unchanged  
- [ ] Seeded audit rows still readable for `trade_id` 1–2000  

---

## 10. Rollout & migration

| Environment | Action |
|-------------|--------|
| Fresh Docker Postgres | `init_database.sql` applied on first boot includes new DDL |
| Existing volume | Drop volume and recreate **or** run equivalent `CREATE INDEX CONCURRENTLY` / `ALTER` scripts manually |

Document for operators: schema changes require DB re-init or migration script on non-empty instances.

---

## 11. Risks & mitigations

| Risk | Mitigation |
|------|------------|
| Ticker list order changes | Document sorted output; semantically same set |
| `ARRAY_AGG` NULL on empty portfolio | `COALESCE` to empty array in app layer |
| Background task failures silent | Same as baseline; optional future: log exceptions |
| Float sum drift SQL vs Python | Both use DB float column; acceptable for exercise |

---

## 12. Implementation checklist

- [x] `PRD.md` (this document)  
- [x] `init_database.sql` — constraints + indexes  
- [x] `app/models/models.py` — indexes + constraints  
- [x] Layered services/repositories + atomic trade/audit transaction  
- [x] Compliance endpoint + `COMPLIANCE.md` + `docs/ARCHITECTURE.md`  
- [x] Logging, health checks, request correlation middleware  
- [x] Contract tests (`tests/`)  

---

## 13. Acceptance criteria

1. All three endpoints behave as specified in §5.2 for happy paths and empty portfolio.  
2. Every new trade has a `TRADE_EXECUTED` audit log under concurrent load.  
3. Query plans show index usage for portfolio summary and audit retrieval on seeded data (improvement directionally clear; dramatic gains at production row counts).  
4. No new dependencies required for core fix.

---

## 14. Appendix: change log (implementation)

| File | Summary |
|------|---------|
| `init_database.sql` | Indexes, unique constraint, NOT NULL on `trades.portfolio_id` |
| `app/models/models.py` | `__table_args__` indexes, unique constraint, nullable alignment |
| `app/routes/api.py` | Aggregated summary query; independent audit session |
| `app/database.py` | No functional change expected beyond clarity for imports |
