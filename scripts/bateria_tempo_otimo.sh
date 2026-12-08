#!/usr/bin/env bash
###############################################################################
# bateria_tempo_otimo.sh: bateria do BRKGA-MP e do BRKGA-MP-IPR nas 201
# instancias de teste, com dois criterios de parada:
#
#   1. 600 s de tempo real;
#   2. otimo provado pelo PLI (status OPTIMAL em results/baseline/alvos.csv).
#
# Usa as configuracoes finais do irace, 10 sementes (0 a 9) nos dois metodos,
# 1 thread por execucao, sem warm start, e grava a curva de convergencia.
#
# Saidas:
#   results/bateria_tempo_otimo/execucoes.csv
#   results/bateria_tempo_otimo/convergencia/<metodo>/<instancia>_s<semente>.csv
#
# Uso (a partir da raiz):
#   ./scripts/bateria_tempo_otimo.sh -n        lista as tarefas sem executar
#   ./scripts/bateria_tempo_otimo.sh           executa (uma execucao por vez)
#   -j N   numero de processos simultaneos (padrao 1)
#
# Execucoes ja' gravadas sao puladas.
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

FEITAS="$SAIDA_DIR/.feitas"
if [ -s "$SAIDA" ]; then
    awk -F, 'NR > 1 { print $1 "|" $5 "|" $8 }' "$SAIDA" | sort -u > "$FEITAS"
else
    : > "$FEITAS"
fi
NOMES_TREINO="$SAIDA_DIR/.treino"
sed 's#.*/##; s#\.txt$##' "$TREINO" | sort -u > "$NOMES_TREINO"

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
