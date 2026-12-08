#!/usr/bin/env bash
###############################################################################
# run_experiment.sh: baterias exploratorias do BRKGA-MP e do BRKGA-MP-IPR.
#
# Executa o main_complete para cada combinacao de instancia, decodificador e
# semente, acumulando os resultados em um unico CSV. Cada processo usa uma
# thread, e varios processos rodam em paralelo. Execucoes ja' presentes no
# CSV de saida sao puladas.
#
# Uso:
#   ./scripts/run_experiment.sh [opcoes]
#
# Opcoes:
#   -c <arq>   config do decodificador 'threshold'
#   -p <arq>   config do decodificador 'permutation'
#   -d "<...>" decodificadores               ["permutation"]
#   -C "<...>" classes                       [todas as cinco]
#   -i <glob>  filtra instancias pelo nome    [todas]  ex.: -i '100_*'
#   -X <arq>   instancias de treino a excluir [irace/treino.txt]; -X none desliga
#   -j <n>     processos em paralelo          [nucleos fisicos - 1]
#   -w <n>     solucoes gulosas no warm start [0]
#   -o <arq>   CSV de saida                   [results/bateria.csv]
#   -t <s>     limite de tempo                [padrao do main_complete]
#   -g <n>     limite de geracoes             [0 = apenas tempo]
#   -n         lista o que seria executado e termina
#
# Exemplo:
#   ./scripts/run_experiment.sh -C random -t 10 -o /tmp/teste.csv
###############################################################################

set -u

RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
cd "$RAIZ"

CONFIG_THRESHOLD="configs/brkga-mp-ipr/dev_threshold.conf"
CONFIG_PERM="configs/brkga-mp-ipr/final_perm.conf"
DECODERS="permutation"
CLASSES="random wireless-networks geoinstances harwell-boeing random_cubic"
FILTRO="*"
EXCLUIR="irace/treino.txt"
FISICOS=$(lscpu -p=Core,Socket 2>/dev/null | grep -v "^#" | sort -u | wc -l)
[ "${FISICOS:-0}" -gt 0 ] || FISICOS=$(nproc 2>/dev/null || echo 2)
JOBS=$(( FISICOS - 1 ))
[ "$JOBS" -lt 1 ] && JOBS=1
WARMSTART=0
OUTPUT="results/bateria.csv"
FORCE_TIME=""
GENERATIONS=0
DRY_RUN=0

while getopts "c:p:d:C:i:X:j:w:o:t:g:nh" opt; do
    case $opt in
        c) CONFIG_THRESHOLD="$OPTARG" ;;
        p) CONFIG_PERM="$OPTARG" ;;
        d) DECODERS="$OPTARG" ;;
        C) CLASSES="$OPTARG" ;;
        i) FILTRO="$OPTARG" ;;
        X) EXCLUIR="$OPTARG" ;;
        j) JOBS="$OPTARG" ;;
        w) WARMSTART="$OPTARG" ;;
        o) OUTPUT="$OPTARG" ;;
        t) FORCE_TIME="$OPTARG" ;;
        g) GENERATIONS="$OPTARG" ;;
        n) DRY_RUN=1 ;;
        h) sed -n '2,45p' "$0"; exit 0 ;;
        *) echo "Use -h para a ajuda." >&2; exit 1 ;;
    esac
done

[ -x ./main_complete ] || { echo "ERRO: ./main_complete nao encontrado. Rode 'make'." >&2; exit 1; }

# Ignora as duplicatas gn-* das geoinstances.
nao_e_duplicata() { case "$(basename "$1")" in gn-*) return 1 ;; *) return 0 ;; esac; }

TREINO=""
if [ "$EXCLUIR" != "none" ]; then
    [ -f "$EXCLUIR" ] || { echo "ERRO: lista de treino '$EXCLUIR' nao encontrada (use -X none para nao excluir)." >&2; exit 1; }
    TREINO=$(xargs -n1 basename < "$EXCLUIR" | sort -u)
fi
e_de_treino() { [ -n "$TREINO" ] && grep -qxF "$(basename "$1")" <<< "$TREINO"; }

# Numero de execucoes por instancia: 10 nas classes sinteticas e 1 nas reais.
sementes_da_classe() {
    case "$1" in
        random|wireless-networks|random_cubic) echo 10 ;;
        geoinstances|harwell-boeing)           echo 1  ;;
        *) echo "ERRO: classe sem numero de execucoes definido: $1" >&2; exit 1 ;;
    esac
}

mkdir -p "$(dirname "$OUTPUT")"
[ "$DRY_RUN" -eq 1 ] || [ -s "$OUTPUT" ] || ./main_complete --header > "$OUTPUT"

