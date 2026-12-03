#!/usr/bin/env python3
"""
Gera as figuras da monografia e o material suplementar S1 (resultados por execucao) a partir
dos dados versionados em dados/. Somente leitura
sobre os dados; escreve apenas em monografia/figuras/ e, com --suplementar-s1, no
arquivo indicado.

Procedimentos estatisticos IDENTICOS aos dos scripts de analise do projeto:
- IQR: np.percentile com interpolacao linear (experimentos/analisar_d4b.py);
- Fligner-Killeen: scipy.stats.fligner;
- IC 95% bootstrap percentilico da razao IQR(y)/IQR(x), 10.000 reamostragens,
  seed 20260909 (pre-registro §5.2):
    * H3.1-H3.3 e D0xD3: UM gerador encadeado, na ordem D0D1, D1D2, D2D3, D0D3
      (apresentacao/gerar_apresentacao.py:165-172, removido em 2026-10-30 e
      preservado em `git show 4f2a61d:apresentacao/gerar_apresentacao.py`;
      caderno 2026-09-22);
    * D3xD4, D3xD4b, D0xH3b, D4bxH3b, D3xH3b: gerador NOVO por comparacao
      (experimentos/analisar_d4b.py e analisar_h3b.py);
- IC 95% nao parametrico da mediana pela formula de Le Boudec citada por
  Hoefler e Belli (pre-registro §5): ranks floor((n - z*sqrt(n))/2) e
  ceil((n + z*sqrt(n))/2) + 1, z = 1,96;
- Shapiro-Wilk: scipy.stats.shapiro (diagnostico pre-registrado no §5).

As figuras do capitulo 1 leem tambem apresentacao/imagens/vistas/ (mapas de dispersao por pixel
gerados por apresentacao/escolher_vistas.py) e incluem uma simulacao ilustrativa com seed 0.

Uso:
    python3 gerar_figuras.py [--introducao] [--suplementar-s1 ../suplementar/S1-resultados-por-execucao.md]
"""
import argparse
import gzip
import itertools
import json
import math
import re
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402
from scipy import stats  # noqa: E402

AQUI = Path(__file__).resolve().parent
DADOS = AQUI.parent.parent / "dados"
SEED, B, LIM_H2 = 20260909, 10000, 0.10
ANSI = re.compile(rb"\x1b\[[0-9;]*[A-Za-z]")
PAT = re.compile(rb"(\d+) dupli, (\d+) split, (\d+) prune -> (\d+) splats")
SERIES = ["D0", "D1", "D2", "D3", "D4", "D4b", "H3b", "H3b_placebo"]
ROTULO = {"H3b_placebo": "Placebo"}
REFINE_START, REFINE_EVERY = 500, 100   # simple_trainer.py:42-44 (caderno 2026-10-05)

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.dpi": 200, "figure.dpi": 100})


# ------------------------------------------------------------------ dados
def carregar(serie):
    hashes = {}
    for ln in open(DADOS / serie / "manifest.tsv"):
        c = ln.rstrip("\n").split("\t")
        if c[1:2] == ["splat.ply"]:
            hashes[c[0]] = c[3]
    runs = []
    for rd in sorted((DADOS / serie).glob("run*")):
        ev = json.load(open(rd / "eval.json"))["mean"]
        tr = json.load(open(rd / "train.json"))
        env = json.load(open(rd / "env.json"))
        log = ANSI.sub(b"", next(rd.glob("run*.log")).read_bytes())
        amb = rd / "ambiente.json"
        amb = json.load(open(amb)) if amb.exists() else None
        bd = tr["breakdown"]
        runs.append(dict(
            run=rd.name, idx=int(rd.name[3:]), psnr=ev["psnr"], ssim=ev["ssim"],
            lpa=ev["lpips_alex"], lpv=ev["lpips_vgg"], n=tr["num_splats"], t=tr["time_elapsed"],
            rb=bd.get("RasterizeBackward", [0, float("nan")])[1],
            fo=bd.get("FusedProjectionBackwardOptimizerStep", [0, float("nan")])[1],
            sched=(bd.get("_RasterizeBackwardScheduling_PerSplat", [0, 0])[0],
                   bd.get("_RasterizeBackwardScheduling_Tensor_0_8_8", [0, 0])[0]),
            device=tr.get("device", {}).get("name"), commit=env["vksplat_commit"],
            dirty=env["vksplat_dirty"], kernel=env.get("kernel"),
            boot=(amb or {}).get("boot_id"), libc=((amb or {}).get("pacotes") or {}).get("libc6"),
            mesa=((amb or {}).get("pacotes") or {}).get("mesa-vulkan-drivers"),
            dens=[int(x[3]) for x in PAT.findall(log)], sha=hashes.get(rd.name)))
    return runs


