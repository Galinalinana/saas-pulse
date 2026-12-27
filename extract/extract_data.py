"""Extract new and changed rows from the source Postgres database into files."""

import argparse
import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql
from psycopg.rows import dict_row

TABLES = ["accounts", "plans", "plan_prices", "subscriptions", "invoices", "payments"]

# Extracted files: data/raw/<table>/<start>_<end>/<time of this run>.jsonl
OUTPUT_DIR = Path("data/raw")


def connect():
    """Open a connection to Postgres that uses UTC and returns each row as a dict."""
    load_dotenv()
    return psycopg.connect(
        host="127.0.0.1",
        port=5432,
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        dbname=os.environ["POSTGRES_DB"],
        options="-c timezone=UTC",
        row_factory=dict_row,
    )


def fetch_rows(conn, table, start, end):
    """Return the rows of a table that were updated from start to end, both days included."""
    query = sql.SQL(
        "SELECT * FROM {} WHERE updated_at >= %s AND updated_at < %s ORDER BY updated_at"
    ).format(sql.Identifier(table))
    return conn.execute(query, (start, end + timedelta(days=1))).fetchall()


def save_rows(rows, path):
    """Write the rows to a new file, one JSON object per line. Never overwrite a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "x", encoding="utf-8") as file:
        for row in rows:
            json.dump(row, file, default=str)
            file.write("\n")


def parse_args():
    parser = argparse.ArgumentParser(description="Extract new and changed rows into files.")
    parser.add_argument("--start", type=date.fromisoformat, required=True,
                        help="first day to extract (YYYY-MM-DD)")
    parser.add_argument("--end", type=date.fromisoformat,
                        help="last day to extract; defaults to --start")
    args = parser.parse_args()
    args.end = args.end or args.start
    if args.end < args.start:
        parser.error("--end must not be before --start")
    return args


def main():
    args = parse_args()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    with connect() as conn:
        for table in TABLES:
            rows = fetch_rows(conn, table, args.start, args.end)
            if not rows:
                print(f"{table}: no changes")
                continue    
            path = OUTPUT_DIR / table / f"{args.start}_{args.end}" / f"{run_id}.jsonl"
            save_rows(rows, path)
            print(f"{table}: {len(rows)} rows -> {path}")


if __name__ == "__main__":
    main()
