"""Pipeline de limpeza do Museum Data Files (IMLS, 2018).

Cada funcao e uma etapa isolada e testavel do saneamento de dados, para que o
notebook possa narrar e justificar cada decisao separadamente. As justificativas
estatisticas completas estao no relatorio tecnico (reports/technical-report.md).
"""
from pathlib import Path

import pandas as pd

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw" / "museum_data_files_2018"

FILE_NAMES = {
    "File1": "MuseumFile2018_File1_Nulls.csv",
    "File2": "MuseumFile2018_File2_Nulls.csv",
    "File3": "MuseumFile2018_File3_Nulls.csv",
}

# File1 usa a coluna "DISCIPL", enquanto File2/File3 usam "DISCIPLINE" -- uma
# inconsistencia de schema entre os proprios arquivos oficiais do IMLS.
COLUMN_RENAMES = {"DISCIPL": "DISCIPLINE"}

DISCIPLINE_LABELS = {
    "ART": "Art Museums",
    "BOT": "Arboretums, Botanical Gardens & Nature Centers",
    "CMU": "Children's Museums",
    "HST": "History Museums",
    "NAT": "Natural History & Science Museums",
    "SCI": "Science & Technology Museums/Planetariums",
    "ZAW": "Zoos, Aquariums & Wildlife Conservation",
    "GMU": "General/Uncategorized Museums",
    "HSC": "Historical Societies/Historic Preservation",
}

DISCIPLINE_CATEGORY = {
    "ART": "Art",
    "BOT": "Nature & Science",
    "CMU": "General",
    "HST": "History",
    "NAT": "Nature & Science",
    "SCI": "Nature & Science",
    "ZAW": "Nature & Science",
    "GMU": "General",
    "HSC": "History",
}

AAMREG_LABELS = {
    1: "New England", 2: "Mid-Atlantic", 3: "Southeastern",
    4: "Midwest", 5: "Mountain Plains", 6: "Western",
}

LOCALE_LABELS = {1: "City", 2: "Suburb", 3: "Town", 4: "Rural"}

KEEP_COLUMNS = [
    "MID", "DISCIPLINE", "COMMONNAME", "LEGALNAME", "ADCITY", "ADSTATE", "ADZIP5",
    "WEBURL", "INCOMECD15", "INCOME15", "REVENUE15", "RULEDATE15", "IPEDS",
    "INSTNAME", "LATITUDE", "LONGITUDE", "AAMREG", "BEAREG", "LOCALE4",
    "BMF15_F", "SOURCE_FILE",
]