R = {s: carregar(s) for s in SERIES}
P = {s: np.array([r["psnr"] for r in R[s]]) for s in SERIES}
IDX = {s: np.array([r["idx"] for r in R[s]]) for s in SERIES}


# ------------------------------------------------------------ estatistica
def iqr(v):
    return float(np.subtract(*np.percentile(v, [75, 25])))


def mad(v):
    return float(np.median(np.abs(np.asarray(v) - np.median(v))))


def ic_mediana(v, z=1.96):
    x = np.sort(np.asarray(v))
    n = len(x)
    lo = max(math.floor((n - z * math.sqrt(n)) / 2), 1)
    hi = min(math.ceil((n + z * math.sqrt(n)) / 2) + 1, n)
    return lo, hi, float(x[lo - 1]), float(x[hi - 1])


def boot(x, y, rng):
    bs = []
    for _ in range(B):
        ix = iqr(rng.choice(x, len(x)))
        bs.append(iqr(rng.choice(y, len(y))) / ix if ix > 0 else np.nan)
    return np.nanpercentile(bs, [2.5, 97.5])


def comparar(x, y, rng):
    lo, hi = boot(x, y, rng)
    return dict(p=float(stats.fligner(x, y).pvalue), rz=iqr(y) / iqr(x), lo=float(lo), hi=float(hi))


def frac_pares(v):
    pr = list(itertools.combinations(v, 2))
    return sum(abs(a - b) >= LIM_H2 for a, b in pr), len(pr)


# H3.1-H3.3 e D0xD3: gerador encadeado
_rng = np.random.default_rng(SEED)
CMP = {}
for a, b in [("D0", "D1"), ("D1", "D2"), ("D2", "D3"), ("D0", "D3")]:
    CMP[(a, b)] = comparar(P[a], P[b], _rng)
# demais: gerador novo por comparacao
for a, b in [("D3", "D4"), ("D3", "D4b"), ("D0", "H3b"), ("D4b", "H3b"), ("D3", "H3b")]:
    CMP[(a, b)] = comparar(P[a], P[b], np.random.default_rng(SEED))

h2_k, h2_n = frac_pares(P["D0"])
_rng = np.random.default_rng(SEED)
_fr = []
for _ in range(B):
    s = _rng.choice(P["D0"], len(P["D0"]))
    dd = np.abs(s[:, None] - s[None, :])[np.triu_indices(len(s), 1)]
    _fr.append(np.mean(dd >= LIM_H2))
h2_ic = np.percentile(_fr, [2.5, 97.5])


