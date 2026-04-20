# Acceptance Checklist

Use this checklist to validate the Snowflake energy AI project after setup or deployment.

## How To Use

1. Run each SQL/command block.
2. Mark each item as PASS or FAIL.
3. Capture evidence (query output, screenshots, or logs).
4. Do not sign off until all critical checks pass.

---

## 1) Environment And Context

- [ ] **PASS/FAIL**: Correct account, user, role, and warehouse context available.

```sql
SELECT CURRENT_ACCOUNT() AS ACCOUNT_NAME, CURRENT_USER() AS USER_NAME, CURRENT_ROLE() AS ROLE_NAME;
SHOW WAREHOUSES LIKE 'WH_ANALYST';
```

Expected:
- `WH_ANALYST` exists.
- Role and user are expected for test execution.

---

## 2) RAW Data Availability

- [ ] **PASS/FAIL**: RAW tables exist and row counts are non-zero.

```sql
USE ROLE ACCOUNTADMIN;
USE WAREHOUSE WH_ANALYST;
USE DATABASE ENERGY_PLATFORM;

SELECT 'PARCELS' AS OBJECT_NAME, COUNT(*) AS ROW_COUNT FROM RAW.PARCELS
UNION ALL
SELECT 'SUBSTATIONS', COUNT(*) FROM RAW.SUBSTATIONS
UNION ALL
SELECT 'PIPELINES', COUNT(*) FROM RAW.PIPELINES
UNION ALL
SELECT 'GENERATORS', COUNT(*) FROM RAW.GENERATORS
UNION ALL
SELECT 'ENERGY_PRICES', COUNT(*) FROM RAW.ENERGY_PRICES
ORDER BY OBJECT_NAME;
```

Expected baseline (for current mock data):
- `PARCELS`: ~1000
- `SUBSTATIONS`: ~1000
- `PIPELINES`: ~1000
- `GENERATORS`: ~1000
- `ENERGY_PRICES`: ~6000

---

## 3) Semantic View Availability

- [ ] **PASS/FAIL**: Semantic views exist and return rows.

```sql
SELECT 'SITE_SCREENING' AS VIEW_NAME, COUNT(*) AS ROW_COUNT FROM SEMANTIC.SITE_SCREENING
UNION ALL
SELECT 'NODAL_ECONOMICS', COUNT(*) FROM SEMANTIC.NODAL_ECONOMICS
UNION ALL
SELECT 'EXISTING_PLANT_ANALYSIS', COUNT(*) FROM SEMANTIC.EXISTING_PLANT_ANALYSIS
UNION ALL
SELECT 'DATA_CENTER_PROXIMITY', COUNT(*) FROM SEMANTIC.DATA_CENTER_PROXIMITY
ORDER BY VIEW_NAME;
```

Expected:
- All 4 views exist.
- Counts are non-zero.

---

## 4) Business Logic Sanity Checks

- [ ] **PASS/FAIL**: Tier1 logic returns rows.
- [ ] **PASS/FAIL**: Grid-ready logic returns rows.
- [ ] **PASS/FAIL**: Retiring-soon logic returns rows.

```sql
SELECT COUNT(*) AS TIER1_ROWS
FROM SEMANTIC.SITE_SCREENING
WHERE TIER1 = TRUE;

SELECT COUNT(*) AS GRID_READY_ROWS
FROM SEMANTIC.DATA_CENTER_PROXIMITY
WHERE GRID_READY = TRUE;

SELECT COUNT(*) AS RETIRING_SOON_ROWS
FROM SEMANTIC.EXISTING_PLANT_ANALYSIS
WHERE RETIRING_SOON = TRUE;
```

Expected:
- Each count > 0.

---

## 5) RBAC Enforcement

- [ ] **PASS/FAIL**: `READ_ONLY_ROLE` can `SELECT` but cannot `CREATE TABLE`.
- [ ] **PASS/FAIL**: `ANALYST_ROLE` can `SELECT` but cannot `CREATE TABLE`.
- [ ] **PASS/FAIL**: `ADMIN_ROLE` can create/insert/select/drop in `RAW`.

