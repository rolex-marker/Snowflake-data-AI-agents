import os
from datetime import datetime

import pandas as pd
import streamlit as st

from app.audit import ensure_audit_table, write_audit_record
from app.query_engine import QueryEngine

SAMPLE_QUESTIONS = [
    "Show all Tier 1 sites in SPP",
    "Which nodes have highest nodal prices?",
    "Show generators retiring soon",
    "Find grid ready data center parcels in PJM",
]


def init_state() -> None:
    if "history" not in st.session_state:
        st.session_state.history = []
    if "question" not in st.session_state:
        st.session_state.question = SAMPLE_QUESTIONS[0]


def render_header() -> None:
    st.set_page_config(page_title="Energy AI Explorer", layout="wide")
    st.title("Energy AI Explorer")
    st.caption("Ask plain-English questions over semantic Snowflake views.")


def render_question_controls() -> tuple[str, bool, bool, bool]:
    st.subheader("Ask a question")
    chip_cols = st.columns(len(SAMPLE_QUESTIONS))
    for idx, q in enumerate(SAMPLE_QUESTIONS):
        if chip_cols[idx].button(q, key=f"chip_{idx}", use_container_width=True):
            st.session_state.question = q

    question = st.text_input(
        "Question",
        value=st.session_state.question,
        placeholder="Example: Find grid ready parcels in PJM",
    )
    st.session_state.question = question

    opt_cols = st.columns(3)
    use_llm = opt_cols[0].toggle("Use LLM SQL generation", value=True)
    show_chart = opt_cols[1].toggle("Show chart", value=True)
    run_query = opt_cols[2].button("Run", use_container_width=True, type="primary")
    return question, use_llm, show_chart, run_query


def _result_summary(result) -> str:
    if result.view_name == "SITE_SCREENING":
        return "Site screening results ranked by your filters and Tier 1 signal."
    if result.view_name == "NODAL_ECONOMICS":
        return "Nodal economics summary with pricing and congestion indicators."
    if result.view_name == "EXISTING_PLANT_ANALYSIS":
        return "Existing generation portfolio view with retirement signals."
    if result.view_name == "DATA_CENTER_PROXIMITY":
        return "Data-center proximity view with grid readiness indicators."
    return "Result set generated from semantic analytics."


def _format_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in out.columns:
        if pd.api.types.is_float_dtype(out[col]):
            out[col] = out[col].round(2)
    return out


def _display_result(result, show_chart: bool) -> None:
    info_cols = st.columns(4)
    info_cols[0].metric("Routed view", result.view_name)
    info_cols[1].metric("Rows returned", result.row_count)
    info_cols[2].metric("Execution ms", f"{result.execution_ms:.1f}")
    mode = "LLM" if result.used_llm else "Rule-based"
    info_cols[3].metric("Mode", mode)
    st.caption(_result_summary(result))

    if result.error and not result.error.startswith("LLM SQL rejected"):
        st.error(f"Query failed: {result.error}")
        st.info("Try a simpler question or use one of the sample prompts.")
        return
    if result.error:
        st.warning(f"{result.error} This is safe fallback behavior.")

    with st.expander("Why this answer?", expanded=False):
        st.code(result.sql, language="sql")

    if result.row_count == 0:
        st.info("No rows returned. Try broadening your filters.")
        return

    df = pd.DataFrame(result.rows, columns=result.columns)
    display_df = _format_dataframe(df)
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    if show_chart:
        numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
        if numeric_cols:
            dim_candidates = [c for c in df.columns if c not in numeric_cols]
            metric_col = st.selectbox("Chart metric", numeric_cols, key="chart_metric")
            if dim_candidates:
                dim_col = st.selectbox("Chart dimension", dim_candidates, key="chart_dimension")
                chart_df = display_df[[dim_col, metric_col]].head(20).set_index(dim_col)
                st.bar_chart(chart_df, height=280)
            else:
                st.bar_chart(display_df[[metric_col]].head(20), height=280)
        else:
            st.caption("No numeric columns available for charting in this result.")

    csv_data = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download results as CSV",
        data=csv_data,
        file_name=f"energy_ai_result_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv",
    )


def _log_audit(engine: QueryEngine, result) -> None:
    conn = engine.connect_snowflake()
    try:
        with conn.cursor() as cur:
            ensure_audit_table(cur, engine.database)
            write_audit_record(cur, engine.database, result)
    except Exception as exc:
        st.warning(f"Audit logging failed: {exc}")
    finally:
        conn.close()


def render_admin_panel(engine: QueryEngine) -> None:
    with st.expander("Admin: Recent query audit", expanded=False):
        conn = engine.connect_snowflake()
        try:
            with conn.cursor() as cur:
                ensure_audit_table(cur, engine.database)
                cur.execute(
                    f"""
                    SELECT RUN_AT, QUESTION, ROUTED_VIEW, USED_LLM, USED_FALLBACK, SUCCESS, ROW_COUNT, EXECUTION_MS
                    FROM {engine.database}.SEMANTIC.APP_QUERY_AUDIT
                    ORDER BY RUN_AT DESC
                    LIMIT 10
                    """
                )
                rows = cur.fetchall()
                cols = [d[0] for d in (cur.description or [])]
            if rows:
                st.dataframe(pd.DataFrame(rows, columns=cols), use_container_width=True)
            else:
                st.caption("No audit rows yet.")
        except Exception as exc:
            st.warning(f"Could not read audit table: {exc}")
        finally:
            conn.close()


def main() -> None:
    init_state()
    render_header()
    engine = QueryEngine()

    question, use_llm, show_chart, run_query = render_question_controls()
    if run_query:
        with st.spinner("Running query..."):
            result = engine.run_question(question, use_llm=use_llm)
            st.session_state.history.insert(0, result)
            _log_audit(engine, result)

    if st.session_state.history:
        st.subheader("Latest result")
        _display_result(st.session_state.history[0], show_chart=show_chart)

    st.subheader("Recent questions")
    for idx, item in enumerate(st.session_state.history[:10], start=1):
        st.write(f"{idx}. {item.question} -> {item.view_name} ({item.row_count} rows)")

    render_admin_panel(engine)
    st.caption(f"Data source: {os.getenv('SNOWFLAKE_DATABASE', 'ENERGY_PLATFORM')}.SEMANTIC")


if __name__ == "__main__":
    main()