def resumo():
    print("== Descritivas de PSNR (dB): N | mediana | IQR | MAD | min | max | amplitude | IC95 mediana (ranks)")
    for s in SERIES:
        v = P[s]
        lo, hi, a, b = ic_mediana(v)
        print(f"  {s:12s} {len(v):3d} | {np.median(v):.4f} | {iqr(v):.4f} | {mad(v):.4f} | {v.min():.4f} | "
              f"{v.max():.4f} | {np.ptp(v):.4f} | [{a:.4f} ; {b:.4f}] (ranks {lo}-{hi}, largura {b - a:.4f})")
    print("== Descritivas de SSIM e LPIPS: N | mediana | IQR (x1e-4) | amplitude (x1e-4) | valores distintos")
    for k, nome in [("ssim", "SSIM"), ("lpa", "LPIPS-Alex"), ("lpv", "LPIPS-VGG")]:
        for s in SERIES:
            v = np.array([r[k] for r in R[s]])
            print(f"  {nome:10s} {s:12s} {len(v):3d} | {np.median(v):.4f} | {iqr(v) * 1e4:.2f} | "
                  f"{np.ptp(v) * 1e4:.2f} | {len(set(v.tolist()))}")
    print(f"== H2: {h2_k}/{h2_n} = {h2_k / h2_n:.4f}; IC95 bootstrap [{h2_ic[0]:.4f} ; {h2_ic[1]:.4f}]")
    print("== Pares por serie (descritivo, fora do criterio): fracao >= 0,05 dB | fracao >= 0,10 dB | maior diferenca")
    for s in SERIES:
        v = P[s]
        if len(v) < 2:
            continue
        dd = np.array([abs(a - b) for a, b in itertools.combinations(v, 2)])
        print(f"  {s:12s} {len(dd):3d} pares | {np.mean(dd >= 0.05):.3f} | {np.mean(dd >= LIM_H2):.3f} | {dd.max():.4f}")
    print("== Comparacoes (Fligner p | razao IQR(y)/IQR(x) | IC95)")
    for (a, b), c in CMP.items():
        print(f"  {a:>4s} x {b:<4s} p = {c['p']:.3e} | {c['rz']:.3f} | [{c['lo']:.3f} ; {c['hi']:.3f}]")
    print("== Hashes distintos por serie:", {s: (len({r['sha'] for r in R[s]}), len(R[s])) for s in SERIES})
    print("== Shapiro-Wilk (PSNR):")
    for s in SERIES:
        if len(P[s]) >= 3:
            w, p = stats.shapiro(P[s])
            print(f"  {s:12s} W = {w:.4f}, p = {p:.4f}")
    print("== Tempo de treino (s), mediana | IQR; RasterizeBackward (s) mediana; Fused (s) mediana")
    for s in SERIES:
        t = np.array([r["t"] for r in R[s]])
        rb = np.array([r["rb"] for r in R[s]])
        fo = np.array([r["fo"] for r in R[s]])
        print(f"  {s:12s} {np.median(t):.1f} | {iqr(t):.1f} | {np.median(rb):.1f} | {np.median(fo):.1f}")
    print("== Contagens do escalonador (PerSplat, Tensor_0_8_8), min-max:")
    for s in SERIES:
        ps = [r["sched"][0] for r in R[s]]
        ts = [r["sched"][1] for r in R[s]]
        print(f"  {s:12s} {min(ps)}-{max(ps)} | {min(ts)}-{max(ts)}")
    print("== Dispositivo por execucao:", {r["device"] for s in SERIES for r in R[s]})
    print("== Arvore suja em alguma execucao:", any(r["dirty"] for s in SERIES for r in R[s]))


# ---------------------------------------------------------------- figuras
VIRGULA = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))


def virgula(ax, eixos="y"):
    """Separador decimal em virgula (PT-BR) nos eixos lineares indicados."""
    if "x" in eixos:
        ax.xaxis.set_major_formatter(VIRGULA)
    if "y" in eixos:
        ax.yaxis.set_major_formatter(VIRGULA)


def salvar(fig, nome):
    for ext in ("png", "svg"):
        fig.savefig(AQUI / f"{nome}.{ext}", bbox_inches="tight")
    plt.close(fig)


def fig_psnr():
    fig, ax = plt.subplots(figsize=(7.5, 4.0))
    rng = np.random.default_rng(1)          # apenas para o espalhamento horizontal dos pontos
    for i, s in enumerate(SERIES):
        v = P[s]
        x = i + rng.uniform(-0.18, 0.18, len(v))
        ax.scatter(x, v, s=14, color="0.35", zorder=3)
        q1, q3 = np.percentile(v, [25, 75])
        ax.plot([i - 0.28, i + 0.28], [np.median(v)] * 2, color="k", lw=2, zorder=4)
        ax.add_patch(Rectangle((i - 0.28, q1), 0.56, q3 - q1, fill=False, ec="k", lw=1, zorder=4))
    ax.set_xticks(range(len(SERIES)))
    ax.set_xticklabels([f"{ROTULO.get(s, s)}\n(N={len(P[s])})" for s in SERIES])
    ax.set_ylabel("PSNR (dB)")
    y0 = 27.43
    ax.annotate("", xy=(7.55, y0), xytext=(7.55, y0 - 0.10), arrowprops=dict(arrowstyle="<->", lw=1))
    ax.text(7.62, y0 - 0.05, "0,10 dB", va="center", fontsize=8)
    ax.set_xlim(-0.6, 8.1)
    # margem explícita: com a margem automática, os pontos de D4 encostam no eixo
    vmin = min(P[s].min() for s in SERIES)
    vmax = max(max(P[s].max() for s in SERIES), y0)
    ax.set_ylim(vmin - 0.04, vmax + 0.03)
    ax.grid(axis="y", color="0.9")
    virgula(ax, "y")
    salvar(fig, "fig01_psnr_por_serie")


