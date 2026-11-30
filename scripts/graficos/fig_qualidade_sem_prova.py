#!/usr/bin/env python3
"""fig_qualidade_sem_prova.py: numeros e figuras da Secao 5.2.2 do TCC 2
(qualidade das solucoes nas 47 instancias de teste SEM otimo provado).

Nessas instancias, z_PLI e' apenas a melhor solucao viavel do solver, um
limite superior para o otimo. Imprime, por base e por metodo:
  - N<, N= e N>: instancias em que o melhor valor z* e' menor, igual ou
    maior que z_PLI (o mesmo para a media);
  - media de g* e de Delta z = z* - z_PLI (negativo = melhor que o PLI).
Lista tambem os valores por instancia.

Gera, no estilo das figuras de Cruz (2026), o desvio g* de cada metodo em
funcao de n(G), com a linha do PLI em zero:
  results/figuras/sem_prova_cubicas.pdf    (Random Cubic)
  results/figuras/sem_prova_hb.pdf         (Harwell-Boeing, eixo x em log)

Uso (a partir da raiz do repositorio):
    python3 scripts/graficos/fig_qualidade_sem_prova.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dados    # noqa: E402
import estilo   # noqa: E402


def contagens(r):
    linhas = []
    grupos = [("Todas", None)] + [(dados.NOME_BASE[b], b) for b in dados.BASES]
    for nome, b in grupos:
        for m in dados.METODOS:
            ri = r[r.Algorithm == m] if b is None else r[(r.Algorithm == m) & (r.Class == b)]
            if ri.empty:
                continue
            linhas.append({
                "grupo": nome, "metodo": dados.NOME_METODO[m], "inst": len(ri),
                "z*<PLI": int((ri.z_best < ri.z_pli).sum()),
                "z*=PLI": int((ri.z_best == ri.z_pli).sum()),
                "z*>PLI": int((ri.z_best > ri.z_pli).sum()),
                "med<PLI": int((ri.z_mean < ri.z_pli).sum()),
                "med=PLI": int((ri.z_mean == ri.z_pli).sum()),
                "med>PLI": int((ri.z_mean > ri.z_pli).sum()),
                "g*_med(%)": round(ri.g_best.mean(), 3),
                "g*_min(%)": round(ri.g_best.min(), 2),
                "g*_max(%)": round(ri.g_best.max(), 2),
                "gbar_med(%)": round(ri.g_mean.mean(), 3),
                "dz*_soma": int((ri.z_best - ri.z_pli).sum()),
            })
    return pd.DataFrame(linhas)


def figura(r, base, arquivo, log=False, legenda="lower left"):
    fig, ax = estilo.eixos()
    ax.lines[-1].remove()                     # troca a linha do zero pela rotulada
    estilo.referencia_pli(ax)
    for m in dados.METODOS:
        rm = r[(r.Algorithm == m) & (r.Class == base)].sort_values("NumNodes")
        estilo.linha_metodo(ax, rm.NumNodes, rm.g_best, m, dados.NOME_METODO[m])
    if log:
        estilo.eixo_x_log(ax)
        ax.set_xlabel(r"$n(G)$ (escala logarítmica)")
    else:
        ax.set_xlabel(r"$n(G)$")
    ax.set_ylabel(r"$g^{*}$ (%)")
    estilo.salva(fig, ax, dados.FIGURAS / arquivo, legenda=legenda)
    print(f"Figura gravada em {dados.FIGURAS.relative_to(dados.RAIZ)}/{arquivo}")


def main():
    e = dados.execucoes()
    e = e[~e.otimo]
    r = dados.por_instancia(e)
    print(f"Instancias sem otimo provado: {r.Instance.nunique()}  | execucoes: {len(e)}\n")
    print(contagens(r).to_string(index=False))

    print("\nValores por instancia (z* e media de cada metodo; dz = z* - z_PLI):")
    w = r.pivot_table(index=["Class", "Instance", "NumNodes", "z_pli"],
                      columns="Algorithm", values=["z_best", "z_mean"]).reset_index()
    w.columns = ["Class", "Instance", "n", "z_pli", "zb_mp", "zb_ipr", "zm_mp", "zm_ipr"]
    w["dz_mp"] = w.zb_mp - w.z_pli
    w["dz_ipr"] = w.zb_ipr - w.z_pli
    w = w.sort_values(["Class", "n"])
    print(w.round(1).to_string(index=False))

    dados.FIGURAS.mkdir(parents=True, exist_ok=True)
    print()
    figura(r, "random_cubic", "sem_prova_cubicas.pdf")
    figura(r, "harwell-boeing", "sem_prova_hb.pdf", log=True, legenda="upper left")


if __name__ == "__main__":
    main()
