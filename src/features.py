"""Engenharia de features para a analise exploratoria do Museum Data Files."""
import numpy as np
import pandas as pd


def add_engineered_features(df: pd.DataFrame) -> pd.DataFrame:
    """Deriva metricas de negocio a partir das colunas ja limpas.

    - revenue_log: log1p da receita, para lidar com a forte assimetria (cauda
      longa) tipica de dados financeiros -- necessario para qualquer
      visualizacao de distribuicao ou modelo que assuma dados aproximadamente
      simetricos.
    - is_university_affiliated: museus vinculados a instituicoes de ensino
      superior tendem a ter estrutura de financiamento distinta (subsidiada),
      relevante para benchmarking.
    - has_website: proxy simples de maturidade digital/institucional.
    - tax_exempt_year / years_since_tax_exempt: idade da organizacao como
      entidade sem fins lucrativos, proxy de maturidade institucional.
    """
    df = df.copy()

    df["revenue_log"] = np.log1p(df["REVENUE15"])

    df["is_university_affiliated"] = df["IPEDS"].notna()
    df["has_website"] = df["WEBURL"].notna()

    tax_year = pd.to_numeric(
        df["RULEDATE15"].astype(str).str.slice(0, 4), errors="coerce"
    )
    # RULEDATE15 == 0 e um valor sentinela usado pela fonte para "sem data
    # registrada" -- sem tratamento, ele produziria uma "idade institucional"
    # de ~2015 anos. Tratamos como ausente, assim como um NaN legitimo.
    tax_year = tax_year.replace(0, np.nan)
    df["tax_exempt_year"] = tax_year
    df["years_since_tax_exempt"] = 2015 - tax_year

    return df