def fig_h2():
    v = P["D0"]
    d = np.array([abs(a - b) for a, b in itertools.combinations(v, 2)])
    fig, ax = plt.subplots(figsize=(6.5, 3.4))
    ax.hist(d, bins=np.arange(0, 0.20, 0.005), color="0.6", ec="0.3")
    ax.axvline(LIM_H2, color="k", ls="--", lw=1.2)
    ax.text(LIM_H2 + 0.002, ax.get_ylim()[1] * 0.9,
            f"limiar de H2 (0,10 dB)\n{h2_k} de {h2_n} pares ≥ limiar", fontsize=8, va="top")
    ax.set_xlabel("|ΔPSNR| entre pares de execuções de D0 (dB)")
    ax.set_ylabel("número de pares")
    virgula(ax, "x")
    salvar(fig, "fig02_h2_pares_d0")


def fig_blocos():
    fig, ax = plt.subplots(figsize=(6.5, 3.4))
    for i, s in enumerate(["D0", "D1", "D2", "D3"]):
        blocos = [iqr(P[s][(IDX[s] >= 10 * b) & (IDX[s] < 10 * b + 10)]) for b in range(3)]
        ax.scatter([i - 0.15, i, i + 0.15], blocos, color="0.4", s=22, zorder=3,
                   label="IQR por bloco de N=10" if i == 0 else None)
        ax.plot([i - 0.3, i + 0.3], [iqr(P[s])] * 2, color="k", lw=2,
                label="IQR com N=30" if i == 0 else None)
    ax.set_xticks(range(4))
    ax.set_xticklabels(["D0", "D1", "D2", "D3"])
    ax.set_ylabel("IQR de PSNR (dB)")
    ax.legend(frameon=False, fontsize=8)
    ax.set_ylim(0, None)
    virgula(ax, "y")
    salvar(fig, "fig03_iqr_blocos")


def fig_razoes():
    itens = [("D0", "D1", "H3.1"), ("D1", "D2", "H3.2"), ("D2", "D3", "H3.3"), ("D0", "D3", "D0→D3"),
             ("D3", "D4", "D3→D4"), ("D3", "D4b", "D3→D4b"), ("D0", "H3b", "H3b × D0"),
             ("D4b", "H3b", "H3b × D4b"), ("D3", "H3b", "H3b × D3")]
    fig, ax = plt.subplots(figsize=(6.8, 4.0))
    for k, (a, b, rot) in enumerate(itens[::-1]):
        c = CMP[(a, b)]
        ax.plot([c["lo"], c["hi"]], [k, k], color="k", lw=1.2)
        ax.scatter([c["rz"]], [k], color="k", s=22, zorder=3)
        ax.text(31, k, f"p = {c['p']:.2g}".replace(".", ","), va="center", fontsize=8)
    ax.axvline(1, color="0.5", ls="--", lw=1)
    ax.set_xscale("log")
    ax.set_xlim(0.02, 30)
    ax.set_yticks(range(len(itens)))
    ax.set_yticklabels([f"{rot}  (IQR {b}/IQR {a})" for a, b, rot in itens[::-1]], fontsize=8)
    ax.set_xlabel("razão de IQR de PSNR, com IC 95% bootstrap (escala log)")
    salvar(fig, "fig04_razoes_iqr")


def spread(serie, filtro=None):
    S = [r["dens"] for r in R[serie] if filtro is None or filtro(r)]
    L = min(map(len, S))
    return np.array([max(s[i] for s in S) - min(s[i] for s in S) for i in range(L)])


def fig_densificacao():
    fig, ax = plt.subplots(figsize=(6.8, 3.4))
    curvas = [("D3", lambda r: r["idx"] >= 20, "D3 (run020–029)", "-"), ("D4", None, "D4", "--"),
              ("D4b", None, "D4b", ":"), ("H3b", None, "H3b", "-.")]
    for s, f, rot, ls in curvas:
        sp = spread(s, f)
        passos = REFINE_START + REFINE_EVERY * (np.arange(len(sp)) + 1)
        ax.plot(passos, sp + 1, ls=ls, color="k", lw=1.1, label=rot)
    ax.set_yscale("log")
    ax.set_xlabel("passo do evento de densificação")
    ax.set_ylabel("amplitude do nº de gaussianas + 1")
    ax.legend(frameon=False, fontsize=8)
    salvar(fig, "fig05_densificacao")


