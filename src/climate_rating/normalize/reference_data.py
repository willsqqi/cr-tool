"""Reference data loaders."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def load_material_scope3_mapping(path: str | Path) -> pd.DataFrame:
    mapping = pd.read_csv(path)
    mapping["gics_sub_industry"] = mapping["gics_sub_industry"].astype(str).str.strip()
    return mapping
