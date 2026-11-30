#!/usr/bin/env python3
"""fig_vns_guloso.py: numeros e figura da Secao 5.2.4 do TCC 2
(comparacao com os resultados PUBLICADOS do VNS e da heuristica gulosa de
Djukanovic et al., 2025, nas instancias de teste que eles avaliaram).

Fonte: results/baseline/vns_k2.csv (melhor, media e pior valor do VNS, numero
de execucoes publicadas e valor do guloso). Imprime, por grupo e por metodo,
quantas instancias cada lado vence e quantas empatam:
  - melhor valor z* contra o melhor valor do VNS;
  - media z-barra contra a media do VNS;
  - melhor valor z* contra o valor do guloso.
Lista as instancias em que o z* difere do melhor VNS e as anomalias.

Gera results/figuras/vns_diferencas.pdf: para cada instancia em que o melhor
valor do BRKGA-MP-IPR difere do melhor valor do VNS, a diferenca
z*(IPR) - melhor(VNS) em funcao de n(G). Valores negativos indicam vantagem
do BRKGA-MP-IPR.

Uso (a partir da raiz do repositorio):
    python3 scripts/graficos/fig_vns_guloso.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dados    # noqa: E402
import estilo   # noqa: E402


def placar(a, b):
    """(a menor, iguais, b menor)."""
    return int((a < b).sum()), int((a == b).sum()), int((b < a).sum())


def main():
    e = dados.execucoes()
    r = dados.por_instancia(e)
    v = pd.read_csv(dados.VNS)[["Instance", "VNSRuns", "VNSBest", "VNSMean", "GreedyTheirs"]]
    r = r.merge(v, on="Instance", how="inner")
    print(f"Instancias de teste com resultados publicados: {r.Instance.nunique()}")
    print("Execucoes publicadas do VNS por base:")
    print(r.drop_duplicates("Instance").groupby("Class").VNSRuns.value_counts().to_string(), "\n")

    grupos = [("Todas", lambda d: d.Instance.notna())]
    grupos += [(dados.NOME_BASE[b], lambda d, b=b: d.Class == b)
               for b in ["random", "wireless-networks", "geoinstances"]]
    grupos += [(f, lambda d, f=f: d.faixa == f) for f in dados.FAIXAS]
    linhas = []
    for nome, f in grupos:
        for m in dados.METODOS:
            x = r[f(r) & (r.Algorithm == m)]
            b = placar(x.z_best, x.VNSBest)
            md = placar(x.z_mean, x.VNSMean)
            g = placar(x.z_best, x.GreedyTheirs)
            linhas.append({"grupo": nome, "metodo": dados.NOME_METODO[m], "inst": len(x),
                           "z*<VNS": b[0], "z*=VNS": b[1], "VNS<z*": b[2],
                           "med<VNSmed": md[0], "med=VNSmed": md[1], "VNSmed<med": md[2],
                           "z*<Gul": g[0], "z*=Gul": g[1], "Gul<z*": g[2]})
    print(pd.DataFrame(linhas).to_string(index=False))

    ot = r[r.otimo & (r.Algorithm == dados.METODOS[1])]
    print(f"\nInstancias com otimo provado e resultados do VNS: {len(ot)}")
    print(f"  melhor do VNS = otimo: {int((ot.VNSBest == ot.z_pli).sum())}")
    for m in dados.METODOS:
        om = r[r.otimo & (r.Algorithm == m)]
        print(f"  z* do {dados.NOME_METODO[m]} = otimo: {int((om.z_best == om.z_pli).sum())}")

    x = r[r.Algorithm == dados.METODOS[1]].copy()
    x["dif"] = x.z_best - x.VNSBest
    d = x[x.dif != 0].sort_values("NumNodes")
    print(f"\nInstancias em que z*(BRKGA-MP-IPR) difere do melhor VNS: {len(d)}")
    print(d[["Instance", "Class", "NumNodes", "otimo", "z_pli", "z_best", "VNSBest",
             "VNSMean", "GreedyTheirs", "dif"]].to_string(index=False))

    print("\nAnomalias nos resultados publicados (melhor VNS pior que o guloso publicado):")
    a = x[x.VNSBest > x.GreedyTheirs]
    print(a[["Instance", "NumNodes", "z_pli", "GreedyTheirs", "VNSBest"]].to_string(index=False)
          if len(a) else "  nenhuma")
    print("\nInstancias em que o guloso publicado e' melhor que o z* de algum metodo:")
    gg = r[r.GreedyTheirs < r.z_best]
    print(gg[["Instance", "Algorithm", "z_pli", "z_best", "GreedyTheirs", "VNSBest"]].to_string(index=False)
          if len(gg) else "  nenhuma")

    dados.FIGURAS.mkdir(parents=True, exist_ok=True)
    fig, ax = estilo.eixos()
    melhor = d[d.dif < 0]
    pior = d[d.dif > 0]
    estilo.pontos_metodo(ax, melhor.NumNodes, melhor.dif, dados.METODOS[1],
                         "Vantagem do BRKGA-MP-IPR")
    ax.scatter(pior.NumNodes, pior.dif, s=34, color="#5f5f5f", marker="s",
               edgecolor="white", linewidth=0.6, zorder=3, label="Vantagem do VNS")
    estilo.eixo_x_log(ax, marcas=[20, 50, 100, 200, 400])
    ax.set_xlabel(r"$n(G)$ (escala logarítmica)")
    ax.set_ylabel(r"$z^{*}_{\mathrm{IPR}} - z^{*}_{\mathrm{VNS}}$")
    estilo.salva(fig, ax, dados.FIGURAS / "vns_diferencas.pdf", legenda="lower left")
    print(f"\nFigura gravada em {dados.FIGURAS.relative_to(dados.RAIZ)}/vns_diferencas.pdf")


if __name__ == "__main__":
    main()