def fig_conica():
    E = np.arange(-160, 140)
    H = np.zeros(E.size)
    for r in range(3):
        with gzip.open(DADOS / "conica" / f"conica_rep0{r}.ndjson.gz", "rt") as f:
            for ln in f:
                x = json.loads(ln)
                if 5000 <= x["step"] < 30000:
                    for k, v in x["comp"]["conic_0"]["hist_exp2"].items():
                        H[int(k) + 160] += v
    frac = H / H.sum()
    m = frac > 0
    fig, ax = plt.subplots(figsize=(7.0, 3.8))
    ax.bar(E[m] - 1, frac[m], width=0.9, color="0.6", ec="0.3", align="edge")  # bin e: [2^(e-1), 2^e)
    linhas = [(-19, r"D4 ($s = 18$): abaixo de $2^{-19}$ vira zero", "--", "0.0"),
              (13, r"D4 ($s = 18$): a partir de $2^{13}$ estoura o acumulador", "-", "0.0"),
              (-31, r"D4b ($s = 30$): abaixo de $2^{-31}$ vira zero", ":", "0.0"),
              (-12, r"D4b ($s = 30$): a partir de $2^{-12}$ satura (indicador)", "-.", "0.0")]
    for xv, txt, ls, cor in linhas:
        ax.axvline(xv, color=cor, ls=ls, lw=1.1, label=txt)
    ax.set_yscale("log")
    ax.set_xlim(-55, 26)
    ax.set_xlabel(r"$\log_2 |g|$ (gradiente acumulado de conic_0 por gaussiana, passos 5.000 a 30.000)")
    ax.set_ylabel("fração dos valores não nulos (log)")
    # legenda fora da área de plotagem, abaixo do rótulo do eixo x
    ax.legend(frameon=False, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2)
    salvar(fig, "fig06_conica_faixa_dinamica")


def fig_qq():
    series = ["D0", "D1", "D2", "D3", "D4", "D4b", "H3b"]
    fig, axs = plt.subplots(2, 4, figsize=(9.5, 4.8))
    for ax, s in zip(axs.flat, series):
        (osm, osr), (sl, ic, _) = stats.probplot(P[s], dist="norm")
        ax.scatter(osm, osr, s=10, color="k")
        ax.plot(osm, sl * np.asarray(osm) + ic, color="0.5", lw=1)
        w, p = stats.shapiro(P[s])
        ax.set_title(f"{s} (N={len(P[s])}); SW p = {p:.2g}".replace(".", ","), fontsize=8)
        ax.tick_params(labelsize=7)
        virgula(ax, "xy")
    axs.flat[-1].axis("off")
    fig.supxlabel("quantis teóricos da normal", fontsize=9)
    fig.supylabel("PSNR (dB)", fontsize=9)
    fig.tight_layout()
    salvar(fig, "fig07_qq_normalidade")


# ------------------------------------------------------------ introducao
VISTAS = AQUI.parent.parent / "apresentacao" / "imagens" / "vistas"   # apresentacao/escolher_vistas.py


def fig_intro_mapa():
    """Vista 'tipica' de escolher_vistas.py: foto e desvio-padrao por pixel entre as execucoes de D0.
    Escreve tambem a miniatura da foto usada pelo esquema do treino (fig_intro_esquema_treino.tex)."""
    from PIL import Image
    from matplotlib.colors import Normalize
    e = json.load(open(VISTAS / "resumo.json"))["escolhidas"]["tipica"]
    v = e["vista"]
    gt, sd = (plt.imread(VISTAS / f"tipica_v{v:02d}_{k}.png") for k in ("gt", "std_D0"))
    Image.open(VISTAS / f"tipica_v{v:02d}_gt.png").convert("RGB").resize((480, 311), Image.Resampling.LANCZOS) \
        .save(AQUI / "fig_intro_miniatura_garden.jpg", quality=90)
    vmax = e["vmax"] / 257                       # PNG de 16 bits -> niveis de 8 bits
    fig, axs = plt.subplots(1, 2, figsize=(7.4, 2.6), gridspec_kw=dict(wspace=0.04))
    for ax, im, tit in zip(axs, (gt, sd), (f"(a) fotografia (vista {v} de 24)",
                                           f"(b) desvio-padrão por pixel entre as {len(P['D0'])} execuções de D0")):
        ax.imshow(im)
        ax.set_title(tit, fontsize=9)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
    cax = axs[1].inset_axes([1.03, 0.0, 0.035, 1.0])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=Normalize(0, vmax), cmap="inferno"), cax=cax)
    cb.set_ticks([0, vmax / 2, vmax], labels=["0", f"{vmax / 2:.0f}", f"≥ {vmax:.0f}"])
    cb.ax.tick_params(labelsize=8)
    cb.set_label("níveis (0 a 255)", fontsize=8)
    fig.savefig(AQUI / "fig_intro_mapa_discordancia.png", bbox_inches="tight", dpi=300)
    plt.close(fig)
    print(f"== mapa: vista {v}, sigma medio D0 = {e['std_media']['D0'] / 257:.2f} niveis, topo da escala = {vmax:.2f}")


