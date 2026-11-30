#!/usr/bin/env python3
"""fig_qualidade_otimo.py: numeros e figura da Secao 5.2.1 do TCC 2
(qualidade das solucoes nas 154 instancias de teste com otimo provado).

Imprime, por grupo (todas, base e faixa de tamanho) e por metodo:
  - s: percentual das execucoes que atingem o otimo;
  - quantas instancias atingem o otimo em todas, em parte ou em nenhuma
    das 10 execucoes;
  - g* e g-barra: media e maximo do desvio relativo do melhor valor e da
    media, em relacao ao otimo.
Gera results/figuras/qualidade_otimo_falhas.pdf: para cada instancia em que
o otimo nunca e' atingido, quantas unidades o melhor valor de cada metodo
fica acima do otimo (barras horizontais, instancias em ordem de n(G)).

Uso (a partir da raiz do repositorio):
    python3 scripts/graficos/fig_qualidade_otimo.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dados    # noqa: E402
import estilo   # noqa: E402


def resumo(r, e, grupos, coluna):
    linhas = []
    for nome, filtro in grupos:
        for m in dados.METODOS:
            ri = r[filtro(r) & (r.Algorithm == m)]
            ei = e[filtro(e) & (e.Algorithm == m)]
            linhas.append({
                coluna: nome, "metodo": dados.NOME_METODO[m],
                "inst": len(ri),
                "s_exec(%)": round(100 * (ei.Weight == ei.z_pli).mean(), 2),
                "todas": int((ri.s == 100).sum()),
                "parte": int(((ri.s > 0) & (ri.s < 100)).sum()),
                "nenhuma": int((ri.s == 0).sum()),
                "g*_med(%)": round(ri.g_best.mean(), 3),
                "g*_max(%)": round(ri.g_best.max(), 2),
                "gbar_med(%)": round(ri.g_mean.mean(), 3),
                "gbar_max(%)": round(ri.g_mean.max(), 2),
            })
    return linhas


def main():
    import pandas as pd
    e = dados.execucoes()
    e = e[e.otimo]
    r = dados.por_instancia(e)
    print(f"Instancias com otimo provado: {r.Instance.nunique()}  "
          f"| execucoes: {len(e)}\n")

    grupos = [("Todas", lambda d: d.Instance.notna())]
    grupos += [(dados.NOME_BASE[b], lambda d, b=b: d.Class == b) for b in dados.BASES]
    grupos += [(f, lambda d, f=f: d.faixa == f) for f in dados.FAIXAS]
    print(pd.DataFrame(resumo(r, e, grupos, "grupo")).to_string(index=False))

    print("\nInstancias em que algum metodo NAO atinge o otimo em nenhuma execucao:")
    nunca = r[r.s == 0].pivot(index="Instance", columns="Algorithm", values="g_best")
    print(nunca.round(2).to_string())

    print("\nInstancias com maior g-barra (top 10 por metodo):")
    for m in dados.METODOS:
        t = r[r.Algorithm == m].nlargest(10, "g_mean")
        print(dados.NOME_METODO[m])
        print(t[["Instance", "Class", "NumNodes", "z_pli", "z_best", "z_mean", "s", "g_mean"]]
              .round(2).to_string(index=False))

    # Figura: as instancias em que algum metodo nunca atinge o otimo, com
    # quantas unidades o melhor valor de cada metodo fica acima do otimo.
    import numpy as np
    dados.FIGURAS.mkdir(parents=True, exist_ok=True)
    falhas = sorted(r[r.s == 0].Instance.unique(),
                    key=lambda i: (int(r[r.Instance == i].NumNodes.iloc[0]), i))
    n_de = r.drop_duplicates("Instance").set_index("Instance").NumNodes
    y = np.arange(len(falhas))[::-1]          # primeira instancia no topo
    altura = 0.38
    fig, ax = estilo.plt.subplots(figsize=(estilo.LARGURA, 0.32 * len(falhas) + 1.1))
    ax.grid(True, axis="x", color=estilo.GRADE, linewidth=0.8)
    ax.set_axisbelow(True)
    for k, m in enumerate(dados.METODOS):
        rm = r[r.Algorithm == m].set_index("Instance")
        dz = [rm.loc[i, "z_best"] - rm.loc[i, "z_pli"] for i in falhas]
        ax.barh(y + (altura / 2 if k == 0 else -altura / 2), dz, height=altura,
                color=estilo.COR_METODO[m], edgecolor="white", linewidth=0.6,
                label=dados.NOME_METODO[m])
    ax.set_yticks(y)
    ax.set_yticklabels([f"{i.replace('_', chr(95))} ({n_de[i]})" for i in falhas], fontsize=9)
    ax.set_xlabel(r"$\Delta z = z^{*} - z_{PLI}$ (unidades acima do ótimo)")
    ax.xaxis.set_major_locator(estilo.plt.MaxNLocator(integer=True))
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    estilo.salva(fig, ax, dados.FIGURAS / "qualidade_otimo_falhas.pdf", legenda="upper right")
    print(f"\nFigura gravada em {dados.FIGURAS.relative_to(dados.RAIZ)}/qualidade_otimo_falhas.pdf")

if __name__ == "__main__":
    main()
