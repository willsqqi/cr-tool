"""Climate Rating V2 scoring logic."""

from __future__ import annotations

from typing import Any

import pandas as pd

from climate_rating.contracts import EFFECTIVE_INDICATOR_COLUMNS, RATING_RANK, as_bool


def _first_value(frame: pd.DataFrame, ticker: str, column: str) -> Any:
    rows = frame[frame["ticker"] == ticker]
    if rows.empty or column not in rows.columns:
        return None
    value = rows.iloc[0][column]
    if pd.isna(value):
        return None
    return value


def _effective_from_provider(
    ticker: str,
    issuer_id: str,
    as_of_date: str,
    indicator_code: str,
    provider: str,
    value: Any,
    evidence_ref: Any = None,
) -> dict[str, Any]:
    pass_flag = value if isinstance(value, bool) else None
    return {
        "as_of_date": as_of_date,
        "issuer_id": issuer_id,
        "ticker": ticker,
        "indicator_code": indicator_code,
        "provider": provider,
        "normalized_value": value,
        "pass_flag": pass_flag,
        "evidence_ref": evidence_ref,
    }


def _bool_value(frame: pd.DataFrame, ticker: str, column: str) -> bool:
    return as_bool(_first_value(frame, ticker, column))


def _governance_count(exec_rem: bool, exec_accountable: bool, board_oversight: bool) -> int:
    return sum(bool(value) for value in (exec_rem, exec_accountable, board_oversight))


def _material_scope3_lookup(material_scope3: pd.DataFrame) -> dict[str, tuple[str, str]]:
    lookup: dict[str, tuple[str, str]] = {}
    for _, row in material_scope3.iterrows():
        lookup[str(row["gics_sub_industry"]).strip()] = (
            str(row["category_number"]),
            str(row["category_name"]),
        )
    return lookup


