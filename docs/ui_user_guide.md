# UI User Guide

## What this app does

`streamlit_app.py` lets non-technical users ask plain-English questions and get answers from semantic Snowflake views.

## How to use

1. Open the app in Snowsight (Streamlit in Snowflake) or run locally with Streamlit.
2. Click a suggested question or type your own question.
3. Toggle **Use LLM SQL generation** on/off:
   - On: model generates SQL with safety checks.
   - Off: rule-based SQL templates are used.
4. Click **Run**.
5. Review:
   - routed view
   - row count and execution time
   - returned table
   - optional chart
6. Expand **Why this answer?** to inspect SQL.
7. Optionally download results as CSV.

## Suggested questions

- Show all Tier 1 sites in SPP
- Which nodes have highest nodal prices?
- Show generators retiring soon
- Find grid ready data center parcels in PJM

## Interpreting no-result or error states

- **No rows returned**: broaden filters (ISO/state/county).
- **Query failed**: simplify wording and retry with a suggested question.
- **LLM fallback message**: generated SQL was rejected by guardrails; heuristic SQL was used safely.

## Data source

The app reads from `ENERGY_PLATFORM.SEMANTIC` views:

- `SITE_SCREENING`
- `NODAL_ECONOMICS`
- `EXISTING_PLANT_ANALYSIS`
- `DATA_CENTER_PROXIMITY`
