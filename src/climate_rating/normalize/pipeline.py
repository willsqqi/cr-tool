"""Build silver-level normalized tables."""

from __future__ import annotations

from typing import Any

import pandas as pd

from climate_rating.config import ProjectConfig
from climate_rating.contracts import CANONICAL_INDICATOR_COLUMNS
from climate_rating.normalize.reference_data import load_material_scope3_mapping


def _merge_with_issuer_master(
    provider_df: pd.DataFrame,
    issuer_master: pd.DataFrame,
    provider_name: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    enriched = provider_df.merge(
        issuer_master[
            [
                "issuer_id",
                "ticker",
                "issuer_name",
                "gics_sector",
                "gics_industry_group",
                "gics_industry",
                "gics_sub_industry",
                "country",
                "isin",
            ]
        ],
        on="ticker",
        how="left",
    )
    misses = enriched[enriched["issuer_id"].isna()].copy()
    if not misses.empty:
        misses["provider"] = provider_name
    return enriched, misses


def _provider_presence(issuer_master: pd.DataFrame, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    presence = issuer_master.copy()
    for provider_name in (
        "cdp",
        "iss_emissions",
        "iss_quality",
        "net_zero_tracker",
        "v2_ratings",
        "engagement_evidence",
    ):
        tickers = set(tables[provider_name]["ticker"].dropna().astype(str))
        presence[f"in_{provider_name}"] = presence["ticker"].isin(tickers)

    presence["valid_iss_only"] = (
        ~presence["in_cdp"]
        & presence["in_iss_emissions"]
        & presence["in_iss_quality"]
    )
    presence["in_universe"] = presence["in_cdp"] | presence["valid_iss_only"]
    presence["universe_reason"] = presence.apply(_universe_reason, axis=1)
    return presence


def _universe_reason(row: pd.Series) -> str:
    if bool(row["in_cdp"]):
        return "Included via CDP"
    if bool(row["valid_iss_only"]):
        return "Included via ISS-only rule"
    if bool(row["in_iss_emissions"]) and not bool(row["in_iss_quality"]):
        return "Excluded: ISS quality missing"
    if bool(row["in_iss_quality"]) and not bool(row["in_iss_emissions"]):
        return "Excluded: ISS emissions missing"
    return "Excluded: missing provider coverage"


def _melt_indicator_records(
    provider_df: pd.DataFrame,
    provider_name: str,
    indicator_map: dict[str, str],
    evidence_column: str | None = None,
) -> pd.DataFrame:
    records = []
    for _, row in provider_df.iterrows():
        for column_name, indicator_code in indicator_map.items():
            if column_name not in row:
                continue
            records.append(
                {
                    "as_of_date": row["as_of_date"],
                    "issuer_id": row.get("issuer_id"),
                    "ticker": row["ticker"],
                    "provider": provider_name,
                    "indicator_code": indicator_code,
                    "raw_value": row[column_name],
                    "normalized_value": row[column_name],
                    "pass_flag": row[column_name] if isinstance(row[column_name], bool) else None,
                    "source_record_id": row.get("source_record_id"),
                    "evidence_ref": row.get(evidence_column) if evidence_column else None,
                }
            )
    return pd.DataFrame(records, columns=CANONICAL_INDICATOR_COLUMNS)


def build_silver_tables(
    raw_tables: dict[str, pd.DataFrame],
    config: ProjectConfig,
    as_of_date: str,
) -> dict[str, pd.DataFrame]:
    issuer_master = raw_tables["internal_ticker_universe"].copy()
    issuer_master = issuer_master[issuer_master["active_flag"]].reset_index(drop=True)

    mapping_misses = []
    normalized_tables: dict[str, pd.DataFrame] = {}
    for provider_name, table in raw_tables.items():
        if provider_name in {"internal_ticker_universe", "portfolio_weights", "benchmark_weights", "overrides"}:
            normalized_tables[provider_name] = table.copy()
            continue
        enriched, misses = _merge_with_issuer_master(table, issuer_master, provider_name)
        normalized_tables[provider_name] = enriched
        if not misses.empty:
            mapping_misses.append(misses)

    weights = pd.concat(
        [
            raw_tables["portfolio_weights"],
            raw_tables["benchmark_weights"],
        ],
        ignore_index=True,
    ).merge(
        issuer_master[["issuer_id", "ticker", "issuer_name"]],
        on="ticker",
        how="left",
    )
    weights["as_of_date"] = weights["as_of_date"].fillna(as_of_date)

    presence = _provider_presence(issuer_master, normalized_tables)
    material_scope3 = load_material_scope3_mapping(config.reference_path)

    indicator_frames = [
        _melt_indicator_records(
            normalized_tables["cdp"],
            "cdp",
            {
                "reports_scope12": "scope12_disclosed",
                "reports_scope3_any": "scope3_any_disclosed",
                "reports_scope3_most_material": "scope3_most_material_disclosed",
                "reduction_target": "reduction_target",
                "net_zero_target": "net_zero_ambition",
                "net_zero_scope3_any": "net_zero_scope3_any",
                "sbti_validated_or_credible": "sbti_validated_or_credible",
                "approved_sbti_net_zero": "approved_sbti_net_zero",
                "exec_rem_linked": "exec_rem_linked",
                "exec_accountable": "exec_accountable",
                "board_oversight": "board_oversight",
            },
        ),
        _melt_indicator_records(
            normalized_tables["iss_emissions"],
            "iss_emissions",
            {
                "accepted_scope12": "scope12_disclosed",
                "reports_scope3_any": "scope3_any_disclosed",
                "reports_scope3_most_material": "scope3_most_material_disclosed",
                "emissions_alignment_1_5c": "emissions_alignment_1_5c",
            },
        ),
        _melt_indicator_records(
            normalized_tables["iss_quality"],
            "iss_quality",
            {
                "reduction_target": "reduction_target",
                "sbti_validated_or_credible": "sbti_validated_or_credible",
                "exec_rem_linked": "exec_rem_linked",
                "exec_accountable": "exec_accountable",
                "board_oversight": "board_oversight",
            },
        ),
        _melt_indicator_records(
            normalized_tables["net_zero_tracker"],
            "net_zero_tracker",
            {
                "net_zero_target": "net_zero_ambition",
                "net_zero_scope3_any": "net_zero_scope3_any",
            },
        ),
        _melt_indicator_records(
            normalized_tables["v2_ratings"],
            "v2_ratings",
            {"management_of_ghg_score": "v2_management_of_ghg_score"},
        ),
        _melt_indicator_records(
            normalized_tables["engagement_evidence"],
            "engagement_evidence",
            {"supports_transitioning": "qualitative_evidence_flag"},
            evidence_column="evidence_ref",
        ),
    ]

    indicator_records = pd.concat(indicator_frames, ignore_index=True)

    return {
        "issuer_master": issuer_master,
        "weights": weights,
        "provider_presence": presence,
        "material_scope3": material_scope3,
        "indicator_records": indicator_records,
        "mapping_misses": pd.concat(mapping_misses, ignore_index=True) if mapping_misses else pd.DataFrame(),
        **normalized_tables,
    }
