#!/usr/bin/env python3
"""fig_sintese.py: figura de sintese das comparacoes de qualidade do Cap. 5.

Para cada comparacao, mostra em quantas instancias o metodo obtem valor
melhor, igual ou pior que a referencia, em percentual das instancias
comparadas (barras horizontais empilhadas):

  - BRKGA-MP-IPR x BRKGA-MP: media das 10 execucoes, nas 201 instancias;
  - cada metodo x PLI, nas 154 instancias com otimo provado: melhor valor z*
    (nao pode ser menor que o otimo);
  - cada metodo x PLI, nas 47 instancias sem otimo provado: melhor valor z*;
  - cada metodo x VNS publicado: z* contra o melhor valor do VNS;
  - cada metodo x heuristica gulosa publicada: z* contra o valor do guloso.

Os numeros sao os mesmos das Tabelas da Secao 5.2 e sao impressos no
terminal para conferencia. Gera results/figuras/sintese_comparacoes.pdf.

Uso (a partir da raiz do repositorio):
    python3 scripts/graficos/fig_sintese.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dados
import estilo

plt = estilo.plt
MP, IPR = dados.METODOS
CURTO = {MP: "BRKGA-MP", IPR: "BRKGA-MP-IPR"}

COR = {"melhor": "#7aa7d9", "igual": "#dcdcdc", "pior": "#e3907d"}
ROTULO = {"melhor": "Melhor que a referência", "igual": "Igual à referência",
          "pior": "Pior que a referência"}

def placar(a, b):
    """(a menor que b, iguais, a maior que b), em numero de instancias."""
    a, b = a.to_numpy(), b.to_numpy()
    return int((a < b).sum()), int((a == b).sum()), int((a > b).sum())

def main():
    r = dados.por_instancia(dados.execucoes())
    v = pd.read_csv(dados.VNS)[["Instance", "VNSBest", "GreedyTheirs"]]
    por = {m: r[r.Algorithm == m].set_index("Instance").sort_index() for m in dados.METODOS}

    linhas = []
    a, b = por[IPR], por[MP]
    linhas.append((f"{CURTO[IPR]} × {CURTO[MP]} (201)", *placar(a.z_mean, b.z_mean)))
    for m in (IPR, MP):
        x = por[m][por[m].otimo]
        linhas.append((f"{CURTO[m]} × PLI, ótimo provado ({len(x)})", *placar(x.z_best, x.z_pli)))
    for m in (IPR, MP):
        x = por[m][~por[m].otimo]
        linhas.append((f"{CURTO[m]} × PLI, sem prova ({len(x)})", *placar(x.z_best, x.z_pli)))
    for m in (IPR, MP):
        x = por[m].join(v.set_index("Instance"), how="inner")
        linhas.append((f"{CURTO[m]} × VNS ({len(x)})", *placar(x.z_best, x.VNSBest)))
    for m in (IPR, MP):
        x = por[m].join(v.set_index("Instance"), how="inner")
        linhas.append((f"{CURTO[m]} × Gulosa ({len(x)})", *placar(x.z_best, x.GreedyTheirs)))

    print(f"{'Comparacao':45s} {'melhor':>7s} {'igual':>7s} {'pior':>7s}")
    for rot, me, ig, pi in linhas:
        print(f"{rot:45s} {me:7d} {ig:7d} {pi:7d}")

    grupos = [1, 2, 2, 2, 2]
    ys, y = [], 0.0
    for tam in grupos:
        for _ in range(tam):
            ys.append(y)
            y -= 1
        y -= 0.45

    fig, ax = plt.subplots(figsize=(estilo.LARGURA, 4.6))
    for yy, (rot, me, ig, pi) in zip(ys, linhas):
        tot = me + ig + pi
        esq = 0.0
        pequenos = []
        for cat, qtd in (("melhor", me), ("igual", ig), ("pior", pi)):
            larg = 100 * qtd / tot
            if larg > 0:
                ax.barh(yy, larg, left=esq, height=0.72, color=COR[cat],
                        edgecolor="white", linewidth=1.5, zorder=2)
                if larg >= 4.5:
                    ax.text(esq + larg / 2, yy, str(qtd), ha="center", va="center",
                            fontsize=8.5, color="#222222", zorder=3)
                else:
                    pequenos.append(str(qtd))
            esq += larg
        if pequenos:
            ax.text(101.2, yy, " + ".join(pequenos), ha="left", va="center",
                    fontsize=8.5, color="#222222", clip_on=False)

    ax.set_yticks(ys)
    ax.set_yticklabels([l[0] for l in linhas], fontsize=9)
    ax.set_xlim(0, 100)
    ax.set_xticks(range(0, 101, 20))
    ax.set_xticklabels([f"{t}%" for t in range(0, 101, 20)])
    ax.set_xlabel("Percentual das instâncias comparadas")
    ax.grid(True, axis="x", color=estilo.GRADE, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)

    from matplotlib.patches import Patch
    alcas = [Patch(facecolor=COR[c], edgecolor="white", label=ROTULO[c])
             for c in ("melhor", "igual", "pior")]
    ax.legend(handles=alcas, loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=3,
              frameon=False, fontsize=9, handlelength=1.2, columnspacing=1.2)

    dados.FIGURAS.mkdir(parents=True, exist_ok=True)
    saida = dados.FIGURAS / "sintese_comparacoes.pdf"
    fig.savefig(saida)
    fig.savefig(str(saida).replace(".pdf", ".png"), dpi=150)
    plt.close(fig)
    print(f"\nFigura gravada em {saida.relative_to(dados.RAIZ)}")

if __name__ == "__main__":
    main()
