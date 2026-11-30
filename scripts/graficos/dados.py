"""dados.py: leitura comum dos resultados para as figuras e tabelas do Cap. 5.

Todas as analises usam apenas as 201 instancias de TESTE (as 86 de treino,
listadas em irace/treino.txt, sao excluidas) e a bateria principal
(results/bateria_tempo_otimo/execucoes.csv).
"""
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
PLI = RAIZ / "results" / "baseline" / "pli_todas.csv"
VNS = RAIZ / "results" / "baseline" / "vns_k2.csv"
TREINO = RAIZ / "irace" / "treino.txt"
BATERIA = RAIZ / "results" / "bateria_tempo_otimo" / "execucoes.csv"
FIGURAS = RAIZ / "results" / "figuras"

METODOS = ["brkga-mp", "brkga-mp-ipr"]
NOME_METODO = {"brkga-mp": "BRKGA-MP", "brkga-mp-ipr": "BRKGA-MP-IPR"}

BASES = ["random", "wireless-networks", "geoinstances", "random_cubic", "harwell-boeing"]
NOME_BASE = {"random": "Random", "wireless-networks": "Wireless Networks",
             "geoinstances": "Geoinstances", "random_cubic": "Random Cubic",
             "harwell-boeing": "Harwell-Boeing"}
FAIXAS = ["n < 30", "30 <= n < 100", "n >= 100"]


def faixa(n):
    if n < 30:
        return FAIXAS[0]
    if n < 100:
        return FAIXAS[1]
    return FAIXAS[2]


def treino():
    return {l.strip().split("/")[-1].replace(".txt", "")
            for l in TREINO.read_text().splitlines() if l.strip()}


def pli_teste():
    """PLI nas instancias de teste: Instance, Class, NumNodes, NumEdges,
    z_pli, otimo (bool), faixa."""
    p = pd.read_csv(PLI)
    p = p[~p.Instance.isin(treino())].copy()
    p = p.rename(columns={"Weight": "z_pli"})
    p["otimo"] = p.Status == "OPTIMAL"
    p["faixa"] = p.NumNodes.map(faixa)
    return p[["Instance", "Class", "NumNodes", "NumEdges", "z_pli", "otimo", "faixa"]]


def execucoes():
    """Uma linha por execucao da bateria principal, com o PLI anexado."""
    e = pd.read_csv(BATERIA)
    if (e.Feasible != "yes").any():
        raise SystemExit("ERRO: ha execucoes com solucao inviavel na bateria")
    p = pli_teste()
    e = e.merge(p[["Instance", "z_pli", "otimo", "faixa"]], on="Instance", how="inner")
    return e


def por_instancia(e):
    """Agrega as 10 execucoes de cada (instancia, metodo)."""
    g = e.groupby(["Instance", "Class", "NumNodes", "Algorithm"])
    r = g.agg(z_best=("Weight", "min"), z_mean=("Weight", "mean"),
              z_median=("Weight", "median"), z_std=("Weight", "std"),
              execs=("Weight", "size")).reset_index()
    p = pli_teste()[["Instance", "z_pli", "otimo", "faixa"]]
    r = r.merge(p, on="Instance")
    r["g_best"] = 100 * (r.z_best - r.z_pli) / r.z_pli
    r["g_mean"] = 100 * (r.z_mean - r.z_pli) / r.z_pli
    r["g_median"] = 100 * (r.z_median - r.z_pli) / r.z_pli
    acerto = (e.assign(hit=e.Weight == e.z_pli)
                .groupby(["Instance", "Algorithm"]).hit.mean() * 100)
    r = r.merge(acerto.rename("s").reset_index(), on=["Instance", "Algorithm"])
    return r
