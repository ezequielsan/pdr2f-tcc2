# Meta-heurísticas para o Problema da Dominação Romana 2-Forte (PDR2F)

Implementações em C++ do **BRKGA-MP** e do **BRKGA-MP-IPR** para o Problema da
Dominação Romana 2-Forte, construídas sobre a API
[BRKGA-MP-IPR](https://github.com/ceandrade/brkga_mp_ipr_cpp) de C. E. Andrade,
com o ambiente experimental completo: calibração com o irace, bateria de
experimentos, resultados brutos e scripts que geram as tabelas e figuras.

Os resultados são comparados com:

- o **modelo de programação linear inteira (PLI)** do Prof. Dr. Atílio Gomes
  Luiz, pelos resultados já existentes (o PLI não é reexecutado);
- o **VNS** e a **heurística gulosa** de Djukanović et al. (2025), pelos
  resultados **publicados** para k = 2 (o VNS não é reexecutado).

> Trabalho de Conclusão de Curso — Engenharia de Software, UFC Quixadá.
> Autor: Ezequiel dos Santos Melo. Orientador: Prof. Dr. Atílio Gomes Luiz.

## Sumário

- [O problema](#o-problema)
- [Métodos](#métodos)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Instalação](#instalação)
- [Uso](#uso)
- [Instâncias](#instâncias)
- [Protocolo experimental](#protocolo-experimental)
- [Calibração](#calibração)
- [Dados de referência](#dados-de-referência)
- [Formato dos resultados](#formato-dos-resultados)
- [Testes e validações](#testes-e-validações)
- [Medição de tempo](#medição-de-tempo)
- [Dependências externas e procedência](#dependências-externas-e-procedência)

## O problema

Dado um grafo simples G = (V, E), uma **função de dominação romana 2-forte**
atribui a cada vértice um rótulo em {0, 1, 2, 3} de modo que a rede continue
protegida contra quaisquer dois ataques simultâneos. O objetivo é minimizar o
peso, a soma dos rótulos.

A viabilidade é verificada pela caracterização local do problema para k = 2,
em tempo O(n + m):

- **C1:** `f(v) = 0` ⇒ `v` tem ao menos um vizinho protetor (rótulo ≥ 2);
- **C2:** `f(v) = 2` ⇒ `v` é protetor exclusivo de no máximo um vértice de
  rótulo 0;
- vértice isolado recebe rótulo 1.

## Métodos

Os dois algoritmos compartilham o mesmo decodificador e diferem apenas no
mecanismo evolutivo:

- **BRKGA-MP**: BRKGA com cruzamento de múltiplos pais;
- **BRKGA-MP-IPR**: o anterior com religação de caminhos implícita (IPR),
  aplicada sempre que um número calibrado de gerações consecutivas se passa sem
  melhora da melhor solução.

**Decodificador por permutação** (`src/decoders/pdr2f_perm_decoder`): as chaves
aleatórias definem a ordem em que os vértices são considerados. Cada vértice
ainda não coberto recebe rótulo `min{3, |N[v] \ C|}`, em que `C` é o conjunto de
vértices já cobertos, com empates desfeitos pelo índice. A solução construída é
sempre viável. Em seguida, uma **busca local de redução de pesos**
(`src/pdr2f/pdr2f_reduction`) percorre os vértices em ordem fixa e reduz cada
rótulo enquanto a viabilidade se mantiver (3→2, 2→1, 1→0), com verificação
incremental pelos contadores de protetores. O custo total da decodificação é
O(n log n + mΔ). As chaves nunca são reescritas.

O repositório também contém um **decodificador por limiares**
(`pdr2f_threshold_decoder`), proposto por Torres, que converte cada chave em um
rótulo e repara a solução. Ele não é usado nos experimentos: sem evolução, com
cromossomos aleatórios e 10 sementes, nas instâncias com ótimo provado, a
permutação com redução obteve o menor gap médio entre as variantes testadas.

| Variante | Gap médio ao ótimo | Instâncias no ótimo |
|---|---|---|
| limiares | 205,5% | 0 |
| limiares + redução | 19,3% | 40 |
| permutação | 23,8% | 34 |
| **permutação + redução** | **16,8%** | **46** |

**Heurística gulosa** (`src/heuristics/greedy_pdr2f`): reimplementação do guloso
de Djukanović et al. (2025, §2.2), usado como construção inicial pelo VNS e
como solução inicial (*warm start*) pelo PLI. É viável por construção, com
desempate aleatório e complexidade O(n(n + m)).

## Estrutura do repositório

```
src/            código compartilhado
  pdr2f/          leitor de instâncias, verificador de viabilidade, busca local, codificação
  heuristics/     heurística gulosa de Djukanović et al.
  decoders/       decodificadores (permutação; limiares, fora dos experimentos)
                  e adaptador para a interface da API
  distances/      função de distância usada pelo IPR
  compat/         compatibilidade da API com GCC < 13
apps/           programas: main_complete, main_minimal, ferramentas *_info e testes
configs/        parâmetros por algoritmo (final_perm.conf: configurações calibradas)
                e limites_geracoes.csv (usado só pela bateria com limite de gerações)
irace/          calibração: cenário, espaço de parâmetros, target-runner, treino,
                validação das finalistas e histórico das rodadas
pli/            modelo de programação linear inteira (cópia de terceiros, ver pli/README.md)
instances/      instâncias, por classe
results/
  baseline/               referências do PLI e do VNS e alvos de parada
  bateria_tempo_otimo/    resultados da bateria experimental
  figuras/                figuras geradas a partir dos resultados
  piloto/                 piloto que definiu os limites de gerações
  bateria/                bateria alternativa, com limite de gerações
scripts/        sorteio do treino, alvos, baterias, validações e diagnóstico
  graficos/       scripts que geram as figuras e os números da análise
external/       API BRKGA-MP-IPR (não versionada)
```

## Instalação

### Requisitos

- **GCC > 9.4** ou **Clang > 10.0**, com suporte a C++20 e OpenMP (com GCC < 13,
  a API depende do cabeçalho `src/compat/brkga_compat.hpp`, já incluído);
- **Python 3** com `matplotlib`, `numpy` e `pandas`, para a análise e as figuras;
- **R** com o pacote `irace` 4.5.1, apenas para reproduzir a calibração;
- **Julia** com CPLEX, apenas para reexecutar o PLI.

Ambiente dos experimentos: Linux (Ubuntu 24.04), g++ 13.3, notebook com
processador Intel Core i5-1345U. `scripts/verifica_ambiente.sh` confere o
ambiente.

### Compilação

A API é *header-only* e não é versionada neste repositório (licença e autoria
próprias), então é preciso cloná-la em `external/`:

```bash
git clone https://github.com/ezequielsan/pdr2f-tcc2.git
cd pdr2f-tcc2
git clone --depth 1 --branch v3.1.1 \
    https://github.com/ceandrade/brkga_mp_ipr_cpp external/brkga_mp_ipr_cpp
make
```

A versão da API é fixada para que os resultados sejam reprodutíveis. O
`Makefile` compila com `-O3` e `-DMATING_SEED_ONLY`, para que o resultado de
uma execução dependa apenas da semente. `make` gera todos os programas, e
`make main_complete` gera apenas o executável principal.

## Uso

### Uma execução

```bash
./main_complete --config configs/brkga-mp-ipr/final_perm.conf \
                --instance instances/random/20_1.txt \
                --decoder permutation --seed 0 --threads 1 --maxtime 10
```

O algoritmo (`brkga-mp` ou `brkga-mp-ipr`) é deduzido do arquivo de
configuração: o IPR é usado quando `ipr_interval` está definido. As
configurações calibradas estão em `configs/brkga-mp/final_perm.conf` e
`configs/brkga-mp-ipr/final_perm.conf`.

| Opção | Efeito |
|---|---|
| `--maxtime <s>` | limite de tempo real, em segundos (padrão: 600) |
| `--target <peso>` | encerra ao atingir o peso indicado |
| `--generations <n>` | encerra após `n` gerações |
| `--convlog <arq>` | grava a curva de convergência |
| `--warmstart <n>` | injeta `n` soluções do guloso na população inicial (padrão: 0) |
| `--threads <n>` | número de threads da decodificação |
| `--no-reduction` | desliga a busca local de redução (apenas para ablação) |
| `--quiet` | suprime o registro de progresso |
| `--header` | imprime o cabeçalho do CSV e termina |

A saída é uma linha CSV por execução, descrita em
[Formato dos resultados](#formato-dos-resultados). Toda solução final é
auditada pelo verificador de viabilidade, de forma independente do
decodificador.

### Bateria experimental

```bash
./scripts/bateria_tempo_otimo.sh -n    # simulação: conta as 4020 execuções
./scripts/bateria_tempo_otimo.sh       # executa (retomável)
```

Roda os dois algoritmos, com as configurações calibradas, nas 201 instâncias de
teste, com 10 sementes cada, em sequência. Se for interrompido, basta executar
de novo: as execuções já gravadas são puladas. O protocolo está descrito em
[Protocolo experimental](#protocolo-experimental), e as saídas vão para
`results/bateria_tempo_otimo/`. A execução completa leva de 7 a 9 dias.

`scripts/bateria.sh` executa a bateria alternativa, com limite de gerações
(ver [Bateria alternativa](#bateria-alternativa-com-limite-de-gerações)).

### Análise e figuras

```bash
pip install -r scripts/graficos/requirements.txt
./scripts/graficos/gera_figuras.sh               # todas as figuras
python3 scripts/graficos/fig_convergencia.py     # ou uma de cada vez
```

Os scripts leem `results/bateria_tempo_otimo/`, `results/baseline/` e a divisão
treino/teste, imprimem no terminal os números usados na análise e gravam as
figuras, em PDF e PNG, em `results/figuras/`.

| Script | Conteúdo |
|---|---|
| `fig_pli_cubicas.py` | resultados do PLI nas cúbicas frente ao limite inferior ⌈2n/3⌉ |
| `fig_qualidade_otimo.py` | instâncias com ótimo provado não atingido |
| `fig_qualidade_sem_prova.py` | desvio em relação ao PLI nas instâncias sem ótimo provado |
| `fig_mp_vs_ipr.py` | diferença entre os dois algoritmos e variabilidade entre sementes |
| `fig_vns_guloso.py` | comparação com o VNS e com a heurística gulosa |
| `fig_custo.py` | tempo até o ótimo e instante da última melhora |
| `fig_convergencia.py` | curvas de convergência em instâncias representativas |

`dados.py` concentra a leitura e a junção dos dados (resultados, PLI, VNS e
divisão treino/teste), e `estilo.py` define o estilo comum dos gráficos.

### Calibração

```bash
python3 scripts/gera_alvos.py        # alvos de parada
python3 scripts/sorteia_treino.py    # irace/treino.txt (86 instâncias)
./irace/roda_irace.sh --check        # valida os arquivos dos dois algoritmos
./irace/roda_irace.sh --teste        # teste rápido: 300 execuções de 2 s por algoritmo
./irace/roda_irace.sh                # as duas calibrações, em sequência
./irace/valida_finalistas.sh         # finalistas nas 86 instâncias de treino
python3 irace/analisa_validacao.py   # escolha da configuração final
```

Detalhes em `irace/README.md`.

### PLI (Julia + CPLEX)

```bash
./scripts/run_pli.sh                          # todas as classes
./scripts/run_pli.sh random wireless-networks # apenas estas
```

Exige Julia com `JuMP`, `CPLEX`, `Graphs`, `DelimitedFiles` e
`MathOptInterface`, além de uma licença do CPLEX. Os resultados vão para
`pli/integer_linear_program/output/<classe>/`. Os resultados usados na análise
estão consolidados em `results/baseline/pli_todas.csv`.

## Instâncias

As instâncias são **matrizes de adjacência**, uma linha por vértice. Qualquer
valor não nulo é aresta, e a diagonal é ignorada. O contrato completo de
leitura está em `pli/README.md`, e o leitor em C++ o reproduz.

| Classe | Instâncias | Resultados do VNS (k = 2) | Ótimo provado pelo PLI | Treino | Teste |
|---|---|---|---|---|---|
| `random` | 35 | sim | 35 | 11 | 24 |
| `wireless-networks` | 20 | sim | 20 | 6 | 14 |
| `geoinstances` | 168 | sim | 152 | 50 | 118 |
| `harwell-boeing` | 38 | não | 10 | 11 | 27 |
| `random_cubic` | 26 | não | 3 | 8 | 18 |
| **total** | **287** | **223** | **220** | **86** | **201** |

A pasta `instances/geoinstances/` tem 258 arquivos: além das 168 instâncias,
há **90 duplicatas com prefixo `gn-`**, que ficam fora das contagens, do
sorteio do treino e dos experimentos.

A divisão em treino (30%) e teste (70%) é um sorteio estratificado por classe,
entre as instâncias com n ≥ 30, com a semente `20261102`
(`scripts/sorteia_treino.py`). As instâncias com n < 30 ficam todas no teste. O
treino é usado apenas na calibração e no piloto, e o teste apenas na bateria
experimental.

## Protocolo experimental

| Item | Valor |
|---|---|
| Instâncias | as 201 de teste |
| Algoritmos | BRKGA-MP e BRKGA-MP-IPR, com decodificador por permutação e busca local de redução |
| Configurações | uma por algoritmo, calibrada com o irace (ver [Calibração](#calibração)) |
| Execuções | 10 por instância e algoritmo, com as sementes 0 a 9, as mesmas nos dois algoritmos |
| Critérios de parada | 600 s de tempo real ou ótimo provado pelo PLI atingido, o que ocorrer primeiro |
| População inicial | aleatória (sem *warm start*) |
| Execução | sequencial, 1 processo e 1 thread por execução |
| Registro | uma linha CSV por execução e a curva de convergência, com uma linha a cada melhora |
| Total | 201 × 10 × 2 = **4020 execuções** |

O ótimo só é usado como critério de parada quando foi provado pelo PLI (status
`OPTIMAL`). Encerrar nesse ponto não altera o resultado, porque nenhuma solução
pode ser melhor que o ótimo, e apenas economiza tempo.

### Bateria alternativa com limite de gerações

`scripts/bateria.sh` executa as mesmas 201 instâncias, configurações e sementes,
com três diferenças: há um limite de gerações por faixa de tamanho, o limite
inferior ⌈2n/3⌉ das cúbicas também é usado como alvo, e as execuções rodam em
6 processos paralelos. Os resultados estão em `results/bateria/`. A bateria
usada na análise é a de `results/bateria_tempo_otimo/`, que não depende de
nenhum valor da bateria alternativa.

Os limites de gerações (`configs/limites_geracoes.csv`) vieram de um piloto nas
86 instâncias de treino, com 5 sementes e até 1800 s (`scripts/piloto.sh`,
análise em `scripts/analisa_piloto.py` e relatório em
`results/piloto/relatorio.txt`). Para cada execução, o piloto registra g\*, a
geração da última melhora antes de 600 s. O limite de cada faixa é 1,5 vez o
maior g\* observado, com as faixas de tamanho do artigo do VNS:

| Algoritmo | n ≤ 99 | n ≥ 100 |
|---|---|---|
| BRKGA-MP | 89 | 42 422 |
| BRKGA-MP-IPR | 74 | 6 024 |

## Calibração

Os parâmetros de cada algoritmo foram calibrados separadamente com o irace,
nas 86 instâncias de treino.

| Item | Valor |
|---|---|
| Ferramenta | irace 4.5.1, uma calibração por algoritmo, mesma semente |
| Instâncias | as 86 de treino |
| Tempo por execução | 120 s, com parada no ótimo provado |
| Custo | peso da melhor solução |
| Orçamento | 8000 execuções por algoritmo |
| `elitistLimit` | 0 |
| Espaço de busca | população 10–2000 (escala log), elite 0,10–0,50, mutantes 0,01–0,30, pais elite 1–5, total de pais 2–15, 6 tipos de viés, populações 1–5; `ipr_interval` 10–200, apenas no BRKGA-MP-IPR |

As configurações finalistas de cada algoritmo foram validadas nas 86 instâncias
de treino, com 2 sementes (1548 execuções, `irace/valida_finalistas.sh`). A
configuração final de cada algoritmo é a de menor posição média do peso por
instância e semente, regra definida antes da validação
(`irace/analisa_validacao.py`).

| Parâmetro | BRKGA-MP (1146) | BRKGA-MP-IPR (829) |
|---|---|---|
| `population_size` | 1998 | 1725 |
| `elite_percentage` | 0,4534 | 0,1665 |
| `mutants_percentage` | 0,1558 | 0,0871 |
| `num_elite_parents` / `total_parents` | 1 / 9 | 1 / 8 |
| `bias_type` | EXPONENTIAL | QUADRATIC |
| `num_independent_populations` | 1 | 2 |
| `ipr_interval` | — | 65 |

Fixos nos dois algoritmos: troca de 2 indivíduos de elite entre populações a
cada 50 gerações sem melhora, sem *shake* e sem *reset*. No IPR: tipo
permutação, distância de Kendall tau e seleção pela melhor solução.

Observações:

- a população do BRKGA-MP (1998) está próxima do limite superior do espaço de
  busca (2000);
- `num_elite_parents` = 1 em todas as finalistas, o mínimo possível;
- a calibração usa 120 s por execução, e a bateria experimental, 600 s.

A configuração definitiva vem da terceira rodada de calibração. As rodadas
anteriores, os motivos das mudanças entre elas e os dados completos estão em
`irace/README.md` e `irace/historico/`.

## Dados de referência

Em `results/baseline/` (detalhes em `results/baseline/README.md`):

- `pli_todas.csv`: resultados do PLI nas 287 instâncias, com status `OPTIMAL`
  ou `TIME_LIMIT` (limite de 10 minutos). No segundo caso, o valor é a melhor
  solução viável encontrada pelo CPLEX, e não um ótimo;
- `vns_k2.csv`: resultados do VNS publicados no repositório
  `StefanKapunac/ksrdp`, filtrados para k = 2, em 223 instâncias. Nas
  geoinstâncias, o repositório tem uma única execução por instância, e nas
  classes `random` e `wireless-networks`, dez;
- `alvos.csv`: alvo de parada de cada instância, gerado por
  `scripts/gera_alvos.py`: o ótimo provado pelo PLI (220 instâncias) e, nas
  cúbicas sem ótimo provado, o limite inferior ⌈2n/3⌉ de Nikolić et al. (23
  instâncias). A bateria experimental usa apenas o ótimo provado.

Validação cruzada: nas 177 instâncias em que o ILP do artigo do VNS e o PLI
provam otimalidade, os valores coincidem, e nenhum valor do VNS fica abaixo do
ótimo provado. Em `ad-hoc-net_150_0.5` e `ad-hoc-net_150_0.6`, o valor
publicado do VNS é pior que o da própria heurística gulosa do artigo.

## Formato dos resultados

`results/bateria_tempo_otimo/execucoes.csv` tem uma linha por execução, com os
29 campos impressos pelo `main_complete`:

| Campo | Conteúdo |
|---|---|
| `Instance`, `Class`, `NumNodes`, `NumEdges` | instância, classe, número de vértices e de arestas |
| `Algorithm`, `Decoder`, `Reduction`, `Seed` | algoritmo, decodificador, uso da busca local e semente |
| `Weight`, `Feasible` | peso da melhor solução e resultado da auditoria de viabilidade |
| `TimeLimit`, `WarmStart`, `InitialWeight`, `Target` | limite de tempo, *warm start*, peso inicial e alvo de parada |
| `Generations`, `LastUpdateGeneration` | gerações executadas e geração da última melhora |
| `TotalTime`, `LastUpdateTime` | tempo total e instante da última melhora, em segundos |
| `LargestIterationOffset`, `StalledIterations` | maior intervalo entre melhoras e gerações sem melhora ao final |
| `IPRTime`, `IPRCalls`, `IPRHomogenities` | tempo no IPR, chamadas e chamadas não realizadas por as soluções escolhidas serem homogêneas |
| `IPRBestImprovements`, `IPREliteImprovements` | melhorias da melhor solução e da elite obtidas pelo IPR |
| `Exchanges`, `Shakes`, `Resets` | trocas de elite, *shakes* e *resets* |
| `StopReason` | critério que encerrou a execução |

`results/bateria_tempo_otimo/convergencia/<algoritmo>/<instância>_s<semente>.csv`
registra a curva de convergência, com as colunas `Instance`, `Algorithm`,
`Seed`, `Event`, `Generation`, `Time` e `Weight`: uma linha `improvement` a
cada melhora da melhor solução e uma linha `end` no encerramento.

## Testes e validações

```bash
make test
```

| Comando | O que verifica |
|---|---|
| `./test_pdr2f` | 47 testes do verificador e do guloso |
| `./test_decoders` | 54 testes dos decodificadores e da busca local |
| `scripts/teste_leitor.sh`, `valida_formato.py`, `valida_leitor.py` | leitor e formato das instâncias, comparados com o leitor do PLI |
| `scripts/valida_guloso.py` | viabilidade e gap do guloso |
| `scripts/valida_decoders.py` | viabilidade e gap dos decodificadores |

Validações realizadas:

- **leitor:** 1885 campos comparados com o leitor do PLI em 377 arquivos de
  instância, sem divergências;
- **caracterização local:** conferida por força bruta em 48 mil rotulações;
- **busca local de redução:** conferida contra uma implementação de referência
  em 32 mil rotulações;
- **guloso:** nenhuma solução inviável em 377 arquivos × 10 sementes;
- **restrições de parâmetros** que a API não verifica (pais não elite fora do
  vetor; troca de elite com populações pequenas): conferidas por força bruta em
  840 combinações e impostas no espaço de busca do irace.

## Medição de tempo

- O `main_complete` mede o tempo real pelo relógio de parede, com duas
  proteções contra saltos do relógio da máquina dos experimentos: o instante
  inicial é estimado por 50 amostras em 0,5 s, e o tempo decorrido nunca
  diminui. O erro máximo é de 0,2 s por execução. `scripts/diagnostico_relogio.py`
  mede o comportamento do relógio.
- O limite de tempo é imposto pelo próprio `main_complete`, que também limita
  o orçamento de tempo que a API repassa ao IPR.
- A coluna `IPRTime` é medida pela própria API, sem essas proteções.
- A calibração e o piloto usaram o relógio monotônico, que nessa máquina
  atrasa cerca de 10% em relação ao tempo real sob carga prolongada; os tempos
  do piloto foram convertidos para tempo real na análise.
- O repositório guarda todos os arquivos de texto com fim de linha LF (ver
  `.gitattributes`).

## Dependências externas e procedência

Este repositório contém e utiliza software e dados de terceiros, que não são de
autoria do autor deste trabalho.

| Componente | Origem | Autor | Licença | Versão | Como é obtido |
|---|---|---|---|---|---|
| API BRKGA-MP-IPR (C++) | [ceandrade/brkga_mp_ipr_cpp](https://github.com/ceandrade/brkga_mp_ipr_cpp) | Carlos Eduardo de Andrade | BSD-3 + citação obrigatória | `v3.1.1` | clonada em `external/`, **não versionada** aqui |
| PLI + guloso (Julia) | [Atilio-Luiz/dominacao_romana_2forte](https://github.com/Atilio-Luiz/dominacao_romana_2forte) | Atílio Gomes Luiz | GNU GPL-3.0 | commit `d350447` (2026-10-09) | **cópia** em `pli/`, ver `pli/README.md` |
| Resultados do VNS | [StefanKapunac/ksrdp](https://github.com/StefanKapunac/ksrdp) | Djukanović et al. | ver repositório de origem | — | filtrados para k = 2 em `results/baseline/vns_k2.csv` |
| Instâncias | repositório do PLI acima e [StefanKapunac/ksrdp](https://github.com/StefanKapunac/ksrdp) | — | ver repositórios de origem | — | versionadas em `instances/` |

### Como citar

A licença da API BRKGA-MP-IPR (cláusula 4) **exige** que qualquer publicação
que a utilize cite:

> C. E. Andrade, R. F. Toso, J. F. Gonçalves, M. G. C. Resende. The Multi-Parent
> Biased Random-Key Genetic Algorithm with Implicit Path Relinking.
> *European Journal of Operational Research*, v. 289, n. 1, p. 17–30, 2021.
> DOI: [10.1016/j.ejor.2019.11.037](https://doi.org/10.1016/j.ejor.2019.11.037).

O VNS, a heurística gulosa e as instâncias de referência:

> M. Djukanović, S. Kapunac, A. Kartelj, D. Matić. Graph protection under
> multiple simultaneous attacks: A heuristic approach.
> *Knowledge-Based Systems*, 2025.
> DOI: [10.1016/j.knosys.2024.112791](https://doi.org/10.1016/j.knosys.2024.112791).

A calibração:

> M. López-Ibáñez, J. Dubois-Lacoste, L. Pérez Cáceres, M. Birattari,
> T. Stützle. The irace package: Iterated racing for automatic algorithm
> configuration. *Operations Research Perspectives*, 2016.
> DOI: [10.1016/j.orp.2016.09.002](https://doi.org/10.1016/j.orp.2016.09.002).
