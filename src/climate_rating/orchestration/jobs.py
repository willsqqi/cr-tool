"""Job execution modules."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from climate_rating.connectors import build_provider_connectors
from climate_rating.methodology import apply_overrides, score_issuers
from climate_rating.normalize import build_silver_tables
from climate_rating.storage import read_dataframe, write_dataframe, write_json


BRONZE_PROVIDERS = [
    "internal_ticker_universe",
    "portfolio_weights",
    "benchmark_weights",
    "cdp",
    "iss_emissions",
    "iss_quality",
    "net_zero_tracker",
    "v2_ratings",
    "engagement_evidence",
    "overrides",
]


def run_ingestion_job(context: Any) -> dict[str, Any]:
    connectors = build_provider_connectors(
        {name: context.config.provider(name) for name in BRONZE_PROVIDERS}
    )
    bronze_tables: dict[str, pd.DataFrame] = {}
    schema_issues: dict[str, list[dict[str, Any]]] = {}
    metadata: dict[str, Any] = {}

    for provider_name, connector in connectors.items():
        output = connector.fetch(context.as_of_date)
        bronze_tables[provider_name] = output.normalized_df
        schema_issues[provider_name] = output.schema_issues
        metadata[provider_name] = output.metadata
        write_dataframe(output.raw_df, context.bronze_dir / f"{provider_name}__raw.csv")
        write_dataframe(output.normalized_df, context.bronze_dir / f"{provider_name}.csv")

    write_json(schema_issues, context.bronze_dir / "schema_issues.json")
    write_json(metadata, context.bronze_dir / "metadata.json")
    return {
        "bronze_tables": bronze_tables,
        "schema_issues": schema_issues,
        "metadata": metadata,
    }


def _load_bronze_tables(context: Any) -> dict[str, pd.DataFrame]:
    return {
        provider_name: read_dataframe(context.bronze_dir / f"{provider_name}.csv")
        for provider_name in BRONZE_PROVIDERS
    }


def run_normalization_job(context: Any, ingestion_result: dict[str, Any] | None = None) -> dict[str, pd.DataFrame]:
    bronze_tables = ingestion_result["bronze_tables"] if ingestion_result else _load_bronze_tables(context)
    silver_tables = build_silver_tables(bronze_tables, context.config, context.as_of_date)
    for table_name, frame in silver_tables.items():
        write_dataframe(frame, context.silver_dir / f"{table_name}.csv")
    return silver_tables


def _load_silver_tables(context: Any) -> dict[str, pd.DataFrame]:
    table_names = [
        "issuer_master",
        "weights",
        "provider_presence",
        "material_scope3",
        "indicator_records",
        "mapping_misses",
        "internal_ticker_universe",
        "portfolio_weights",
        "benchmark_weights",
        "cdp",
        "iss_emissions",
        "iss_quality",
        "net_zero_tracker",
        "v2_ratings",
        "engagement_evidence",
        "overrides",
    ]
    return {
        table_name: read_dataframe(context.silver_dir / f"{table_name}.csv")
        for table_name in table_names
    }


def run_scoring_job(context: Any, silver_tables: dict[str, pd.DataFrame] | None = None) -> dict[str, pd.DataFrame]:
    tables = silver_tables if silver_tables is not None else _load_silver_tables(context)
    scoring_outputs = score_issuers(tables, context.config.methodology, context.as_of_date)
    applied_snapshot, override_audit = apply_overrides(
        scoring_outputs["rating_snapshot"],
        tables["overrides"],
        context.as_of_date,
    )
    scoring_outputs["rating_snapshot"] = applied_snapshot
    scoring_outputs["override_audit"] = override_audit
    for name, frame in scoring_outputs.items():
        write_dataframe(frame, context.silver_dir / f"{name}.csv")
    return scoring_outputs


def run_publish_job(
    context: Any,
    silver_tables: dict[str, pd.DataFrame] | None = None,
    scoring_outputs: dict[str, pd.DataFrame] | None = None,
) -> dict[str, pd.DataFrame]:
    tables = silver_tables if silver_tables is not None else _load_silver_tables(context)
    scores = scoring_outputs if scoring_outputs is not None else {
        "rating_snapshot": read_dataframe(context.silver_dir / "rating_snapshot.csv"),
        "effective_indicators": read_dataframe(context.silver_dir / "effective_indicators.csv"),
        "override_audit": read_dataframe(context.silver_dir / "override_audit.csv"),
    }
    issuer_dimension = tables["issuer_master"][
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
    ].copy()
    rating_snapshot = scores["rating_snapshot"].copy()
    indicator_status = scores["effective_indicators"].copy()
    override_audit = scores["override_audit"].copy()

    history_path = context.state_dir / "rating_history_fact.csv"
    if history_path.exists():
        history = pd.concat([pd.read_csv(history_path), rating_snapshot], ignore_index=True)
        history = history.drop_duplicates(subset=["as_of_date", "issuer_id"], keep="last")
    else:
        history = rating_snapshot.copy()
    write_dataframe(history, history_path)

    outputs = {
        "issuer_dimension": issuer_dimension,
        "rating_snapshot_fact": rating_snapshot,
        "indicator_status_fact": indicator_status,
        "override_audit_fact": override_audit,
        "rating_history_fact": history,
    }
    manifest = {}
    for name, frame in outputs.items():
        output_path = context.gold_dir / f"{name}.csv"
        write_dataframe(frame, output_path)
        manifest[name] = str(output_path)
    summary = {
        "run_id": context.run_id,
        "as_of_date": context.as_of_date,
        "issuer_count": int(len(rating_snapshot)),
        "override_count": int(rating_snapshot["override_applied"].sum()),
    }
    write_json(summary, context.gold_dir / "summary.json")
    write_json(manifest, context.gold_dir / "table_manifest.json")
    return outputs


def run_full_pipeline(context: Any) -> dict[str, Any]:
    ingestion = run_ingestion_job(context)
    silver_tables = run_normalization_job(context, ingestion)
    scoring_outputs = run_scoring_job(context, silver_tables)
    serving_tables = run_publish_job(context, silver_tables, scoring_outputs)
    manifest = {
        "run_id": context.run_id,
        "as_of_date": context.as_of_date,
        "gold_manifest": str(context.gold_dir / "table_manifest.json"),
    }
    write_json(manifest, context.run_root / "run_manifest.json")
    return {
        "ingestion": ingestion,
        "silver_tables": silver_tables,
        "scoring_outputs": scoring_outputs,
        "serving_tables": serving_tables,
    }
