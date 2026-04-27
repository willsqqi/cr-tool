"""Base connector implementations."""

from __future__ import annotations

from dataclasses import dataclass
from io import StringIO
from pathlib import Path
from typing import Any

import pandas as pd
import requests

from climate_rating.contracts import BOOLEAN_COLUMNS, NUMERIC_COLUMNS, missing_columns, unexpected_columns


def _coerce_bool_columns(df: pd.DataFrame, provider_name: str) -> pd.DataFrame:
    for column in BOOLEAN_COLUMNS.get(provider_name, []):
        if column in df.columns:
            df[column] = df[column].map(
                lambda value: str(value).strip().lower() in {"1", "true", "t", "yes", "y"}
            )
    return df


def _coerce_numeric_columns(df: pd.DataFrame, provider_name: str) -> pd.DataFrame:
    for column in NUMERIC_COLUMNS.get(provider_name, []):
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")
    return df


@dataclass
class ConnectorOutput:
    provider_name: str
    raw_df: pd.DataFrame
    normalized_df: pd.DataFrame
    schema_issues: list[dict[str, Any]]
    metadata: dict[str, Any]


class BaseConnector:
    provider_name: str

    def __init__(self, provider_name: str, config: dict[str, Any]) -> None:
        self.provider_name = provider_name
        self.config = config

    def fetch(self, as_of_date: str) -> ConnectorOutput:
        raw_df, source = self._read_source()
        raw_df = self._standardize(raw_df)
        schema_issues = self._schema_issues(raw_df)
        normalized_df = self.normalize(raw_df.copy(), as_of_date)
        return ConnectorOutput(
            provider_name=self.provider_name,
            raw_df=raw_df,
            normalized_df=normalized_df,
            schema_issues=schema_issues,
            metadata={
                "mode": self.config.get("mode", "file_drop"),
                "source": source,
                "row_count": int(len(raw_df)),
            },
        )

    def normalize(self, df: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
        raise NotImplementedError

    def _schema_issues(self, df: pd.DataFrame) -> list[dict[str, Any]]:
        missing = missing_columns(self.provider_name, list(df.columns))
        extras = unexpected_columns(self.provider_name, list(df.columns))
        issues = []
        if missing:
            issues.append({"issue": "missing_columns", "columns": missing})
        if extras:
            issues.append({"issue": "unexpected_columns", "columns": extras})
        return issues

    def _read_source(self) -> tuple[pd.DataFrame, str]:
        mode = self.config.get("mode", "file_drop")
        if mode == "file_drop":
            path = Path(self.config["file_drop_path"])
            return self._read_path(path), str(path)
        if mode == "api":
            api_fixture = self.config.get("api_fixture_path")
            if api_fixture:
                path = Path(api_fixture)
                return self._read_path(path), str(path)
            response = requests.get(self.config["api_url"], timeout=30)
            response.raise_for_status()
            fmt = self.config.get("api_response_format", self.config.get("format", "csv"))
            return self._read_buffer(response.text, fmt), self.config["api_url"]
        raise ValueError(f"Unsupported connector mode '{mode}' for {self.provider_name}")

    def _read_path(self, path: Path) -> pd.DataFrame:
        fmt = self.config.get("format", "csv")
        if fmt == "csv":
            return pd.read_csv(path)
        if fmt == "json":
            return pd.read_json(path)
        raise ValueError(f"Unsupported file format '{fmt}' for {self.provider_name}")

    def _read_buffer(self, content: str, fmt: str) -> pd.DataFrame:
        if fmt == "csv":
            return pd.read_csv(StringIO(content))
        if fmt == "json":
            return pd.read_json(StringIO(content))
        raise ValueError(f"Unsupported API response format '{fmt}' for {self.provider_name}")

    def _standardize(self, df: pd.DataFrame) -> pd.DataFrame:
        normalized = df.copy()
        normalized.columns = [str(column).strip() for column in normalized.columns]
        if "ticker" in normalized.columns:
            normalized["ticker"] = normalized["ticker"].astype(str).str.strip().str.upper()
        normalized = _coerce_bool_columns(normalized, self.provider_name)
        normalized = _coerce_numeric_columns(normalized, self.provider_name)
        return normalized
