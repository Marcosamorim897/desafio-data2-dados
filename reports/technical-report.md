# Relatório Técnico — Inteligência de Mercado e Benchmarking para o Nur Mah Museum

**Desafio DATA2 — Ciência e Análise de Dados | Processo Seletivo CODE[] Jr.**

---

## 1. Contextualização do problema

A direção executiva do **Nur Mah Museum**, museu de arte moderna em expansão, precisa
entender o panorama financeiro e tipológico do setor de museus americano antes de
desenhar sua próxima estratégia de captação de recursos e parcerias. A direção não
tem, hoje, visibilidade sobre como sua receita e classificação se comparam ao restante
do mercado.

O desafio fornece o dataset público **Museum Directory** (IMLS, via Kaggle), contendo
o diretório de organizações culturais dos EUA — museus, zoológicos, aquários,
jardins botânicos e sociedades históricas — com sua classificação e saúde financeira.

## 2. Interpretação do desafio

Interpretei o desafio como um problema de **inteligência de mercado orientada a
dados**, não apenas um exercício de EDA acadêmico. Isso implica três compromissos:

1. **Rigor no saneamento**: a nota do "Arquiteto de Dados" no enunciado é explícita
   sobre dados em falta, registros desatualizados e duplicados institucionais — então
   tratei a auditoria de qualidade como parte central da entrega, não um pré-processo
   descartável.
2. **Neutralidade estatística**: qualquer recomendação de negócio precisa estar
   ancorada em métricas robustas (mediana, percentis) e não em médias distorcidas por
   outliers — comum em dados financeiros de cauda longa.
3. **Reprodutibilidade total**: qualquer avaliador deve conseguir clonar o repositório
   e reproduzir a análise do zero, sem depender de arquivos locais não versionados ou
   de autenticação em serviços de terceiros.

## 3. Arquitetura e abordagem escolhida

```
├── src/                     # Pipeline modular e testável (não é "notebook spaghetti")
│   ├── download_data.py     # Reprodutibilidade: busca os dados na fonte oficial
│   ├── data_cleaning.py     # Cada anomalia de dados é uma função isolada e testada
│   └── features.py          # Engenharia de features derivadas
├── notebooks/
│   └── museum-analysis.ipynb  # Narrativa analítica (Markdown + código + gráficos)
├── dashboard/
│   └── streamlit-app.py     # Diferencial: exploração interativa dos mesmos dados
├── reports/
│   ├── technical-report.md  # Este documento
│   └── figures/             # Gráficos exportados, referenciados no notebook
├── tests/                   # Testes automatizados (pytest) do pipeline de limpeza
└── .github/workflows/ci.yml # Lint + testes automatizados a cada push/PR
```

**Por que separar `src/` do notebook?** Um notebook monolítico com toda a lógica de
limpeza embutida em células é difícil de testar e de auditar. Ao isolar cada decisão de
limpeza como uma função pura em `src/data_cleaning.py`, foi possível:
- Escrever testes unitários (`tests/`) que documentam o comportamento esperado de cada
  anomalia tratada;
- Reutilizar exatamente a mesma lógica no notebook **e** no dashboard Streamlit, sem
  duplicação de código;
- Tornar cada decisão de limpeza revisável isoladamente (uma função, uma
  responsabilidade).

### Fonte de dados: por que não usamos a API do Kaggle

O dataset do desafio (`imls/museum-directory`, Kaggle) exige autenticação via
`kaggle.json` para download programático. Isso quebraria a reprodutibilidade
automática do projeto — qualquer avaliador precisaria criar uma conta e gerar
credenciais antes mesmo de rodar o código. Investigando a origem do dataset,
identifiquei que ele é uma redistribuição do **Museum Data Files (MDF)**, publicado
oficialmente e **sem autenticação** pelo IMLS (Institute of Museum and Library
Services), o órgão federal americano responsável pelos dados. `src/download_data.py`
busca os mesmos dados diretamente na fonte primária (`imls.gov`), com o mesmo conteúdo
e a mesma origem factual, garantindo reprodutibilidade `git clone && pip install &&
run` sem etapas manuais.

### Convenção de nomenclatura: kebab-case vs. PEP 8

O enunciado exige kebab-case para toda a árvore de diretórios e arquivos. Segui essa
convenção rigorosamente para diretórios, notebooks, documentos e artefatos de dados
(`museum-analysis.ipynb`, `technical-report.md`, `streamlit-app.py`). A única exceção
documentada é o **nome dos módulos Python importáveis** dentro de `src/`
(`data_cleaning.py`, `features.py`, `download_data.py`): o interpretador Python não
permite hífens em nomes de módulos importados (`import data-cleaning` é um erro de
sintaxe), e a PEP 8 — a convenção oficial da linguagem — exige `snake_case` para
módulos. Priorizar PEP 8 nesse caso específico é a escolha que qualquer time de
engenharia Python experiente tomaria; usar kebab-case ali exigiria hacks de
`importlib` que prejudicariam a legibilidade sem qualquer benefício real.

