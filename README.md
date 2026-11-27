# O Preço da Paixão

**Quanto custa torcer no Brasil?** Estudo exploratório de Ciência de Dados sobre o ticket médio de partidas do Brasileirão Série A (2022–2026) e cenários para 2027.

Projeto de portfólio de Vinícius Santos da Silva | Python · Web scraping · Estatística · Machine Learning

## Resultados em números

| Indicador | Resultado |
|---|---:|
| Partidas coletadas | 1.844 |
| Partidas aptas à análise | 1.825 |
| Clubes no histórico | 30 |
| Registros excluídos | 19 |
| Duplicidades detectadas | 0 |
| Ticket nominal médio, 2022 | R$ 32,60 |
| Ticket nominal médio, 2026 parcial | R$ 50,91 |
| Variação nominal | +56,2% |
| Variação real | +31,4% |

![Evolução dos tickets](graficos/evolucao.svg)

A média simples do ticket por jogo aumentou acima do IPCA no período analisado. Isso não demonstra causalidade nem significa que todos os ingressos ou clubes tenham encarecido igualmente.

## Metodologia

1. Coleta de tabelas por clube em Público e Renda, filtradas pela Série A e pelas temporadas de 2022 a 2026.
2. Auditoria de chaves temporada/mandante/visitante, datas, valores monetários, público e renda. Foram excluídos 19 registros com renda zero.
3. Ticket estimado = renda bruta / público informado; correção monetária pelo IPCA mensal (base: outubro de 2026). Acessibilidade medida em relação ao salário mínimo vigente.
4. Análise descritiva: médias simples e ponderadas, medianas, comparações entre temporadas e clubes.
5. Modelagem com os primeiros 15 jogos como mandante de cada clube/temporada e pelo menos 12 jogos válidos. Variáveis defasadas em um ano: ticket real e público médio. Validação temporal em 2024, 2025 e 2026 (47 observações clube-temporada no total).
6. Seleção pelo MAE agregado; projeção condicional para 2027 em cenários ilustrativos de inflação acumulada de 3%, 4,5% e 6% a partir do mês-base.

## Avaliação dos modelos

| Modelo | MAE (R$) | RMSE (R$) |
|---|---:|---:|
| Baseline | 5,81 | 7,34 |
| Ridge Regression | 7,43 | 9,06 |
| Crescimento histórico | 8,63 | 10,71 |

O baseline venceu: manter o ticket real anterior apresentou menor erro na validação. O desempenho não garante precisão futura; não há conjunto de teste independente após a escolha do modelo.

## Cenário para 2027

Custo estimado de 19 ingressos, hipótese de inflação acumulada de 4,5% a partir do mês-base:

![Projeção de custo](graficos/projecao.svg)

Flamengo: R$ 1.640,77; Vitória: R$ 517,79. São projeções para os clubes observados em 2026, condicionais à participação na Série A de 2027. Não são preços anunciados.

## Reproduzir

```bash
pip install -r requirements.txt
python src/coletar.py --saida data
python src/analisar.py --dados data/brasileirao_auditado.csv --ipca data/ipca_mensal.csv --saida resultados_recalculados
```

O coletor é uma reconstrução do procedimento original e pode obter valores revisados posteriormente; para reproduzir os números publicados, use os CSVs auditado e IPCA da coleta original no lugar de uma coleta nova. Os scripts ainda não foram testados de ponta a ponta neste repositório.

| Caminho | Conteúdo |
|---|---|
| [src/](src/) | Coleta e reprodução da análise/modelagem |
| [resultados/](resultados/) | Tabelas agregadas do estudo (projeção arredondada) |
| [graficos/](graficos/) | Visualizações dos resultados |
| [data/](data/) | Instruções para os dados locais |
| [notebooks/](notebooks/) | Instruções para inclusão do notebook original |
| [relatorio/](relatorio/) | Instruções para inclusão do PDF |

## Limitações e fontes

- 2026 parcial até 29/10/2026 na base; 324 jogos. 2022–2025: 380 registros em cada temporada antes da exclusão dos inválidos.
- O ticket é uma aproximação baseada nos borderôs compilados; nem todos os documentos originais foram auditados. Não inclui transporte, alimentação ou mensalidade de sócio.
- Mudanças na composição da Série A e na distribuição de jogos limitam a comparação anual.
- Cenários de inflação são hipóteses, não previsões oficiais. A base anual em reais constantes utiliza um mês-base comum; os erros não são intervalos de confiança.

Fontes: [Público e Renda](https://publicoerenda.com.br/clubes), [CBF](https://www.cbf.com.br/), [IBGE — IPCA](https://www.ibge.gov.br/explica/inflacao.php), [Banco Central — SGS 433](https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json), [legislação federal — salário mínimo](https://www.planalto.gov.br/).

A licença MIT aplica-se ao código próprio, não aos dados ou documentos de terceiros. Os microdados originais não são redistribuídos aqui sem confirmação das condições de uso.
