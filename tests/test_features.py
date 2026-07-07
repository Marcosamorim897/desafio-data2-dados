"""Testes unitarios da engenharia de features (dados sinteticos)."""
import numpy as np
import pandas as pd

from src.features import add_engineered_features


def test_revenue_log_handles_zero_and_missing():
    df = pd.DataFrame({
        "REVENUE15": [0.0, 1000.0, np.nan],
        "IPEDS": [np.nan, "12345", np.nan],
        "WEBURL": ["http://a.org", np.nan, np.nan],
        "RULEDATE15": ["199501", "0", np.nan],
    })
    result = add_engineered_features(df)

    assert result.loc[0, "revenue_log"] == 0.0
    assert np.isnan(result.loc[2, "revenue_log"])


def test_university_and_website_flags():
    df = pd.DataFrame({
        "REVENUE15": [1.0, 2.0],
        "IPEDS": [np.nan, "12345"],
        "WEBURL": ["http://a.org", np.nan],
        "RULEDATE15": ["199501", "200001"],
    })
    result = add_engineered_features(df)

    assert result["is_university_affiliated"].tolist() == [False, True]
    assert result["has_website"].tolist() == [True, False]


def test_ruledate_zero_sentinel_treated_as_missing():
    df = pd.DataFrame({
        "REVENUE15": [1.0, 2.0],
        "IPEDS": [np.nan, np.nan],
        "WEBURL": [np.nan, np.nan],
        "RULEDATE15": ["0", "200001"],
    })
    result = add_engineered_features(df)

    assert np.isnan(result.loc[0, "tax_exempt_year"])
    assert result.loc[1, "tax_exempt_year"] == 2000
    assert result.loc[1, "years_since_tax_exempt"] == 15
