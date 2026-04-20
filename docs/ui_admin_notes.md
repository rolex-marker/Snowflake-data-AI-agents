# UI Admin Notes

## Components

- Query engine: `app/query_engine.py`
- SQL safety guardrails: `app/safety.py`
- Audit logging: `app/audit.py`
- UI entrypoint: `streamlit_app.py`
- CLI wrapper: `scripts/ai_query_agent.py`

## Prerequisites

- Snowflake objects from phases 1-4 are already created.
- `.env` contains valid Snowflake and OpenAI credentials.
- `APP_QUERY_AUDIT` table exists (or allow app to auto-create).

## Setup

1. Install dependencies:
   - `pip install -r requirements.txt`
2. (Optional) create audit table manually:
   - run `sql/04_app_query_audit.sql`
3. For local UI testing:
   - `streamlit run streamlit_app.py`

## Security controls in place

- SELECT-only SQL enforcement
- single-statement enforcement
- allowed semantic view enforcement
- allowed column enforcement
- automatic fallback to heuristic SQL if LLM output is unsafe/invalid

## Audit table

`ENERGY_PLATFORM.SEMANTIC.APP_QUERY_AUDIT` captures:

- run timestamp
- user question
- routed semantic view
- SQL text and hash
- LLM/fallback flags
- success flag
- row count
- execution time
- error text (if present)

## Operational checks

- Confirm warehouse:
  - `WH_ANALYST`, `X-SMALL`, auto-suspend `60`, auto-resume `TRUE`
- Confirm role grants for runtime user:
  - read access to semantic views
- Monitor:
  - `SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY`
  - `SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY`
  - app audit table

## Known limitations

- UI currently assumes a single-user internal workflow.
- Routing is keyword-based; complex intent splitting is not implemented yet.
- Charting is basic and automatically picks numeric columns.
