"""Concrete provider connectors."""

from __future__ import annotations

from typing import Any

import pandas as pd

from climate_rating.connectors.base import BaseConnector


class InternalTickerUniverseConnector(BaseConnector):
    def normalize(self, df: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
        normalized = df.copy()
        normalized["as_of_date"] = as_of_date
        return normalized


class WeightConnector(BaseConnector):
    id_column: str
    name_column: str
    weight_source: str

    def normalize(self, df: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
        normalized = df.copy()
        normalized["as_of_date"] = normalized.get("as_of_date", as_of_date)
        normalized["weight_source"] = self.weight_source
        normalized["weight_id"] = normalized[self.id_column]
        normalized["weight_name"] = normalized[self.name_column]
        return normalized[
            ["as_of_date", "ticker", "weight_source", "weight_id", "weight_name", "weight"]
        ]


class PortfolioWeightsConnector(WeightConnector):
    id_column = "portfolio_id"
    name_column = "portfolio_name"
    weight_source = "portfolio"


class BenchmarkWeightsConnector(WeightConnector):
    id_column = "benchmark_id"
    name_column = "benchmark_name"
    weight_source = "benchmark"


class CdpConnector(BaseConnector):
    def normalize(self, df: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
        normalized = df.copy()
        normalized["provider"] = "cdp"
        normalized["as_of_date"] = as_of_date
        return normalized


class IssEmissionsConnector(BaseConnector):
    def normalize(self, df: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
        normalized = df.copy()
        normalized["provider"] = "iss_emissions"
        normalized["as_of_date"] = as_of_date
        return normalized


class IssQualityConnector(BaseConnector):
    def normalize(self, df: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
        normalized = df.copy()
        normalized["provider"] = "iss_quality"
        normalized["as_of_date"] = as_of_date
        return normalized


class NetZeroTrackerConnector(BaseConnector):
    def normalize(self, df: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
        normalized = df.copy()
        normalized["provider"] = "net_zero_tracker"
        normalized["as_of_date"] = as_of_date
        return normalized


class V2RatingsConnector(BaseConnector):
    def normalize(self, df: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
        normalized = df.copy()
        normalized["provider"] = "v2_ratings"
        normalized["as_of_date"] = as_of_date
        return normalized


class EngagementEvidenceConnector(BaseConnector):
    def normalize(self, df: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
        normalized = df.copy()
        normalized["provider"] = "engagement_evidence"
        normalized["as_of_date"] = as_of_date
        return normalized


class OverridesConnector(BaseConnector):
    def normalize(self, df: pd.DataFrame, as_of_date: str) -> pd.DataFrame:
        normalized = df.copy()
        normalized["as_of_date"] = normalized.get("effective_date", as_of_date)
        return normalized


CONNECTOR_TYPES: dict[str, type[BaseConnector]] = {
    "internal_ticker_universe": InternalTickerUniverseConnector,
    "portfolio_weights": PortfolioWeightsConnector,
    "benchmark_weights": BenchmarkWeightsConnector,
    "cdp": CdpConnector,
    "iss_emissions": IssEmissionsConnector,
    "iss_quality": IssQualityConnector,
    "net_zero_tracker": NetZeroTrackerConnector,
    "v2_ratings": V2RatingsConnector,
    "engagement_evidence": EngagementEvidenceConnector,
    "overrides": OverridesConnector,
}


def build_provider_connectors(provider_configs: dict[str, dict[str, Any]]) -> dict[str, BaseConnector]:
    connectors: dict[str, BaseConnector] = {}
    for provider_name, provider_config in provider_configs.items():
        connector_cls = CONNECTOR_TYPES[provider_name]
        connectors[provider_name] = connector_cls(provider_name, provider_config)
    return connectors