def score_issuers(
    silver_tables: dict[str, pd.DataFrame],
    methodology_config: dict[str, Any],
    as_of_date: str,
) -> dict[str, pd.DataFrame]:
    issuer_master = silver_tables["issuer_master"]
    presence = silver_tables["provider_presence"]
    material_scope3 = silver_tables["material_scope3"]
    cdp = silver_tables["cdp"]
    iss_emissions = silver_tables["iss_emissions"]
    iss_quality = silver_tables["iss_quality"]
    net_zero_tracker = silver_tables["net_zero_tracker"]
    v2_ratings = silver_tables["v2_ratings"]
    engagement = silver_tables["engagement_evidence"]

    threshold_payload = methodology_config["v2_management_threshold"]
    v2_threshold = float(threshold_payload["value"])
    scope3_lookup = _material_scope3_lookup(material_scope3)

    effective_rows: list[dict[str, Any]] = []
    snapshot_rows: list[dict[str, Any]] = []

    universe = presence[presence["in_universe"]].merge(
        issuer_master,
        on=["issuer_id", "ticker", "issuer_name", "gics_sector", "gics_industry_group", "gics_industry", "gics_sub_industry", "country", "isin", "active_flag"],
        how="left",
    )

    for _, issuer in universe.iterrows():
        ticker = issuer["ticker"]
        issuer_id = issuer["issuer_id"]
        use_cdp = bool(issuer["in_cdp"])

        scope12 = _bool_value(cdp, ticker, "reports_scope12") if use_cdp else _bool_value(iss_emissions, ticker, "accepted_scope12")
        effective_rows.append(
            _effective_from_provider(
                ticker,
                issuer_id,
                as_of_date,
                "scope12_disclosed",
                "cdp" if use_cdp else "iss_emissions",
                scope12,
            )
        )

        scope3_any = _bool_value(cdp, ticker, "reports_scope3_any") if use_cdp else _bool_value(iss_emissions, ticker, "reports_scope3_any")
        effective_rows.append(
            _effective_from_provider(
                ticker,
                issuer_id,
                as_of_date,
                "scope3_any_disclosed",
                "cdp" if use_cdp else "iss_emissions",
                scope3_any,
            )
        )

        scope3_most = _bool_value(cdp, ticker, "reports_scope3_most_material") if use_cdp else _bool_value(iss_emissions, ticker, "reports_scope3_most_material")
        effective_rows.append(
            _effective_from_provider(
                ticker,
                issuer_id,
                as_of_date,
                "scope3_most_material_disclosed",
                "cdp" if use_cdp else "iss_emissions",
                scope3_most,
            )
        )

        reduction_target = _bool_value(cdp, ticker, "reduction_target") if use_cdp else _bool_value(iss_quality, ticker, "reduction_target")
        effective_rows.append(
            _effective_from_provider(
                ticker,
                issuer_id,
                as_of_date,
                "reduction_target",
                "cdp" if use_cdp else "iss_quality",
                reduction_target,
            )
        )

        net_zero_ambition = _bool_value(cdp, ticker, "net_zero_target") if use_cdp else _bool_value(net_zero_tracker, ticker, "net_zero_target")
        effective_rows.append(
            _effective_from_provider(
                ticker,
                issuer_id,
                as_of_date,
                "net_zero_ambition",
                "cdp" if use_cdp else "net_zero_tracker",
                net_zero_ambition,
            )
        )

        net_zero_scope3_any = _bool_value(cdp, ticker, "net_zero_scope3_any") if use_cdp else _bool_value(net_zero_tracker, ticker, "net_zero_scope3_any")
        effective_rows.append(
            _effective_from_provider(
                ticker,
                issuer_id,
                as_of_date,
                "net_zero_scope3_any",
                "cdp" if use_cdp else "net_zero_tracker",
                net_zero_scope3_any,
            )
        )

        sbti_validated = _bool_value(cdp, ticker, "sbti_validated_or_credible") if use_cdp else _bool_value(iss_quality, ticker, "sbti_validated_or_credible")
        effective_rows.append(
            _effective_from_provider(
                ticker,
                issuer_id,
                as_of_date,
                "sbti_validated_or_credible",
                "cdp" if use_cdp else "iss_quality",
                sbti_validated,
            )
        )

        approved_sbti_net_zero = _bool_value(cdp, ticker, "approved_sbti_net_zero")
        effective_rows.append(
            _effective_from_provider(
                ticker,
                issuer_id,
                as_of_date,
                "approved_sbti_net_zero",
                "cdp",
                approved_sbti_net_zero,
            )
        )

        exec_rem_linked = _bool_value(cdp, ticker, "exec_rem_linked") if use_cdp else _bool_value(iss_quality, ticker, "exec_rem_linked")
        exec_accountable = _bool_value(cdp, ticker, "exec_accountable") if use_cdp else _bool_value(iss_quality, ticker, "exec_accountable")
        board_oversight = _bool_value(cdp, ticker, "board_oversight") if use_cdp else _bool_value(iss_quality, ticker, "board_oversight")
        for indicator_code, value in (
            ("exec_rem_linked", exec_rem_linked),
            ("exec_accountable", exec_accountable),
            ("board_oversight", board_oversight),
        ):
            effective_rows.append(
                _effective_from_provider(
                    ticker,
                    issuer_id,
                    as_of_date,
                    indicator_code,
                    "cdp" if use_cdp else "iss_quality",
                    value,
                )
            )

        emissions_alignment = _bool_value(iss_emissions, ticker, "emissions_alignment_1_5c")
        effective_rows.append(
            _effective_from_provider(
                ticker,
                issuer_id,
                as_of_date,
                "emissions_alignment_1_5c",
                "iss_emissions",
                emissions_alignment,
            )
        )

        v2_score = _first_value(v2_ratings, ticker, "management_of_ghg_score")
        v2_pass = bool(v2_score is not None and float(v2_score) >= v2_threshold)
        effective_rows.append(
            _effective_from_provider(
                ticker,
                issuer_id,
                as_of_date,
                "v2_management_of_ghg_score",
                "v2_ratings",
                v2_score,
            )
        )
        effective_rows.append(
            _effective_from_provider(
                ticker,
                issuer_id,
                as_of_date,
                "v2_management_pass",
                "v2_ratings",
                v2_pass,
            )
        )

        qualitative_evidence = _bool_value(engagement, ticker, "supports_transitioning")
        evidence_ref = _first_value(engagement, ticker, "evidence_ref")
        effective_rows.append(
            _effective_from_provider(
                ticker,
                issuer_id,
                as_of_date,
                "qualitative_evidence_flag",
                "engagement_evidence",
                qualitative_evidence,
                evidence_ref=evidence_ref,
            )
        )

        governance_count = _governance_count(exec_rem_linked, exec_accountable, board_oversight)
        material_scope3_key = str(issuer["gics_sub_industry"]).strip()
        material_scope3_required = material_scope3_key in scope3_lookup
        category_number, category_name = scope3_lookup.get(material_scope3_key, ("", ""))

        scope3_any_pass = True if not material_scope3_required else scope3_any
        scope3_most_pass = True if not material_scope3_required else scope3_most
        net_zero_scope3_pass = True if not material_scope3_required else net_zero_scope3_any
        management_target_pass = bool(sbti_validated or (net_zero_ambition and net_zero_scope3_pass))
        credible_transition_strategy = bool(
            approved_sbti_net_zero or emissions_alignment or qualitative_evidence
        )

        base_rating = "Not disclosed"
        if scope12:
            base_rating = "Disclosure"
        if scope12 and scope3_any_pass and reduction_target and governance_count >= 1:
            base_rating = "Integration"
        if (
            scope12
            and scope3_any_pass
            and reduction_target
            and governance_count >= 1
            and scope3_most_pass
            and management_target_pass
            and governance_count >= 2
        ):
            base_rating = "Management"
        if approved_sbti_net_zero:
            base_rating = "Transitioning to a Net Zero pathway"
        elif (
            base_rating == "Management"
            and credible_transition_strategy
            and v2_pass
        ):
            base_rating = "Transitioning to a Net Zero pathway"

        snapshot_rows.append(
            {
                "as_of_date": as_of_date,
                "issuer_id": issuer_id,
                "ticker": ticker,
                "issuer_name": issuer["issuer_name"],
                "gics_sector": issuer["gics_sector"],
                "gics_industry_group": issuer["gics_industry_group"],
                "gics_industry": issuer["gics_industry"],
                "gics_sub_industry": issuer["gics_sub_industry"],
                "material_scope3_required": material_scope3_required,
                "material_scope3_category_number": category_number,
                "material_scope3_category_name": category_name,
                "scope12_disclosed": scope12,
                "scope3_any_disclosed": scope3_any,
                "scope3_any_pass": scope3_any_pass,
                "scope3_most_material_disclosed": scope3_most,
                "scope3_most_pass": scope3_most_pass,
                "reduction_target": reduction_target,
                "net_zero_ambition": net_zero_ambition,
                "net_zero_scope3_any": net_zero_scope3_any,
                "net_zero_scope3_pass": net_zero_scope3_pass,
                "sbti_validated_or_credible": sbti_validated,
                "approved_sbti_net_zero": approved_sbti_net_zero,
                "exec_rem_linked": exec_rem_linked,
                "exec_accountable": exec_accountable,
                "board_oversight": board_oversight,
                "governance_count": governance_count,
                "emissions_alignment_1_5c": emissions_alignment,
                "v2_management_of_ghg_score": v2_score,
                "v2_management_pass": v2_pass,
                "qualitative_evidence_flag": qualitative_evidence,
                "base_rating": base_rating,
                "base_rating_rank": RATING_RANK[base_rating],
                "credible_transition_strategy": credible_transition_strategy,
                "auto_top_bucket": approved_sbti_net_zero,
            }
        )

    effective_indicators = pd.DataFrame(effective_rows, columns=EFFECTIVE_INDICATOR_COLUMNS)
    rating_snapshot = pd.DataFrame(snapshot_rows)
    rating_snapshot["final_rating"] = rating_snapshot["base_rating"]
    rating_snapshot["final_rating_rank"] = rating_snapshot["base_rating_rank"]
    rating_snapshot["override_applied"] = False
    return {
        "effective_indicators": effective_indicators,
        "rating_snapshot": rating_snapshot,
        "universe_exclusions": presence[~presence["in_universe"]].copy(),
    }


