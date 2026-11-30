#!/usr/bin/env python3
"""fig_pli_cubicas.py: figuras da Secao 5.1 do TCC 2.

Para as instancias cubicas do conjunto de TESTE, mostra o intervalo entre o
valor do PLI (z_PLI) e o limitante inferior LB = ceil(2n/3) de Nikolic et al.
(2024), em funcao da ordem do grafo:

  pli_cubicas_delta.pdf   Delta_LB = z_PLI - LB
  pli_cubicas_gap.pdf     g_LB = 100 * Delta_LB / z_PLI

Entradas: results/baseline/pli_todas.csv e irace/treino.txt (as instancias de
treino sao excluidas). Saida: results/figuras/.

Uso (a partir da raiz do repositorio):
    python3 scripts/graficos/fig_pli_cubicas.py
"""
import math
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import estilo  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
PLI = RAIZ / "results" / "baseline" / "pli_todas.csv"
TREINO = RAIZ / "irace" / "treino.txt"
SAIDA = RAIZ / "results" / "figuras"


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    treino = {l.strip().split("/")[-1].replace(".txt", "")
              for l in TREINO.read_text().splitlines() if l.strip()}

    p = pd.read_csv(PLI)
    c = p[(p.Class == "random_cubic") & (~p.Instance.isin(treino))].copy()
    c["LB"] = c.NumNodes.map(lambda n: math.ceil(2 * n / 3))
    c["delta"] = c.Weight - c.LB
    c["gap"] = 100 * c.delta / c.Weight
    c = c.sort_values("NumNodes")

    fig, ax = estilo.eixos()
    estilo.pontos_e_ajuste(ax, c.NumNodes, c.delta, "Random Cubic")
    ax.set_xlabel(r"$n(G)$")
    ax.set_ylabel(r"$\Delta_{LB}$")
    estilo.salva(fig, ax, SAIDA / "pli_cubicas_delta.pdf")

    fig, ax = estilo.eixos()
    estilo.pontos_e_ajuste(ax, c.NumNodes, c.gap, "Random Cubic")
    ax.set_xlabel(r"$n(G)$")
    ax.set_ylabel(r"$g_{LB}$ (%)")
    estilo.salva(fig, ax, SAIDA / "pli_cubicas_gap.pdf")

    print(c[["Instance", "NumNodes", "Weight", "Status", "LB", "delta", "gap"]]
          .to_string(index=False))
    print(f"\nFiguras gravadas em {SAIDA.relative_to(RAIZ)}/")


if __name__ == "__main__":
    main()