def fig_intro_float32():
    f32 = np.float32
    ex_a = f32(f32(f32(2 ** 24) + f32(1)) + f32(1))
    ex_b = f32(f32(2 ** 24) + f32(f32(1) + f32(1)))
    # simulacao ilustrativa, a mesma de apresentacao/gerar_apresentacao_nova.py (seed 0)
    rs = np.random.default_rng(0)
    n, k = 1000, 20
    g = (rs.standard_normal(n) * 1e-6).astype(np.float32)
    q = np.rint(g.astype(np.float64) * 2 ** 40).astype(np.int64)
    sf, si = [], []
    for _ in range(k):
        o = rs.permutation(n)
        acc = f32(0)
        for v in g[o]:
            acc = f32(acc + v)
        sf.append(float(acc))
        si.append(int(np.sum(q[o].astype(np.int32), dtype=np.int32)) * 2.0 ** -40)
    exato = math.fsum(g.astype(np.float64).tolist())
    ulp = float(np.spacing(np.float32(abs(exato))))
    mil = lambda x: f"{int(x):,}".replace(",", ".")
    fig = plt.figure(figsize=(7.0, 3.5))
    gs = fig.add_gridspec(2, 1, height_ratios=[0.75, 2], hspace=0.55)
    ax = fig.add_subplot(gs[0])
    ax.axis("off")
    ax.set_title("(a) os mesmos três números em float32, em duas ordens", fontsize=9, loc="left")
    for y, txt in [(0.68, f"({mil(2 ** 24)} + 1) + 1 = {mil(ex_a)}"), (0.18, f"{mil(2 ** 24)} + (1 + 1) = {mil(ex_b)}")]:
        ax.text(0.5, y, txt, family="monospace", fontsize=10, ha="center", va="center", transform=ax.transAxes)
    ax = fig.add_subplot(gs[1])
    contagem = {}
    for y, vals, nome in [(1, sf, "float32"), (0, si, "inteiro em ponto fixo")]:
        mult = {}
        for v in vals:
            x = round((v - exato) / ulp, 6)
            mult[x] = mult.get(x, 0) + 1
        contagem[nome] = len(mult)
        for x, m in mult.items():
            if m <= 4:                                   # repetições empilhadas
                ax.scatter([x] * m, y + 0.15 * np.arange(m), s=16, color="0.3", zorder=3)
            else:
                ax.scatter([x], [y], s=16, color="0.3", zorder=3)
                ax.text(x + 0.5, y, f"× {m}", va="center", fontsize=8)
        ax.text(max(mult) + (3.5 if len(mult) == 1 else 0.8), y,
                f"{len(mult)} resultado{'s' if len(mult) > 1 else ''} distinto"
                f"{'s' if len(mult) > 1 else ''} em {k} ordens", va="center", fontsize=8)
    ax.set_yticks([1, 0])
    ax.set_yticklabels(["float32", "inteiro em\nponto fixo"], fontsize=8)
    ax.set_ylim(-0.5, 1.75)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(ax.get_xlim()[0], ax.get_xlim()[1] + 5)
    ax.set_title(f"(b) soma de {mil(n)} parcelas em {k} ordens diferentes", fontsize=9, loc="left")
    ax.set_xlabel("resultado − soma exata, em unidades na última casa (ULP) do float32")
    ax.grid(axis="x", color="0.9")
    virgula(ax, "x")
    salvar(fig, "fig_intro_float32")
    print(f"== float32: {ex_a} vs {ex_b}; simulacao: {contagem} (ULP = {ulp:.3e})")