## 4. Principais decisões técnicas

### 4.1 Saneamento de dados

| Achado | Decisão | Justificativa estatística |
|---|---|---|
| 1 linha 100% vazia | Remover | Não representa entidade real (artefato de exportação) |
| 2 pares de `MID` duplicado (exato) | Remover, manter 1ª ocorrência | Identidade replicada — a própria documentação do IMLS afirma que `MID` deveria ser único |
| 82 registros com nome+cidade+estado duplicado | **Sinalizar, não remover** | Podem representar museus distintos legitimamente co-localizados (ex: distritos de museus); remover automaticamente arriscaria descartar entidades reais |
| 37 valores de receita negativa | *Winsorizar* para 0, com flag `revenue_was_negative` | "Total revenue" no Form 990 pode ser negativo por perdas de investimento contabilizadas — não é erro de digitação, mas também não representa receita de mercado para benchmarking |
| 32,6% de receita ausente | **Não imputar** — manter `NaN` + flag `has_revenue_data` | A ausência está correlacionada ao porte da organização (`BMF15_F`): organizações pequenas usam o Form 990-N, que não reporta receita. É *Missing Not At Random* — imputar pela média/mediana inventaria receita para organizações estruturalmente pequenas, inflando a "receita típica" do setor |
| **1.672 registros com receita idêntica compartilhada entre 2+ museus distintos** | Sinalizar via `revenue_likely_consolidated` | **Achado mais relevante da análise** (ver seção 4.2) |

### 4.2 O "problema Harvard": receita institucional consolidada

Ao investigar valores extremos de receita, encontrei **19 museus com nomes e
localizações completamente distintas** — da "Warren Anatomical Museum" ao "Fred
Lawrence Whipple Observatory" (Arizona) — reportando o **exato mesmo valor de receita**
(US$ 5.840.349.457). Coincidência estatística é praticamente impossível: receitas reais
não coincidem ao centavo entre organizações não relacionadas.

