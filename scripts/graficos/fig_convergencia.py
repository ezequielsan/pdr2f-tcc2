#!/usr/bin/env python3
"""fig_convergencia.py: numeros e figuras da Secao 5.4 do TCC 2 (curvas de
convergencia em instancias representativas).

Para cada instancia escolhida, le as curvas gravadas pela bateria principal
(results/bateria_tempo_otimo/convergencia/<metodo>/<instancia>_s<semente>.csv),
reconstroi, para cada semente, o peso da melhor solucao ao longo do tempo
(funcao em escada) e desenha, para cada metodo, a mediana das 10 sementes e a
faixa entre a melhor e a pior semente. A linha tracejada e' o valor do PLI.

Instancias (escolhidas para mostrar comportamentos diferentes):
  cubic_800  maior cubica de teste; maior vantagem do BRKGA-MP-IPR nas cubicas
  young1c    Harwell-Boeing em que o BRKGA-MP-IPR se destaca
  bcspwr10   maior instancia (5300 vertices); ainda melhora perto de 600 s
  chapel-hill  instancia com otimo provado que nenhum metodo atinge

Imprime o peso mediano em alguns instantes e gera
results/figuras/conv_<instancia>.pdf.

Uso (a partir da raiz do repositorio):
    python3 scripts/graficos/fig_convergencia.py
"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dados    # noqa: E402
import estilo   # noqa: E402

CONV = dados.RAIZ / "results" / "bateria_tempo_otimo" / "convergencia"
INSTANCIAS = ["cubic_800", "young1c", "bcspwr10", "chapel-hill"]
INSTANTES = [0.1, 1, 10, 60, 300, 600]
GRADE = np.logspace(-2, np.log10(600), 400)   # 0,01 s a 600 s


def curva(arq):
    """Peso da melhor solucao em cada ponto da GRADE (escada)."""
    c = pd.read_csv(arq)
    t = c.Time.to_numpy()
    w = c.Weight.to_numpy()
    idx = np.searchsorted(t, GRADE, side="right") - 1
    y = np.where(idx >= 0, w[np.clip(idx, 0, None)], np.nan)
    return y


def main():
    # Antes do primeiro registro de uma semente a curva nao existe (NaN);
    # as medianas nesses pontos ficam vazias, o que e' o comportamento desejado.
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    pli = dados.pli_teste().set_index("Instance")
    bat = dados.execucoes()
    dados.FIGURAS.mkdir(parents=True, exist_ok=True)
    for inst in INSTANCIAS:
        zp, ot, n = pli.loc[inst, "z_pli"], pli.loc[inst, "otimo"], pli.loc[inst, "NumNodes"]
        print(f"\n{inst} (n = {n}, z_PLI = {zp}, {'otimo provado' if ot else 'sem prova'})")
        fig, ax = estilo.plt.subplots(figsize=(estilo.LARGURA, estilo.ALTURA))
        ax.grid(True, color=estilo.GRADE, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.axhline(zp, color=estilo.REFERENCIA, linewidth=1, linestyle="--", zorder=1,
                   label=r"$z_{PLI}$" + (" (ótimo)" if ot else ""))
        for m in dados.METODOS:
            arqs = sorted((CONV / m).glob(f"{inst}_s*.csv"))
            Y = np.vstack([curva(a) for a in arqs])
            med = np.nanmedian(Y, axis=0)
            lo, hi = np.nanmin(Y, axis=0), np.nanmax(Y, axis=0)
            cor = estilo.COR_METODO[m]
            ax.fill_between(GRADE, lo, hi, color=cor, alpha=0.18, linewidth=0, step="post")
            ax.step(GRADE, med, where="post", color=cor, linewidth=1.6,
                    label=dados.NOME_METODO[m])
            linha = [f"{dados.NOME_METODO[m]:13s} sementes={len(arqs)}"]
            for t in INSTANTES:
                k = np.searchsorted(GRADE, t, side="right") - 1
                linha.append(f"t={t:g}s: {med[k]:.1f}")
            melhoras = [int((pd.read_csv(a).Event == "improvement").sum()) for a in arqs]
            linha.append(f"melhoras (mediana) = {int(np.median(melhoras))}")
            if m == dados.METODOS[1]:
                b = bat[(bat.Instance == inst) & (bat.Algorithm == m)]
                linha.append(f"melhorias feitas pelo IPR: {int(b.IPRBestImprovements.sum())} "
                             f"em {int((b.IPRBestImprovements > 0).sum())} sementes")
            print("  " + " | ".join(linha))
        ax.set_xscale("log")
        from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter
        ax.xaxis.set_major_locator(FixedLocator([0.01, 0.1, 1, 10, 100, 600]))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",")))
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.set_xlim(0.01, 600)
        ax.set_xlabel("Tempo de execução (s, escala logarítmica)")
        ax.set_ylabel("Peso da melhor solução")
        estilo.salva(fig, ax, dados.FIGURAS / f"conv_{inst}.pdf", legenda="lower left")
    print("\nFiguras gravadas em results/figuras/conv_<instancia>.pdf")


if __name__ == "__main__":
    main()
