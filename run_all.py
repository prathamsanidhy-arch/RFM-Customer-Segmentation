"""Run the complete Online Retail RFM pipeline end-to-end (01 through test_pipeline)."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent


def run_step(label: str, cmd: list[str]) -> None:
    """Execute a pipeline step, streaming output and failing fast on non-zero exit."""
    print(f"\n=== {label} ===")
    start = time.perf_counter()
    subprocess.run(cmd, cwd=ROOT_DIR, check=True)
    elapsed = time.perf_counter() - start
    print(f"Completed {label} in {elapsed:.2f}s")


def main() -> None:
    total_start = time.perf_counter()
    steps: list[tuple[str, list[str]]] = [
        ("Step 1: Generate Raw Data & Data Dictionary", [sys.executable, "src/01_generate_data.py"]),
        ("Step 2: Clean Data & Log Quality Metrics", [sys.executable, "src/02_clean_data.py"]),
        ("Step 3: Load SQLite & Execute 7 SQL Queries", [sys.executable, "src/03_load_sql.py"]),
        ("Step 4: Python RFM Verification, KPIs & Charts", [sys.executable, "src/04_analysis_charts.py"]),
    ]

    if importlib.util.find_spec("pytest") is not None:
        steps.append(("Step 5: Run Pipeline Tests (pytest)", [sys.executable, "-m", "pytest", "-v", "tests/test_pipeline.py"]))
    else:
        steps.append(("Step 5: Run Pipeline Tests", [sys.executable, "tests/test_pipeline.py"]))

    for label, cmd in steps:
        run_step(label, cmd)

    total_elapsed = time.perf_counter() - total_start
    print(f"\nEnd-to-end pipeline finished cleanly in {total_elapsed:.2f}s")


if __name__ == "__main__":
    main()
