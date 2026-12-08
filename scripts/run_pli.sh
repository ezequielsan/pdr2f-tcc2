#!/usr/bin/env bash
###############################################################################
# run_pli.sh: executa o modelo de PLI (Julia + CPLEX) sobre as instancias.
#
# As instancias ficam em instances/<classe>/ e cada resultado e' gravado em
# pli/integer_linear_program/output/<classe>/<instancia>.csv. Instancias ja'
# processadas sao puladas.
#
# Uso:
#   ./scripts/run_pli.sh                          # todas as classes
#   ./scripts/run_pli.sh random wireless-networks # apenas estas
###############################################################################

set -u

RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
PLI="$RAIZ/pli/integer_linear_program"

CLASSES=${*:-"random wireless-networks geoinstances harwell-boeing random_cubic"}

if ! command -v julia > /dev/null; then
    echo "ERRO: julia nao encontrado no PATH." >&2
    exit 1
fi

for classe in $CLASSES; do
    entrada_dir="$RAIZ/instances/$classe"
    saida_dir="$PLI/output/$classe"

    if [ ! -d "$entrada_dir" ]; then
        echo "ERRO: classe desconhecida: '$classe'" >&2
        exit 1
    fi

    mkdir -p "$saida_dir"

    for entrada in "$entrada_dir"/*.txt; do
        nome=$(basename "$entrada" .txt)
        saida="$saida_dir/$nome.csv"

        if [ -f "$saida" ]; then
            echo "pulando (ja' existe): $classe/$nome"
            continue
        fi

        echo "==> $classe/$nome"
        ( cd "$PLI" && julia pli.jl "$entrada" "$saida_dir" )
    done
done
