"""Runtime context for jobs."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from climate_rating.config import ProjectConfig, load_project_config
from climate_rating.storage import ensure_dir


@dataclass(frozen=True)
class RunContext:
    config: ProjectConfig
    as_of_date: str
    run_id: str
    run_root: Path
    state_dir: Path
    bronze_dir: Path
    silver_dir: Path
    gold_dir: Path


def build_run_context(
    repo_root: str | Path,
    environment_name: str | None = None,
    as_of_date: str | None = None,
) -> RunContext:
    env_name = environment_name or os.getenv("CLIMATE_RATING_ENV", "local")
    config = load_project_config(repo_root, env_name)
    run_date = as_of_date or os.getenv("CLIMATE_RATING_AS_OF_DATE", config.default_as_of_date)
    run_root = ensure_dir(config.artifacts_root / run_date)
    state_dir = ensure_dir(config.artifacts_root / "_state")
    bronze_dir = ensure_dir(run_root / "bronze")
    silver_dir = ensure_dir(run_root / "silver")
    gold_dir = ensure_dir(run_root / "gold")
    return RunContext(
        config=config,
        as_of_date=run_date,
        run_id=f"{run_date}-{uuid4().hex[:8]}",
        run_root=run_root,
        state_dir=state_dir,
        bronze_dir=bronze_dir,
        silver_dir=silver_dir,
        gold_dir=gold_dir,
    )
