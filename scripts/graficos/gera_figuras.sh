#!/usr/bin/env bash
# gera_figuras.sh: gera todas as figuras do TCC 2 em results/figuras/.
# Uso (a partir da raiz do repositorio): ./scripts/graficos/gera_figuras.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
for s in scripts/graficos/fig_*.py; do
    echo "== $s"
    python3 "$s"
done