def load_raw_files(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    """Carrega e concatena os 3 arquivos oficiais em um unico DataFrame."""
    frames = []
    for source, filename in FILE_NAMES.items():
        df = pd.read_csv(
            raw_dir / filename,
            encoding="latin-1",  # arquivos do IMLS nao sao UTF-8 (caracteres acentuados quebram o parser)
            na_values=[" ", ""],
            low_memory=False,
        )
        df = df.rename(columns=COLUMN_RENAMES)
        df["SOURCE_FILE"] = source
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def deduplicate(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Remove registros vazios e duplicatas exatas de MID; sinaliza (sem
    remover) duplicatas prováveis por nome+cidade+estado.

    A documentacao oficial do IMLS afirma que MID e unico em cada arquivo, mas a
    inspecao dos dados revela (a) uma linha totalmente vazia (provavel artefato
    de exportacao do CSV original) e (b) um par de MID duplicados -- erros de
    qualidade dos dados de origem, nao um artefato da nossa concatenacao.
    Ambos sao removidos com seguranca (nao representam entidades reais ou sao
    identidade replicada). Duplicatas por nome/localizacao sao apenas
    sinalizadas: podem ser instituicoes distintas coincidentemente
    co-localizadas (ex: um distrito de museus), entao remove-las
    automaticamente arriscaria descartar entidades legitimas.
    """
    stats = {"rows_before": len(df)}

    blank_rows = df["MID"].isna().sum()
    df = df.dropna(subset=["MID"])
    stats["blank_rows_removed"] = int(blank_rows)

    exact_dupes = df["MID"].duplicated().sum()
    df = df.drop_duplicates(subset="MID", keep="first")
    stats["exact_mid_duplicates_removed"] = int(exact_dupes)

    probable_dupe_mask = df.duplicated(
        subset=["COMMONNAME", "ADSTATE", "ADCITY"], keep=False
    )
    df = df.copy()
    df["possible_duplicate"] = probable_dupe_mask
    stats["possible_duplicates_flagged"] = int(probable_dupe_mask.sum())

    stats["rows_after"] = len(df)
    return df, stats


def clean_revenue(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Trata REVENUE15: valores negativos e ausencia estrutural de dados.

    Decisao 1 - Valores negativos (9 registros, ~0.1%): "Total revenue" no
    Form 990 pode ser negativo por perdas de investimento contabilizadas na
    receita bruta -- nao e um erro de digitacao, mas tambem nao representa
    receita operacional para fins de benchmarking de mercado. Optamos por
    "winsorizar" (capping) esses valores em 0 em vez de descarta-los, e
    sinalizamos com uma flag para manter transparencia (revenue_was_negative).

    Decisao 2 - Ausencia de dados (16% a 55% conforme o arquivo): NAO e
    Missing At Random. A ausencia decorre de organizacoes que nao aparecem no
    IRS Business Master File (BMF15_F == 0), tipicamente entidades pequenas
    demais para exigencia de Form 990 completo (usam o 990-N, que nao reporta
    receita). Imputar pela media/mediana geral distorceria a analise ao
    inventar receita para organizacoes estruturalmente pequenas ou nao
    registradas. Em vez disso, mantemos o valor ausente (NaN) e adicionamos uma
    flag explicita (has_revenue_data), reportando sempre a cobertura nas
    analises subsequentes.
    """
    stats = {}
    df = df.copy()

    negative_mask = df["REVENUE15"] < 0
    stats["negative_revenue_capped"] = int(negative_mask.sum())
    df["revenue_was_negative"] = negative_mask
    df.loc[negative_mask, "REVENUE15"] = 0

    df["has_revenue_data"] = df["REVENUE15"].notna()
    stats["revenue_missing_pct"] = round(100 * (1 - df["has_revenue_data"].mean()), 1)

    return df, stats


def flag_shared_institutional_revenue(df: pd.DataFrame, min_group_size: int = 2) -> tuple[pd.DataFrame, dict]:
    """Sinaliza valores de REVENUE15 identicos compartilhados por 2+ museus.

    Descoberta na exploracao dos dados: 19 museus com nomes e localizacoes
    completamente distintos (ex: "Harvard University Museum of Comparative
    Zoology", "Semitic Museum", "Fred Lawrence Whipple Observatory") reportam
    o exato mesmo REVENUE15 de US$ 5.84 bilhoes -- e todos sao afiliados a
    instituicoes de ensino superior (IPEDS preenchido). Isso confirma, na
    pratica, a limitacao (2) documentada pelo proprio IMLS: "EIN and DUNS
    numbers are not unique identifiers... colleges and universities often
    have multiple entities that are separate museums". Ou seja, quando uma
    universidade declara um unico Form 990 consolidado, a receita total da
    universidade e propagada para cada museu/unidade afiliada individualmente,
    inflando artificialmente a receita "por museu".

    Duas ou mais organizacoes reportando o mesmo valor exato de receita (ate o
    centavo) e estatisticamente quase impossivel por acaso -- por isso
    usamos repeticao exata como heuristica de deteccao. Registros afetados sao
    sinalizados (nao removidos) para que analises de distribuicao financeira
    por museu individual possam exclui-los explicitamente, evitando superestimar
    a receita tipica do setor.
    """
    stats = {}
    df = df.copy()

    valid = df["REVENUE15"].notna() & (df["REVENUE15"] > 0)
    group_sizes = df.loc[valid].groupby("REVENUE15")["MID"].transform("size")
    flag = pd.Series(False, index=df.index)
    flag.loc[valid] = group_sizes >= min_group_size
    df["revenue_likely_consolidated"] = flag

    stats["flagged_rows"] = int(flag.sum())
    stats["distinct_shared_values"] = int(
        df.loc[flag, "REVENUE15"].nunique()
    )
    return df, stats


def add_labels(df: pd.DataFrame) -> pd.DataFrame:
    """Adiciona colunas legiveis para codigos categoricos (discipline, regiao, locale)."""
    df = df.copy()
    df["DISCIPLINE_LABEL"] = df["DISCIPLINE"].map(DISCIPLINE_LABELS)
    df["DISCIPLINE_CATEGORY"] = df["DISCIPLINE"].map(DISCIPLINE_CATEGORY)
    df["REGION"] = df["AAMREG"].map(AAMREG_LABELS)
    df["LOCALE"] = df["LOCALE4"].map(LOCALE_LABELS)
    return df


def run_cleaning_pipeline(raw_dir: Path = RAW_DIR) -> tuple[pd.DataFrame, dict]:
    """Executa o pipeline completo e retorna (dataframe limpo, relatorio de limpeza)."""
    report: dict = {}

    df = load_raw_files(raw_dir)
    report["rows_raw"] = len(df)

    df, dedupe_stats = deduplicate(df)
    report["deduplication"] = dedupe_stats

    df, revenue_stats = clean_revenue(df)
    report["revenue_cleaning"] = revenue_stats

    df, shared_revenue_stats = flag_shared_institutional_revenue(df)
    report["shared_institutional_revenue"] = shared_revenue_stats

    df = add_labels(df)

    df = df[[c for c in KEEP_COLUMNS if c in df.columns] +
            ["possible_duplicate", "revenue_was_negative", "has_revenue_data",
             "revenue_likely_consolidated",
             "DISCIPLINE_LABEL", "DISCIPLINE_CATEGORY", "REGION", "LOCALE"]]

    report["rows_final"] = len(df)
    return df, report


if __name__ == "__main__":
    cleaned, cleaning_report = run_cleaning_pipeline()
    out_path = Path(__file__).resolve().parents[1] / "data" / "processed" / "museums-clean.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(out_path, index=False)
    print(cleaning_report)
    print(f"Dataset limpo salvo em {out_path} ({len(cleaned)} linhas)")