A explicação real: **todos são afiliados à Harvard University**. Quando uma
universidade declara um único Form 990 consolidado para toda a instituição, essa
receita total é propagada, nos dados do IMLS, para **cada museu/galeria afiliado
individualmente** — confirmando na prática a limitação nº 2 já documentada pelo próprio
IMLS ("EIN and DUNS numbers are not unique identifiers... colleges and universities
often have multiple entities that are separate museums").

Generalizei a detecção: qualquer valor de receita repetido exatamente entre 2+ museus
distintos é sinalizado como `revenue_likely_consolidated`. Isso capturou **1.672
registros (753 valores distintos)** em todo o dataset — muito além do caso Harvard.
Sem esse tratamento, qualquer estatística de "receita média por tipo de museu" estaria
contaminada por artefatos institucionais bilionários, não pela receita real dos museus.

**Limitação transparente:** essa heurística é conservadora — só captura valores
*exatamente* repetidos entre 2+ organizações. Um caso residual encontrado
manualmente ("Art Collection at Cedars-Sinai", US$ 2,79 bi, provavelmente herdando a
receita consolidada do hospital) não foi capturado automaticamente por aparecer como
valor único no dataset. Documentar esse limite é, na minha visão, mais honesto
intelectualmente do que aplicar um corte arbitrário (ex: "descartar tudo acima de X
dólares") que acabaria também descartando museus genuinamente grandes e legítimos como
o Metropolitan Museum of Art (receita real ≈ US$ 660 milhões em 2015).

### 4.3 Engenharia de features

- `revenue_log` — log1p da receita, necessário dado o formato de cauda longa extrema
  da distribuição financeira (medida diretamente: top 1% dos museus concentra ~72% de
  toda a receita reportada do setor).
- `is_university_affiliated` / `has_website` — proxies de maturidade institucional.
- `years_since_tax_exempt` — idade da organização como entidade sem fins lucrativos,
  com tratamento do valor sentinela `0` em `RULEDATE15` (sem essa correção, o cálculo
  geraria uma "idade institucional" de ~2015 anos para registros sem data).

## 5. Principais descobertas (resumo)

1. Museus de **Arte** têm a maior mediana de receita entre categorias comparáveis
   (~US$ 219 mil) e o maior teto (p90 ≈ US$ 5,7 milhões), à frente de "Nature &
   Science", "General" e "History" — mais da metade das sociedades históricas reporta
   receita zero.
2. A composição geográfica varia significativamente: **History** domina a composição
   em New England (63,9%) e Midwest (60,3%); **Western** e **Southeastern** têm a maior
   proporção relativa de museus de Arte (9-11%) e museus gerais (29-33%).
3. O mercado segue uma distribuição de cauda longa extrema: **1% dos museus concentram
   ~72% de toda a receita** do setor — média é uma métrica enganosa para
   benchmarking; mediana e percentis são muito mais informativos.
4. Presença de website correlaciona-se fortemente com receita reportada (mediana de
   US$ 24,8 mil com website vs. US$ 0 sem) — proxy de formalização institucional.

As três recomendações estratégicas completas, com evidência de suporte, estão
desenvolvidas no notebook (Seção 8) e resumidas abaixo:

1. **Priorizar grandes doações/endowment** em vez de crescimento incremental de
   receita operacional — a distância entre a mediana do setor e os líderes reais
   (Met, MoMA) só se fecha com capital filantrópico de grande porte.
2. **Priorizar parcerias regionais no Oeste e Sudeste dos EUA**, onde museus de Arte
   representam uma fatia relativamente maior do ecossistema cultural local.
3. **Tratar presença digital e conformidade fiscal como pré-requisito de
   "prontidão para captação"**, dado seu forte poder discriminativo sobre o perfil de
   receita observado.

## 6. Dificuldades encontradas

- **Ambiente Python 3.14**: a máquina de desenvolvimento já tinha o Python 3.14
  instalado (lançamento recente). Antes de escrever qualquer código, validei que
  `pandas`, `numpy` e `scikit-learn` já possuíam wheels pré-compilados para essa
  versão — evitando a armadilha comum de assumir compatibilidade sem checar.
- **Encoding dos CSVs**: os arquivos do IMLS não são UTF-8 (contêm caracteres
  Latin-1/Windows-1252 em nomes de organizações), o que quebra `pd.read_csv` com o
  encoding padrão. Detectado e corrigido explicitamente (`encoding="latin-1"`).
- **Inconsistência de schema entre arquivos oficiais**: o File 1 usa a coluna
  `DISCIPL`, enquanto File 2 e File 3 usam `DISCIPLINE` — uma inconsistência real nos
  arquivos publicados pelo próprio IMLS, não um erro nosso, exigindo harmonização
  explícita antes da concatenação.
- **Contagens de linhas divergentes da documentação**: a documentação oficial (PDF)
  cita 7.429 / 7.959 / 14.783 registros por arquivo; os CSVs publicados têm alguns
  registros a mais em cada um (linha vazia, MIDs duplicados). Isso exigiu investigação
  ativa em vez de aceitar os números "oficiais" sem verificação — coerente com o
  princípio de Feynman citado no enunciado do desafio.
- **O achado da receita consolidada institucional** foi o mais desafiador: exigiu ir
  além de checagens de qualidade "de manual" (nulos, duplicatas óbvias) para uma
  investigação forense sobre por que valores extremos apareciam repetidos entre
  entidades aparentemente não relacionadas.

## 7. Possíveis melhorias futuras

- **Deduplicação institucional por EIN**: cruzar cada registro com seu `EIN` (removido
  do dataset final por não ser necessário à análise, mas presente nos dados brutos)
  permitiria detectar de forma mais completa (não apenas por valor de receita
  idêntico) quais museus compartilham a mesma entidade fiscal-mãe. Corresponde a uma
  limitação já sinalizada na seção 4.2.
- **Enriquecimento com dados de visitação**: o dataset não inclui número de visitantes,
  o que limitaria qualquer métrica de "receita por visitante" — um enriquecimento com
  fontes externas (ex: TripAdvisor, Google Places) poderia viabilizar essa métrica.
- **Deploy público do dashboard** (ex: Streamlit Community Cloud) para acesso direto
  pela direção do museu, sem depender de ambiente local.
- **Modelagem preditiva de receita (ver seção EXTRA do desafio)**: não implementada
  nesta entrega por decisão de escopo (ver `README.md`, seção "Escopo desta entrega") —
  o dataset já limpo e com features derivadas (`src/features.py`) está pronto para
  alimentar um pipeline de Scikit-Learn caso essa extensão seja priorizada no futuro.

## 8. Conclusão

Tratei este desafio como um projeto real de engenharia de dados, priorizando rigor no
saneamento, transparência estatística e reprodutibilidade sobre a produção de gráficos
"bonitos" sem lastro metodológico. O achado mais valioso — a receita institucional
consolidada distorcendo o benchmarking de museus universitários — só emergiu porque
tratei cada anomalia como uma pergunta a ser investigada, não uma caixa a ser marcada.
As três recomendações estratégicas entregues à direção do Nur Mah Museum estão
diretamente ancoradas em evidência quantitativa, com as limitações do próprio dado
documentadas ao lado de cada conclusão — para que a direção do museu possa confiar no
grau de certeza real por trás de cada número.
