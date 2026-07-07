"""Dashboard interativo do Museum Data Files para o Nur Mah Museum.

Execucao: streamlit run dashboard/streamlit-app.py
"""
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parents[1]))

from src.data_cleaning import run_cleaning_pipeline
from src.features import add_engineered_features

st.set_page_config(
    page_title="Nur Mah Museum — Inteligência de Mercado",
    page_icon="🏛️",
    layout="wide",
)


@st.cache_data
def load_data():
    df, _ = run_cleaning_pipeline()
    df = add_engineered_features(df)
    return df


df = load_data()
benchmark = df[~df["revenue_likely_consolidated"]]

st.title("🏛️ Inteligência de Mercado — Setor de Museus dos EUA")
st.caption(
    "Fonte: Museum Data Files (IMLS, 2018). Dados de receita excluem registros "
    "sinalizados como artefatos de receita institucional consolidada "
    "(museus universitários compartilhando o Form 990 da universidade-mãe)."
)

st.sidebar.header("Filtros")
regions = st.sidebar.multiselect(
    "Região", sorted(df["REGION"].dropna().unique()), default=None
)
categories = st.sidebar.multiselect(
    "Categoria de museu", sorted(df["DISCIPLINE_CATEGORY"].dropna().unique()), default=None
)
only_with_revenue = st.sidebar.checkbox("Apenas museus com receita reportada", value=True)

filtered = benchmark.copy()
if regions:
    filtered = filtered[filtered["REGION"].isin(regions)]
if categories:
    filtered = filtered[filtered["DISCIPLINE_CATEGORY"].isin(categories)]
if only_with_revenue:
    filtered = filtered[filtered["has_revenue_data"]]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Museus (filtro atual)", f"{len(filtered):,}")
col2.metric("Receita mediana", f"US$ {filtered['REVENUE15'].median():,.0f}")
col3.metric(
    "Cobertura de dados financeiros",
    f"{filtered['has_revenue_data'].mean() * 100:.1f}%" if len(filtered) else "—",
)
col4.metric("Com website ativo", f"{filtered['has_website'].mean() * 100:.1f}%" if len(filtered) else "—")

st.divider()

left, right = st.columns(2)

with left:
    st.subheader("Distribuição de receita por categoria")
    fig_box = px.box(
        filtered.dropna(subset=["REVENUE15"]),
        x="DISCIPLINE_CATEGORY",
        y="revenue_log",
        points=False,
        labels={"DISCIPLINE_CATEGORY": "Categoria", "revenue_log": "log(1 + Receita, USD)"},
    )
    st.plotly_chart(fig_box, use_container_width=True)

with right:
    st.subheader("Composição por região")
    composition = pd.crosstab(
        filtered["REGION"], filtered["DISCIPLINE_CATEGORY"], normalize="index"
    ) * 100
    fig_bar = px.bar(
        composition.reset_index().melt(id_vars="REGION", var_name="Categoria", value_name="%"),
        x="%", y="REGION", color="Categoria", orientation="h",
    )
    st.plotly_chart(fig_bar, use_container_width=True)

st.subheader("Museus com maior receita reportada (subconjunto filtrado)")
top_n = st.slider("Nº de museus a exibir", 5, 50, 15)
st.dataframe(
    filtered.dropna(subset=["REVENUE15"])
    .sort_values("REVENUE15", ascending=False)
    .head(top_n)[["COMMONNAME", "ADSTATE", "DISCIPLINE_LABEL", "REGION", "REVENUE15"]],
    use_container_width=True,
)

st.subheader("Mapa geográfico dos museus (amostra)")
geo_sample = filtered.dropna(subset=["LATITUDE", "LONGITUDE"]).sample(
    min(3000, filtered["LATITUDE"].notna().sum()), random_state=42
)
fig_map = px.scatter_geo(
    geo_sample,
    lat="LATITUDE",
    lon="LONGITUDE",
    color="DISCIPLINE_CATEGORY",
    scope="usa",
    hover_name="COMMONNAME",
    opacity=0.5,
)
st.plotly_chart(fig_map, use_container_width=True)