# ------------------------------------------------------------- apendice B
def br(x, nd=4):
    return f"{x:.{nd}f}".replace(".", ",")


def milhar(n):
    return f"{n:,}".replace(",", ".")


def estrato(r):
    """Estrato de ambiente: A/B sem ambiente.json (kernel do env.json); C/D/E pelo boot_id."""
    if r["boot"] is None:
        return {"7.0.0-30-generic": "A", "7.0.0-31-generic": "B"}.get(r["kernel"], "?")
    return {"1a08d41c": "C", "8d0e782c": "D", "d6ccf370": "E"}.get(r["boot"][:8], "?")


def suplementar_s1(caminho):
    linhas = [
        "# MATERIAL SUPLEMENTAR S1 – RESULTADOS POR EXECUÇÃO",
        "",
        "Este material foi gerado por `monografia/figuras/gerar_figuras.py` a partir dos arquivos "
        "`eval.json`, `train.json`, `env.json`, `ambiente.json` e `manifest.tsv` de cada execução em "
        "`dados/`. PSNR, SSIM e LPIPS são médias sobre as 24 imagens de validação, em precisão total do "
        "`eval.json`, arredondadas aqui a quatro casas. O LPIPS-VGG está sob a convenção de "
        "normalização herdada do pipeline do 3DGS (`normalize=False` sobre imagens em [0, 1]); o "
        "LPIPS-Alex, sob a convenção pretendida (`normalize=True`). O hash é o prefixo de 12 "
        "caracteres do SHA-256 do `splat.ply`; o valor completo está no `manifest.tsv` da série.",
        "",
        "A coluna Estrato identifica o ambiente de software de cada execução: A, kernel "
        "`7.0.0-30-generic` (sem `ambiente.json`; `libc6` 2.39-0ubuntu8.8 segundo o histórico de pacotes "
        "registrado no caderno de campo em 2026-09-21); B, kernel `7.0.0-31-generic`, mesmo `libc6` de A "
        "(sem `ambiente.json`); C, kernel `-31`, boot `1a08d41c`, `libc6` 2.39-0ubuntu8.9; D, boot "
        "`8d0e782c`; E, boot `d6ccf370`. Em C, D e E o kernel, o `libc6` e o Mesa (`mesa-vulkan-drivers` "
        "25.2.8-0ubuntu0.24.04.2) são os mesmos; mudam o boot e a data. O Mesa foi o mesmo em todas as "
        "execuções (material suplementar S3).",
        "",
    ]
    nt = 1
    for s in SERIES:
        rot = ROTULO.get(s, s)
        commits = sorted({r["commit"][:10] for r in R[s]})
        linhas += [f"Tabela S1.{nt} – Resultados por execução da série {rot}", ""]
        linhas += ["| Execução | Estrato | PSNR (dB) | SSIM | LPIPS-Alex | LPIPS-VGG | Gaussianas | Tempo (s) | Hash |",
                   "|---|---|---|---|---|---|---|---|---|"]
        for r in R[s]:
            linhas.append(f"| {r['run']} | {estrato(r)} | {br(r['psnr'])} | {br(r['ssim'])} | {br(r['lpa'])} | "
                          f"{br(r['lpv'])} | {milhar(r['n'])} | {br(r['t'], 1)} | `{r['sha'][:12]}` |")
        linhas += ["", f"Fonte: elaborado pelo autor (2026), a partir de `dados/{s}/`. Commit do fork em todas as "
                   f"execuções da série: `{', '.join(commits)}`.", ""]
        nt += 1
    Path(caminho).write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("material suplementar S1 escrito em", caminho)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--suplementar-s1")
    ap.add_argument("--introducao", action="store_true", help="gera só as figuras da introdução")
    a = ap.parse_args()
    fig_intro_mapa()
    fig_intro_float32()
    if a.introducao:
        raise SystemExit
    resumo()
    fig_psnr()
    fig_h2()
    fig_blocos()
    fig_razoes()
    fig_densificacao()
    fig_conica()
    fig_qq()
    if a.suplementar_s1:
        suplementar_s1(a.suplementar_s1)
