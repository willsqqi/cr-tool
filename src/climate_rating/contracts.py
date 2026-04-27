"""Schemas and shared constants."""

from __future__ import annotations

from typing import Any

RATING_ORDER = [
    "Not disclosed",
    "Disclosure",
    "Integration",
    "Management",
    "Transitioning to a Net Zero pathway",
]

RATING_RANK = {name: idx + 1 for idx, name in enumerate(RATING_ORDER)}

PROVIDER_SCHEMAS: dict[str, list[str]] = {
    "internal_ticker_universe": [
        "issuer_id",
        "ticker",
        "issuer_name",
        "gics_sector",
        "gics_industry_group",
        "gics_industry",
        "gics_sub_industry",
        "country",
        "isin",
        "active_flag",
    ],
    "portfolio_weights": [
        "as_of_date",
        "portfolio_id",
        "portfolio_name",
        "ticker",
        "weight",
    ],
    "benchmark_weights": [
        "as_of_date",
        "benchmark_id",
        "benchmark_name",
        "ticker",
        "weight",
    ],
    "cdp": [
        "ticker",
        "reports_scope12",
        "reports_scope3_any",
        "reports_scope3_most_material",
        "reduction_target",
        "net_zero_target",
        "net_zero_scope3_any",
        "sbti_validated_or_credible",
        "approved_sbti_net_zero",
        "exec_rem_linked",
        "exec_accountable",
        "board_oversight",
        "source_record_id",
    ],
    "iss_emissions": [
        "ticker",
        "in_emissions_dataset",
        "accepted_scope12",
        "accepted_scope3",
        "reports_scope3_any",
        "reports_scope3_most_material",
        "emissions_alignment_1_5c",
        "source_record_id",
    ],
    "iss_quality": [
        "ticker",
        "in_quality_dataset",
        "reduction_target",
        "sbti_validated_or_credible",
        "exec_rem_linked",
        "exec_accountable",
        "board_oversight",
        "source_record_id",
    ],
    "net_zero_tracker": [
        "ticker",
        "net_zero_target",
        "net_zero_scope3_any",
        "source_record_id",
    ],
    "v2_ratings": [
        "ticker",
        "management_of_ghg_score",
        "source_record_id",
    ],
    "engagement_evidence": [
        "ticker",
        "supports_transitioning",
        "evidence_ref",
        "notes",
    ],
    "overrides": [
        "issuer_id",
        "effective_date",
        "override_rating",
        "reason",
        "evidence",
        "reviewer",
        "approved_at",
        "expires_at",
        "active_flag",
    ],
}

BOOLEAN_COLUMNS: dict[str, list[str]] = {
    "internal_ticker_universe": ["active_flag"],
    "cdp": [
        "reports_scope12",
        "reports_scope3_any",
        "reports_scope3_most_material",
        "reduction_target",
        "net_zero_target",
        "net_zero_scope3_any",
        "sbti_validated_or_credible",
        "approved_sbti_net_zero",
        "exec_rem_linked",
        "exec_accountable",
        "board_oversight",
    ],
    "iss_emissions": [
        "in_emissions_dataset",
        "accepted_scope12",
        "accepted_scope3",
        "reports_scope3_any",
        "reports_scope3_most_material",
        "emissions_alignment_1_5c",
    ],
    "iss_quality": [
        "in_quality_dataset",
        "reduction_target",
        "sbti_validated_or_credible",
        "exec_rem_linked",
        "exec_accountable",
        "board_oversight",
    ],
    "net_zero_tracker": [
        "net_zero_target",
        "net_zero_scope3_any",
    ],
    "engagement_evidence": ["supports_transitioning"],
    "overrides": ["active_flag"],
}

NUMERIC_COLUMNS: dict[str, list[str]] = {
    "portfolio_weights": ["weight"],
    "benchmark_weights": ["weight"],
    "v2_ratings": ["management_of_ghg_score"],
}

CANONICAL_INDICATOR_COLUMNS = [
    "as_of_date",
    "issuer_id",
    "ticker",
    "provider",
    "indicator_code",
    "raw_value",
    "normalized_value",
    "pass_flag",
    "source_record_id",
    "evidence_ref",
]

EFFECTIVE_INDICATOR_COLUMNS = [
    "as_of_date",
    "issuer_id",
    "ticker",
    "indicator_code",
    "provider",
    "normalized_value",
    "pass_flag",
    "evidence_ref",
]


def missing_columns(provider_name: str, columns: list[str]) -> list[str]:
    expected = set(PROVIDER_SCHEMAS[provider_name])
    return sorted(expected.difference(columns))


def unexpected_columns(provider_name: str, columns: list[str]) -> list[str]:
    expected = set(PROVIDER_SCHEMAS[provider_name])
    return sorted(set(columns).difference(expected))


def as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    text = str(value).strip().lower()
    return text in {"1", "true", "t", "yes", "y"}
