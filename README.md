# Inteligência de Mercado e Benchmarking — Nur Mah Museum

[![CI](https://github.com/Marcosamorim897/desafio-data2-dados/actions/workflows/ci.yml/badge.svg)](https://github.com/Marcosamorim897/desafio-data2-dados/actions/workflows/ci.yml)

Análise de dados do setor de museus americano (Museum Data Files, IMLS 2018) para
apoiar a estratégia de captação de recursos e parcerias do **Nur Mah Museum**, museu de
arte moderna em expansão.

> Desenvolvido como parte do processo seletivo de Desafios Técnicos da **CODE[] Jr.**
> (Desafio DATA2 — Ciência e Análise de Dados).

## Sumário

- [O que este projeto entrega](#o-que-este-projeto-entrega)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Como reproduzir](#como-reproduzir)
- [Escopo desta entrega](#escopo-desta-entrega)
- [Principais descobertas](#principais-descobertas)
- [Testes automatizados e CI](#testes-automatizados-e-ci)
- [Relatório técnico completo](#relatório-técnico-completo)

## O que este projeto entrega

- **Pipeline de limpeza modular e testado** (`src/`), que trata valores ausentes,
  duplicatas exatas/prováveis, valores negativos e — o achado mais relevante da
  análise — um viés sistemático de receita institucional consolidada em museus
  afiliados a universidades (ver [relatório técnico](reports/technical-report.md)).
- **Notebook analítico narrativo** (`notebooks/museum-analysis.ipynb`) com storytelling
  em Markdown, EDA completa e visualizações.
- **Dashboard interativo** (Streamlit) para exploração ad-hoc dos mesmos dados.
- **Relatório técnico** documentando contexto, decisões, dificuldades e melhorias
  futuras.
- **Testes automatizados** (pytest) cobrindo cada transformação do pipeline de
  limpeza, executados automaticamente via GitHub Actions a cada push/PR.

## Estrutura do repositório

```
├── src/                      # Pipeline de dados (reutilizado pelo notebook e pelo dashboard)
│   ├── download_data.py      # Baixa o dataset oficial do IMLS (fonte primária, sem auth)
│   ├── data_cleaning.py      # Limpeza: dedupe, valores negativos, MNAR, receita consolidada
│   └── features.py           # Engenharia de features
├── notebooks/
│   └── museum-analysis.ipynb # Notebook principal (narrativa completa da análise)
├── dashboard/
│   └── streamlit-app.py      # Dashboard interativo
├── reports/
│   ├── technical-report.md   # Relatório técnico obrigatório
│   └── figures/              # Gráficos exportados pelo notebook
├── tests/                    # Testes automatizados do pipeline (pytest)
├── data/                     # raw/ e processed/ são gerados localmente (git-ignored)
├── .github/workflows/ci.yml  # Lint + testes a cada push/PR
└── requirements.txt
```

## Como reproduzir

Pré-requisitos: Python 3.11+ (testado em 3.14).

```bash
# 1. Clonar o repositório e instalar dependências
git clone <url-deste-repositorio>
cd <pasta-do-repositorio>
pip install -r requirements.txt

# 2. Baixar o dataset oficial (fonte primária IMLS, sem necessidade de autenticação)
python -m src.download_data

# 3. Rodar o pipeline de limpeza (gera data/processed/museums-clean.csv)
python -m src.data_cleaning

# 4. Abrir o notebook de análise
jupyter notebook notebooks/museum-analysis.ipynb

# 5. (Opcional) Rodar o dashboard interativo
streamlit run dashboard/streamlit-app.py

# 6. Rodar os testes automatizados
pytest tests/ -v
```

> **Por que não usamos a API do Kaggle?** O dataset do desafio é uma redistribuição do
> Museum Data Files, publicado oficialmente pelo IMLS **sem exigência de
> autenticação**. Usar a fonte primária evita depender de credenciais do Kaggle para
> reproduzir o projeto — ver justificativa completa no
> [relatório técnico](reports/technical-report.md#3-arquitetura-e-abordagem-escolhida).

## Escopo desta entrega

Este projeto cobre os **requisitos obrigatórios** (saneamento de dados, EDA,
visualização, recomendações estratégicas) e os **diferenciais de reprodutibilidade e
dashboard interativo**. A extensão opcional de **modelagem preditiva (Machine
Learning)** não foi incluída nesta entrega — decisão consciente de escopo (YAGNI) para
priorizar profundidade e rigor no núcleo da análise (MVP) dentro do teto de tempo
recomendado pelo desafio. O pipeline de features (`src/features.py`) já deixa os dados
prontos para alimentar um modelo Scikit-Learn, caso essa extensão seja retomada — ver
"Melhorias futuras" no relatório técnico.

## Principais descobertas

1. **Distribuição de receita por tipo de museu**: museus de Arte lideram a mediana de
   receita (~US$ 219 mil) entre categorias comparáveis, com um teto (p90) de ~US$ 5,7
   milhões — bem acima de "Nature & Science", "General" e "History".
2. **Composição geográfica desigual**: sociedades históricas dominam a composição em
   New England (63,9%) e Midwest (60,3%); museus de Arte têm peso relativamente maior
   nas regiões Western e Southeastern.
3. **Concentração extrema de mercado**: o 1% de museus mais bem financiados concentra
   ~72% de toda a receita reportada do setor — uma distribuição de cauda longa clássica
   de "superstar economics" cultural.
4. **Achado de qualidade de dados**: identificamos e corrigimos um viés sistemático em
   que museus afiliados a universidades reportam a receita **consolidada da
   universidade-mãe** (não a receita do museu individual) — 1.672 registros afetados,
   confirmando na prática uma limitação já documentada pelo próprio IMLS.

Detalhes completos, gráficos e as três recomendações estratégicas para o Nur Mah
Museum estão no [notebook](notebooks/museum-analysis.ipynb) e no
[relatório técnico](reports/technical-report.md).

## Testes automatizados e CI

```bash
pytest tests/ -v
```

O pipeline de CI (`.github/workflows/ci.yml`) roda `ruff` (lint) e `pytest` (testes
unitários) a cada push e pull request.

## Relatório técnico completo

Ver [`reports/technical-report.md`](reports/technical-report.md) para contextualização
do problema, decisões técnicas detalhadas, dificuldades encontradas e melhorias
futuras.
