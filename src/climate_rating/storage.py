"""Filesystem helpers for local artifact persistence."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


def ensure_dir(path: str | Path) -> Path:
    resolved = Path(path)
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


def write_dataframe(df: pd.DataFrame, path: str | Path) -> Path:
    output_path = Path(path)
    ensure_dir(output_path.parent)
    df.to_csv(output_path, index=False)
    return output_path


def read_dataframe(path: str | Path) -> pd.DataFrame:
    return pd.read_csv(path)


def write_json(payload: Any, path: str | Path) -> Path:
    output_path = Path(path)
    ensure_dir(output_path.parent)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, default=str)
    return output_path


def read_json(path: str | Path) -> Any:
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def append_history(current: pd.DataFrame, history_path: str | Path, key_columns: list[str]) -> pd.DataFrame:
    history_file = Path(history_path)
    if history_file.exists():
        existing = pd.read_csv(history_file)
        merged = pd.concat([existing, current], ignore_index=True)
        merged = merged.drop_duplicates(subset=key_columns, keep="last")
        return merged
    return current.copy()
