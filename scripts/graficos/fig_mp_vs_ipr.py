#!/usr/bin/env python3
"""fig_mp_vs_ipr.py: numeros e figura da Secao 5.2.3 do TCC 2
(comparacao direta entre o BRKGA-MP e o BRKGA-MP-IPR nas 201 instancias de
teste).

Imprime, por grupo (todas, base e faixa de tamanho), quantas vezes cada
metodo obtem valor menor que o outro e quantos empates ha:
  - por instancia, pelo melhor valor z*;
  - por instancia, pela media z-barra das 10 execucoes;
  - por execucao, comparando as execucoes com a MESMA semente.
Lista tambem as instancias em que as medias diferem e a variacao entre as
10 execucoes de cada metodo (desvio-padrao e amplitude).

Gera results/figuras/mp_vs_ipr.pdf: para cada instancia em que as medias
diferem, a diferenca z-barra(MP) - z-barra(IPR) em funcao de n(G).
Valores positivos indicam vantagem do BRKGA-MP-IPR.

Uso (a partir da raiz do repositorio):
    python3 scripts/graficos/fig_mp_vs_ipr.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dados    # noqa: E402
import estilo   # noqa: E402

MP, IPR = dados.METODOS


def placar(a, b):
    """(vitorias do IPR, empates, vitorias do MP), dado a = MP e b = IPR."""
    return int((b < a).sum()), int((b == a).sum()), int((a < b).sum())


def main():
    e = dados.execucoes()
    r = dados.por_instancia(e)
    w = r.pivot_table(index=["Instance", "Class", "NumNodes", "faixa", "otimo"],
                      columns="Algorithm", values=["z_best", "z_mean"]).reset_index()
    w.columns = ["Instance", "Class", "n", "faixa", "otimo",
                 "zb_mp", "zb_ipr", "zm_mp", "zm_ipr"]
    x = e.pivot_table(index=["Instance", "Class", "faixa", "Seed"],
                      columns="Algorithm", values="Weight").reset_index()

    grupos = [("Todas", lambda d: d.Instance.notna())]
    grupos += [(dados.NOME_BASE[b], lambda d, b=b: d.Class == b) for b in dados.BASES]
    grupos += [(f, lambda d, f=f: d.faixa == f) for f in dados.FAIXAS]

    linhas = []
    for nome, f in grupos:
        wi, xi = w[f(w)], x[f(x)]
        b = placar(wi.zb_mp, wi.zb_ipr)
        m = placar(wi.zm_mp, wi.zm_ipr)
        s = placar(xi[MP], xi[IPR])
        linhas.append({"grupo": nome, "inst": len(wi),
                       "z*: IPR<": b[0], "z*: =": b[1], "z*: MP<": b[2],
                       "med: IPR<": m[0], "med: =": m[1], "med: MP<": m[2],
                       "exec": len(xi), "exec: IPR<": s[0], "exec: =": s[1], "exec: MP<": s[2]})
    print("Placar (IPR< = BRKGA-MP-IPR obtem valor menor; MP< = BRKGA-MP obtem valor menor)\n")
    print(pd.DataFrame(linhas).to_string(index=False))

    d = w[w.zm_mp != w.zm_ipr].copy()
    d["dif_media"] = d.zm_mp - d.zm_ipr
    d["dif_melhor"] = d.zb_mp - d.zb_ipr
    d = d.sort_values("n")
    print(f"\nInstancias em que as medias diferem: {len(d)} "
          f"(IPR melhor em {int((d.dif_media > 0).sum())}, MP melhor em {int((d.dif_media < 0).sum())})")
    print(d[["Instance", "Class", "n", "otimo", "zm_mp", "zm_ipr", "dif_media", "dif_melhor"]]
          .round(2).to_string(index=False))
    for nome, f in [("n < 100", d.n < 100), ("n >= 100", d.n >= 100)]:
        print(f"  {nome}: soma das diferencas das medias = {d[f].dif_media.sum():.1f} "
              f"em {int(f.sum())} instancias")

    # Variacao entre as 10 execucoes de cada metodo (sigma_z e amplitude).
    amp = (e.groupby(["Instance", "Algorithm"]).Weight
             .agg(lambda z: z.max() - z.min()).rename("amp").reset_index())
    rv = r.merge(amp, on=["Instance", "Algorithm"])
    rv["cv"] = 100 * rv.z_std / rv.z_mean
    print("\nVariacao entre execucoes (var = instancias com pesos diferentes entre as 10 execucoes;")
    print("dp_medio = media de sigma_z nessas instancias; cv_max = maior sigma_z/media, em %):")
    lv = []
    for nome, f in grupos:
        for m in dados.METODOS:
            xi = rv[f(rv) & (rv.Algorithm == m)]
            vi = xi[xi.z_std > 0]
            lv.append({"grupo": nome, "metodo": dados.NOME_METODO[m], "inst": len(xi),
                       "var": len(vi), "dp_medio": round(vi.z_std.mean(), 2) if len(vi) else 0.0,
                       "dp_max": round(xi.z_std.max(), 2), "amp_max": int(xi.amp.max()),
                       "cv_max(%)": round(xi.cv.max(), 2)})
    print(pd.DataFrame(lv).to_string(index=False))

    dados.FIGURAS.mkdir(parents=True, exist_ok=True)
    fig, ax = estilo.eixos()
    ipr = d[d.dif_media > 0]
    mp = d[d.dif_media < 0]
    estilo.pontos_metodo(ax, ipr.n, ipr.dif_media, IPR, "Vantagem do BRKGA-MP-IPR")
    estilo.pontos_metodo(ax, mp.n, mp.dif_media, MP, "Vantagem do BRKGA-MP")
    estilo.eixo_x_log(ax)
    ax.set_xlabel(r"$n(G)$ (escala logarítmica)")
    ax.set_ylabel(r"$\bar{z}_{\mathrm{MP}} - \bar{z}_{\mathrm{IPR}}$")
    estilo.salva(fig, ax, dados.FIGURAS / "mp_vs_ipr.pdf", legenda="upper left")
    print(f"\nFigura gravada em {dados.FIGURAS.relative_to(dados.RAIZ)}/mp_vs_ipr.pdf")


if __name__ == "__main__":
    main()