```sql
-- READ_ONLY_ROLE test
USE ROLE READ_ONLY_ROLE;
SELECT COUNT(*) FROM ENERGY_PLATFORM.SEMANTIC.SITE_SCREENING;
CREATE TABLE ENERGY_PLATFORM.RAW.TEST_RO (ID INT); -- should fail

-- ANALYST_ROLE test
USE ROLE ANALYST_ROLE;
SELECT COUNT(*) FROM ENERGY_PLATFORM.RAW.PARCELS;
CREATE TABLE ENERGY_PLATFORM.RAW.TEST_AN (ID INT); -- should fail

-- ADMIN_ROLE test
USE ROLE ADMIN_ROLE;
CREATE OR REPLACE TABLE ENERGY_PLATFORM.RAW.TEST_AD (ID INT);
INSERT INTO ENERGY_PLATFORM.RAW.TEST_AD VALUES (1);
SELECT * FROM ENERGY_PLATFORM.RAW.TEST_AD;
DROP TABLE ENERGY_PLATFORM.RAW.TEST_AD;
```

Expected:
- First two create statements fail with privilege errors.
- Admin role statements succeed.

---

## 6) AI Agent Rule-Based Tests

- [ ] **PASS/FAIL**: Rule-based router maps questions to correct view and returns rows.

```powershell
python scripts\ai_query_agent.py --question "Show all Tier 1 sites in SPP"
python scripts\ai_query_agent.py --question "Which nodes have highest nodal prices?"
python scripts\ai_query_agent.py --question "Show generators retiring soon"
python scripts\ai_query_agent.py --question "Find grid ready data center parcels in PJM"
```

Expected:
- Routed view printed correctly.
- SQL executes successfully.
- Result rows printed.

---

## 7) AI Agent LLM Tests

- [ ] **PASS/FAIL**: LLM mode generates valid SELECT and executes safely.
- [ ] **PASS/FAIL**: Safety fallback works if LLM SQL is invalid.

```powershell
python scripts\ai_query_agent.py --use-llm --question "Find grid ready data center parcels in PJM"
```

Expected:
- SQL references the routed view and valid columns.
- Query succeeds, or script falls back to heuristic SQL without crashing.

---

## 8) Warehouse Cost Controls

- [ ] **PASS/FAIL**: Warehouse config is cost-optimized (`X-Small`, auto-suspend 60, auto-resume true).
- [ ] **PASS/FAIL**: Recent credits are reasonable for dev/testing.

```sql
SHOW WAREHOUSES LIKE 'WH_ANALYST';

SELECT
  DATE_TRUNC('DAY', START_TIME) AS USAGE_DAY,
  SUM(CREDITS_USED) AS DAILY_CREDITS
FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
WHERE WAREHOUSE_NAME = 'WH_ANALYST'
  AND START_TIME >= DATEADD(DAY, -14, CURRENT_TIMESTAMP())
GROUP BY 1
ORDER BY 1 DESC;
```

Expected:
- Warehouse settings match target.
- Credit usage aligns with expected workload.

---

## 9) Query Health Monitoring

- [ ] **PASS/FAIL**: Top elapsed queries are explainable (ingestion, view creation, analytics).

```sql
SELECT
  QUERY_ID,
  USER_NAME,
  ROLE_NAME,
  WAREHOUSE_NAME,
  TOTAL_ELAPSED_TIME/1000 AS ELAPSED_SEC,
  BYTES_SCANNED,
  ROWS_PRODUCED,
  START_TIME
FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
WHERE WAREHOUSE_NAME = 'WH_ANALYST'
  AND START_TIME >= DATEADD(DAY, -7, CURRENT_TIMESTAMP())
ORDER BY TOTAL_ELAPSED_TIME DESC
LIMIT 20;
```

Expected:
- No unknown long-running query pattern.

---

## 10) Sign-Off

- [ ] **PASS/FAIL**: All critical checks passed.
- [ ] **PASS/FAIL**: Known issues documented.
- [ ] **PASS/FAIL**: Handoff complete.

---

## 11) Snowsight UI Validation

- [ ] **PASS/FAIL**: `streamlit_app.py` launches in Snowsight Streamlit.
- [ ] **PASS/FAIL**: Suggested prompts execute and return data.
- [ ] **PASS/FAIL**: "Why this answer?" SQL panel shows generated SQL.
- [ ] **PASS/FAIL**: CSV download works.
- [ ] **PASS/FAIL**: Admin audit panel shows the latest 10 queries.

Manual test prompts:

- `Show all Tier 1 sites in SPP`
- `Which nodes have highest nodal prices?`
- `Show generators retiring soon`
- `Find grid ready data center parcels in PJM`

### Sign-Off Metadata

- Checked by:
- Date:
- Environment:
- Snowflake account:
- Notes:
