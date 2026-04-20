import hashlib
import os
import re
import time
from dataclasses import dataclass
from typing import List, Optional, Sequence

import snowflake.connector
from dotenv import load_dotenv

from app.safety import ALLOWED_VIEW_COLUMNS, sanitize_llm_sql

try:
    from openai import OpenAI
except Exception:
    OpenAI = None


@dataclass
class QueryResult:
    question: str
    view_name: str
    sql: str
    rows: List[Sequence]
    columns: List[str]
    execution_ms: float
    used_llm: bool
    used_fallback: bool
    error: Optional[str] = None

    @property
    def row_count(self) -> int:
        return len(self.rows)

    @property
    def sql_hash(self) -> str:
        return hashlib.sha256(self.sql.encode("utf-8")).hexdigest()


class QueryEngine:
    def __init__(self) -> None:
        load_dotenv()
        self.database = os.getenv("SNOWFLAKE_DATABASE", "ENERGY_PLATFORM")

    def connect_snowflake(self):
        return snowflake.connector.connect(
            account=os.getenv("SNOWFLAKE_ACCOUNT"),
            user=os.getenv("SNOWFLAKE_USER"),
            password=os.getenv("SNOWFLAKE_PASSWORD"),
            role=os.getenv("SNOWFLAKE_ROLE", "ACCOUNTADMIN"),
            warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", "WH_ANALYST"),
            database=self.database,
            schema="SEMANTIC",
        )

    @staticmethod
    def route_question(question: str) -> str:
        q = question.lower()
        if any(k in q for k in ["data center", "pipeline", "proximity", "grid ready"]):
            return "DATA_CENTER_PROXIMITY"
        if any(k in q for k in ["generator", "plant", "retirement", "fuel", "heat rate"]):
            return "EXISTING_PLANT_ANALYSIS"
        if any(k in q for k in ["nodal", "lmp", "price", "congestion", "node"]):
            return "NODAL_ECONOMICS"
        if any(k in q for k in ["tier 1", "site", "parcel", "screening", "voltage"]):
            return "SITE_SCREENING"
        return "SITE_SCREENING"

    @staticmethod
    def heuristic_sql(question: str, view_name: str) -> str:
        q = question.lower()
        if view_name == "SITE_SCREENING":
            if "spp" in q:
                return "SELECT * FROM SITE_SCREENING WHERE ISO = 'SPP' AND TIER1 = TRUE LIMIT 50"
            return "SELECT * FROM SITE_SCREENING LIMIT 50"
        if view_name == "NODAL_ECONOMICS":
            if "highest" in q or "top" in q or "max" in q:
                return (
                    "SELECT * FROM NODAL_ECONOMICS "
                    "WHERE OBS_COUNT >= 3 "
                    "ORDER BY AVG_LMP_USD_MWH DESC LIMIT 50"
                )
            return "SELECT * FROM NODAL_ECONOMICS ORDER BY PRICE_MONTH DESC LIMIT 50"
        if view_name == "EXISTING_PLANT_ANALYSIS":
            if "retiring" in q:
                return "SELECT * FROM EXISTING_PLANT_ANALYSIS WHERE RETIRING_SOON = TRUE LIMIT 50"
            return "SELECT * FROM EXISTING_PLANT_ANALYSIS LIMIT 50"
        if view_name == "DATA_CENTER_PROXIMITY":
            if "pjm" in q:
                return "SELECT * FROM DATA_CENTER_PROXIMITY WHERE ISO = 'PJM' AND GRID_READY = TRUE LIMIT 50"
            return "SELECT * FROM DATA_CENTER_PROXIMITY WHERE GRID_READY = TRUE LIMIT 50"
        return "SELECT * FROM SITE_SCREENING LIMIT 50"

    @staticmethod
    def _normalize_llm_sql(raw_text: str) -> str:
        text = (raw_text or "").strip()
        if not text:
            return ""

        # Remove markdown code fences if present.
        text = re.sub(r"^```(?:sql)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)

        # If model added prose, extract first SELECT statement body.
        match = re.search(r"(?is)\bselect\b.*", text)
        if not match:
            return text.strip()
        sql = match.group(0).strip()

        # Keep only first statement if multiple are returned.
        if ";" in sql:
            sql = sql.split(";")[0].strip()
        return sql

    @staticmethod
    def _maybe_expand_projection(sql: str, view_name: str, question: str) -> str:
        q = question.lower()
        upper = sql.upper()

        # Only rewrite simple SELECT ... FROM <VIEW> queries.
        simple_select = re.search(
            rf"(?is)^SELECT\s+.+\s+FROM\s+{view_name}\b",
            upper,
        )
        if not simple_select:
            return sql
        if any(token in upper for token in ["GROUP BY", "HAVING", "COUNT(", "AVG(", "SUM(", "MIN(", "MAX("]):
            return sql

        projection_map = {
            "EXISTING_PLANT_ANALYSIS": (
                "GENERATOR_ID, ISO, FUEL_TYPE, CAPACITY_MW, RETIREMENT_YEAR, COUNTY, STATE, RETIRING_SOON"
            ),
            "SITE_SCREENING": (
                "PARCEL_ID, ISO, COUNTY, STATE, ACREAGE, MAX_VOLTAGE_KV, INTERCONNECTION_DISTANCE_MILES, TIER1"
            ),
            "NODAL_ECONOMICS": (
                "ISO, NODE, PRICE_MONTH, AVG_LMP_USD_MWH, AVG_CONGESTION_USD_MWH, AVG_LOSS_USD_MWH, OBS_COUNT"
            ),
            "DATA_CENTER_PROXIMITY": (
                "PARCEL_ID, ISO, COUNTY, STATE, INTERCONNECTION_DISTANCE_MILES, MIN_PIPELINE_DISTANCE_MILES, "
                "MAX_SUBSTATION_CAPACITY_MW, GRID_READY"
            ),
        }

        # Trigger expansion for shortlist-style questions.
        should_expand = any(k in q for k in ["show", "list", "retiring", "sites", "parcels", "find"])
        if not should_expand:
            return sql

        from_pattern = re.compile(rf"(?is)\bFROM\s+{view_name}\b")
        match = from_pattern.search(sql)
        if not match:
            return sql

        new_sql = f"SELECT {projection_map[view_name]} " + sql[match.start():]
        return new_sql

    @staticmethod
    def llm_generate_sql(question: str, view_name: str) -> str:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is not set.")
        if OpenAI is None:
            raise RuntimeError("OpenAI SDK not installed. Run: pip install openai")

        client = OpenAI(api_key=api_key)
        prompt = f"""
You generate Snowflake SQL for exactly one semantic view.

Allowed view: {view_name}
Allowed columns: {", ".join(sorted(ALLOWED_VIEW_COLUMNS[view_name]))}
Question: {question}

Rules:
- Output SQL only
- SELECT only (no DDL/DML)
- Query only the allowed view
- Use only allowed columns
- Add LIMIT 50 unless user asks otherwise
- For listing questions, return business-friendly columns (not just one identifier)
""".strip()
        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            input=prompt,
        )
        sql = QueryEngine._normalize_llm_sql(response.output_text or "")
        sql = QueryEngine._maybe_expand_projection(sql, view_name, question)
        return sanitize_llm_sql(sql, allowed_view=view_name)

    def run_question(self, question: str, use_llm: bool = False) -> QueryResult:
        question = question.strip()
        if not question:
            return QueryResult(
                question=question,
                view_name="SITE_SCREENING",
                sql="",
                rows=[],
                columns=[],
                execution_ms=0.0,
                used_llm=use_llm,
                used_fallback=False,
                error="Question is empty. Please enter a natural-language query.",
            )

        view_name = self.route_question(question)
        used_fallback = False
        sql_error = None
        if use_llm:
            try:
                sql = self.llm_generate_sql(question, view_name)
            except Exception as exc:
                used_fallback = True
                sql_error = str(exc)
                sql = self.heuristic_sql(question, view_name)
        else:
            sql = self.heuristic_sql(question, view_name)

        started = time.perf_counter()
        conn = self.connect_snowflake()
        try:
            with conn.cursor() as cur:
                cur.execute(f"USE DATABASE {self.database}")
                cur.execute("USE SCHEMA SEMANTIC")
                cur.execute(sql)
                rows = cur.fetchmany(200)
                columns = [d[0] for d in (cur.description or [])]
        except Exception as exc:
            elapsed = (time.perf_counter() - started) * 1000
            return QueryResult(
                question=question,
                view_name=view_name,
                sql=sql,
                rows=[],
                columns=[],
                execution_ms=elapsed,
                used_llm=use_llm,
                used_fallback=used_fallback,
                error=str(exc),
            )
        finally:
            conn.close()

        elapsed = (time.perf_counter() - started) * 1000
        if sql_error:
            error_msg = f"LLM SQL rejected ({sql_error}); heuristic SQL used."
        else:
            error_msg = None
        return QueryResult(
            question=question,
            view_name=view_name,
            sql=sql,
            rows=rows,
            columns=columns,
            execution_ms=elapsed,
            used_llm=use_llm,
            used_fallback=used_fallback,
            error=error_msg,
        )
