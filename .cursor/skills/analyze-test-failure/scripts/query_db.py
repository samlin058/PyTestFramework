#!/usr/bin/env python3
"""Run a read-only SQL query for failure diagnosis.

Usage (from repo root)::

    python .cursor/skills/analyze-test-failure/scripts/query_db.py --project AITF --sql "SELECT 1"
"""

from __future__ import annotations

import argparse
import json
import re
import sys

from _bootstrap import ROOT  # noqa: F401  # inserts repo root on sys.path

from service.config.diagnosis import db_config_gaps, get_diagnosis_config
from service.execution.run_recorder import redact

_ALLOWED = re.compile(r"^(SELECT|SHOW|DESCRIBE|DESC|EXPLAIN)\b", re.IGNORECASE)
_FORBIDDEN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|REPLACE|GRANT|REVOKE|CALL|LOAD|INTO\s+OUTFILE|INTO\s+DUMPFILE|LOCK|UNLOCK|SET)\b",
    re.IGNORECASE,
)
MAX_ROWS = 50


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a read-only diagnosis query.")
    parser.add_argument("--project", required=True)
    parser.add_argument("--sql", required=True)
    parser.add_argument("--limit", type=int, default=MAX_ROWS)
    return parser.parse_args()


def validate_sql(sql: str) -> str:
    text = (sql or "").strip().rstrip(";").strip()
    if not text:
        raise SystemExit("SQL is empty")
    if ";" in text:
        raise SystemExit("Multiple SQL statements are not allowed")
    if not _ALLOWED.match(text):
        raise SystemExit("Only SELECT / SHOW / DESCRIBE / EXPLAIN queries are allowed")
    if _FORBIDDEN.search(text):
        raise SystemExit("Write or unsafe SQL is not allowed")
    return text


def main() -> int:
    args = parse_args()
    sql = validate_sql(args.sql)
    limit = max(1, min(int(args.limit or MAX_ROWS), MAX_ROWS))
    diagnosis = get_diagnosis_config(args.project)
    gaps = db_config_gaps(diagnosis)
    if gaps:
        print("Database diagnosis config is incomplete:", file=sys.stderr)
        for item in gaps:
            print(f"  - {item}", file=sys.stderr)
        return 2

    db = diagnosis.get("db") or {}
    import pymysql

    conn = pymysql.connect(
        host=db.get("host", "127.0.0.1"),
        port=int(db.get("port", 3306)),
        user=str(db.get("user", "")),
        password=str(db.get("password", "")),
        database=str(db.get("database", "")),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
        read_timeout=15,
        write_timeout=15,
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            rows = list(cursor.fetchmany(limit))
    finally:
        conn.close()

    json.dump(
        {"project": args.project, "row_count": len(rows), "rows": redact(rows)},
        sys.stdout,
        ensure_ascii=False,
        indent=2,
        default=str,
    )
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
