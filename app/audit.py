from app.query_engine import QueryResult


def ensure_audit_table(cursor, database: str) -> None:
    cursor.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {database}.SEMANTIC.APP_QUERY_AUDIT (
            RUN_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
            QUESTION STRING,
            ROUTED_VIEW STRING,
            SQL_TEXT STRING,
            SQL_HASH STRING,
            USED_LLM BOOLEAN,
            USED_FALLBACK BOOLEAN,
            SUCCESS BOOLEAN,
            ROW_COUNT NUMBER,
            EXECUTION_MS FLOAT,
            ERROR_TEXT STRING
        )
        """
    )


def write_audit_record(cursor, database: str, result: QueryResult) -> None:
    success = result.error is None or result.error.startswith("LLM SQL rejected")
    cursor.execute(
        f"""
        INSERT INTO {database}.SEMANTIC.APP_QUERY_AUDIT (
            QUESTION, ROUTED_VIEW, SQL_TEXT, SQL_HASH,
            USED_LLM, USED_FALLBACK, SUCCESS, ROW_COUNT, EXECUTION_MS, ERROR_TEXT
        )
        SELECT
            %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s
        """,
        (
            result.question,
            result.view_name,
            result.sql,
            result.sql_hash,
            result.used_llm,
            result.used_fallback,
            success,
            result.row_count,
            result.execution_ms,
            result.error,
        ),
    )
