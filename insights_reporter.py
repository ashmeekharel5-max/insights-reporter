"""
AI-Powered Data Insights Reporter
----------------------------------
Ask plain-English questions about a CSV dataset.
Claude translates them to SQL, runs the query, and summarizes results.

Usage:
    python insights_reporter.py --file data.csv
    python insights_reporter.py --file data.csv --question "Which city had the most cases?"
"""

import os
import sys
import sqlite3
import argparse
import pandas as pd
import anthropic

client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
MODEL = "claude-sonnet-4-6"


# ── 1. Load CSV into an in-memory SQLite database ──────────────────────────

def load_csv_to_sqlite(filepath: str) -> tuple[sqlite3.Connection, str, str]:
    """Load a CSV into SQLite. Returns (connection, table_name, schema_string)."""
    df = pd.read_csv(filepath)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    table_name = "data"
    conn = sqlite3.connect(":memory:")
    df.to_sql(table_name, conn, index=False, if_exists="replace")

    # Build a human-readable schema string for Claude's context
    cursor = conn.execute(f"PRAGMA table_info({table_name})")
    cols = cursor.fetchall()
    schema_lines = [f"  {col[1]} ({col[2]})" for col in cols]
    schema = f"Table: {table_name}\nColumns:\n" + "\n".join(schema_lines)

    # Add a sample of values so Claude understands the data better
    sample_df = df.head(3)
    schema += f"\n\nSample rows (first 3):\n{sample_df.to_string(index=False)}"

    return conn, table_name, schema


# ── 2. Ask Claude to write SQL ──────────────────────────────────────────────

def generate_sql(question: str, schema: str) -> str:
    """Send the user's question + schema to Claude; get back a SQL query."""
    prompt = f"""You are a SQL expert. Given the table schema below, write a single valid SQLite query that answers the user's question.

SCHEMA:
{schema}

QUESTION:
{question}

Rules:
- Return ONLY the raw SQL query, no explanation, no markdown, no backticks.
- Use only columns that exist in the schema.
- Keep it simple and correct.
"""
    response = client.messages.create(
        model=MODEL,
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.content[0].text.strip()


# ── 3. Run the SQL query ────────────────────────────────────────────────────

def run_query(conn: sqlite3.Connection, sql: str) -> pd.DataFrame:
    """Execute SQL and return results as a DataFrame."""
    try:
        return pd.read_sql_query(sql, conn)
    except Exception as e:
        raise ValueError(f"Query failed: {e}\n\nSQL attempted:\n{sql}")


# ── 4. Ask Claude to summarize results in plain English ────────────────────

def summarize_results(question: str, sql: str, results: pd.DataFrame) -> str:
    """Ask Claude to explain the query results in plain English."""
    if results.empty:
        results_text = "No rows returned."
    else:
        results_text = results.to_string(index=False)

    prompt = f"""A user asked: "{question}"

We ran this SQL query:
{sql}

The results were:
{results_text}

Write a clear, plain-English summary of these results for someone with no data or SQL background.
Be specific — mention actual numbers and names from the results.
Keep it to 2–4 sentences. Do not mention SQL or technical terms.
"""
    response = client.messages.create(
        model=MODEL,
        max_tokens=300,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.content[0].text.strip()


# ── 5. Interactive loop ─────────────────────────────────────────────────────

def interactive_loop(conn: sqlite3.Connection, schema: str):
    print("\nData loaded. Ask questions in plain English. Type 'exit' to quit.\n")
    print("Schema overview:")
    print(schema)
    print("\n" + "─" * 50)

    while True:
        question = input("\nYour question: ").strip()
        if question.lower() in ("exit", "quit", "q"):
            print("Goodbye!")
            break
        if not question:
            continue

        try:
            print("Generating SQL...")
            sql = generate_sql(question, schema)
            print(f"SQL: {sql}\n")

            results = run_query(conn, sql)
            print("Results:")
            print(results.to_string(index=False) if not results.empty else "(no results)")

            print("\nSummary:")
            summary = summarize_results(question, sql, results)
            print(summary)
            print("\n" + "─" * 50)

        except ValueError as e:
            print(f"Error: {e}")
        except Exception as e:
            print(f"Unexpected error: {e}")


# ── 6. Entry point ─────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="AI-Powered Data Insights Reporter")
    parser.add_argument("--file", required=True, help="Path to your CSV file")
    parser.add_argument("--question", help="Single question (skips interactive mode)")
    args = parser.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Error: Set your ANTHROPIC_API_KEY environment variable first.")
        print("  export ANTHROPIC_API_KEY=your_key_here")
        sys.exit(1)

    print(f"Loading {args.file}...")
    conn, table_name, schema = load_csv_to_sqlite(args.file)
    print(f"Loaded '{table_name}' table successfully.")

    if args.question:
        # Single-question mode (good for demos and testing)
        try:
            sql = generate_sql(args.question, schema)
            results = run_query(conn, sql)
            summary = summarize_results(args.question, sql, results)
            print(f"\nQ: {args.question}")
            print(f"SQL: {sql}")
            print(f"\nResults:\n{results.to_string(index=False)}")
            print(f"\nSummary: {summary}")
        except Exception as e:
            print(f"Error: {e}")
    else:
        interactive_loop(conn, schema)


if __name__ == "__main__":
    main()
