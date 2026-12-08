#!/usr/bin/env python3
"""gera_apendice.py: gera o Apendice A do TCC 2 (tabelas completas por
instancia) a partir dos resultados da bateria principal.

Para cada base de instancias de teste, gera tres tabelas:

  1. valores: n(G), m(G), limitante inferior (so nas cubicas), z_PLI (com *
     quando o otimo foi provado), valores publicados da heuristica gulosa e do
     VNS (so nas bases em que existem) e melhor valor z* de cada metodo; o
     menor valor da linha fica em negrito;
  2. estatisticas das 10 execucoes: media, mediana e desvio-padrao do peso
     de cada metodo (e a media publicada do VNS, quando existe);
  3. custo: taxa de acerto do otimo s (so com otimo provado), instante
     mediano da melhor solucao t_mel e geracao mediana da melhor solucao
     c_mel de cada metodo.

Cada base comeca em uma nova pagina (\\clearpage), para que as tabelas
fiquem junto da sua secao. Tabelas com mais de LINHAS instancias sao divididas
em partes. A saida e' o
arquivo LaTeX completo do apendice, pronto para substituir apendice-a.tex:
    results/tabelas/apendice-a.tex

Uso (a partir da raiz do repositorio):
    python3 scripts/graficos/gera_apendice.py
"""
import math
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dados

MP, IPR = dados.METODOS
LINHAS = 30
SAIDA = dados.RAIZ / "results" / "tabelas" / "apendice-a.tex"

NOME_TEX = {"random": "Random", "wireless-networks": "Wireless Networks",
            "geoinstances": "Geoinstances", "random_cubic": "Random Cubic",
            "harwell-boeing": "Harwell--Boeing"}
ROTULO = {"random": "random", "wireless-networks": "wireless", "geoinstances": "geo",
          "random_cubic": "cubic", "harwell-boeing": "hb"}
FONTE = r"{\raggedright \small Fonte: Elaborado pelo autor.\par}"

