import re
from typing import Dict, Set

FORBIDDEN_SQL = [
    "INSERT",
    "UPDATE",
    "DELETE",
    "MERGE",
    "DROP",
    "ALTER",
    "TRUNCATE",
    "CREATE",
    "REPLACE",
    "GRANT",
    "REVOKE",
    "CALL",
    "COPY",
    "PUT",
    "GET",
]

ALLOWED_VIEW_COLUMNS: Dict[str, Set[str]] = {
    "SITE_SCREENING": {
        "PARCEL_ID",
        "ISO",
        "COUNTY",
        "STATE",
        "ACREAGE",
        "LAND_COST_USD",
        "FLOOD_RISK_SCORE",
        "INTERCONNECTION_DISTANCE_MILES",
        "MAX_VOLTAGE_KV",
        "MAX_SUBSTATION_CAPACITY_MW",
        "TIER1",
    },
    "NODAL_ECONOMICS": {
        "ISO",
        "NODE",
        "PRICE_MONTH",
        "AVG_LMP_USD_MWH",
        "AVG_CONGESTION_USD_MWH",
        "AVG_LOSS_USD_MWH",
        "OBS_COUNT",
    },
    "EXISTING_PLANT_ANALYSIS": {
        "GENERATOR_ID",
        "PARCEL_ID",
        "ISO",
        "FUEL_TYPE",
        "CAPACITY_MW",
        "HEAT_RATE",
        "RETIREMENT_YEAR",
        "COUNTY",
        "STATE",
        "LAND_COST_USD",
        "RETIRING_SOON",
    },
    "DATA_CENTER_PROXIMITY": {
        "PARCEL_ID",
        "ISO",
        "COUNTY",
        "STATE",
        "INTERCONNECTION_DISTANCE_MILES",
        "MIN_PIPELINE_DISTANCE_MILES",
        "MAX_SUBSTATION_CAPACITY_MW",
        "GRID_READY",
    },
}

ALL_VIEWS = list(ALLOWED_VIEW_COLUMNS.keys())

ALLOWED_SQL_KEYWORDS = {
    "SELECT",
    "FROM",
    "WHERE",
    "AND",
    "OR",
    "NOT",
    "IN",
    "IS",
    "NULL",
    "TRUE",
    "FALSE",
    "ORDER",
    "BY",
    "GROUP",
    "HAVING",
    "LIMIT",
    "ASC",
    "DESC",
    "COUNT",
    "AVG",
    "SUM",
    "MIN",
    "MAX",
    "ROUND",
    "DATE_TRUNC",
    "AS",
    "LIKE",
    "BETWEEN",
    "CASE",
    "WHEN",
    "THEN",
    "ELSE",
    "END",
}


def sanitize_llm_sql(sql: str, allowed_view: str) -> str:
    s = sql.strip().rstrip(";").strip()
    upper = s.upper()

    if not upper.startswith("SELECT"):
        raise ValueError("LLM SQL must start with SELECT.")
    if ";" in s:
        raise ValueError("LLM SQL must be a single statement.")

    for keyword in FORBIDDEN_SQL:
        if re.search(rf"\b{keyword}\b", upper):
            raise ValueError(f"Forbidden SQL keyword: {keyword}")

    allowed_view_upper = allowed_view.upper()
    if allowed_view_upper not in upper:
        raise ValueError(f"LLM SQL must reference allowed view: {allowed_view_upper}")

    for view in ALL_VIEWS:
        if view != allowed_view_upper and re.search(rf"\b{view}\b", upper):
            raise ValueError(f"LLM SQL references disallowed view: {view}")

    sql_no_strings = re.sub(r"'[^']*'", "''", s)
    tokens = re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", sql_no_strings)
    allowed_columns = ALLOWED_VIEW_COLUMNS[allowed_view_upper]

    for token in tokens:
        tu = token.upper()
        if tu in ALLOWED_SQL_KEYWORDS or tu in allowed_columns or tu == allowed_view_upper:
            continue
        if len(token) == 1:
            continue
        if "_" in token or tu.isupper():
            raise ValueError(f"Unknown identifier in SQL: {token}")

    return s
