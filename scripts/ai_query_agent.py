import argparse
import pathlib
import sys

ROOT_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.query_engine import QueryEngine


def main():
    parser = argparse.ArgumentParser(description="Simple NL -> Snowflake semantic view query tool")
    parser.add_argument("--question", required=True, help="Natural language question")
    parser.add_argument("--use-llm", action="store_true", help="Use OpenAI to generate SQL (SELECT-only).")
    args = parser.parse_args()

    engine = QueryEngine()
    result = engine.run_question(args.question, use_llm=args.use_llm)

    print(f"Question: {result.question}")
    print(f"Routed View: {result.view_name}")
    print(f"SQL: {result.sql}")
    if result.error:
        print(f"Note: {result.error}")

    print("\nTop rows:")
    for row in result.rows[:20]:
        print(row)

if __name__ == "__main__":
    main()
