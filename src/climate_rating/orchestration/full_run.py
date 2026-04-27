"""Entry module for full pipeline run."""

from __future__ import annotations

from pathlib import Path

from climate_rating.orchestration.context import build_run_context
from climate_rating.orchestration.jobs import run_full_pipeline


def main() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    context = build_run_context(repo_root)
    run_full_pipeline(context)


if __name__ == "__main__":
    main()
