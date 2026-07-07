"""Testes unitarios do pipeline de limpeza (dados sinteticos, sem I/O de rede)."""
import numpy as np
import pandas as pd
import pytest

from src.data_cleaning import (
    add_labels,
    clean_revenue,
    deduplicate,
    flag_shared_institutional_revenue,
)


def _sample_df():
    return pd.DataFrame({
        "MID": ["1", "2", "2", None, "3"],
        "COMMONNAME": ["Museum A", "Museum B", "Museum B", "Ghost", "Museum C"],
        "ADSTATE": ["NY", "CA", "CA", None, "CA"],
        "ADCITY": ["NYC", "LA", "LA", None, "LA"],
        "REVENUE15": [1000.0, -500.0, -500.0, np.nan, np.nan],
        "DISCIPLINE": ["ART", "HST", "HST", None, "ZAW"],
        "AAMREG": [2, 6, 6, None, 6],
        "LOCALE4": [1, 2, 2, None, 3],
    })


def test_deduplicate_removes_blank_and_exact_mid_duplicates():
    df, stats = deduplicate(_sample_df())

    assert stats["blank_rows_removed"] == 1
    assert stats["exact_mid_duplicates_removed"] == 1
    assert df["MID"].tolist() == ["1", "2", "3"]


def test_deduplicate_flags_possible_duplicates_without_removing():
    df = pd.DataFrame({
        "MID": ["1", "2"],
        "COMMONNAME": ["Same Name", "Same Name"],
        "ADSTATE": ["NY", "NY"],
        "ADCITY": ["NYC", "NYC"],
    })
    result, stats = deduplicate(df)

    assert len(result) == 2
    assert stats["possible_duplicates_flagged"] == 2
    assert result["possible_duplicate"].all()


def test_clean_revenue_caps_negative_values_and_flags_them():
    df = pd.DataFrame({"REVENUE15": [-100.0, 500.0, np.nan]})
    result, stats = clean_revenue(df)

    assert stats["negative_revenue_capped"] == 1
    assert result.loc[0, "REVENUE15"] == 0
    assert result.loc[0, "revenue_was_negative"]
    assert not result.loc[1, "revenue_was_negative"]


def test_clean_revenue_does_not_impute_missing_values():
    df = pd.DataFrame({"REVENUE15": [100.0, np.nan, np.nan]})
    result, stats = clean_revenue(df)

    assert result["REVENUE15"].isna().sum() == 2
    assert result["has_revenue_data"].tolist() == [True, False, False]
    assert stats["revenue_missing_pct"] == pytest.approx(200 / 3, abs=0.1)


def test_flag_shared_institutional_revenue_detects_repeated_exact_values():
    df = pd.DataFrame({
        "MID": ["1", "2", "3", "4", "5"],
        "REVENUE15": [5_000_000_000.0, 5_000_000_000.0, 5_000_000_000.0, 42.0, np.nan],
    })
    result, stats = flag_shared_institutional_revenue(df, min_group_size=3)

    assert result["revenue_likely_consolidated"].tolist() == [True, True, True, False, False]
    assert stats["flagged_rows"] == 3
    assert stats["distinct_shared_values"] == 1


def test_add_labels_maps_known_codes():
    df = pd.DataFrame({
        "DISCIPLINE": ["ART", "HSC"],
        "AAMREG": [1, 6],
        "LOCALE4": [1, 4],
    })
    result = add_labels(df)

    assert result.loc[0, "DISCIPLINE_LABEL"] == "Art Museums"
    assert result.loc[0, "DISCIPLINE_CATEGORY"] == "Art"
    assert result.loc[1, "DISCIPLINE_CATEGORY"] == "History"
    assert result.loc[0, "REGION"] == "New England"
    assert result.loc[1, "LOCALE"] == "Rural"