JA_FEITAS=$(mktemp); trap 'rm -f "$JA_FEITAS"' EXIT
[ -f "$OUTPUT" ] && awk -F, 'NR>1 {print $1"|"$5"|"$6"|"$8}' "$OUTPUT" | sort -u > "$JA_FEITAS"

# Nome do algoritmo definido pelo arquivo de configuracao.
algoritmo_do_config() {
    local intervalo
    intervalo=$(awk '/^ipr_interval/ {print $2}' "$1")
    [ "${intervalo:-0}" = "0" ] && echo "brkga-mp" || echo "brkga-mp-ipr"
}

TAREFAS=$(mktemp); trap 'rm -f "$JA_FEITAS" "$TAREFAS"' EXIT
total=0; puladas=0; excluidas=0

for classe in $CLASSES; do
    [ -d "instances/$classe" ] || { echo "ERRO: classe '$classe' inexistente." >&2; exit 1; }
    n_sementes=$(sementes_da_classe "$classe")

    for instancia in instances/"$classe"/$FILTRO.txt; do
        [ -f "$instancia" ] || continue
        nao_e_duplicata "$instancia" || continue
        if e_de_treino "$instancia"; then excluidas=$((excluidas + 1)); continue; fi
        nome=$(basename "$instancia" .txt)

        for decoder in $DECODERS; do
            case $decoder in
                threshold)   config="$CONFIG_THRESHOLD" ;;
                permutation) config="$CONFIG_PERM" ;;
                *) echo "ERRO: decodificador '$decoder' desconhecido." >&2; exit 1 ;;
            esac
            [ -f "$config" ] || { echo "ERRO: config '$config' nao encontrado." >&2; exit 1; }
            algo=$(algoritmo_do_config "$config")

            for semente in $(seq 0 $((n_sementes - 1))); do
                if grep -qxF "$nome|$algo|$decoder|$semente" "$JA_FEITAS"; then
                    puladas=$((puladas + 1)); continue
                fi
                printf '%s\t%s\t%s\t%s\n' "$instancia" "$config" "$decoder" "$semente" >> "$TAREFAS"
                total=$((total + 1))
            done
        done
    done
done

echo "=============================================================="
echo " execucoes a fazer : $total"
echo " ja' no CSV        : $puladas  (serao puladas)"
echo " treino do irace   : $excluidas instancias excluidas ($EXCLUIR)"
echo " filtro            : $FILTRO"
echo " paralelismo       : $JOBS processos de 1 thread"
echo " warm start        : $WARMSTART"
echo " limite de tempo   : ${FORCE_TIME:-faixa do protocolo (300/600/1200 s)}"
echo " saida             : $OUTPUT"
echo "=============================================================="

if [ "$DRY_RUN" -eq 1 ]; then
    echo; echo "Simulacao (-n). Primeiras 10 execucoes:"
    head -10 "$TAREFAS" | awk -F'\t' '{printf "  %-46s %-12s semente %s\n", $1, $3, $4}'
    exit 0
fi
[ "$total" -eq 0 ] && { echo "Nada a fazer."; exit 0; }

executa_uma() {
    IFS=$'\t' read -r instancia config decoder semente <<< "$1"

    local extra=()
    [ -n "$FORCE_TIME" ] && extra+=(--maxtime "$FORCE_TIME")
    [ "$GENERATIONS" -gt 0 ] && extra+=(--generations "$GENERATIONS")
    [ "$WARMSTART" -gt 0 ] && extra+=(--warmstart "$WARMSTART")

    local linha
    if ! linha=$(./main_complete --config "$config" --instance "$instancia" \
                     --decoder "$decoder" --seed "$semente" --threads 1 \
                     --quiet "${extra[@]}" 2>/dev/null | tail -1); then
        echo "FALHOU: $(basename "$instancia" .txt) $decoder semente $semente" >&2
        return
    fi

    if [ "$(echo "$linha" | awk -F, '{print NF}')" -ne 29 ]; then
        echo "SAIDA INESPERADA: $(basename "$instancia" .txt) $decoder semente $semente" >&2
        return
    fi

    ( flock 9; printf '%s\n' "$linha" >> "$OUTPUT" ) 9> "$OUTPUT.lock"
    echo "$linha" | awk -F, '{printf "  %-26s %-12s s=%-3s peso %-6s %6.1fs\n", $1, $6, $8, $9, $16}'
}
export -f executa_uma
export OUTPUT FORCE_TIME GENERATIONS WARMSTART

inicio=$(date +%s)
cat "$TAREFAS" | xargs -d '\n' -P "$JOBS" -I{} bash -c 'executa_uma "{}"'
fim=$(date +%s)

echo "=============================================================="
echo " concluido em $(( (fim - inicio) / 60 )) min"
echo " linhas no CSV: $(( $(wc -l < "$OUTPUT") - 1 ))"
echo " proximo passo: python3 scripts/analisa_bateria.py $OUTPUT"
echo "=============================================================="
