"""estilo.py: estilo comum das figuras do TCC 2.

Todas as figuras do Capitulo 5 importam este modulo, para que tenham a mesma
aparencia: fonte serifada proxima da Times do texto, grade clara, pontos
roxos, linha de ajuste vermelha e legenda com moldura no canto superior
esquerdo (no estilo das figuras de Cruz, 2026).
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

PONTO = "#8a7cbf"      # roxo claro dos pontos
LINHA = "#c25a68"      # vermelho claro da linha de ajuste
REFERENCIA = "#555555" # linha tracejada de referencia (zero)
GRADE = "#e3e3e3"

# Cor e marcador de cada metodo, iguais em todas as figuras.
COR_METODO = {"brkga-mp": PONTO, "brkga-mp-ipr": LINHA}
MARCADOR_METODO = {"brkga-mp": "o", "brkga-mp-ipr": "^"}

LARGURA, ALTURA = 6.3, 3.9   # polegadas; ocupa a largura do texto (16 cm)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["STIXGeneral", "Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "font.size": 11,
    "axes.labelsize": 11,
    "legend.fontsize": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#333333",
    "savefig.bbox": "tight",
})


def eixos():
    """Cria uma figura com a grade e a linha de referencia em zero."""
    fig, ax = plt.subplots(figsize=(LARGURA, ALTURA))
    ax.grid(True, color=GRADE, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.axhline(0, color=REFERENCIA, linewidth=1, linestyle="--", zorder=1)
    return fig, ax


def pontos_e_ajuste(ax, x, y, rotulo, mostrar_r=False):
    """Desenha os pontos e a reta de ajuste linear (minimos quadrados)."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if mostrar_r:
        r = np.corrcoef(x, y)[0, 1]
        rotulo = f"{rotulo} ($r$ = {r:.3f})".replace(".", ",")
    ax.scatter(x, y, s=40, color=PONTO, edgecolor="white", linewidth=0.8,
               zorder=3, label=rotulo)
    a, b = np.polyfit(x, y, 1)
    xs = np.linspace(x.min(), x.max(), 100)
    ax.plot(xs, a * xs + b, color=LINHA, linewidth=1.4, zorder=2,
            label="Ajuste linear")


def pontos_metodo(ax, x, y, metodo, rotulo):
    """Pontos de um metodo, com a cor e o marcador fixos desse metodo."""
    ax.scatter(x, y, s=34, color=COR_METODO[metodo], marker=MARCADOR_METODO[metodo],
               edgecolor="white", linewidth=0.6, alpha=0.9, zorder=3, label=rotulo)


def eixo_x_log(ax, marcas=None):
    """Eixo x em escala logaritmica, com rotulos em numeros comuns (10, 100).
    marcas: lista opcional de valores a rotular (ex.: [20, 50, 100, 200])."""
    from matplotlib.ticker import FixedLocator, NullFormatter, ScalarFormatter
    ax.set_xscale("log")
    if marcas is not None:
        ax.xaxis.set_major_locator(FixedLocator(marcas))
    fmt = ScalarFormatter()
    fmt.set_scientific(False)
    ax.xaxis.set_major_formatter(fmt)
    ax.xaxis.set_minor_formatter(NullFormatter())


def linha_metodo(ax, x, y, metodo, rotulo):
    """Linha com marcadores de um metodo (pontos ligados em ordem de x)."""
    ax.plot(x, y, color=COR_METODO[metodo], marker=MARCADOR_METODO[metodo],
            markersize=5, markeredgecolor="white", markeredgewidth=0.6,
            linewidth=1.4, zorder=3, label=rotulo)


def referencia_pli(ax):
    """Linha tracejada em zero, rotulada como a referencia do PLI."""
    ax.axhline(0, color=REFERENCIA, linewidth=1, linestyle="--", zorder=1,
               label=r"PLI ($z_{PLI}$)")


def salva(fig, ax, caminho, legenda="upper left"):
    """Coloca a legenda e salva em PDF (para o LaTeX) e PNG (para conferir)."""
    ax.legend(loc=legenda, frameon=True, framealpha=1, edgecolor="#cccccc")
    fig.savefig(caminho)
    fig.savefig(str(caminho).replace(".pdf", ".png"), dpi=150)
    plt.close(fig)