def apply_overrides(
    rating_snapshot: pd.DataFrame,
    overrides: pd.DataFrame,
    as_of_date: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    applicable = overrides.copy()
    applicable["active_flag"] = applicable["active_flag"].map(as_bool)
    applicable = applicable[applicable["active_flag"]].copy()
    effective_dates = applicable["effective_date"].fillna("").astype(str)
    expiry_dates = applicable["expires_at"].fillna("").astype(str)
    applicable = applicable[effective_dates <= as_of_date].copy()
    applicable = applicable[(expiry_dates == "") | (expiry_dates >= as_of_date)].copy()
    applicable = applicable.sort_values(["issuer_id", "approved_at"]).drop_duplicates(
        subset=["issuer_id"], keep="last"
    )

    merged = rating_snapshot.merge(
        applicable[
            [
                "issuer_id",
                "override_rating",
                "reason",
                "evidence",
                "reviewer",
                "approved_at",
                "expires_at",
            ]
        ],
        on="issuer_id",
        how="left",
    )

    merged["override_applied"] = merged["override_rating"].notna()
    merged["final_rating"] = merged["override_rating"].fillna(merged["base_rating"])
    merged["final_rating_rank"] = merged["final_rating"].map(RATING_RANK)
    merged = merged.rename(
        columns={
            "reason": "override_reason",
            "evidence": "override_evidence",
            "reviewer": "override_reviewer",
            "approved_at": "override_approved_at",
            "expires_at": "override_expires_at",
        }
    )
    override_audit = merged[merged["override_applied"]].copy()
    return merged, override_audit
