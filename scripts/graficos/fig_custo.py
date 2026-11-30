#!/usr/bin/env python3
"""fig_custo.py: numeros e figuras da Secao 5.3 do TCC 2 (custo
computacional do BRKGA-MP e do BRKGA-MP-IPR na bateria principal).

Imprime:
  A. criterio de parada (otimo provado ou tempo), por grupo e metodo;
  B. execucoes que param no otimo: tempo e geracao em que o otimo e'
     atingido, e quantas o atingem ja na populacao inicial (geracao 1);
  C. pares de execucoes com a mesma semente em que os DOIS metodos atingem o
     otimo: qual chega primeiro;
  D. execucoes que param pelo tempo: instante da ultima melhora (t_mel),
     numero de geracoes e geracoes por segundo;
  E. uso do IPR no BRKGA-MP-IPR: chamadas, fracao do tempo e melhorias.

Gera:
  results/figuras/custo_tempo_otimo.pdf  tempo mediano ate o otimo, por
                                         instancia, em funcao de n(G)
  results/figuras/custo_tmel_sem_prova.pdf  instante mediano da ultima
                                         melhora nas instancias sem prova

Uso (a partir da raiz do repositorio):
    python3 scripts/graficos/fig_custo.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dados    # noqa: E402
import estilo   # noqa: E402

MP, IPR = dados.METODOS


def q(s, p):
    return round(float(s.quantile(p)), 2) if len(s) else float("nan")


def main():
    e = dados.execucoes()
    grupos = [("Todas", lambda d: d.Instance.notna())]
    grupos += [(dados.NOME_BASE[b], lambda d, b=b: d.Class == b) for b in dados.BASES]
    grupos += [(f, lambda d, f=f: d.faixa == f) for f in dados.FAIXAS]

    print("A. Criterio de parada (otimo = atingiu o otimo provado; tempo = 600 s)\n")
    la = []
    for nome, f in grupos:
        for m in dados.METODOS:
            x = e[f(e) & (e.Algorithm == m)]
            la.append({"grupo": nome, "metodo": dados.NOME_METODO[m], "exec": len(x),
                       "otimo": int((x.StopReason == "target").sum()),
                       "tempo": int((x.StopReason == "time").sum())})
    print(pd.DataFrame(la).to_string(index=False))

    print("\nB. Execucoes que param no otimo (t = TotalTime, em s; ger = geracoes)\n")
    lb = []
    alvo = e[e.StopReason == "target"]
    for nome, f in grupos:
        for m in dados.METODOS:
            x = alvo[f(alvo) & (alvo.Algorithm == m)]
            if x.empty:
                continue
            lb.append({"grupo": nome, "metodo": dados.NOME_METODO[m], "exec": len(x),
                       "ger1": int((x.Generations == 1).sum()),
                       "t_med": q(x.TotalTime, .5), "t_p90": q(x.TotalTime, .9),
                       "t_max": round(x.TotalTime.max(), 2),
                       "ger_med": q(x.Generations, .5), "ger_max": int(x.Generations.max()),
                       "t>60s": int((x.TotalTime > 60).sum())})
    print(pd.DataFrame(lb).to_string(index=False))
    lento = alvo[alvo.TotalTime > 60].groupby(["Instance", "Algorithm"]).TotalTime.agg(["size", "median"])
    print("\n  Instancias com execucoes que levam mais de 60 s ate o otimo:")
    print(lento.round(1).to_string())

    print("\nC. Pares (mesma instancia e semente) em que os dois metodos atingem o otimo\n")
    p = alvo.pivot_table(index=["Instance", "Seed", "faixa"], columns="Algorithm",
                         values=["TotalTime", "Generations"]).dropna().reset_index()
    p.columns = ["Instance", "Seed", "faixa", "g_mp", "g_ipr", "t_mp", "t_ipr"]
    g1 = (p.g_mp == 1) & (p.g_ipr == 1)
    print(f"  pares: {len(p)} | os dois na geracao 1: {int(g1.sum())}")
    r = p[~g1]
    print(f"  pares restantes: {len(r)} | IPR mais rapido: {int((r.t_ipr < r.t_mp).sum())}"
          f" | MP mais rapido: {int((r.t_mp < r.t_ipr).sum())}")
    print(f"  tempo mediano nesses pares: MP {q(r.t_mp, .5)} s | IPR {q(r.t_ipr, .5)} s")
    print(f"  soma dos tempos nesses pares: MP {r.t_mp.sum():.1f} s | IPR {r.t_ipr.sum():.1f} s")

    print("\nD. Execucoes que param pelo tempo (t_mel = instante da ultima melhora)\n")
    tmp = e[e.StopReason == "time"].copy()
    tmp["ger_s"] = tmp.Generations / tmp.TotalTime
    ld = []
    for nome, f in [("Todas", lambda d: d.Instance.notna()),
                    ("sem prova", lambda d: ~d.otimo), ("com prova", lambda d: d.otimo)] + grupos[1:]:
        for m in dados.METODOS:
            x = tmp[f(tmp) & (tmp.Algorithm == m)]
            if x.empty:
                continue
            ld.append({"grupo": nome, "metodo": dados.NOME_METODO[m], "exec": len(x),
                       "tmel_med": q(x.LastUpdateTime, .5), "tmel_p90": q(x.LastUpdateTime, .9),
                       "tmel>300": int((x.LastUpdateTime > 300).sum()),
                       "tmel>540": int((x.LastUpdateTime > 540).sum()),
                       "ger_med": q(x.Generations, .5), "ger/s_med": q(x.ger_s, .5)})
    print(pd.DataFrame(ld).to_string(index=False))

    print("\nE. Uso do IPR no BRKGA-MP-IPR\n")
    i = e[e.Algorithm == IPR]
    for nome, x in [("todas", i), ("param no tempo", i[i.StopReason == "time"])]:
        frac = x.IPRTime.sum() / x.TotalTime.sum() if x.TotalTime.sum() else 0
        print(f"  {nome}: execucoes {len(x)} | com ao menos 1 chamada {int((x.IPRCalls > 0).sum())}"
              f" | chamadas (mediana) {q(x.IPRCalls, .5)} | fracao do tempo no IPR {100*frac:.1f}%"
              f" | execucoes em que o IPR melhorou a melhor solucao {int((x.IPRBestImprovements > 0).sum())}"
              f" | total dessas melhorias {int(x.IPRBestImprovements.sum())}")

    # Figura 1: tempo mediano ate o otimo, por instancia
    dados.FIGURAS.mkdir(parents=True, exist_ok=True)
    fig, ax = estilo.eixos()
    ax.lines[-1].remove()
    for m in dados.METODOS:
        x = alvo[alvo.Algorithm == m].groupby(["Instance", "NumNodes"]).TotalTime.median().reset_index()
        x["TotalTime"] = x.TotalTime.clip(lower=0.001)
        estilo.pontos_metodo(ax, x.NumNodes, x.TotalTime, m, dados.NOME_METODO[m])
    estilo.eixo_x_log(ax, marcas=[5, 10, 20, 50, 100, 200, 500])
    ax.set_yscale("log")
    ax.set_xlabel(r"$n(G)$ (escala logarítmica)")
    ax.set_ylabel(r"$t_{tot}$ mediano até o ótimo (s, escala log.)")
    estilo.salva(fig, ax, dados.FIGURAS / "custo_tempo_otimo.pdf", legenda="upper left")

    # Figura 2: instante mediano da ultima melhora nas instancias sem prova
    fig, ax = estilo.eixos()
    ax.lines[-1].remove()
    ax.axhline(600, color=estilo.REFERENCIA, linewidth=1, linestyle="--", zorder=1,
               label=r"$T_{max}$ = 600 s")
    for m in dados.METODOS:
        x = tmp[(~tmp.otimo) & (tmp.Algorithm == m)].groupby(["Instance", "NumNodes"]) \
            .LastUpdateTime.median().reset_index()
        estilo.pontos_metodo(ax, x.NumNodes, x.LastUpdateTime, m, dados.NOME_METODO[m])
    estilo.eixo_x_log(ax, marcas=[100, 200, 500, 1000, 2000, 5000])
    ax.set_ylim(0, 640)
    ax.set_xlabel(r"$n(G)$ (escala logarítmica)")
    ax.set_ylabel(r"$t_{mel}$ mediano (s)")
    estilo.salva(fig, ax, dados.FIGURAS / "custo_tmel_sem_prova.pdf", legenda="center left")
    print("\nFiguras gravadas em results/figuras/: custo_tempo_otimo.pdf e custo_tmel_sem_prova.pdf")


if __name__ == "__main__":
    main()