def num(x, casas=0):
    """Numero com virgula decimal; inteiros sem casas."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "--"
    if casas == 0:
        return f"{int(round(x))}"
    return f"{x:.{casas}f}".replace(".", ",")

def media(x):
    """Media/mediana: inteiro quando exato, senao uma casa."""
    if isinstance(x, float) and math.isnan(x):
        return "--"
    return num(x, 0) if abs(x - round(x)) < 1e-9 else num(x, 1)

def nome(inst):
    return inst.replace("_", r"\_")

def negrito(s):
    return rf"\textbf{{{s}}}"

def tabela(cab, linhas, legenda_curta, legenda, rotulo, parte=None, grupos=None):
    """Monta um ambiente table com booktabs. grupos: lista opcional de
    (titulo, numero de colunas) para uma linha de cabecalho agrupada acima
    de cab (titulo vazio = sem agrupamento)."""
    if parte is not None:
        legenda_curta += f" Parte {parte[0]} de {parte[1]}."
        legenda += f" Parte {parte[0]} de {parte[1]}."
        rotulo += f"-{parte[0]}"
    col = "l" + "r" * (len(cab) - 1)
    t = [r"\begin{table}[htbp]", r"    \centering",
         rf"    \caption[{legenda_curta}]{{{legenda}}}",
         rf"    \label{{{rotulo}}}", r"    \footnotesize", r"    \setlength{\tabcolsep}{" + ("6pt" if grupos else "4pt") + "}",
         rf"    \begin{{tabular}}{{{col}}}", r"        \toprule"]
    if grupos:
        celulas, regras, j = [], [], 1
        for tit, ncol in grupos:
            celulas.append(rf"\multicolumn{{{ncol}}}{{c}}{{\textbf{{{tit}}}}}" if tit else
                           " & ".join([""] * ncol))
            if tit:
                regras.append(rf"\cmidrule(lr){{{j}-{j + ncol - 1}}}")
            j += ncol
        t += ["        " + " & ".join(celulas) + r" \\", "        " + " ".join(regras)]
    t += ["        " + " & ".join(rf"\textbf{{{c}}}" for c in cab) + r" \\", r"        \midrule"]
    t += ["        " + " & ".join(l) + r" \\" for l in linhas]
    t += [r"        \bottomrule", r"    \end{tabular}", "", r"    \vspace{0.2cm}",
          "    " + FONTE, r"\end{table}", ""]
    return "\n".join(t)

def partes(df):
    k = max(1, math.ceil(len(df) / LINHAS))
    tam = math.ceil(len(df) / k)
    return [df.iloc[i * tam:(i + 1) * tam] for i in range(k)], k

def main():
    e = dados.execucoes()
    r = dados.por_instancia(e)
    tmel = (e.groupby(["Instance", "Algorithm"])
              .agg(t_mel=("LastUpdateTime", "median"), c_mel=("LastUpdateGeneration", "median"))
              .reset_index())
    r = r.merge(tmel, on=["Instance", "Algorithm"])
    info = (e[["Instance", "Class", "NumNodes", "NumEdges"]].drop_duplicates("Instance")
              .set_index("Instance"))
    v = pd.read_csv(dados.VNS).set_index("Instance")
    w = {m: r[r.Algorithm == m].set_index("Instance") for m in dados.METODOS}

    out = [r"\chapter{Tabelas completas dos resultados computacionais}",
           r"\label{ap:tabelas-completas}", "",
           "Este apêndice reúne os resultados completos, por instância, das 201 instâncias de teste,",
           "organizados por base. Para cada base são apresentadas três tabelas: os valores obtidos pelo",
           r"modelo de \gls{PLI}, pelas referências publicadas e pelos dois métodos propostos; as",
           r"estatísticas das 10 execuções de cada método; e o custo computacional dessas execuções. As",
           "instâncias estão ordenadas pela ordem do grafo.", ""]

    total = 0
    for base in dados.BASES:
        ids = info[info.Class == base].reset_index().sort_values(["NumNodes", "Instance"])
        tem_vns = ids.Instance.isin(v.index).all()
        cubica = base == "random_cubic"
        if total > 0:
            out += [r"\clearpage", ""]
        total += len(ids)
        out += [rf"\section{{Resultados da base {NOME_TEX[base]}}}",
                rf"\label{{ap:{ROTULO[base]}}}", ""]
        blocos, k = partes(ids)

        cab = ["Grafo", "$n(G)$", "$m(G)$"] + (["$LB$"] if cubica else []) + ["$z_{PLI}$"]
        if tem_vns:
            cab += ["Gulosa", r"VNS $z^{*}$"]
        cab += [r"MP $z^{*}$", r"MP-IPR $z^{*}$"]
        leg = (f"Valores obtidos por instância na base {NOME_TEX[base]}. Legenda: Grafo identifica a "
               r"instância, $n(G)$ e $m(G)$ indicam a quantidade de vértices e de arestas, ")
        if cubica:
            leg += r"$LB = \lceil 2n/3 \rceil$ indica o limitante inferior, "
        leg += r"$z_{PLI}$ indica o valor do modelo de \gls{PLI}, com $^{*}$ indicando ótimo provado, "
        if tem_vns:
            leg += r"Gulosa e VNS $z^{*}$ indicam os valores publicados da heurística gulosa e o melhor valor publicado do \gls{VNS}, "
        leg += (r"e MP $z^{*}$ e MP-IPR $z^{*}$ indicam o melhor valor das 10 execuções do \gls{BRKGA-MP} e do "
                r"\gls{BRKGA-MP-IPR}. O menor valor de cada linha está em negrito.")
        curta = f"Valores obtidos por instância na base {NOME_TEX[base]}."
        for i, bl in enumerate(blocos, 1):
            linhas = []
            for _, row in bl.iterrows():
                inst = row.Instance
                zp = int(w[MP].loc[inst, "z_pli"])
                ot = bool(w[MP].loc[inst, "otimo"])
                vals = {"pli": zp, "mp": int(w[MP].loc[inst, "z_best"]),
                        "ipr": int(w[IPR].loc[inst, "z_best"])}
                if tem_vns:
                    vals["gul"] = int(v.loc[inst, "GreedyTheirs"])
                    vals["vns"] = int(v.loc[inst, "VNSBest"])
                menor = min(vals.values())
                f = lambda k: negrito(str(vals[k])) if vals[k] == menor else str(vals[k])
                pli = f("pli") + (r"$^{*}$" if ot else "")
                l = [nome(inst), str(int(row.NumNodes)), str(int(row.NumEdges))]
                if cubica:
                    l.append(str(math.ceil(2 * int(row.NumNodes) / 3)))
                l.append(pli)
                if tem_vns:
                    l += [f("gul"), f("vns")]
                l += [f("mp"), f("ipr")]
                linhas.append(l)
            out.append(tabela(cab, linhas, curta, leg, f"tab:ap-{ROTULO[base]}-valores",
                              (i, k) if k > 1 else None))

        cab = ["Grafo"]
        if tem_vns:
            cab += [r"VNS $\bar{z}$"]
        cab += [r"$\bar{z}$", r"$\tilde{z}$", r"$\sigma_z$"] * 2
        grupos = [("", 1)] + ([("VNS", 1)] if tem_vns else []) + [("MP", 3), ("MP-IPR", 3)]
        if tem_vns:
            cab[1] = r"$\bar{z}$"
        leg = (f"Estatísticas das 10 execuções por instância na base {NOME_TEX[base]}. Legenda: Grafo "
               "identifica a instância, ")
        if tem_vns:
            leg += r"na coluna VNS, $\bar{z}$ indica a média publicada do \gls{VNS}, "
        leg += (r"e $\bar{z}$, $\tilde{z}$ e $\sigma_z$ indicam a média, a mediana e o desvio-padrão "
                r"dos pesos obtidos nas 10 execuções do \gls{BRKGA-MP} (MP) e do \gls{BRKGA-MP-IPR} (MP-IPR).")
        if base == "geoinstances":
            leg += r" Nas Geoinstances, o \gls{VNS} tem uma única execução publicada."
        curta = f"Estatísticas das 10 execuções por instância na base {NOME_TEX[base]}."
        for i, bl in enumerate(blocos, 1):
            linhas = []
            for _, row in bl.iterrows():
                inst = row.Instance
                l = [nome(inst)]
                if tem_vns:
                    l.append(media(float(v.loc[inst, "VNSMean"])))
                for m in dados.METODOS:
                    l += [media(w[m].loc[inst, "z_mean"]), media(w[m].loc[inst, "z_median"]),
                          num(w[m].loc[inst, "z_std"], 2)]
                linhas.append(l)
            out.append(tabela(cab, linhas, curta, leg, f"tab:ap-{ROTULO[base]}-estat",
                              (i, k) if k > 1 else None, grupos))

        cab = ["Grafo"] + [r"$s$ (\%)", r"$\tilde{t}_{mel}$ (s)", r"$\tilde{c}_{mel}$"] * 2
        grupos = [("", 1), ("MP", 3), ("MP-IPR", 3)]
        leg = (f"Custo computacional por instância na base {NOME_TEX[base]}. Legenda: Grafo identifica a "
               r"instância, $s$ indica o percentual das 10 execuções que atingem o ótimo provado (-- quando "
               r"não há ótimo provado), e $\tilde{t}_{mel}$ e $\tilde{c}_{mel}$ indicam a mediana, nas 10 "
               r"execuções, do instante, em segundos, e da geração em que a melhor solução foi encontrada, "
               r"para o \gls{BRKGA-MP} (MP) e o \gls{BRKGA-MP-IPR} (MP-IPR).")
        curta = f"Custo computacional por instância na base {NOME_TEX[base]}."
        for i, bl in enumerate(blocos, 1):
            linhas = []
            for _, row in bl.iterrows():
                inst = row.Instance
                l = [nome(inst)]
                for m in dados.METODOS:
                    x = w[m].loc[inst]
                    l += [num(x.s, 0) if x.otimo else "--", num(x.t_mel, 2), media(x.c_mel)]
                linhas.append(l)
            out.append(tabela(cab, linhas, curta, leg, f"tab:ap-{ROTULO[base]}-custo",
                              (i, k) if k > 1 else None, grupos))
        print(f"{NOME_TEX[base]:18s} {len(ids):4d} instancias | VNS: {'sim' if tem_vns else 'nao'} "
              f"| partes por tabela: {k}")

    print(f"Total: {total} instancias")
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    out += [r"\clearpage", ""]
    SAIDA.write_text("\n".join(out), encoding="utf-8")
    print(f"Apendice gravado em {SAIDA.relative_to(dados.RAIZ)}")

if __name__ == "__main__":
    main()
