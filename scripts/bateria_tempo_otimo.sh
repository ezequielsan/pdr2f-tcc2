#!/usr/bin/env bash
###############################################################################
# bateria_tempo_otimo.sh: VARIANTE da bateria final com apenas dois criterios
# de parada, para comparacao com o protocolo principal (scripts/bateria.sh):
#
#   1. 600 s de tempo REAL;
#   2. otimo PROVADO PELO PLI atingido (status OPTIMAL em
#      results/baseline/alvos.csv). O limite inferior ceil(2n/3) das cubicas
#      NAO e' usado como alvo, porque nao e' um otimo provado pelo PLI.
#
# SEM limite de geracoes. O resto e' igual a' bateria principal: as 201
# instancias de teste, as configuracoes finais do irace, 10 sementes (0 a 9)
# nos dois bracos, 1 thread por execucao, sem warm start, curva de
# convergencia gravada.
#
# Saidas SEPARADAS da bateria principal:
#   results/bateria_tempo_otimo/execucoes.csv
#   results/bateria_tempo_otimo/convergencia/<braco>/<instancia>_s<semente>.csv
#
# INDEPENDENCIA: esta variante NAO le nada da bateria principal
# (results/bateria/): todas as 4020 execucoes rodam do zero. As unicas
# entradas sao as do protocolo, anteriores a' bateria: as instancias, a
# divisao treino/teste (irace/treino.txt), os otimos do PLI
# (results/baseline/alvos.csv) e as configuracoes finais do irace.
#
# SEQUENCIAL: por padrao roda 1 execucao por vez (1 processo, 1 thread),
# sem paralelismo, como no artigo do VNS.
#
# Uso (a partir da raiz):
#   ./scripts/bateria_tempo_otimo.sh -n        simulacao: conta as tarefas
#   ./scripts/bateria_tempo_otimo.sh           roda (sequencial)
#   -j N   numero de processos simultaneos (padrao 1)
#
# RETOMAVEL: execucoes ja' gravadas na saida desta variante sao puladas.
###############################################################################

set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
cd "$RAIZ"

BINARIO="$RAIZ/main_complete"
ALVOS="$RAIZ/results/baseline/alvos.csv"
TREINO="$RAIZ/irace/treino.txt"
SAIDA_DIR="$RAIZ/results/bateria_tempo_otimo"
SAIDA="$SAIDA_DIR/execucoes.csv"
CONFIG_MP="configs/brkga-mp/final_perm.conf"
CONFIG_IPR="configs/brkga-mp-ipr/final_perm.conf"

SEMENTES=10
TEMPO=600
JOBS=1
SIMULA=0
while getopts "j:n" op; do
    case "$op" in
        j) JOBS="$OPTARG" ;;
        n) SIMULA=1 ;;
        *) echo "Uso: $0 [-j processos] [-n]" >&2; exit 1 ;;
    esac
done

[ -x "$BINARIO" ] || { echo "ERRO: $BINARIO nao existe; rode 'make main_complete'" >&2; exit 1; }
for f in "$ALVOS" "$TREINO" "$CONFIG_MP" "$CONFIG_IPR"; do
    [ -s "$f" ] || { echo "ERRO: $f ausente" >&2; exit 1; }
done
mkdir -p "$SAIDA_DIR/convergencia/brkga-mp" "$SAIDA_DIR/convergencia/brkga-mp-ipr"

# Execucoes ja' feitas nesta variante: Instance|Algorithm|Seed.
FEITAS="$SAIDA_DIR/.feitas"
if [ -s "$SAIDA" ]; then
    awk -F, 'NR > 1 { print $1 "|" $5 "|" $8 }' "$SAIDA" | sort -u > "$FEITAS"
else
    : > "$FEITAS"
fi
NOMES_TREINO="$SAIDA_DIR/.treino"
sed 's#.*/##; s#\.txt$##' "$TREINO" | sort -u > "$NOMES_TREINO"

# Tarefas: instancias sem otimo do PLI primeiro (rodam o tempo todo), depois
# as maiores primeiro.
TAREFAS="$SAIDA_DIR/tarefas.txt"
: > "$TAREFAS"
NINST=0
while IFS=, read -r nome classe n alvo fonte; do
    grep -qxF "$nome" "$NOMES_TREINO" && continue
    arq="$RAIZ/instances/$classe/$nome.txt"
    [ -s "$arq" ] || { echo "ERRO: $arq ausente" >&2; exit 1; }
    NINST=$((NINST + 1))
    if [ "$fonte" = "PLI_OPTIMAL" ]; then prio=1; else prio=0; alvo=0; fi
    for par in "brkga-mp|$CONFIG_MP" "brkga-mp-ipr|$CONFIG_IPR"; do
        algo="${par%%|*}"; conf="${par#*|}"
        for s in $(seq 0 $((SEMENTES - 1))); do
            grep -qxF "$nome|$algo|$s" "$FEITAS" && continue
            printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
                "$prio" "$n" "$algo" "$conf" "$arq" "$alvo" "$s" "$nome" >> "$TAREFAS"
        done
    done
done < <(tail -n +2 "$ALVOS")
sort -t$'\t' -k1,1n -k2,2nr -o "$TAREFAS" "$TAREFAS"

TOTAL=$(wc -l < "$TAREFAS")
echo "bateria tempo+otimo: $NINST instancias de teste | $TOTAL execucoes pendentes | $SEMENTES sementes | $TEMPO s | sem limite de geracoes | $JOBS processos"
echo "pior caso (todas ate' $TEMPO s): $(awk -v t="$TOTAL" -v T="$TEMPO" -v j="$JOBS" 'BEGIN { printf "%.1f h", t * T / j / 3600 }')"
if [ "$SIMULA" = 1 ]; then
    awk -F'\t' '{ c[$3 (($1 == 0) ? " | sem otimo do PLI" : " | com otimo do PLI")]++ } END { for (k in c) printf "  %-38s %5d execucoes\n", k, c[k] }' "$TAREFAS" | sort
    exit 0
fi
[ "$TOTAL" -gt 0 ] || { echo "nada a fazer"; exit 0; }
[ -s "$SAIDA" ] || "$BINARIO" --header > "$SAIDA"

executa() {
    IFS=$'\t' read -r _p _n algo conf arq alvo s nome <<< "$1"
    local conv="$SAIDA_DIR/convergencia/$algo/${nome}_s${s}.csv"
    local linha
    linha=$("$BINARIO" --config "$conf" --instance "$arq" --decoder permutation \
                       --seed "$s" --maxtime "$TEMPO" --target "$alvo" \
                       --generations 0 --convlog "$conv" \
                       --threads 1 --quiet 2> /dev/null | tail -1)
    if [ "$(echo "$linha" | awk -F, '{print NF}')" != 29 ]; then
        echo "FALHOU: $algo $nome semente $s" >&2; return 0
    fi
    ( flock 9; echo "$linha" >> "$SAIDA" ) 9> "$SAIDA.lock"
}
export -f executa
export BINARIO SAIDA SAIDA_DIR TEMPO

echo "inicio: $(date '+%d/%m %H:%M')"
xargs -d '\n' -P "$JOBS" -I{} bash -c 'executa "$1"' _ {} < "$TAREFAS"
FEITO=$(($(wc -l < "$SAIDA") - 1))
echo "fim: $(date '+%d/%m %H:%M') | $FEITO execucoes gravadas"
