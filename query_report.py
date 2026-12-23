"""query_report.py : compare query counts with and without optimization.

Run from the folder that contains manage.py:
    python query_report.py
Writes docs/query_report.md
"""

import os
from pathlib import Path

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from documents.views import (  # noqa: E402
    PAGE_SIZE,
    get_optimized_documents,
    get_unoptimized_documents,
    measure,
)

VERSIONS = [
    ("Without optimization", get_unoptimized_documents),
    ("With optimization", get_optimized_documents),
]

results = []
for label, getter in VERSIONS:
    measure(getter)  # warm-up run, so connection setup is not counted
    rows, count, elapsed_ms, captured = measure(getter)
    results.append((label, count, elapsed_ms, captured))
    print(f"{label}: {count} queries, {elapsed_ms:.1f} ms")

lines = [
    "# Query Count Report",
    "",
    f"View: list of {PAGE_SIZE} documents, reading author, category, and tags.",
    "",
    "| Implementation | Query Count | Time (ms) |",
    "|---|---|---|",
]
for label, count, elapsed_ms, _ in results:
    lines.append(f"| {label} | {count} | {elapsed_ms:.1f} |")

lines += ["", "## SQL of the optimized version", ""]
for number, query in enumerate(results[1][3], start=1):
    lines += [f"**Query {number}**", "", "```sql", query["sql"], "```", ""]

report_path = Path("docs") / "query_report.md"
report_path.write_text("\n".join(lines), encoding="utf-8")
print("Report written to", report_path)