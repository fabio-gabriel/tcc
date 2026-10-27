#!/usr/bin/env python3
"""
Gera a apresentacao para o Prof. Gilvan e o documento de notas, a partir dos
dados versionados em pivo-reprodutibilidade-3dgs/dados/.

Regras do gerador:
- todo numero que vem de dados e calculado aqui (funcao `c`);
- numero que so existe em documento versionado (pre-registro, PLANO) entra por
  `doc`, com a secao de origem;
- numero que so existe no caderno de campo (saida de terminal colada, projecao)
  entra por `cad` e aparece no slide com o sinal de adaga;
- cada numero usado fica registrado e e listado nas notas, com a fonte.

Uso:   python3 apresentacao/gerar_apresentacao.py [--data AAAA-MM-DD]
       --data e a data da reuniao; sem ela, a contagem de dias parte da data
       de geracao, e o slide diz isso.
Saida: apresentacao/apresentacao-gilvan.html  (slides: setas, espaco ou clique;
       ?todos mostra todos os slides empilhados)
       apresentacao/notas-gilvan.html         (ressalvas completas e fontes)
"""
import argparse, datetime as dt, html, itertools, json, math, re
from pathlib import Path
import numpy as np
from scipy.stats import chi2, fligner, shapiro
import gzip, subprocess

ap = argparse.ArgumentParser()
ap.add_argument("--data", help="data da reuniao, AAAA-MM-DD")
ap.add_argument("--reduzida", action="store_true", help="versao reduzida, em arquivos proprios (nao toca nos completos)")
ARGS = ap.parse_args()

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
DADOS = RAIZ / "pivo-reprodutibilidade-3dgs" / "dados"
SUFIXO = "-reduzida" if ARGS.reduzida else ""
SAIDA = AQUI / f"apresentacao-gilvan{SUFIXO}.html"
SAIDA_NOTAS = AQUI / f"notas-gilvan{SUFIXO}.html"
DEG = ["D0", "D1", "D2", "D3", "D4"]
SEED = 20260909          # pre-registro §5.2 e caderno 2026-09-22
B = 10000                # reamostragens bootstrap, pre-registro §5.2
LIM_H2 = 0.10            # dB, pre-registro §6

# ======================================================= registro de numeros
REG, _SL = [], [0]
F_CAD = "caderno de campo"

def _r(txt, rot, fonte, tipo):
    REG.append(dict(slide=_SL[0], valor=txt, rotulo=rot, fonte=fonte, tipo=tipo))
    return txt

def c(txt, rot, fonte):
    """numero calculado aqui a partir do arquivo citado"""
    return _r(txt, rot, fonte, "calculado")

def doc(txt, rot, fonte):
    """numero que existe so em documento versionado"""
    return _r(txt, rot, fonte, "documento")

def cad(txt, rot, fonte):
    """numero que so existe no caderno de campo: leva adaga no slide"""
    _r(txt, rot, fonte, "caderno")
    return txt + '<sup class="dag">†</sup>'

# ============================================================== formatacao
SUP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")

def br(x, nd=2):
    s = f"{abs(x):,.{nd}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("−" if x < 0 and float(s.replace(".", "").replace(",", ".")) != 0 else "") + s

def ib(x):
    return br(x, 0)

def sci(x, nd=1):
    e = math.floor(math.log10(abs(x)))
    m = x / 10 ** e
    if round(m, nd) >= 10:
        m, e = m / 10, e + 1
    return f"{br(m, nd)}·10{str(e).translate(SUP)}"

def pct(x, nd=1):
    return br(100 * x, nd) + "%"

def faixa_pct(xs, rot, fonte):
    a, b = pct(min(xs), 0), pct(max(xs), 0)
    return c(a if a == b else f"{a} a {b}", rot, fonte)

def dm(d):
    return f"{d.day:02d}/{['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'][d.month-1]}"

esc = lambda s: html.escape(s, quote=False)

# =================================================================== dados
ANSI = re.compile(rb"\x1b\[[0-9;]*[A-Za-z]")
PAT = re.compile(rb"(\d+) dupli, (\d+) split, (\d+) prune -> (\d+) splats")
TS = re.compile(r"/(\d{8}_\d{6})_garden/")

def carregar(deg):
    runs = []
    for rd in sorted((DADOS / deg).glob("run*")):
        ev = json.load(open(rd / "eval.json"))
        tr = json.load(open(rd / "train.json"))
        env = json.load(open(rd / "env.json"))
        log = ANSI.sub(b"", next(rd.glob("run*.log")).read_bytes())
        amb = rd / "ambiente.json"
        m = TS.search(ev["images"][0]["im_render"])
        runs.append(dict(
            idx=int(rd.name[3:]), psnr=ev["mean"]["psnr"], ssim=ev["mean"]["ssim"],
            lpa=ev["mean"]["lpips_alex"], n=tr["num_splats"], t=tr["time_elapsed"],
            dens=[int(x[3]) for x in PAT.findall(log)],
            commit=env["vksplat_commit"], dirty=env["vksplat_dirty"], dev=env["train_device"],
            gpu=b"(RADV GFX1201) - VIABLE" in log, dev0=b"Using device [0]" in log,
            emul=b"USE_EMULATED" in log,
            amb=json.load(open(amb)) if amb.exists() else None,
            inicio=m.group(1) if m else None))
    hashes = [l.split("\t")[3] for l in open(DADOS / deg / "manifest.tsv")
              if l.split("\t")[1:2] == ["splat.ply"]]
    return runs, hashes

R, H = {}, {}
for d in DEG:
    R[d], H[d] = carregar(d)
arr = lambda d, k: np.array([r[k] for r in R[d]], float)
P = {d: arr(d, "psnr") for d in DEG}
NS = {d: arr(d, "n") for d in DEG}
T = {d: arr(d, "t") for d in DEG}
SS = {d: arr(d, "ssim") for d in DEG}
LA = {d: arr(d, "lpa") for d in DEG}
IDX = {d: np.array([r["idx"] for r in R[d]]) for d in DEG}
iqr = lambda v: float(np.subtract(*np.percentile(v, [75, 25])))
med = lambda v: float(np.median(v))

def boot(x, y, rng):
    """IC 95% percentilico da razao IQR(y)/IQR(x), pre-registro §5.2"""
    bs = []
    for _ in range(B):
        ix = iqr(rng.choice(x, len(x)))
        bs.append(iqr(rng.choice(y, len(y))) / ix if ix > 0 else np.nan)
    return np.nanpercentile(bs, [2.5, 97.5])

def frac_pares(x):
    pr = list(itertools.combinations(x, 2))
    k = sum(abs(a - b) >= LIM_H2 for a, b in pr)
    return k, len(pr)

# ---- H1
h_all = [h for d in DEG for h in H[d]]
n_exec, n_dist = len(h_all), len(set(h_all))
h1_d0 = (len(set(H["D0"])), len(H["D0"]))
h_d4 = (len(set(H["D4"])), len(H["D4"]))
assert n_exec == sum(len(R[d]) for d in DEG)

# ---- H2
h2_k, h2_n = frac_pares(P["D0"])
h2_frac = h2_k / h2_n
h2_por_n = {n: (lambda kn: kn[0] / kn[1])(frac_pares(P["D0"][IDX["D0"] < n])) for n in (10, 20)}
h2_bloco = [(lambda kn: kn[0] / kn[1])(frac_pares(P["D0"][(IDX["D0"] >= 10 * b) & (IDX["D0"] < 10 * b + 10)])) for b in range(3)]
h2_bloco_d2 = [(lambda kn: kn[0] / kn[1])(frac_pares(P["D2"][(IDX["D2"] >= 10 * b) & (IDX["D2"] < 10 * b + 10)])) for b in range(3)]
_rng = np.random.default_rng(SEED)
_fr = []
for _ in range(B):
    s = _rng.choice(P["D0"], len(P["D0"]))
    dd = np.abs(s[:, None] - s[None, :])[np.triu_indices(len(s), 1)]
    _fr.append(np.mean(dd >= LIM_H2))
h2_ic = np.percentile(_fr, [2.5, 97.5])
ampl_d0, iqr_d0 = float(np.ptp(P["D0"])), iqr(P["D0"])

# ---- H3.1-H3.3 (um RNG encadeado na ordem abaixo, como no caderno de 2026-09-22)
_rng = np.random.default_rng(SEED)
H3 = []
for a, b in [("D0", "D1"), ("D1", "D2"), ("D2", "D3"), ("D0", "D3")]:
    p = fligner(P[a], P[b]).pvalue
    rz = iqr(P[b]) / iqr(P[a])
    lo, hi = boot(P[a], P[b], _rng)
    H3.append(dict(a=a, b=b, p=p, rz=rz, lo=lo, hi=hi, ok=(p < 0.05 and hi < 1)))
p_global = fligner(*[P[d] for d in DEG[:4]]).pvalue
p_n20 = fligner(P["D0"][IDX["D0"] < 20], P["D3"][IDX["D3"] < 20]).pvalue
rz_n20 = iqr(P["D3"][IDX["D3"] < 20]) / iqr(P["D0"][IDX["D0"] < 20])
IQB = {d: [iqr(P[d][(IDX[d] >= 10 * b) & (IDX[d] < 10 * b + 10)]) for b in range(3)] for d in DEG[:4]}
var_d3 = max(IQB["D3"]) / min(IQB["D3"])

# ---- D3 -> D4
p34 = fligner(P["D3"], P["D4"]).pvalue
rz34 = iqr(P["D4"]) / iqr(P["D3"])
lo34, hi34 = boot(P["D3"], P["D4"], np.random.default_rng(SEED))
d3s = IDX["D3"] >= 20
p34s = fligner(P["D3"][d3s], P["D4"]).pvalue
rz34s = iqr(P["D4"]) / iqr(P["D3"][d3s])
lo34s, hi34s = boot(P["D3"][d3s], P["D4"], np.random.default_rng(SEED))
p34n = fligner(NS["D3"], NS["D4"]).pvalue
rz34n = iqr(NS["D4"]) / iqr(NS["D3"])
lo34n, hi34n = boot(NS["D3"], NS["D4"], np.random.default_rng(SEED))
dq = med(P["D4"]) - med(P["D3"])
dt_pct = med(T["D4"]) / med(T["D3"]) - 1
morton_pct = med(T["D3"]) / med(T["D2"]) - 1
run_max_d4 = R["D4"][int(np.argmax(P["D4"]))]["idx"]
P4_sem_max = np.sort(P["D4"])[:-1]

# ---- gradientes medidos em D3 (dados/gradientes/), escala do §11.2
G = [json.load(open(DADOS / f"gradientes/gradientes_rep0{i}.json")) for i in range(3)]
G_STEPS = [r["step"] for r in G[0]["registros"]]
CON = ["conic_0", "conic_1", "conic_2"]

def gmax(comp, cond):
    return max(r["componentes"][comp]["max_abs"] for g in G for r in g["registros"] if cond(r["step"]))

S_ESC = {k: math.floor(math.log2(2 ** 30 / gmax(k, lambda s: True))) for k in CON}
P99Q = {k: {r["step"]: max(g["registros"][j]["componentes"][k]["p99_abs"] for g in G) * 2 ** S_ESC[k]
            for j, r in enumerate(G[0]["registros"])} for k in CON}

def desde_abaixo_de_1(k):
    passos = [s for s in G_STEPS if s >= 1000]
    for s in passos:
        if all(P99Q[k][t] < 1 for t in passos if t >= s):
            return s

P99_DESDE = {k: desde_abaixo_de_1(k) for k in CON}
P99_REGIME = {k: [P99Q[k][s] for s in G_STEPS if s >= P99_DESDE[k]] for k in CON}
MAX_ESP_5000 = {k: gmax(k, lambda s: s >= 5000) for k in CON}
S_REGIME = {k: math.floor(math.log2(2 ** 30 / MAX_ESP_5000[k])) for k in CON}
L_ACC = 2147483520.0                                   # pre-registro §11.2
CAPAC = {k: L_ACC / 2 ** S_REGIME[k] for k in CON}
MAX_ESP_10K = {k: max(r["componentes"][k]["max_abs"] for g in G for r in g["registros"] if r["step"] in (10000, 12500)) for k in CON}
# saida de terminal do modo --custo de medir_conica_d4b.py, 50 amostras 10.010-10.500,
# colada no caderno em 2026-10-15; nao ha arquivo em dados/
CUSTO_DENSO = {"conic_0": 35.3, "conic_1": 51.6, "conic_2": 20.9}
RAZ_DENSO = {k: CUSTO_DENSO[k] / MAX_ESP_10K[k] for k in CON}

# ---- diagnostico dos .ply de D4
DPLY = json.load(open(DADOS / "D4/diagnostico_ply.json"))
pares_ply = DPLY["pares"]
mesmo_ms = sum(p["mesmo_multiconjunto"] for p in pares_ply.values())
ident_b = sum(p["identicos_byte_a_byte"] for p in pares_ply.values())
iguais_n = {k: p for k, p in pares_ply.items() if "fracao_gaussianas_diferentes" in p}
fr_gauss = [p["fracao_gaussianas_diferentes"] for p in iguais_n.values()]

def frac_prop(p, pref):
    ks = [k for k in DPLY["propriedades"] if k.startswith(pref)]
    return sum(p["valores_diferentes_por_propriedade"][k] for k in ks) / (len(ks) * p["n_b"])

fr_pos = [frac_prop(p, ("x", "y", "z")) for p in iguais_n.values()]
fr_esc = [frac_prop(p, "scale_") for p in iguais_n.values()]
fr_rot = [frac_prop(p, "rot_") for p in iguais_n.values()]

# ---- densificacao (bloco de N=10 do mesmo estrato em D0-D3; todas em D4)
REFINE_START, REFINE_EVERY = 500, 100                  # simple_trainer.py:42-44 (caderno 2026-10-05)
passo_ev = lambda i: REFINE_START + REFINE_EVERY * (i + 1)

def bloco(d):
    return [r for r in R[d] if d not in ("D0", "D1", "D2", "D3") or r["idx"] >= 20]

def spread(d):
    S = [r["dens"] for r in bloco(d)]
    L = min(map(len, S))
    return [max(s[i] for s in S) - min(s[i] for s in S) for i in range(L)]

SP = {d: spread(d) for d in DEG}
onset = {d: next((i for i, v in enumerate(SP[d]) if v > 0), None) for d in DEG}
n_ev = len(SP["D4"])
grupo_d4 = max(sum(1 for r in R["D4"] if r["dens"] == s["dens"]) for s in R["D4"])
seq_d4 = len({tuple(r["dens"]) for r in R["D4"]})

# ---- rastreamento de D4
def comparar_traj(fa, fb):
    A = json.load(open(DADOS / fa))["registros"]
    Bm = {r["step"]: r for r in json.load(open(DADOS / fb))["registros"]}
    ultimo, nbuf = None, sum(len(v) for k, v in A[0].items() if k != "step")
    for r in A:
        rb = Bm.get(r["step"])
        if rb is None:
            continue
        dif = [(e, b) for e in r if e != "step" for b, v in r[e].items()
               if rb[e].get(b) is None or v["h"] != rb[e][b]["h"] or v["shape"] != rb[e][b]["shape"]]
        if dif:
            com_conteudo = sum(1 for e in r if e != "step" for v in r[e].values() if np.prod(v["shape"]) > 0)
            return dict(ultimo=ultimo, primeiro=r["step"], dif=dif, amostras=len(A), nbuf=nbuf,
                        com_conteudo=com_conteudo, estagios=[e for e in r if e != "step"])
        ultimo = r["step"]
    return dict(ultimo=ultimo, primeiro=None, dif=[], amostras=len(A), nbuf=nbuf)

TR_L = comparar_traj("D4/trajetoria_rep00.json", "D4/trajetoria_rep01.json")
TR_D = comparar_traj("D4/trajetoria_denso_rep00.json", "D4/trajetoria_denso_rep01.json")
REFINE_STOP = 15000                                   # gs_trainer.cpp / simple_trainer.py (caderno 2026-10-05)
ultima_dens = passo_ev(n_ev - 1)

# ---- teste de estagios
EST = {k: json.load(open(DADOS / f"estagios/estagios_{k}.json")) for k in ("D3", "D4", "D4_fase2", "D4_captura")}
BUF = ["pixel_state", "n_contributors", "v_pixel_state", "v_xy_vs", "v_inv_cov_vs_opacity", "v_rgb"]
BWD = ["v_xy_vs", "v_inv_cov_vs_opacity", "v_rgb"]
FWD = ["pixel_state", "n_contributors", "v_pixel_state"]

def resumo_fase1(k):
    e = EST[k]
    kk, pts = e["meta"]["k"], e["resultados"]
    reps = kk * len(pts)
    bwd_dist = min(sum(r["buffers"][b]["distintos"] for r in pts) for b in BWD)
    fwd_max = max(r["buffers"][b]["distintos"] for r in pts for b in FWD)
    eventos = sum(max(kk - max(r["buffers"][b]["multiplicidades"]) for b in BUF) for r in pts)
    lim = pts[0]["buffers"]["pixel_state"]["limite_sup_95"]
    return dict(k=kk, npts=len(pts), reps=reps, bwd_dist=bwd_dist, fwd_max=fwd_max, eventos=eventos, lim=lim,
                pontos=[r["step"] for r in pts])

F1 = {k: resumo_fase1(k) for k in ("D3", "D4")}
ler_frac = []
for k in ("D3", "D4"):
    for r in EST[k]["resultados"]:
        if r["num_splats"] > 5e6:
            ler_frac.append(np.median(r["tempo"]["leitura_hash_s"]) / np.median(r["tempo"]["rep_s"]))
img_iguais = [r["image_idx"] for r in EST["D3"]["resultados"]] == [r["image_idx"] for r in EST["D4"]["resultados"]]
recomp = [(dt.datetime.fromisoformat(e["meta"]["inicio"]) - dt.datetime.fromisoformat(e["meta"]["modulo_mtime"])).total_seconds()
          for e in EST.values()]

def linhas_d4(k):
    out = []
    for r in EST[k]["resultados"]:
        kk = EST[k]["meta"]["k"]
        ev = sum(kk - max(r["buffers"][b]["multiplicidades"]) for b in BUF)
        bufs_ev = [b for b in BUF if r["buffers"][b]["distintos"] > 1]
        out.append(dict(step=r["step"], k=kk, ev=ev, bufs=bufs_ev,
                        mult=r["buffers"][bufs_ev[0]]["multiplicidades"] if bufs_ev else None,
                        lim=r["buffers"]["pixel_state"]["limite_sup_95"], n=r["num_splats"]))
    return out

F2, CAP = linhas_d4("D4_fase2"), linhas_d4("D4_captura")
reps_d4 = F1["D4"]["reps"] + sum(x["k"] for x in F2 + CAP)
ev_d4 = F1["D4"]["eventos"] + sum(x["ev"] for x in F2 + CAP)

def poisson_ic(k, n):
    lo = chi2.ppf(0.025, 2 * k) / 2 / n if k > 0 else 0.0
    return lo, chi2.ppf(0.975, 2 * k + 2) / 2 / n

ic_tot = poisson_ic(ev_d4, reps_d4)
n_fim_f1 = EST["D4"]["resultados"][-1]["num_splats"]
n_modal_d4 = max(set(NS["D4"]), key=list(NS["D4"]).count)
n_inst = [F2[-1]["n"], CAP[-1]["n"]]

# ---- integridade
INT = {d: dict(n=len(R[d]), commits={r["commit"] for r in R[d]}, limpos=sum(r["dirty"] == "" for r in R[d]),
               dev0=sum(r["dev"] == 0 and r["dev0"] for r in R[d]), gpu=sum(r["gpu"] for r in R[d]),
               emul=sum(r["emul"] for r in R[d])) for d in DEG}
AMB = [r["amb"] for d in DEG for r in R[d] if r["amb"]]
mesa_v = {a["pacotes"]["mesa-vulkan-drivers"] for a in AMB}
libc_v = {a["pacotes"]["libc6"] for a in AMB}
T0 = json.load(open(DADOS / "toolchain/reproducao.json"))
VER = json.load(open(DADOS / "toolchain/verificacao_d4.json"))
inicio_d0 = min(r["inicio"] for r in R["D0"] if r["inicio"])

# ---- séries novas (caderno 2026-10-15 a 2026-10-18): D4b, H3b e o controle placebo
EXTRA = ["D4b", "H3b", "H3b_placebo"]
for _d in EXTRA:
    R[_d], H[_d] = carregar(_d)
    P[_d], NS[_d], T[_d], SS[_d], LA[_d] = (arr(_d, k) for k in ("psnr", "n", "t", "ssim", "lpa"))
    IDX[_d] = np.array([r["idx"] for r in R[_d]])
TODAS = DEG + EXTRA
h_tot = [h for d in TODAS for h in H[d]]
n_exec_tot, n_dist_tot = len(h_tot), len(set(h_tot))
INT = {d: dict(n=len(R[d]), commits={r["commit"] for r in R[d]}, limpos=sum(r["dirty"] == "" for r in R[d]),
               dev0=sum(r["dev"] == 0 and r["dev0"] for r in R[d]), gpu=sum(r["gpu"] for r in R[d]),
               emul=sum(r["emul"] for r in R[d])) for d in TODAS}
AMB = [r["amb"] for d in TODAS for r in R[d] if r["amb"]]
mesa_v = {a["pacotes"]["mesa-vulkan-drivers"] for a in AMB}
libc_v = {a["pacotes"]["libc6"] for a in AMB}
VER4B = json.load(open(DADOS / "toolchain/verificacao_d4b.json"))

def s52(x, y):
    """procedimento do §5.2: Fligner, razão IQR(y)/IQR(x), IC com gerador novo de seed 20260909"""
    lo, hi = boot(x, y, np.random.default_rng(SEED))
    return dict(p=fligner(x, y).pvalue, rz=iqr(y) / iqr(x), lo=lo, hi=hi)

S4B = s52(P["D3"], P["D4b"])
S4B_EST = s52(P["D3"][d3s], P["D4b"])
q4b = med(P["D4b"]) - med(P["D3"])
ganho_4b = med(P["D4b"]) - med(P["D4"])
rec_4b = ganho_4b / (med(P["D3"]) - med(P["D4"]))
dt_4b = med(T["D4b"]) / med(T["D3"]) - 1
seqs = lambda d: {tuple(r["dens"]) for r in R[d]}
n_vals = lambda d: sorted({int(x) for x in NS[d]})
SP["D4b"] = spread("D4b")
onset["D4b"] = next((i for i, v in enumerate(SP["D4b"]) if v > 0), None)

H3P = s52(P["D0"], P["H3b"])                 # primário: refutada se p < 0,05 e IC sup < 1
h3_refutada = H3P["p"] < 0.05 and H3P["hi"] < 1
H3S = s52(P["D4b"], P["H3b"])                # secundário: aumento se p < 0,05 e IC inf > 1
h3_aumento = H3S["p"] < 0.05 and H3S["lo"] > 1
H3C = s52(P["D3"], P["H3b"])                 # contexto
SP["H3b"] = spread("H3b")
ev_h3b = next((i for i, v in enumerate(SP["H3b"]) if v > 0), None)
ref_seq, ref_n = R["D4b"][0]["dens"], R["D4b"][0]["n"]
plac_ok = [r["dens"] == ref_seq and r["n"] == ref_n for r in R["H3b_placebo"]]
env_h3 = lambda d: [json.load(open(DADOS / d / f"run{r['idx']:03d}" / "env.json"))["h3b"] for r in R[d]]
ENV_H3B, ENV_PLAC = env_h3("H3b"), env_h3("H3b_placebo")
gauss_h3b = [int(e["gaussiana"]) for e in ENV_H3B]
perm_ok = gauss_h3b == [int(x) for x in np.random.default_rng(20261016).permutation(int(ENV_H3B[0]["n_inicial"]))[:len(gauss_h3b)]]
bit_ok = all(int(e["uint32_diferentes_apos_releitura"]) == 1 and str(e["verificado"]) == "True" for e in ENV_H3B)
plac_bit_ok = all(int(e["uint32_diferentes_apos_releitura"]) == 0 and str(e["verificado"]) == "True" for e in ENV_PLAC)
sha_ini_unico = len({e["sha256_xyz_inicial"] for e in ENV_H3B + ENV_PLAC}) == 1

# ---- medição densa da cônica em D3 (dados/conica/), regras de experimentos/analisar_conica_d4b.py
CONICA = []
for _i in range(3):
    with gzip.open(DADOS / f"conica/conica_rep0{_i}.ndjson.gz", "rt") as _f:
        CONICA.append([json.loads(_l) for _l in _f])
_TC = [x for rr in CONICA for x in rr]
EB = np.arange(-160, 140)
FAIXAS = [(0, 1000), (1000, 3051), (3051, 5000), (5000, 15051), (15051, 30000)]
S_D4 = {"conic_0": 18, "conic_1": 18, "conic_2": 20}          # pre-registro §11.2
S_D4B = 30                                                      # pre-registro §11.12.3

def hist_c(c, a, b):
    sel = [x for x in _TC if a <= x["step"] < b]
    Hm = np.zeros((len(sel), EB.size), np.int64)
    for i, x in enumerate(sel):
        for k, v in x["comp"][c]["hist_exp2"].items():
            Hm[i, int(k) + 160] = v
    return Hm

_frac_m = lambda Hm, m: Hm[:, m].sum() / Hm.sum()
zera = lambda Hm, s_: _frac_m(Hm, EB <= -(s_ + 1))
estouro_passos = lambda Hm, s_: float(np.mean(Hm[:, EB >= 32 - s_].sum(axis=1) > 0))
ZER4, ZER4B, EST4 = {}, {}, {}
for _c in CON:
    for _a, _b in FAIXAS:
        _H = hist_c(_c, _a, _b)
        ZER4[_c, _a], ZER4B[_c, _a], EST4[_c, _a] = zera(_H, S_D4[_c]), zera(_H, S_D4B), estouro_passos(_H, S_D4[_c])
    _H = hist_c(_c, 3051, 30000)
    ZER4[_c, "reg"], ZER4B[_c, "reg"] = zera(_H, S_D4[_c]), zera(_H, S_D4B)
del _H
zer4_desde_1000 = [ZER4[c_, a_] for c_ in CON for a_, _ in FAIXAS if a_ >= 1000]
est4_ate_3050 = [EST4[c_, a_] for c_ in CON for a_, _ in FAIXAS if a_ < 3051]
zer4b_reg = [ZER4B[c_, "reg"] for c_ in CON]
zer4_reg = [ZER4[c_, "reg"] for c_ in CON]
_h = hist_c("conic_0", 5000, 30000).sum(axis=0)
_cum = np.cumsum(_h) / _h.sum()
EXP_Q = {q: int(EB[np.searchsorted(_cum, q)]) - 1 for q in (0.1, 0.5, 0.9, 0.99)}   # |g| ~ 2^(e-1)
MAX_C0 = max(x["comp"]["conic_0"]["max_abs"] or 0.0 for x in _TC)
EXP_MAX = round(math.log2(MAX_C0))
_opa = np.array([x["comp"]["opacity"]["max_abs"] or 0.0 for x in _TC])
CAP_OPA = 2.0 ** (31 - 34)
opa_acima, opa_tot, opa_max = int((_opa >= CAP_OPA).sum()), int(_opa.size), float(_opa.max())

# ---- diagnóstico pareado dos .ply (dados/diag_pareado/)
DPAR = {k: json.load(open(DADOS / f"diag_pareado/{k}.json")) for k in ("D3", "D4", "D4b")}
fpar = {k: float(np.median([p_["fracao_pareada_ref"] for p_ in DPAR[k]["pares"].values()])) for k in DPAR}

def estrita(k, pref):
    out = []
    for p_ in DPAR[k]["pares"].values():
        e = p_.get("estrita_por_indice") or {}
        vd = e.get("valores_diferentes_por_propriedade")
        if vd:
            ks = [x for x in vd if x.startswith(pref)]
            out.append(sum(vd[x] for x in ks) / (len(ks) * e["n_b"]))
    return out

def ulp_med(k):
    out = []
    for p_ in DPAR[k]["pares"].values():
        hh = (p_.get("estrita_por_indice") or {}).get("histograma_log2_ulp")
        if hh:
            ks = sorted(hh, key=lambda x: int(x.split("^")[1]))
            cum = np.cumsum([hh[x] for x in ks]) / sum(hh.values())
            out.append(int(ks[int(np.searchsorted(cum, 0.5))].split("^")[1]))
    return int(np.median(out))

dif_er = {k: float(np.median(estrita(k, "scale_") + estrita(k, "rot_"))) for k in ("D4", "D4b")}
fr_gauss_dif = {k: float(np.median([p_["estrita_por_indice"]["fracao_gaussianas_diferentes"] for p_ in DPAR[k]["pares"].values()
                                     if (p_.get("estrita_por_indice") or {}).get("fracao_gaussianas_diferentes") is not None])) for k in ("D4", "D4b")}
ULP = {k: ulp_med(k) for k in ("D4", "D4b")}

# ---- conferência do protocolo: regra de parada (§5.1), normalidade, datas do git
def lb_larg(x):
    n = len(x); s_ = np.sort(x); z = 1.959963985
    lo = max(1, math.floor((n - z * math.sqrt(n)) / 2)); hi = min(n, math.ceil((n + z * math.sqrt(n)) / 2) + 1)
    return float(s_[hi - 1] - s_[lo - 1])

LARG_ALVO = 0.02                                                 # pre-registro §5.1
LB = {d: lb_larg(P[d]) for d in DEG + ["D4b"]}
SW4 = shapiro(P["D4"])

def git_quando(ref):
    try:
        out = subprocess.run(["git", "-C", str(RAIZ), "show", "-s", "--format=%cI", ref], capture_output=True, text=True, check=True).stdout.strip()
        return dt.datetime.fromisoformat(out)
    except Exception:
        return None

GITC = {k: git_quando(k) for k in ("f02183b", "6418e81", "b876397", "aa79cf9", "02722af", "b8b766d", "de8693f", "5a3b4a7", "9bc1086",
                                    "8787bde", "6335a17", "c138f67", "766ee14")}

def snapshot(d):
    f = sorted((DADOS / d).glob("ambiente-serie-*.json"))[0]
    return dt.datetime.strptime(f.stem.split("-")[-1], "%Y%m%dT%H%M%S").replace(tzinfo=dt.timezone(dt.timedelta(hours=-3)))

SNAP = {d: snapshot(d) for d in ("D4", "D4b", "H3b", "H3b_placebo")}


# ---- mecanismo: exemplo e simulacao
f32 = np.float32
ex_a = f32(f32(16777216) + f32(1)) + f32(1)
ex_b = f32(16777216) + f32(f32(1) + f32(1))
_rs = np.random.default_rng(0)
SIM_N, SIM_ORD = 1000, 20
_g = (_rs.standard_normal(SIM_N) * 1e-6).astype(np.float32)
_q = np.rint(_g.astype(np.float64) * 2 ** 40).astype(np.int64)
_rf, _ri = set(), set()
for _ in range(SIM_ORD):
    o = _rs.permutation(SIM_N)
    acc = f32(0)
    for v in _g[o]:
        acc = f32(acc + v)
    _rf.add(acc.tobytes())
    _ri.add(int(np.sum(_q[o].astype(np.int32), dtype=np.int32)))
sim_f, sim_i = len(_rf), len(_ri)

# ---- datas
DEPOSITO = dt.date(2026, 11, 6)                         # PLANO §1
CONGELA_PROP = dt.date(2026, 10, 16)                   # caderno 2026-10-05 (proposta)
CONGELA = dt.date(2026, 10, 20)                        # caderno 2026-10-15 ("passa de ~20/out")
REF = dt.date.fromisoformat(ARGS.data) if ARGS.data else dt.date.today()
REF_ROT = "reunião" if ARGS.data else "geração"
dias_dep = (DEPOSITO - REF).days
fim_iter = max(CONGELA, REF + dt.timedelta(days=1))
janela = (DEPOSITO - fim_iter).days
serie_h = 10 * med(T["D4"]) / 3600

# ================================================================= SVG
COR = {"D0": "#c2410c", "D1": "#d97706", "D2": "#b7791f", "D3": "#64748b", "D4": "#0f766e", "D4b": "#0369a1", "H3b": "#7c3aed", "H3b_placebo": "#a78bfa"}

def svg_d0_lit():
    W, Hh, ml, mr = 900, 206, 290, 24
    x = P["D0"]
    lo, hi = x.min() - 0.012, x.max() + 0.012
    tx = lambda v: ml + (v - lo) / (hi - lo) * (W - ml - mr)
    y0 = 46
    o = [f'<svg viewBox="0 0 {W} {Hh}" class="g" role="img" aria-label="PSNR das execuções de D0 e ganhos publicados">']
    o.append(f'<text x="{ml-14}" y="{y0+5}" text-anchor="end" class="lb">{len(x)} execuções idênticas (D0)</text>')
    o.append(f'<line x1="{tx(lo):.1f}" x2="{tx(hi):.1f}" y1="{y0}" y2="{y0}" stroke="#e2e8f0" stroke-width="2"/>')
    for v in x:
        o.append(f'<circle cx="{tx(v):.1f}" cy="{y0}" r="5.5" fill="{COR["D0"]}" fill-opacity=".5"/>')
    for v in np.arange(math.ceil(lo * 20) / 20, hi, 0.05):
        o.append(f'<text x="{tx(v):.1f}" y="{y0+25}" text-anchor="middle" class="ax">{br(v)}</text>')
    o.append(f'<text x="{W-mr}" y="{y0-18}" text-anchor="end" class="ax">PSNR (dB): mesma cena, seed, commit e máquina</text>')
    lit = [("gsplat, feature", 0.03), ('gsplat, "paridade"', 0.05), ("Mip-Splatting, contra 3DGS retreinado", 0.09),
           ("gsplat, feature", 0.11), ("gsplat, feature", 0.18)]
    base = med(x)
    y = 110
    o.append(f'<text x="{ml-14}" y="{y-10}" text-anchor="end" class="ax">ganhos publicados, na mesma escala:</text>')
    for k, (nome, dv) in enumerate(lit):
        doc(f"+{br(dv)} dB", f"delta publicado: {nome}", "pre-registro §6 (levantamento de 2026-08-26)")
        yy = y + k * 19
        x1, x2 = tx(base - dv / 2), tx(base + dv / 2)
        o.append(f'<text x="{ml-14}" y="{yy+10}" text-anchor="end" class="ax">+{br(dv)} dB · {esc(nome)}</text>')
        o.append(f'<rect x="{x1:.1f}" y="{yy}" width="{x2-x1:.1f}" height="12" fill="#334155" rx="2"/>')
    o.append("</svg>")
    return "".join(o)

def svg_iqr_blocos():
    W, Hh, ml, mr, mt, mb = 640, 340, 54, 6, 44, 50
    ymax = 0.068
    ty = lambda v: mt + (1 - v / ymax) * (Hh - mt - mb)
    cw = (W - ml - mr) / 4
    o = [f'<svg viewBox="0 0 {W} {Hh}" class="g" role="img" aria-label="IQR de PSNR por bloco de 10 execuções">']
    for v in (0, 0.02, 0.04, 0.06):
        o.append(f'<line x1="{ml}" x2="{W-mr}" y1="{ty(v):.1f}" y2="{ty(v):.1f}" stroke="#e2e8f0"/>')
        o.append(f'<text x="{ml-8}" y="{ty(v)+4:.1f}" text-anchor="end" class="ax">{br(v,2)}</text>')
    o.append(f'<text x="{ml}" y="14" class="ax">IQR de PSNR (dB), por bloco de 10 execuções</text>')
    o.append(f'<line x1="{ml}" x2="{ml+22}" y1="29" y2="29" stroke="#0f172a" stroke-width="2" stroke-dasharray="6 3"/><text x="{ml+28}" y="33" class="ax">IQR com N = 30</text>')
    rot = []
    for i, d in enumerate(DEG[:4]):
        x0 = ml + cw * i + cw * .1
        bw = cw * .8 / 3
        v30 = iqr(P[d])
        for b, v in enumerate(IQB[d]):
            xb = x0 + b * bw
            o.append(f'<rect x="{xb+2:.1f}" y="{ty(v):.1f}" width="{bw-4:.1f}" height="{ty(0)-ty(v):.1f}" fill="{COR[d]}" fill-opacity="{.45+.2*b:.2f}" rx="2"/>')
            rot.append(f'<text x="{xb+bw/2:.1f}" y="{ty(v)-5:.1f}" text-anchor="middle" class="vl halo">{br(v,3)}</text>')
        o.append(f'<line x1="{x0-4:.1f}" x2="{x0+3*bw+4:.1f}" y1="{ty(v30):.1f}" y2="{ty(v30):.1f}" stroke="#0f172a" stroke-width="2" stroke-dasharray="6 3"/>')
    o.extend(rot)
    for i, d in enumerate(DEG[:4]):
        x0 = ml + cw * i + cw * .1
        bw = cw * .8 / 3
        o.append(f'<text x="{x0+1.5*bw:.1f}" y="{Hh-26}" text-anchor="middle" class="lb">{d}</text>')
        o.append(f'<text x="{x0+1.5*bw:.1f}" y="{Hh-9}" text-anchor="middle" class="ax">blocos 1 · 2 · 3</text>')
    o.append("</svg>")
    return "".join(o)

def svg_d3_d4_d4b():
    W, Hh, ml, mr, mt, mb = 560, 380, 62, 70, 18, 44
    lo = math.floor((P["D4"].min() - 0.02) * 20) / 20
    hi = math.ceil((P["D3"].max() + 0.02) * 20) / 20
    ty = lambda v: mt + (hi - v) / (hi - lo) * (Hh - mt - mb)
    cols = [("D3", 0.17), ("D4", 0.5), ("D4b", 0.83)]
    o = [f'<svg viewBox="0 0 {W} {Hh}" class="g" role="img" aria-label="PSNR absoluto de D3, D4 e D4b">']
    for v in np.arange(lo, hi + 1e-9, 0.1):
        o.append(f'<line x1="{ml}" x2="{W-mr}" y1="{ty(v):.1f}" y2="{ty(v):.1f}" stroke="#e2e8f0"/>')
        o.append(f'<text x="{ml-8}" y="{ty(v)+4:.1f}" text-anchor="end" class="ax">{br(v,1)}</text>')
    o.append(f'<text x="16" y="{(mt+Hh-mb)/2:.0f}" transform="rotate(-90 16 {(mt+Hh-mb)/2:.0f})" text-anchor="middle" class="ax">PSNR (dB)</text>')
    rng = np.random.default_rng(7)
    for d, fx in cols:
        cx = ml + fx * (W - ml - mr)
        q1, q3 = np.percentile(P[d], [25, 75])
        o.append(f'<rect x="{cx-44:.1f}" y="{ty(q3):.1f}" width="88" height="{max(ty(q1)-ty(q3),1.5):.1f}" fill="{COR[d]}" fill-opacity=".16"/>')
        o.append(f'<line x1="{cx-48:.1f}" x2="{cx+48:.1f}" y1="{ty(med(P[d])):.1f}" y2="{ty(med(P[d])):.1f}" stroke="{COR[d]}" stroke-width="2.5"/>')
        for v in P[d]:
            o.append(f'<circle cx="{cx+rng.uniform(-34,34):.1f}" cy="{ty(v):.1f}" r="4.2" fill="{COR[d]}" fill-opacity=".72"/>')
        o.append(f'<text x="{cx:.0f}" y="{Hh-22}" text-anchor="middle" class="lb">{d}</text>')
        o.append(f'<text x="{cx:.0f}" y="{Hh-6}" text-anchor="middle" class="ax">N = {len(P[d])}</text>')
        o.append(f'<text x="{cx+52:.0f}" y="{ty(med(P[d]))+4:.1f}" class="vl halo">{br(med(P[d]),3)}</text>')
        o.append(f'<text x="{cx:.0f}" y="{ty(P[d].max())-12:.1f}" text-anchor="middle" class="ax halo">IQR {br(iqr(P[d]),4)}</text>')
    o.append("</svg>")
    return "".join(o)
def svg_onset():
    W, Hh, ml, mr, mt, mb = 900, 216, 64, 20, 28, 40
    L = n_ev
    ymax = max(max(SP[d]) for d in DEG)
    s0, s1 = passo_ev(0), passo_ev(L - 1)
    tx = lambda s_: ml + (s_ - s0) / (s1 - s0) * (W - ml - mr)
    ty = lambda v: mt + (1 - math.log10(1 + v) / math.log10(1 + ymax)) * (Hh - mt - mb)
    o = [f'<svg viewBox="0 0 {W} {Hh}" class="g" role="img" aria-label="Diferença de número de gaussianas entre execuções, por evento de densificação">']
    for v in (0, 10, 100, 1000, 10000):
        if v <= ymax:
            o.append(f'<line x1="{ml}" x2="{W-mr}" y1="{ty(v):.1f}" y2="{ty(v):.1f}" stroke="#e2e8f0"/>')
            o.append(f'<text x="{ml-8}" y="{ty(v)+4:.1f}" text-anchor="end" class="ax">{ib(v)}</text>')
    for s_ in (s0, 3000, 6000, 9000, 12000, s1):
        o.append(f'<text x="{tx(s_):.1f}" y="{Hh-20}" text-anchor="middle" class="ax">{ib(s_)}</text>')
    o.append(f'<text x="{(ml+W-mr)/2:.0f}" y="{Hh-3}" text-anchor="middle" class="ax">passo de treino dos {L} eventos de densificação</text>')
    o.append(f'<text x="{ml}" y="13" class="ax">máx − mín do nº de gaussianas entre 10 execuções (escala log)</text>')
    for d in DEG + ["D4b"]:
        pts = " ".join(f"{tx(passo_ev(i)):.1f},{ty(v):.1f}" for i, v in enumerate(SP[d]))
        larg = 3.4 if d in ("D4", "D4b") else 1.6
        tr = ' stroke-dasharray="7 5"' if d == "D4b" else ""
        o.append(f'<polyline points="{pts}" fill="none" stroke="{COR[d]}" stroke-width="{larg}" stroke-opacity="{1 if d in ("D3","D4","D4b") else .5}"{tr}/>')
    s4 = passo_ev(onset["D4"])
    o.append(f'<line x1="{tx(s4):.1f}" x2="{tx(s4):.1f}" y1="{mt}" y2="{Hh-mb}" stroke="{COR["D4"]}" stroke-dasharray="4 4"/>')
    o.append(f'<text x="{tx(s4)-10:.1f}" y="{ty(40):.1f}" text-anchor="end" class="lb halo" fill="{COR["D4"]}">D4: divergem a partir do evento {onset["D4"]}, passo {ib(s4)}</text>')
    o.append(f'<text x="{tx(s4)-10:.1f}" y="{ty(3):.1f}" text-anchor="end" class="lb halo" fill="{COR["D4b"]}">D4b: idênticas nos {L} eventos</text>')
    o.append(f'<text x="{tx(2600):.1f}" y="{ty(1800):.1f}" class="lb halo" fill="#334155">D0 a D3: divergem no primeiro evento</text>')
    leg = DEG + ["D4b"]
    lx = W - mr - len(leg) * 58
    for k, d in enumerate(leg):
        x = lx + k * 58
        o.append(f'<line x1="{x}" x2="{x+18}" y1="9" y2="9" stroke="{COR[d]}" stroke-width="3"/><text x="{x+22}" y="13" class="ax">{d}</text>')
    o.append("</svg>")
    return "".join(o)
ROT_BUF = {"pixel_state": "imagem", "n_contributors": "contrib.", "v_pixel_state": "∂ perda",
           "v_xy_vs": "∂ xy", "v_inv_cov_vs_opacity": "∂ cônica", "v_rgb": "∂ cor"}

def svg_estagios():
    cw, ch, top, lab, gap = 50, 25, 68, 60, 34
    pw = lab + 6 * cw
    W, Hh = 2 * pw + gap + 4, 68 + 7 * 25 + 6
    o = [f'<svg viewBox="0 0 {W} {Hh}" class="g" role="img" aria-label="Hashes distintos por buffer e passo, D3 e D4">']
    for p_i, (k, x0) in enumerate((("D3", 2), ("D4", 2 + pw + gap))):
        e = EST[k]
        kk = e["meta"]["k"]
        o.append(f'<text x="{x0}" y="15" class="lb" fill="{COR[k]}">{k}: hashes distintos em {kk} repetições</text>')
        for gname, a, b in (("forward", 0, 2), ("perda", 2, 3), ("backward", 3, 6)):
            gx = x0 + lab + a * cw
            o.append(f'<line x1="{gx+3}" x2="{x0+lab+b*cw-3}" y1="36" y2="36" stroke="#94a3b8"/>')
            o.append(f'<text x="{(gx+x0+lab+b*cw)/2:.0f}" y="31" text-anchor="middle" class="ax">{gname}</text>')
        o.append(f'<text x="{x0+lab-8}" y="{top-12}" text-anchor="end" class="ax">passo</text>')
        for j, bname in enumerate(BUF):
            o.append(f'<text x="{x0+lab+j*cw+cw/2:.0f}" y="{top-12}" text-anchor="middle" class="ax">{ROT_BUF[bname]}</text>')
        for i, r in enumerate(e["resultados"]):
            y = top + i * ch
            o.append(f'<text x="{x0+lab-8}" y="{y+ch/2+4:.0f}" text-anchor="end" class="ax">{ib(r["step"])}</text>')
            for j, bname in enumerate(BUF):
                v = r["buffers"][bname]["distintos"]
                fill = "#f1f5f9" if v == 1 else ("#c2410c" if v == kk else "#fdba74")
                txt_c = "#0f172a" if v == 1 else "#fff"
                o.append(f'<rect x="{x0+lab+j*cw+2}" y="{y+2}" width="{cw-4}" height="{ch-4}" rx="3" fill="{fill}"/>')
                o.append(f'<text x="{x0+lab+j*cw+cw/2:.0f}" y="{y+ch/2+5:.0f}" text-anchor="middle" class="cel" fill="{txt_c}">{v}</text>')
    o.append("</svg>")
    return "".join(o)

def svg_zerada(c="conic_0"):
    W, Hh, ml, mr, mt, mb = 560, 340, 48, 8, 56, 70
    ty = lambda v: mt + (1 - v) * (Hh - mt - mb)
    n = len(FAIXAS)
    cw = (W - ml - mr) / n
    rot = ["0–1 mil", "1–3 mil", "3–5 mil", "5–15 mil", "15–30 mil"]
    o = [f'<svg viewBox="0 0 {W} {Hh}" class="g" role="img" aria-label="Fração do gradiente de cônica que vira zero, D4 e D4b">']
    o.append(f'<text x="{ml}" y="13" class="ax">fração do gradiente de cônica não nulo que vira zero ({c.replace("conic_","cônica ")}),</text>')
    o.append(f'<text x="{ml}" y="28" class="ax">medida em 3 trajetórias de D3 e avaliada com a escala de cada degrau</text>')
    o.append(f'<rect x="{ml}" y="37" width="12" height="10" fill="{COR["D4"]}"/><text x="{ml+17}" y="46" class="ax">D4 (s = {S_D4[c]})</text>')
    o.append(f'<rect x="{ml+110}" y="37" width="12" height="10" fill="{COR["D4b"]}"/><text x="{ml+127}" y="46" class="ax">D4b (s = {S_D4B}, limite por termo)</text>')
    for v in (0, .25, .5, .75, 1):
        o.append(f'<line x1="{ml}" x2="{W-mr}" y1="{ty(v):.1f}" y2="{ty(v):.1f}" stroke="#e2e8f0"/>')
        o.append(f'<text x="{ml-6}" y="{ty(v)+4:.1f}" text-anchor="end" class="ax">{pct(v,0)}</text>')
    for i, (a, b) in enumerate(FAIXAS):
        x0 = ml + cw * i + cw * .14
        bw = cw * .34
        for j, (v, col) in enumerate(((ZER4[c, a], COR["D4"]), (ZER4B[c, a], COR["D4b"]))):
            xb = x0 + j * (bw + 4)
            o.append(f'<rect x="{xb:.1f}" y="{ty(v):.1f}" width="{bw:.1f}" height="{ty(0)-ty(v):.1f}" fill="{col}" rx="2"/>')
            o.append(f'<text x="{xb+bw/2:.1f}" y="{ty(v)-5:.1f}" text-anchor="middle" class="vl halo">{pct(v,0)}</text>')
        o.append(f'<text x="{x0+bw+2:.1f}" y="{Hh-48}" text-anchor="middle" class="ax">{rot[i]}</text>')
        o.append(f'<text x="{x0+bw+2:.1f}" y="{Hh-30}" text-anchor="middle" class="vl" fill="{COR["D4"]}">{pct(EST4[c, a],0)}</text>')
    o.append(f'<text x="{ml}" y="{Hh-12}" class="ax">1ª linha: faixa de passos de treino · 2ª linha, em verde: passos com estouro do acumulador em D4</text>')
    o.append("</svg>")
    return "".join(o)

def svg_strip_h3b():
    series = [("D0", "D0"), ("D3", "D3"), ("D4b", "D4b"), ("H3b", "H3b"), ("H3b_placebo", "placebo")]
    W, Hh, ml, mr, mt, mb = 560, 350, 58, 8, 30, 62
    ymax = 0.11
    ty = lambda v: mt + (ymax - v) / (2 * ymax) * (Hh - mt - mb)
    cw = (W - ml - mr) / len(series)
    o = [f'<svg viewBox="0 0 {W} {Hh}" class="g" role="img" aria-label="PSNR de cada execução, centrado na mediana da série">']
    o.append(f'<rect x="{ml}" y="{ty(0.05):.1f}" width="{W-ml-mr}" height="{ty(-0.05)-ty(0.05):.1f}" fill="#f8fafc"/>')
    for v in (-0.10, -0.05, 0, 0.05, 0.10):
        o.append(f'<line x1="{ml}" x2="{W-mr}" y1="{ty(v):.1f}" y2="{ty(v):.1f}" stroke="{"#94a3b8" if v == 0 else "#e2e8f0"}"/>')
        o.append(f'<text x="{ml-8}" y="{ty(v)+4:.1f}" text-anchor="end" class="ax">{"+" if v > 0 else ""}{br(v)}</text>')
    o.append(f'<text x="{ml}" y="14" class="ax">PSNR − mediana da própria série (dB)</text>')
    rng = np.random.default_rng(7)
    for i, (d, lab) in enumerate(series):
        cx = ml + cw * (i + .5)
        m = med(P[d])
        for v in P[d]:
            o.append(f'<circle cx="{cx + rng.uniform(-cw*.26, cw*.26):.1f}" cy="{ty(v-m):.1f}" r="4" fill="{COR[d]}" fill-opacity=".75"/>')
        o.append(f'<text x="{cx:.0f}" y="{Hh-34}" text-anchor="middle" class="lb">{lab}</text>')
        o.append(f'<text x="{cx:.0f}" y="{Hh-18}" text-anchor="middle" class="ax">N = {len(P[d])}</text>')
        if len(P[d]) >= 10:
            o.append(f'<text x="{cx:.0f}" y="{Hh-3}" text-anchor="middle" class="ax">IQR {br(iqr(P[d]),3)}</text>')
    o.append("</svg>")
    return "".join(o)
def svg_tempo():
    W, Hh, ml, mr = 900, 130, 20, 20
    ini = dt.date(2026, 10, 15)
    d0, d1 = min(REF, ini) - dt.timedelta(days=1), DEPOSITO + dt.timedelta(days=1)
    tx = lambda d: ml + (d - d0).days / (d1 - d0).days * (W - ml - mr)
    o = [f'<svg viewBox="0 0 {W} {Hh}" class="g" role="img" aria-label="Linha do tempo até o depósito">']
    o.append(f'<line x1="{ml}" x2="{W-mr}" y1="92" y2="92" stroke="#cbd5e1"/>')
    d = d0
    while d <= d1:
        o.append(f'<line x1="{tx(d):.1f}" x2="{tx(d):.1f}" y1="88" y2="96" stroke="#cbd5e1"/>')
        d += dt.timedelta(days=1)
    yb = 44
    fim_exp = dt.date(2026, 10, 18)
    o.append(f'<rect x="{tx(ini):.1f}" y="{yb}" width="{tx(fim_exp)-tx(ini):.1f}" height="26" rx="4" fill="#94a3b8"/>')
    o.append(f'<text x="{tx(ini)+8:.1f}" y="{yb+18}" class="sm" fill="#fff">D4b, H3b, placebo</text>')
    o.append(f'<rect x="{tx(REF):.1f}" y="{yb}" width="{tx(DEPOSITO)-tx(REF):.1f}" height="26" rx="4" fill="#c2410c" fill-opacity=".88"/>')
    o.append(f'<text x="{(tx(REF)+tx(DEPOSITO))/2:.1f}" y="{yb+18}" text-anchor="middle" class="sm" fill="#fff">{dias_dep} dias até o depósito</text>')
    for dd, txt, col, anc, y in ((ini, f"{dm(ini)}", "#475569", "start", 118), (fim_exp, f"{dm(fim_exp)}: placebo analisado", "#475569", "start", 24),
                                 (REF, f"{REF_ROT}: {dm(REF)}", "#0f172a", "start", 118), (DEPOSITO, f"{dm(DEPOSITO)}: depósito", "#9a3412", "end", 24)):
        x = tx(dd)
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{yb+26 if y > 100 else 30}" y2="{106 if y > 100 else yb}" stroke="{col}"/>')
        o.append(f'<text x="{x:.1f}" y="{y}" text-anchor="{anc}" class="ax" fill="{col}">{txt}</text>')
    o.append("</svg>")
    return "".join(o)
# ============================================================ blocos HTML
def livro(itens, cls=""):
    o = [f'<div class="livro {cls}">']
    for it in itens:
        num, rot = it[0], it[1]
        k = it[2] if len(it) > 2 else ""
        o.append(f'<div class="{k}"><b>{num}</b><span>{rot}</span></div>')
    o.append("</div>")
    return "".join(o)

def colunas(itens, n=None, cls=""):
    n = n or len(itens)
    o = [f'<div class="cols {cls}" style="--n:{n}">']
    for h, corpo, k in itens:
        o.append(f'<div class="col {k}"><h3>{h}</h3>{corpo}</div>')
    o.append("</div>")
    return "".join(o)

ul = lambda xs: "<ul>" + "".join(f"<li>{x}</li>" for x in xs) + "</ul>"
ol = lambda xs: "<ol>" + "".join(f"<li>{x}</li>" for x in xs) + "</ol>"

SHA = {d: next(iter(INT[d]["commits"])) for d in TODAS}

def html_escada():
    itens = [("D0", "código como distribuído", "nada: é a referência"),
             ("D1", "+ semear a ordem das imagens", "ordem de visitação dos dados"),
             ("D2", "+ fixar o kernel de backward", "seleção de kernel por latência"),
             ("D3", "+ desligar a reordenação Morton", "6 atômicos float e a permutação"),
             ("D4", "+ soma em ponto fixo, int32", "9 atômicos float do backward"),
             ("D4b", "D4 com a cônica refeita", "a supressão da cônica de D4")]
    o = ['<div class="escada">']
    for i, (d, a, b) in enumerate(itens):
        lbl = "remove" if d != "D4b" else "corrige"
        o.append(f'<div class="deg" style="--c:{COR[d]};height:{64+i*7.2:.1f}%"><b>{d}</b><p>{esc(a)}</p>'
                 f'<small>{lbl}: {esc(b)}</small><em>N = {c(str(len(R[d])), f"execuções de {d}", f"dados/{d}/run*")}'
                 f' · <code>{c(SHA[d][:7], f"commit de {d}", f"dados/{d}/run*/env.json (vksplat_commit)")}</code></em></div>')
    o.append("</div>")
    return "".join(o)

# ================================================================= slides
SLIDES = []

def add(fn):
    _SL[0] = len(SLIDES) + 1
    d = fn()
    d["n"] = _SL[0]
    d["id"] = fn.__name__
    SLIDES.append(d)
    return fn

data_txt = f"reunião de {dm(REF)}/{REF.year}" if ARGS.data else "outubro de 2026"

@add
def s_capa():
    return dict(cls="capa", titulo="Capa e pauta", tempo=20, fontes=[], selos=[], corpo=f"""
<h1>Reprodutibilidade em treino de 3D&nbsp;Gaussian&nbsp;Splatting</h1>
<p class="sub">Dispersão entre execuções, acumulação atômica não-associativa e a comparabilidade de resultados publicados <span class="prov">título provisório</span></p>
<p class="byline">TCC · Engenharia de Computação · UFC · Orientador: Prof. Gilvan · {data_txt}</p>
<ol class="pauta">
<li>O tema mudou</li><li>O que está medido, e com que força</li><li>O que não posso afirmar</li>
<li>O que falta até {doc(dm(DEPOSITO), "data de depósito", "pivo/PLANO.md §1")}</li><li>As decisões que preciso do senhor</li></ol>
<svg class="motivo" viewBox="0 0 250 120" aria-hidden="true">{''.join(f'<rect x="{i*50+4}" y="{100-18*(i+1)}" width="42" height="{18*(i+1)}" rx="3" fill="{COR[d]}"/>' for i, d in enumerate(DEG))}</svg>""",
        ressalvas=["Sem números na capa por decisão: o mais vistoso (a redução de dispersão de D3 para D4 e D4b) é também o mais confundido, e não pode abrir a apresentação.",
                   "O título é o provisório do pivo/PLANO.md §1; sua validação é a primeira decisão do slide de validação."])

@add
def s_tema():
    return dict(titulo="O tema mudou, foi mal", tempo=70,
                fontes=["PLANO.md (raiz) §2", "pivo-reprodutibilidade-3dgs/PLANO.md §1, §2.1, §6"], selos=[], cls="solto", corpo=f"""
<div class="cols antes-agora" style="--n:2">
<div class="col antes"><h3>Antes: comparação de hardware</h3>
<p class="tit">Renderização neural em hardware heterogêneo: portabilidade e desempenho de NeRF/3DGS em GPUs AMD RDNA&nbsp;4</p>
{ul(["Hardware, backend e implementação variavam ao mesmo tempo. Nenhuma diferença medida podia ser atribuída a um deles.",
     "As hipóteses afirmavam magnitude (&quot;gap de X%&quot;), que muda a cada versão de driver, e não mecanismo.",
     "Não tenho GPU NVIDIA. O lado CUDA dependeria de aluguel.",
     "Um segundo professor apontou falta de produção de ciência no desenho. A crítica procedia."])}</div>
<div class="col agora"><h3>Agora: reprodutibilidade do treino</h3>
<p class="tit">Quão reprodutíveis são as métricas de qualidade do 3DGS, e o que a dispersão entre execuções idênticas implica para comparar resultados publicados?</p>
{ul(["Hipóteses com mecanismo e critério de refutação, fixados em commit antes dos dados.",
     "Tudo roda na minha máquina (RX 9070 XT, Vulkan)",
     "Uso o VkSplat, que treina 3DGS em Vulkan. Colocá-lo para rodar em RDNA 4 fez parte do trabalho.",
     "Há código meu: uma intervenção na causa numérica, o degrau D4."])}</div></div>""",
        ressalvas=["Simplificação declarada: entre 20 e 26/ago houve formulações intermediárias (custo de backends agnósticos; MLP fundido em Vulkan, abandonado no mesmo dia). Estão no pivo/PLANO.md §1 e §6, se o professor perguntar.",
                   "A crítica do segundo professor está registrada no PLANO.md da raiz, §2 (motivação da reformulação de 20/ago). O documento não registra o nome nem a data.",
                   "Os documentos divergem na contagem de reenquadramentos (três no pivo/PLANO.md, quatro no caderno). Por isso o slide não diz um número.",
                   "A máquina foi reinstalada em 25/ago com base numa afirmação falsa sobre a matriz do ROCm. A configuração atual é válida; o episódio não muda o tema e não está no slide."])

@add
def s_mecanismo():
    return dict(titulo="O mecanismo: em ponto flutuante, a ordem da soma muda o resultado", tempo=60,
                fontes=["pre-registro §11.3", "simulação feita neste gerador (seed 0)"], selos=[], cls="solto", corpo=f"""
<div class="cols" style="--n:2">
<div class="col nada"><p>No backward do 3DGS, várias threads da GPU somam gradientes no mesmo endereço por adição atômica em float32. Nem o código nem o hardware fixam a ordem dessas somas, e em float32 a ordem altera o resultado:</p>
<div class="eq"><div>(16.777.216 + 1) + 1 = <b class="r">{c(ib(float(ex_a)), "(2^24+1)+1 em float32", "numpy float32 neste gerador")}</b></div>
<div>16.777.216 + (1 + 1) = <b class="g2">{c(ib(float(ex_b)), "2^24+(1+1) em float32", "numpy float32 neste gerador")}</b></div></div>
<p class="nota">Calculado em float32 pelo gerador.</p></div>
<div class="col nada"><p>Simulação: os mesmos {c(ib(SIM_N), "valores na simulação", "gerador")} valores, da ordem de 10⁻⁶, somados em {c(str(SIM_ORD), "ordens na simulação", "gerador")} ordens aleatórias.</p>
{livro([(c(str(sim_f), "somas float32 distintas na simulação", "gerador, seed 0"), "resultados distintos em float32", "ref"),
        (c(str(sim_i), "somas int32 distintas na simulação", "gerador, seed 0"), "resultado em inteiro de 32 bits (ponto fixo, como em D4)", "ok")])}
<p>D4 converte cada termo para inteiro antes da soma atômica. Pela especificação SPIR-V, <code>OpAtomicIAdd</code> faz <i>"integer addition"</i> e <code>OpIAdd</code> devolve os N bits baixos do resultado. Juntas, as duas cláusulas dão uma soma associativa mesmo com estouro.</p>
<p class="nota">É composição de duas cláusulas, não uma frase da especificação. A especificação Vulkan não foi conferida.</p></div></div>""",
        ressalvas=["A simulação é ilustrativa: valores sorteados (normal, σ = 10⁻⁶, seed 0, escala 2⁴⁰ no inteiro), não gradientes reais. Outra seed dá outra contagem de resultados distintos em float32; em inteiro dá sempre 1.",
                   "Não afirmar que -fp-mode fast autoriza reassociação: a documentação do Slang não diz isso.",
                   "A especificação admite que a API cliente acrescente restrições; a especificação Vulkan não foi conferida (pre-registro §11.3, §11.9 item 5).",
                   "Em D4 só o acumulado foi medido, não os termos individuais (pre-registro §11.9 item 2)."])

@add
def s_literatura():
    tl = [("2023", "Kerbl, coautor do 3DGS", 'Issue #89 do gaussian-splatting: <i>"there will always be SOME randomness caused by GPU scheduling"</i>. Fechada sem correção.', ""),
          ("2024", "Mantenedor do nerfstudio", "Issue nerfstudio #2996 atribui o fenômeno aos atômicos de ponto flutuante, sem medir.", ''),
          ("2025", "NerfBaselines v2 (arXiv)", f"σ de PSNR sobre {doc('4', 'treinos por método no NerfBaselines v2', 'caderno 2026-09-21 (Tabela 2 do artigo)')} treinos de 3DGS: ±{doc('0,02', 'σ de PSNR do 3DGS no NerfBaselines v2', 'caderno 2026-09-21')} dB, na média das {doc('9', 'cenas do Mip-NeRF 360', 'caderno 2026-09-21')} cenas do Mip-NeRF 360. A seed não é declarada.", ""),
          ("2026", "VkSplat (EG 2026)", f"{doc('5', 'execuções no artigo do VkSplat', 'pivo/PLANO.md §2.1.1')} execuções com IC de {doc('90%', 'IC do VkSplat', 'pivo/PLANO.md §2.1.1')}. No código, o embaralhamento das imagens não é semeado: não são repetições a seed fixa.", ""),
          ("2026", "FreeTimeGS++ v3 (arXiv, 4DGS)", f"{doc('10', 'execuções no FreeTimeGS++ v3', 'caderno 2026-09-21')} execuções com seed variável e inicialização fixa. Causa atribuída a <i>\"small stochastic differences\"</i>, sem investigar.", "")]
    tlh = "".join(f'<div><span class="ano">{a}</span><b>{b}</b>{t} {x}</div>' for a, b, t, x in tl)
    return dict(titulo="O fenômeno já é conhecido. O que sobra é atribuir a causa e intervir nela", tempo=80,
                fontes=["pivo/PLANO.md §2.1.1, §2.1.3, §2.3.1, §2.5", "caderno 2026-09-21 (busca de originalidade)"], selos=[], corpo=f"""
<div class="tl">{tlh}</div>
{colunas([("Caiu", "<p>A afirmação de que o fenômeno nunca foi quantificado. NerfBaselines, FreeTimeGS++ e o próprio VkSplat reportam dispersão.</p>", "ref"),
          ("Em suspenso", "<p>Que ninguém mediu a dispersão a seed fixa. A v1 do NerfBaselines dizia fixar seeds; a v2 apagou a frase e não declara o protocolo.</p>", "neutra"),
          ("Sobrevive", "<p>Separar as fontes por ablação, localizar o não-determinismo por estágio e intervir na causa numérica, com custo medido. Os dois trabalhos mais próximos não mencionam atômicos nem associatividade.</p>", "ok")])}
<p class="nota">O ponto fixo não é método novo: o somatório reprodutível já existe (Demmel e Nguyen; Collange et al.). A contribuição é aplicá-lo ao backward do 3DGS e medir.</p>""",
        ressalvas=["As citações literais de #89, #2996 e do PR gsplat #970 foram reconferidas na fonte primária em 18/out (caderno). A conta Snosixtyboo assina 'Bernhard' e é COLLABORATOR; a identidade com Kerbl é inferência. maturk é COLLABORATOR do nerfstudio. O PR #970 não é usado nos slides.",
                   "Issue #89: percent_dense=1e-5 não está no corpo da issue; está num comentário do próprio autor, que diz tê-lo levado a 1e-5 (conferido em 18/out).",
                   "O venue NeurIPS 2025 D&B do NerfBaselines consta só do comentário dos autores no arXiv, sem registro independente nem DOI; não verificado.",
                   "A busca de originalidade continua incompleta (IEEE Xplore, ACM DL, Eurographics e OpenReview não consultados). A frase saiu deste slide em 20/out e o ponto continua em 'O que não posso afirmar'.",
                   "Inferência minha, não número deles: se as 9 cenas fossem independentes, ±0,02 dB na média equivaleria a ~0,06 dB por cena, a ordem do IQR de D0. Não apresentar como dado do NerfBaselines.",
                   "FreeTimeGS++: o contraste certo é 'seed fixa' contra 'seed variável com inicialização fixa', e não 'sem nenhum isolamento'. Monitorar arXiv:2605.03337 até o depósito.",
                   "A afirmação sobre o VkSplat (embaralhamento não semeado) vem da leitura do código do fork, não do artigo (pivo/PLANO.md §2.3.1).",
                   "Ação pendente que decide a coluna 'em suspenso': perguntar ao autor do NerfBaselines, ou inspecionar o runner deles (slide de validação)."])

@add
def s_metodo():
    crit = [("H1", "existe não-determinismo", "refutada se as N execuções de D0 tiverem <code>splat.ply</code> de hash idêntico", "§6"),
            ("H2", "a dispersão é relevante", f"sustentada se ≥ {doc('5%', 'limiar de H2 (fração de pares)', 'pre-registro §6')} dos pares de D0 diferirem ≥ {doc('0,10 dB', 'limiar de relevância de H2', 'pre-registro §6')}", "§6"),
            ("H3.1–3.3", "cada degrau reduz a dispersão", "Fligner-Killeen rejeita e o IC 95% bootstrap da razão de IQR exclui 1", "§5.2"),
            ("H3.4 · H3.4b", "D4 e D4b eliminam a dispersão", "as N execuções têm hash idêntico", "§6 · §11.12.6"),
            ("QD4b", "D4b recupera a qualidade", "|mediana de PSNR de D4b − mediana de D3| < 0,10 dB", "§11.12.6"),
            ("H3b", "repetibilidade não implica estabilidade", "refutada se 1 bit invertido der dispersão substancialmente menor que a de D0, pelo §5.2", "§6 · §11.14.5")]
    tab = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{x}</td><td class='src'>{s_}</td></tr>" for a, b, x, s_ in crit)
    return dict(titulo="Método: escada de ablação, com critérios fixados antes de cada série", tempo=70,
                fontes=["pre-registro §3.1, §5.2, §6, §11, §11.12, §11.14", "dados/*/run*/env.json"], selos=[], corpo=f"""
{html_escada()}
<p class="faixa">Cena garden (Mip-NeRF 360), images_4, {doc('30.000', 'passos de treino', 'pre-registro §3')} passos, densificação ADC · RX 9070 XT, RADV/Mesa 25.2.8, ambiente congelado desde 21/set · H3b: D4b com 1 bit invertido numa posição inicial ({c(str(len(R['H3b'])), 'execuções de H3b', 'dados/H3b/run*')} execuções) e controle placebo ({c(str(len(R['H3b_placebo'])), 'execuções placebo', 'dados/H3b_placebo/run*')})</p>
<table class="tab">{tab}</table>""",
        ressalvas=["D4b não é degrau cumulativo novo: é filho de D4 e muda só a cônica (escala 2³⁰ e limite por termo de 2¹⁸ − 1, pre-registro §11.12.3). Opacidade, xy e rgb ficam como em D4.",
                   "H3b usa D4b como base, e não D4 como dizia o §6 (desvio D-11): em D4 a forma de ~76% das gaussianas ficava congelada. 'Substancialmente menor' foi operado pelo §5.2 (D-12).",
                   "O §5.2 declara a própria fraqueza: foi especificado depois de ver os descritivos de N=10 e N=20. A cronologia dos commits está no slide de conferência do protocolo.",
                   "D4 cobre só a variante per-splat do backward; é completo porque D2 é cumulativo e fixa essa variante (pre-registro §3.1).",
                   f"Desligar o Morton (D3) custou {pct(morton_pct,0)} de tempo de treino mediano contra D2 (train.json).",
                   "D0–D2 têm dois estratos de ambiente (20 + 10) e D3 tem três (10 + 10 + 10). D4, D4b, H3b e o placebo correram sob o ambiente congelado."])

@add
def s_h1h2():
    return dict(titulo="Execuções idênticas não reproduzem o modelo, e a diferença tem a ordem dos ganhos publicados", tempo=70,
                fontes=["dados/*/manifest.tsv", "dados/D0/run*/eval.json", "dados/diag_pareado/D3.json", "pre-registro §5.1, §6"],
                selos=[("cat", "H1 · confirmada"), ("sus", "H2 · sustentada, margem estreita")], corpo=f"""
{svg_d0_lit()}
{livro([(f"{c(str(n_dist_tot), 'hashes distintos de splat.ply, todas as séries', 'dados/*/manifest.tsv')}/{c(str(n_exec_tot), 'execuções medidas, todas as séries', 'dados/*/run*')}", f"modelos com hash distinto, em todas as séries (D0–D4, D4b, H3b e placebo). O critério de H1 é D0: {c(str(h1_d0[0]), 'hashes distintos em D0', 'dados/D0/manifest.tsv')}/{h1_d0[1]}"),
        (f"{c(str(h2_k), 'pares de D0 com |ΔPSNR| ≥ 0,10 dB', 'dados/D0/run*/eval.json')}/{c(str(h2_n), 'pares de D0', 'C(30,2)')}", f"pares de D0 com |ΔPSNR| ≥ 0,10 dB: {c(pct(h2_frac), 'fração H2', 'dados/D0/run*/eval.json')}, contra o critério de 5%", "ok"),
        (f"[{c(pct(h2_ic[0]), 'IC 95% bootstrap de H2, limite inferior', 'dados/D0; seed 20260909, 10.000 reamostragens')}; {c(pct(h2_ic[1]), 'IC 95% bootstrap de H2, limite superior', 'idem')}]", "IC 95% bootstrap da fração. Não exclui 5%: declara a incerteza, não é o critério"),
        (" · ".join(c(br(100*f,1), f"fração H2 no bloco {i+1} de D0", "dados/D0/run*/eval.json") for i, f in enumerate(h2_bloco)) + "%", "a mesma fração em blocos de 10 execuções: o estimador oscila muito")])}
<p class="nota">Em D0, a amplitude de PSNR é {c(br(ampl_d0,2), 'amplitude de PSNR em D0', 'dados/D0/run*/eval.json')} dB e o IQR, {c(br(iqr_d0,3), 'IQR de PSNR em D0', 'idem')} dB. Nos parâmetros, dois modelos de D3 nem têm "a mesma gaussiana": só {c(pct(fpar['D3'],0), 'fração com vizinho mútuo, D3', 'dados/diag_pareado/D3.json')} delas têm vizinho mútuo (exploratório). H2 foi avaliada em N = 30, antes do ponto de parada do §5.1 (desvio R-1, slide de conferência).</p>""",
        ressalvas=[f"H2 foi de {pct(h2_por_n[10])} (N=10) a {pct(h2_por_n[20])} (N=20) e {pct(h2_frac)} (N=30). Não é tendência: em blocos de 10, D2 vai de {pct(h2_bloco_d2[0])} a {pct(h2_bloco_d2[1])} e volta a {pct(h2_bloco_d2[2])}.",
                   "O IC bootstrap não pode ser promovido a critério depois de ver os dados (caderno 2026-09-22).",
                   f"R-1: pelo §5.1 a série de cada degrau devia continuar até a largura do IC da mediana ficar ≤ 0,02 dB ou N = 50. Em N = 30 a largura em D0 era {br(LB['D0'],4)} dB. A parada em 30 (decisão de 2026-09-22) não foi declarada como desvio.",
                   "Os deltas publicados vêm do levantamento de 26/ago (pre-registro §6), conferidos nas fontes em 18/out (caderno): gsplat, Tabelas 1 e 2; Mip-Splatting, Tabela 4. São médias de dataset; aqui é uma cena.",
                   f"Diagnóstico pareado (exploratório, desenhado depois dos dados): D3 run020 × run021–029, mediana {pct(fpar['D3'],1)} de gaussianas com vizinho mútuo. A calibração do instrumento se mostrou otimista, e por isso D3 não ganha número de correspondência.",
                   "Placebo e H3b entram na contagem de H1 porque também são execuções nominalmente idênticas dentro de cada série."])

@add
def s_h3():
    linhas = []
    for h in H3:
        nome = f"{h['a']} → {h['b']}"
        linhas.append(f"<tr><td>{nome}</td><td class='n'>{c(br(h['p'],3), f'Fligner p {nome}', 'dados/D*/run*/eval.json')}</td>"
                      f"<td class='n'>{c(br(h['rz'],3), f'razão de IQR {nome}', 'idem')}</td>"
                      f"<td class='n'>[{c(br(h['lo'],3), f'IC inf {nome}', 'bootstrap encadeado, seed 20260909')}; {c(br(h['hi'],3), f'IC sup {nome}', 'idem')}]</td>"
                      f"<td>{'sustentada' if h['ok'] else 'não'}</td></tr>")
    return dict(titulo="De D0 a D3, nenhuma redução de dispersão se estabelece com N = 30", tempo=60,
                fontes=["dados/D0–D3/run*/eval.json", "pre-registro §5.2", "caderno 2026-09-21/22"],
                selos=[("neg", "H3.1–H3.3 · não estabelecidas")], corpo=f"""
<div class="cols" style="--n:2;--g:1fr .95fr">
<div class="col nada"><table class="tab grande"><tr><th>Comparação</th><th class='n'>Fligner p</th><th class='n'>razão de IQR</th><th class='n'>IC 95%</th><th>§5.2</th></tr>{''.join(linhas)}
<tr><td colspan="5" class="rodape">Fligner nos quatro degraus juntos: p = {c(br(p_global,3), 'Fligner global D0–D3', 'idem')}</td></tr></table>
{ul([f"Em N = 20, D0 × D3 rejeitava (p = {c(br(p_n20,3), 'Fligner D0×D3 em N=20', 'run000–019')}). Em N = 30 não rejeita, e a razão subiu de {c(br(rz_n20,2), 'razão IQR D0×D3 em N=20', 'run000–019')} para {br(H3[3]['rz'],2)}: o efeito aparente encolheu.",
     f"Excluir 1 em D0 → D3 pediria N ≈ {cad('95', 'N por degrau para excluir 1 em D0→D3', 'caderno 2026-09-22 (projeção por 1/√N)')} por degrau, cerca de {cad('90 h', 'horas de máquina para N≈95', 'caderno 2026-09-22')} de máquina. Não ampliei: reporto como não estabelecido por falta de poder, com o N necessário."])}</div>
<div class="col nada">{svg_iqr_blocos()}
<p class="nota">O IQR de D3 varia {c(br(var_d3,1)+'×', 'variação do IQR de D3 entre blocos', 'dados/D3/run*/eval.json')} entre blocos de 10 execuções. Em D0 e D1, o bloco 1 inverte a ordem que a escada mede. A própria medida de dispersão oscila na ordem do efeito procurado.</p></div></div>""",
        ressalvas=["D3 tem três estratos de ambiente (10 + 10 + 10, por kernel e libc). Restringir D3 a um estrato está proibido sem desvio declarado, por ser o recorte favorável. O Mesa/RADV foi o mesmo nas 120 execuções (caderno 2026-09-21).",
                   "A projeção de N≈95 contrai o IC em 1/√N supondo a razão de 0,631 constante: é aproximação, não cálculo de poder formal.",
                   f"A anomalia D1 → D2 (razão 1,335 em N=20) caiu para {br(H3[1]['rz'],3)} em N=30, comportamento de ruído; reportar como episódio.",
                   "O bootstrap usa um único gerador com seed 20260909, encadeado na ordem D0→D1, D1→D2, D2→D3, D0→D3; assim reproduz os IC do caderno de 2026-09-22.",
                   "Não se pode dizer que a atualização de kernel entre os blocos de D3 alterou a dispersão, nem que não alterou: N=10 por bloco não decide."])

@add
def s_d4():
    z = zer4_desde_1000
    e = est4_ate_3050
    return dict(titulo="D4: a dispersão cai, mas a escala da cônica zerou quase todo o gradiente", tempo=80,
                fontes=["dados/D3, D4/run*", "dados/conica/ (medição densa em D3)", "dados/diag_pareado/D4.json", "pre-registro §5.2, §11.12.2"],
                selos=[("ref", "H3.4 · refutada"), ("sus", "§5.2 D3→D4 · sustentada, com confundidor")], corpo=f"""
<div class="cols" style="--n:2;--g:1fr 1.02fr">
<div class="col nada">{svg_zerada()}</div>
<div class="col nada">
{livro([(f"{c(str(h_d4[0]), 'hashes distintos em D4', 'dados/D4/manifest.tsv')}/{c(str(h_d4[1]), 'execuções de D4', 'dados/D4')}", "hashes distintos em D4: H3.4 refutada", "ref"),
        (c(br(rz34,3), 'razão de IQR de PSNR D4/D3', 'dados/D3, D4/run*/eval.json'), f"razão de IQR de PSNR, D4/D3. IC [{c(br(lo34,3), 'IC inf D3→D4', 'bootstrap, seed 20260909')}; {c(br(hi34,3), 'IC sup D3→D4', 'idem')}], p = {c(br(p34,4), 'Fligner D3×D4', 'idem')}", "ok"),
        (c(br(dq,2)+" dB", 'diferença de PSNR mediano D3→D4', 'eval.json'), f"PSNR mediano, de {c(br(med(P['D3']),3), 'PSNR mediano D3', 'eval.json')} para {c(br(med(P['D4']),3), 'PSNR mediano D4', 'eval.json')}", "ref"),
        (f"{c(pct(min(z),0), 'fração zerada mínima em D4 desde o passo 1.000', 'dados/conica/')}–{c(pct(max(z),0), 'fração zerada máxima em D4 desde o passo 1.000', 'idem')}", "do gradiente de cônica não nulo vira zero com a escala de D4, do passo 1.000 em diante", "ref")], "duas")}
<div class="aviso"><h3>O confundidor, agora medido</h3><p>Medição densa em D3 ({c(str(len(CONICA)), 'repetições da medição densa', 'dados/conica/')} × {c(ib(len(CONICA[0])), 'passos amostrados por repetição', 'idem')} passos): o gradiente acumulado de cônica vai de ~2<sup>{c(str(EXP_Q[0.1]), 'expoente do q10 de |g| (cônica 0)', 'dados/conica/, passos 5.000–30.000')}</sup> (q10) a ~2<sup>{c(str(EXP_MAX), 'expoente do máximo de |g| (cônica 0)', 'dados/conica/')}</sup> (máximo). Com a escala de D4, além de zerar, o acumulador estourou em {c(pct(min(e),0), 'fração mínima de passos com estouro até 3.050', 'dados/conica/')} a {c(pct(max(e),0), 'fração máxima de passos com estouro até 3.050', 'idem')} dos passos até 3.050. Nos <code>.ply</code> de D4, escala e rotação ficaram bit a bit iguais entre execuções em {c(pct(1-dif_er['D4'],0), 'fração de valores de escala/rotação iguais em D4', 'dados/diag_pareado/D4.json')} dos valores.</p></div>
</div></div>""",
        ressalvas=["O estouro não afeta H3.4: a soma modular continua associativa (pre-registro §11.3). Afeta a qualidade de D4 e a descrição de D4 como intervenção limpa.",
                   f"A escala de D4 saiu de 16 amostras por execução; a 'folga de 2,1× a 2,8×' do §11.2 estava errada, e o máximo denso é ~3 ordens de grandeza maior (correção datada no §11.12.2). Máximo denso de cônica 0: {sci(MAX_C0)}.",
                   f"A opacidade também passou da capacidade em D4: máximo {br(opa_max,3)} contra {br(CAP_OPA,3)}, em {opa_acima} de {ib(opa_tot)} passos amostrados.",
                   "A medição foi feita em trajetórias de D3, não de D4. Só o acumulado por gaussiana foi medido, não os termos. xy e rgb não foram medidos densamente.",
                   f"Quantis de |g| não nulo no regime (5.000–30.000), cônica 0: q10 ~2^{EXP_Q[0.1]}, q50 ~2^{EXP_Q[0.5]}, q90 ~2^{EXP_Q[0.9]}, q99 ~2^{EXP_Q[0.99]}.",
                   f"O 'cai ~12×' do caderno de 2026-10-01 compara com o bloco run020–029. Contra D3 com N=30, a razão é {br(rz34,3)}, ~{br(1/rz34,1)}×.",
                   f"Shapiro-Wilk rejeita a normalidade só em D4 (W = {br(SW4.statistic,4)}, p = {br(SW4.pvalue,4)}), pela run{run_max_d4:03d} ({br(P['D4'].max(),4)}). O plano é não-paramétrico, então não muda o teste.",
                   f"No mesmo estrato de ambiente (D3 run020–029): razão {br(rz34s,3)}, IC [{br(lo34s,3)}; {br(hi34s,3)}]. O caderno de 2026-10-05 tinha [0,021; 0,481]; o recálculo de 18/out confirmou [0,020; 0,473]."])

@add
def s_d4b():
    rr = S4B
    return dict(titulo="D4b: com a cônica preservada, a dispersão continua baixa e a qualidade volta", tempo=80,
                fontes=["dados/D3, D4, D4b/run*", "dados/conica/", "pre-registro §11.12, §11.13"],
                selos=[("ref", "H3.4b · refutada"), ("sus", "§5.2 D3→D4b · sustentada"), ("sus", "QD4b · satisfeito")], corpo=f"""
<p class="intro">D4b mantém a soma inteira e muda só a cônica: escala 2<sup>30</sup> e limite por termo de 2<sup>18</sup> − 1, que torna o estouro impossível. Parâmetros no §11.12, commitado antes do código e da série.</p>
<div class="cols" style="--n:2;--g:.95fr 1.05fr">
<div class="col nada">{svg_d3_d4_d4b()}</div>
<div class="col nada">
{livro([(c(br(rr['rz'],3), 'razão de IQR de PSNR D4b/D3', 'dados/D3, D4b/run*/eval.json'), f"razão de IQR de PSNR, D4b/D3. IC [{c(br(rr['lo'],3), 'IC inf D3→D4b', 'bootstrap, seed 20260909')}; {c(br(rr['hi'],3), 'IC sup D3→D4b', 'idem')}], p = {c(sci(rr['p']), 'Fligner D3×D4b', 'idem')}", "ok"),
        (c(br(abs(q4b),3)+" dB", '|mediana D4b − mediana D3|', 'eval.json'), f"entre as medianas de D4b ({c(br(med(P['D4b']),3), 'PSNR mediano D4b', 'eval.json')}) e D3: abaixo de 0,10 dB, QD4b satisfeito", "ok"),
        (c("+"+br(ganho_4b,3)+" dB", 'D4b − D4, PSNR mediano', 'eval.json'), f"de D4 para D4b: recupera {c(pct(rec_4b,0), 'fração recuperada da perda de D4', 'eval.json')} da perda de D4"),
        (c(str(len(seqs('D4b'))), 'sequências de densificação distintas em D4b', 'logs de D4b'), f"sequência de densificação nas 10 execuções, com N = {c(ib(n_vals('D4b')[0]), 'N final de D4b', 'train.json')} em todas. Ainda {c(str(len(set(H['D4b']))), 'hashes distintos em D4b', 'dados/D4b/manifest.tsv')}/{len(H['D4b'])} hashes distintos")], "duas")}
<div class="aviso neutro"><h3>Ressalvas</h3>{ol([f"Pela medição em D3, D4b ainda zera {c(pct(min(zer4b_reg),0), 'fração zerada mínima em D4b no regime', 'dados/conica/')} a {c(pct(max(zer4b_reg),0), 'fração zerada máxima em D4b no regime', 'idem')} da cônica no regime (D4: {c(pct(min(zer4_reg),0), 'fração zerada mínima em D4 no regime', 'idem')} a {pct(max(zer4_reg),0)}). O confundidor enfraquece, não some.",
     f"São dois pontos de 'dose-resposta': a supressão cai muito e a razão de IQR fica em {br(rz34,3)} e {br(rr['rz'],3)}, com ICs sobrepostos.",
     "Opacidade, xy e rgb ficam como em D4. D4 × D4b isola a cônica; D3 × D4b não.",
     "O IQR do nº de gaussianas de D4b é zero: o IC desse secundário é degenerado."])}</div></div></div>""",
        ressalvas=["Leitura pela tabela do §11.12.6, fixada antes de rodar: redução de dispersão com qualidade recuperada; a atribuição à acumulação inteira se fortalece e o confundidor de D4 enfraquece, sem sumir.",
                   "A hipótese de que a perda de 0,39 dB de D4 vinha da quantização da cônica não é refutada e ganha evidência direta a favor.",
                   f"Sensibilidade no mesmo estrato (D3 run020–029 × D4b), fora do critério: razão {br(S4B_EST['rz'],3)}, IC [{br(S4B_EST['lo'],3)}; {br(S4B_EST['hi'],3)}]. Esse estrato é o bloco de maior IQR de D3, então a análise é favorável por construção.",
                   f"Tempo mediano de D4b {pct(dt_4b,1)} contra D3, registrado sem interpretação.",
                   f"Nos .ply, D4b deriva em valor (mediana 2^{ULP['D4b']} ULP) e escala e rotação diferem em {pct(dif_er['D4b'],0)} dos valores, contra {pct(dif_er['D4'],0)} em D4: a forma deixou de ficar congelada.",
                   f"R-2: o §5.1 também valia para D4, e em N = 10 a largura do IC da mediana de D4 era {br(LB['D4'],4)} dB, acima de 0,02: a série devia ir a N = 20. D4b atingiu o alvo ({br(LB['D4b'],4)} dB). H3.4 e H3.4b não dependem de N.",
                   "Verificações V0–V5 de D4b antes da série: §11.13 e dados/toolchain/verificacao_d4b.json (apêndice)."])

@add
def s_estagios():
    f3, f4 = F1["D3"], F1["D4"]
    return dict(titulo="Em estado fixo, o não-determinismo de D3 está todo no backward. Em D4, não aparece", tempo=80,
                fontes=["dados/estagios/estagios_D3.json, estagios_D4.json", "caderno 2026-10-13/14"],
                selos=[("cat", f"observação direta · {f3['reps']} repetições por degrau")], corpo=f"""
<p class="intro">Parâmetros congelados em {c(str(f3['npts']), 'pontos do teste de estágios', 'estagios_D3.json')} passos do treino. Em cada um, {c(str(f3['k']), 'repetições por ponto (fase 1)', 'idem')} repetições de forward → perda → backward, contando os hashes distintos de cada buffer.</p>
<div class="cols" style="--n:2;--g:1.6fr 1fr">
<div class="col nada">{svg_estagios()}
{livro([(f"{c(str(f3['bwd_dist']), 'repetições de backward distintas em D3', 'estagios_D3.json')}/{f3['reps']}", f"repetições do backward de D3 com gradiente diferente; forward e perda: {c(str(f3['fwd_max']), 'hashes de forward/perda em D3', 'idem')} hash em {f3['reps']}", "ref"),
        (f"{c(str(f4['eventos']), 'repetições de D4 com diferença (fase 1)', 'estagios_D4.json')}/{f4['reps']}", "repetições de D4 com qualquer diferença, nos 6 buffers. Controle positivo (D3) aprovado", "ok")], "duas")}</div>
<div class="col nada"><div class="aviso neutro" style="margin-top:0"><h3>Ressalvas</h3>{ol([f"{faixa_pct(ler_frac, 'fração do tempo de cada repetição gasta em leitura e hash', 'estagios_D*.json (tempo), pontos com N > 5 M')} do tempo de cada repetição é leitura e hash na CPU, com a GPU ociosa. Uma corrida dependente de temporização pode estar suprimida, nos dois degraus.",
     "Buffers zerados dariam hash constante. Excluído só de forma indireta: eles alimentam o otimizador, e D4 treina até PSNR ≈ 27.",
     f"Tudo idêntico em {f4['k']} repetições não refuta um evento raro: limite superior de 95% de {c(br(f4['lim'],3), 'limite superior 95% por repetição, K=20', 'estagios_D4.json')} por repetição, por passo.",
     "Cada estágio é submetido e sincronizado em separado (patch só no binding). No treino, vão num lote só: mesma aritmética, outra temporização."])}</div></div></div>""",
        ressalvas=["É a localização por estágio que o mecanismo prevê: o backward é onde estão os atômicos de float. Contraste com instrumentação idêntica nos dois degraus.",
                   "A leitura pré-definida foi corrigida em 13/out, antes dos dados, no sentido desfavorável à tese: 'tudo idêntico' em D4 não refuta forward raramente não-determinístico. A correção é diagnóstico exploratório, não desvio do pré-registro.",
                   "O JSON não grava os valores dos buffers, só hashes e contagens. Por isso a exclusão de buffers nulos é indireta.",
                   f"Agregar os 7 pontos daria um limite menor, mas supõe taxa constante entre estados, o que não foi fixado nem verificado. Não se reporta.",
                   f"Integridade: commit-base igual às tags D3 e D4; mesmas imagens sorteadas nos mesmos passos nos dois degraus ({'sim' if img_iguais else 'NÃO'}); módulo recompilado {br(min(recomp),1)} a {br(max(recomp),1)} s antes de cada execução; D4 termina com {ib(n_fim_f1)} gaussianas, o valor modal da série de D4.",
                   "A primeira tentativa travou no passo 1.050 por uso errado da API do fork (timer gravado fora de lote). A causa foi inferida pela leitura do código e corroborada pela correção; o stack da execução travada não foi capturado.",
                   "Os contadores de timers do fork confirmam que as repetições executaram forward, perda e backward e nunca o otimizador (30.140 contra 30.000; D4.log, não versionado, citado no caderno de 2026-10-14)."])

@add
def s_residual():
    return dict(titulo="O que sobra em D4 e D4b é raro, tardio e sem fonte identificada", tempo=75,
                fontes=["dados/D*/run*/run*.log", "dados/D4/trajetoria*.json", "dados/estagios/estagios_D4*.json", "dados/diag_pareado/", "caderno 2026-10-18 (PR #1)"],
                selos=[("neg", "fonte não identificada"), ("exp", "caça encerrada")], corpo=f"""
{svg_onset()}
<div class="cols fatos" style="--n:3">
<div class="col neutra"><h3>Quando aparece</h3><p>Série D4: densificação idêntica até divergir no evento {c(str(onset['D4']), 'primeiro evento divergente em D4', 'logs de D4')} (passo {c(ib(passo_ev(onset['D4'])), 'passo do evento 129', 'logs + simple_trainer.py:42-44')}). Em D4b, nenhum dos {n_ev} eventos diverge. Rastreando 1 par de D4: estado bit-idêntico em {TR_L['nbuf']} buffers até o passo {c(ib(TR_L['ultimo']), 'último passo idêntico (leve)', 'trajetoria_rep0x.json')}, e no modo denso até {c(ib(TR_D['ultimo']), 'último passo idêntico (denso)', 'trajetoria_denso_rep0x.json')}.</p></div>
<div class="col neutra"><h3>Com que frequência</h3><p>Em estado fixo, {c(str(ev_d4), 'eventos em D4, total', 'estagios_D4*.json')} evento em {c(ib(reps_d4), 'repetições de estágio em D4, total', 'idem')} repetições, só em <code>v_rgb</code> (Poisson [{c(sci(ic_tot[0]), 'IC Poisson inf, total', 'idem')}; {c(sci(ic_tot[1]), 'IC Poisson sup, total', 'idem')}], descritivo). A captura com releitura viu 0 em {ib(CAP[0]['k'])} e não separou cálculo de leitura.</p></div>
<div class="col neutra"><h3>De onde vem</h3><p>Não identificada. Por inferência, não é a soma, que em D4 é inteira. Candidata não testada: o PR #1 do VkSplat (16/out) mostra que o SSIM lê um campo além dos {doc('12', 'bytes de push constants enviados', 'caderno 2026-10-18; gs_trainer.cpp:670')} bytes de <i>push constants</i> enviados. É comportamento indefinido, em todos os degraus.</p></div></div>
<p class="nota">Nos <code>.ply</code>, D4 e D4b se correspondem gaussiana a gaussiana pelo índice e diferem por deriva de valor: mediana de 2<sup>{c(str(ULP['D4']), 'mediana log2 ULP, D4', 'dados/diag_pareado/D4.json')}</sup> e 2<sup>{c(str(ULP['D4b']), 'mediana log2 ULP, D4b', 'dados/diag_pareado/D4b.json')}</sup> ULP, em {c(pct(fr_gauss_dif['D4b'],1), 'fração de gaussianas diferentes, D4b', 'idem')} das gaussianas de D4b. Não são permutação.</p>""",
        ressalvas=["Cada rastreamento é um par só. Ler buffers sincroniza a GPU e pode mudar onde uma fonte dependente de temporização aparece.",
                   "O modo denso não monitora SH, escala e rotação: a primeira diferença no forward de 16.165 pode vir de escala ou rotação divergindo antes.",
                   "O evento único de v_rgb (fase 2, 1 em 3.406 no passo 16.050) ficou sem caracterização: memória sem ECC, e a captura com releitura não o reproduziu.",
                   "O IC de Poisson da soma supõe a mesma taxa em estados diferentes, o que não foi fixado. É descritivo.",
                   "PR #1 (lholland-amd, 16/out): executeComputeSSIMGradient envia 3*sizeof(Uniform32_t) bytes e o ssim.slang lê gradWeightSSIM no offset 12. Conferido no fork em D0, D3, D4 e D4b (gs_trainer.cpp:670). Não testado aqui. No teste de estágios, v_pixel_state deu 1 hash em todas as repetições, mais compatível com valor constante naquela condição. Afeta todos os degraus igualmente se o valor for constante.",
                   "A afirmação 'o vksplat tem 0 issues e 0 PRs' deixou de valer em 16/out (PR #1 e PR #2).",
                   "A caça à fonte residual foi encerrada por decisão minha em 15/out. Afirmação com a força declarada: a acumulação em float é a fonte dominante; em D4 resta uma fonte rara, não identificada; por inferência, não é a não-associatividade."])

@add
def s_h3b():
    pr, se, cx = H3P, H3S, H3C
    return dict(titulo="Repetibilidade não implica estabilidade: um bit devolve a dispersão", tempo=80,
                fontes=["dados/D0, D3, D4b, H3b, H3b_placebo/run*", "pre-registro §11.14, §11.15"],
                selos=[("sus", "H3b · sustentada"), ("sus", "aumento sobre D4b · sustentado"), ("exp", "placebo: setter inócuo")], corpo=f"""
<p class="intro">A partir de D4b, inverto o bit menos significativo da coordenada x de uma gaussiana inicial antes do passo 0, ou seja, 1 ULP. É uma gaussiana diferente em cada uma das {len(R['H3b'])} execuções.</p>
<div class="cols" style="--n:2;--g:1fr 1.05fr">
<div class="col nada">{svg_strip_h3b()}</div>
<div class="col nada">
{livro([(c(br(pr['rz'],3), 'razão IQR(H3b)/IQR(D0)', 'dados/D0, H3b/run*/eval.json'), f"IQR(H3b)/IQR(D0), IC [{c(br(pr['lo'],3), 'IC inf H3b×D0', 'bootstrap, seed 20260909')}; {c(br(pr['hi'],3), 'IC sup H3b×D0', 'idem')}], p = {c(br(pr['p'],3), 'Fligner D0×H3b', 'idem')}: não é menor, H3b sustentada"),
        (c(br(se['rz'],2), 'razão IQR(H3b)/IQR(D4b)', 'dados/D4b, H3b/run*/eval.json'), f"IQR(H3b)/IQR(D4b), IC [{c(br(se['lo'],2), 'IC inf H3b×D4b', 'bootstrap, seed 20260909')}; {c(br(se['hi'],1), 'IC sup H3b×D4b', 'idem')}], p = {c(br(se['p'],4), 'Fligner D4b×H3b', 'idem')}: aumento sustentado"),
        (f"{c(str(sum(plac_ok)), 'execuções placebo idênticas a D4b', 'dados/H3b_placebo/')}/{len(plac_ok)}", f"placebo, mesmo setter sem inverter bit: repete D4b (N = {ib(ref_n)} e os {n_ev} eventos). O aumento vem do bit"),
        (f"evento {c(str(ev_h3b), 'primeiro evento divergente em H3b', 'logs de H3b')}", "primeiro evento de densificação em que H3b diverge. Em D4b, nenhum")], "duas")}
<div class="aviso"><h3>Leitura, fixada antes de rodar</h3><p>D4b é repetível, mas 1 ULP numa condição inicial devolve a dispersão ao nível de D0 e de D3 (IQR(H3b)/IQR(D3) = {c(br(cx['rz'],3), 'razão IQR(H3b)/IQR(D3)', 'idem')}, IC [{br(cx['lo'],2)}; {br(cx['hi'],2)}]). Um treino repetível entrega uma amostra da distribuição, e não a distribuição.</p></div>
</div></div>""",
        ressalvas=["H3b é sustentada por omissão, pelo enunciado do §6: basta não demonstrar dispersão menor. O secundário dá evidência positiva de amplificação (IC inferior > 1).",
                   f"O IC do primário não exclui que a dispersão de H3b seja ~{br(pr['lo'],2)} da de D0.",
                   "O controle placebo foi acrescentado depois de ver o resultado de H3b (§11.15), na direção que podia enfraquecê-lo, com leitura fixada antes de rodar. N = 3, porque o teste é binário.",
                   f"Integridade: as {len(gauss_h3b)} gaussianas perturbadas são as primeiras de default_rng(20261016).permutation ({'conferido' if perm_ok else 'NÃO confere'}); exatamente 1 uint32 mudou em cada uma ({'sim' if bit_ok else 'NÃO'}); o placebo mudou 0 ({'sim' if plac_bit_ok else 'NÃO'}); posição inicial com o mesmo SHA-256 nas 13 ({'sim' if sha_ini_unico else 'NÃO'}).",
                   "Um único tipo de perturbação: o bit 0 de x da posição. Outros parâmetros e bits não foram testados.",
                   "Verificação exploratória de comparações múltiplas (Bonferroni sobre 9 comparações, 0,05/9): D3→D4 e D3→D4b passam; H3b × D4b (p ≈ 0,014) não.",
                   "Consequência para D4b: suas 10 execuções seguem praticamente uma trajetória, então a mediana de qualidade de D4b é, na prática, uma amostra da distribuição que H3b revela."])

@add
def s_nao():
    itens = ["Que o trabalho descobre o não-determinismo. Kerbl o reconheceu em 2023; um mantenedor do nerfstudio o atribuiu aos atômicos em 2024.",
             "Que o tema é inédito, ou que o fenômeno nunca foi quantificado. NerfBaselines v2 e FreeTimeGS++ quantificam; a busca está incompleta.",
             "Que nenhum trabalho mede a dispersão a seed fixa. O protocolo de seed do NerfBaselines v2 é indeterminado.",
             "Que D3 reduz a dispersão. Nenhuma H3.1–H3.3 se sustenta em N = 30.",
             f"Que as {len(R['D3'])} execuções de D3 são nominalmente idênticas entre si. Há três estratos de ambiente.",
             f"Que a acumulação inteira elimina a dispersão. H3.4 e H3.4b estão refutadas: {h_d4[0]}/{h_d4[1]} e {len(set(H['D4b']))}/{len(H['D4b'])} hashes distintos.",
             "Que a redução de dispersão se deve só à soma inteira. O confundidor da cônica enfraqueceu em D4b, mas não sumiu.",
             "Que ponto fixo de 32 bits substitui o float sem custo. A faixa dinâmica do gradiente de cônica não cabe nele.",
             "Que um treino repetível é estável. Um bit invertido devolve a dispersão (H3b).",
             "Que a fonte residual é X, nem que é o defeito do PR #1, que não foi testado.",
             "Que H2 foi avaliada no ponto de parada pré-registrado (R-1), ou que o §5.2 precedeu o primeiro cálculo de escala.",
             "Que D4 elimina a dependência de VK_EXT_shader_atomic_float, ou que -fp-mode fast autoriza reassociação."]
    return dict(titulo="O que eu não posso afirmar", tempo=50, fontes=["caderno, seção 'O que NÃO pode ser afirmado' e entradas de 2026-10-15 a 2026-10-18", "dados/*/"],
                selos=[], cls="solto", corpo=f'<ol class="nao">{"".join(f"<li>{x}</li>" for x in itens)}</ol>',
                ressalvas=["A lista do caderno tem itens superados que não entraram: 'que D4 funciona: nunca foi executado'; 'os 20 runs de D3' (são 30); 'a perda de 0,39 dB é o custo do determinismo' (agora há evidência direta contra, D4b); 'se sabe quando a divergência de D4 começa' (há dois pares rastreados).",
                           "Também ficam de fora, mas valem: que o Mesa/RADV mudou nas séries (não mudou); que a atualização de libc6 de 21/set afeta as métricas (hipótese não testada); que o acumulador de D4b nunca estoura para termos (só o acumulado foi medido; o limite por termo garante para K ≤ 2¹³)."])

@add
def s_auditoria():
    def q(k):
        d_ = GITC.get(k)
        return f"{dm(d_.date())} {d_.hour:02d}h{d_.minute:02d}" if d_ else "?"
    def delta(a, b):
        if a is None or b is None:
            return "?"
        m = int((b - a).total_seconds() // 60)
        return f"{m} min" if abs(m) < 120 else f"{m/60:.1f} h".replace(".", ",") if abs(m) < 2880 else f"{round(m/1440)} dias"
    pasta_d0 = dt.datetime.strptime(inicio_d0, "%Y%m%d_%H%M%S").replace(tzinfo=dt.timezone(dt.timedelta(hours=-3)))
    linhas = [("f02183b", "protocolo de D0–D3", f"{delta(GITC['f02183b'], pasta_d0)} antes da 1ª execução de D0", "ok"),
              ("aa79cf9", "desvio §5.2 (teste de escala)", f"{delta(GITC['6418e81'], GITC['aa79cf9'])} depois de D0–D2 com N = 20, {delta(GITC['aa79cf9'], GITC['b876397'])} antes do 2º bloco de D3 entrar no git; o cabeçalho diz 09/set", "mau"),
              ("02722af", "adendo de D4 (§11)", f"{delta(GITC['02722af'], SNAP['D4'])} antes da série; parâmetros vistos D0–D3 (D-3)", "meio"),
              ("b8b766d", "§11.11, SHA de D4", f"{delta(SNAP['D4'], GITC['b8b766d'])} depois da série; commit e tag já no remoto", "meio"),
              ("5a3b4a7", "adendo de D4b (§11.12)", f"{delta(GITC['5a3b4a7'], SNAP['D4b'])} antes da série", "ok"),
              ("8787bde", "adendo de H3b (§11.14)", f"{delta(GITC['8787bde'], SNAP['H3b'])} antes da série", "ok"),
              ("c138f67", "placebo (§11.15)", f"depois do resultado de H3b; {delta(GITC['c138f67'], SNAP['H3b_placebo'])} antes da série placebo", "meio")]
    for sha, _, rel, _k in linhas:
        c(q(sha), f"data do commit {sha}", "git log do repositório do TCC")
    tab = "".join(f"<tr class='{k}'><td><code>{sha}</code></td><td class='n'>{q(sha)}</td><td>{o_}</td><td>{rel}</td></tr>" for sha, o_, rel, k in linhas)
    achados = [f"<b>R-1, não declarado.</b> O §5.1 manda parar com o IC da mediana ≤ {doc('0,02 dB', 'largura-alvo do IC da mediana', 'pre-registro §5.1')} ou N = 50. Em N = 30, D0 a D3 tinham {', '.join(c(br(LB[d],3), f'largura do IC da mediana, {d}, N=30', f'dados/{d}/run*/eval.json, Le Boudec') for d in DEG[:4])} dB. Parei em 30.",
               f"<b>R-2, não declarado.</b> D4 com N = 10 tinha {c(br(LB['D4'],3), 'largura do IC da mediana, D4', 'dados/D4, Le Boudec')} dB: devia ir a N = 20. D4b atingiu o alvo ({c(br(LB['D4b'],3), 'largura do IC da mediana, D4b', 'dados/D4b, Le Boudec')} dB). H3.4 não depende de N.",
               "<b>Data do §5.2.</b> O git prova que o desvio veio antes de D3 chegar a N = 20, mas não que veio antes do primeiro cálculo de escala.",
               "<b>Defeito no código original</b> (PR #1 do VkSplat, 16/out): <i>push constants</i> lidas além do enviado no SSIM, em todos os degraus. Não testado."]
    return dict(titulo="Conferência do protocolo: o que o git prova, e dois desvios não declarados", tempo=70,
                fontes=["git log do repositório do TCC", "dados/*/ambiente-serie-*.json", "pre-registro §5.1", "caderno 2026-10-18"],
                selos=[("neg", "R-1 e R-2 · a declarar")], corpo=f"""
<div class="cols" style="--n:2;--g:1.12fr .88fr">
<div class="col nada"><h3>Commits do pré-registro, contra as séries</h3><table class="tab git2"><tr><th>commit</th><th class="n">quando</th><th>o quê</th><th>em relação aos dados</th></tr>{tab}</table></div>
<div class="col nada"><h3>O que a conferência achou</h3><ul class="achados">{''.join(f"<li>{x}</li>" for x in achados)}</ul>
<p class="nota">Proposta: declarar R-1 e R-2 no pré-registro por entrada datada, como os desvios D-1 a D-13.</p></div></div>""",
        ressalvas=["Horários dos commits pelo git (fuso −03:00); horário de início das séries pelo nome do ambiente-serie-*.json de cada série, em hora local; início de D0 pela pasta de saída no eval.json.",
                   "O §5.2 tem cabeçalho 'Data: 2026-09-09', mas entra no histórico em aa79cf9 (20/set 22h46), 4 min depois do início do segundo bloco de D3. O primeiro código versionado com Fligner-Killeen é de 05/out (f66123e). 'Nenhum teste de escala antes desta especificação' é declaração, não verificável pelo git.",
                   "A entrada de 2026-09-09 do caderno e a seção 'Feito' citam commits errados (879dc87 para o estágio 1; aa79cf9 como de 09/set).",
                   "R-1 e R-2 são do §5.1 (regra de parada por largura do IC da mediana, Le Boudec). H1, H3.4 e H3.4b não dependem de N; H2 e o poder do §5.2 dependem.",
                   "Repositório privado: a anterioridade do pré-registro só é verificável por terceiros se o repositório e o fork ficarem públicos, ou houver cópia datada (slide de validação)."])

@add
def s_cronograma():
    falta = ["Declarar R-1 e R-2 no pré-registro, por entrada datada",
             "Decidir se testo o defeito do PR #1 como candidata à fonte residual (teste barato) ou se fica como ameaça declarada",
             "Copiar os .ply para a nuvem: hoje há cópia única no HD externo",
             "Monitorar FreeTimeGS++ e o protocolo de seed do NerfBaselines"]
    return dict(titulo=f"Os experimentos terminaram. Faltam {dias_dep} dias para o depósito", tempo=60,
                fontes=["pivo/PLANO.md §1 (depósito)", "caderno 2026-10-15 a 2026-10-18"], selos=[], corpo=f"""
{svg_tempo()}
<p class="nota tempo">Contagem a partir de {dm(REF)} ({'data da reunião' if ARGS.data else 'data de geração; passe --data com a data da reunião'}): {c(str(dias_dep), 'dias até o depósito', 'gerador, a partir das datas')} dias até {dm(DEPOSITO)}.</p>
<div class="cols" style="--n:2;--g:1fr 1fr">
<div class="col nada"><h3>Feito desde 15/out</h3>{ul(["D4b, com adendo e verificações antes da série", "Diagnóstico pareado dos .ply de D3, D4 e D4b", "H3b, com o controle placebo", "H4 declarada não executada: a comparação com o artigo do VkSplat não vale sem PNG e sem a mesma convenção de LPIPS"])}</div>
<div class="col nada"><h3>Falta</h3>{ol(falta)}</div></div>""",
        ressalvas=["H4 foi cortada por decisão minha em 16/out. O PLANO §4 já a listava entre os cortes de escopo-base, e o pré-registro §8 registra que a comparação de valores absolutos com o artigo não é válida (images_4_png × JPEG; LPIPS-VGG com convenção herdada).",
                   "Só a cópia em nuvem ainda usa máquina. O resto é decisão ou registro.",
                   "O PR #1 oferece um teste barato da candidata à fonte residual; ele não foi executado."])

@add
def s_validar():
    itens = [("Tema e título", "<i>Reprodutibilidade em treino de 3D Gaussian Splatting: dispersão entre execuções, acumulação atômica não-associativa e a comparabilidade de resultados publicados.</i>"),
             ("Escopo final", "H4 cortada; D4b e H3b executados. O senhor concorda com o corte e com a inclusão?"),
             ("Desvios R-1 e R-2", "Declaro no pré-registro por entrada datada, sem reabrir as séries?"),
             ("Defeito do PR #1", "Testo antes do depósito, ou fica como ameaça à validade declarada?"),
             ("Banca", "Nomes e data da defesa."),
             ("Verificabilidade e contato", "Torno públicos o repositório e o fork, ou guardo cópia datada? Posso perguntar ao autor do NerfBaselines qual foi o protocolo de seed?")]
    return dict(titulo="O que preciso validar com o senhor", tempo=60, fontes=["pivo/PLANO.md §1, §7", "caderno 2026-09-21 e 2026-10-18"], selos=[], cls="solto",
                corpo='<ol class="decisoes">' + "".join(f"<li><h3>{a}</h3><p>{b}</p></li>" for a, b in itens) + "</ol>",
                ressalvas=["Se não der para decidir tudo na reunião, as perguntas com prazo são o escopo final, o PR #1 e a banca.",
                           "A pergunta ao autor do NerfBaselines decide se a medição a seed fixa é diferencial do trabalho; a alternativa sem contato é inspecionar o runner deles."])

@add
def s_extensoes():
    return dict(titulo="Extensões, fora do prazo", tempo=15, fontes=["pivo/PLANO.md §2.5", "dados/D2, D3/run*/train.json"], selos=[], cls="solto", corpo=colunas([
        ("Fechar o que D4 deixou", ul(["Testar o defeito do PR #1 como fonte residual.",
                                         "Acumulação de 64 bits ou somatório reprodutível (Demmel e Nguyen; Collange et al.) para cobrir a faixa dinâmica.",
                                         f"Tornar determinística só a fase ComputeStats do Morton; desligá-lo custou {c(pct(morton_pct,0), 'custo de tempo de D3 contra D2', 'train.json')} de tempo."]), "neutra"),
        ("Ampliar o alcance", ul(["Outras cenas e a densificação MCMC.", "Outras perturbações em H3b: parâmetros e bits.", "Outras GPUs e drivers; o 3DGS em CUDA e o gsplat."]), "neutra"),
        ("Devolver", ul(["Issue no VkSplat com as medições e os patches de D4 e D4b."]), "ok")]),
        ressalvas=["Slide de fechamento rápido; pode ser pulado se o tempo apertar."])

@add
def s_apendice():
    tot_ok = sum(INT[d]["limpos"] == INT[d]["n"] == INT[d]["dev0"] == INT[d]["gpu"] and INT[d]["emul"] == 0 and len(INT[d]["commits"]) == 1 for d in TODAS)
    v3 = VER["V3"]["itens"]
    v4b = [VER4B[k]["ok"] for k in ("V2", "V3", "V4", "V5")]
    comp4b = VER4B.get("compilados", [])
    linhas = [("Séries", f"{c(str(n_exec_tot), 'execuções conferidas', 'dados/*/run*')} execuções em {len(TODAS)} séries: {c(str(tot_ok), 'séries com todas as checagens ok', 'env.json e logs')} de {len(TODAS)} com um único commit, árvore limpa, TRAIN_DEVICE 0, GPU RADV GFX1201 selecionada e nenhum USE_EMULATED nos logs."),
              ("Ambiente", f"{c(str(len(AMB)), 'execuções com ambiente.json', 'dados/*/run*/ambiente.json')} execuções com <code>ambiente.json</code>, todas com Mesa {esc(', '.join(sorted(mesa_v)))} e libc {esc(', '.join(sorted(libc_v)))}. Para as {n_exec_tot - len(AMB)} anteriores, o dpkg.log não registra {cad('mudança de Mesa', 'Mesa constante nas 80 primeiras execuções', 'caderno 2026-09-21 (dpkg.log, não versionado)')}."),
              ("Compilador", f"T0: o slangc {esc(T0['slangc_versao'])} reproduziu {c(str(T0['contagem'].get('IDENTICO',0)), '.spv idênticos no T0', 'dados/toolchain/reproducao.json')} de {len(T0['resultados'])} .spv do upstream bit a bit."),
              ("D3 → D4", f"V2: {c(str(len(VER['V2']['alterados'])), 'arquivos alterados D3→D4', 'dados/toolchain/verificacao_d4.json')} arquivos, {len(VER['V2']['extra'])} a mais. V3 ({sum(v3.values())} de {len(v3)} ok): <code>OpAtomicIAdd</code> ×9, <code>OpAtomicFAddEXT</code> ×0, +{VER['V3']['deltas']['round']} round, +{VER['V3']['deltas']['clamp']} clamp."),
              ("D4 → D4b", f"V2–V5: {c(str(sum(v4b)), 'verificações ok em D4b', 'dados/toolchain/verificacao_d4b.json')} de 4 ok; {len(VER4B['V2']['alterados'])} arquivos alterados e <code>default_update_state</code> bit-idêntico; {len(comp4b)} jobs, {sum(x.get('returncode',0) != 0 for x in comp4b)} falhas e {sum(bool(x.get('saida')) for x in comp4b)} avisos."),
              ("H3b", f"Gaussianas perturbadas = <code>permutation(20261016)[:10]</code>: {'sim' if perm_ok else 'NÃO'}. 1 <code>uint32</code> alterado em cada: {'sim' if bit_ok else 'NÃO'}. Placebo com 0: {'sim' if plac_bit_ok else 'NÃO'}. Mesma posição inicial nas 13: {'sim' if sha_ini_unico else 'NÃO'}."),
              ("Estágios", f"Mesmas imagens sorteadas nos mesmos passos em D3 e D4; módulo recompilado {br(min(recomp),1)} a {br(max(recomp),1)} s antes de cada execução.")]
    return dict(titulo="Apêndice: integridade das séries e do binário", tempo=0, cls="solto", fontes=["dados/*/run*/env.json, ambiente.json, run*.log", "dados/toolchain/", "dados/estagios/"],
                selos=[("exp", "reserva")], corpo='<table class="tab app">' + "".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in linhas) + "</table>"
                + '<p class="nota">D4 e D4b ainda exigem VK_EXT_shader_atomic_float: as outras variantes de backward e o morton_sort.slang continuam com atômicos de float.</p>',
                ressalvas=["Slide de reserva: só se o professor perguntar sobre integridade.",
                           "'Nenhum USE_EMULATED' e 'GPU selecionada' são conferidos nos logs sem códigos ANSI.",
                           "As execuções anteriores a 21/set não têm ambiente.json; a constância do Mesa nelas vem do dpkg.log e do inventário de 25/ago (caderno 2026-09-21)."])

# ================================================================== render
CSS = """
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:#0f172a;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:#0f172a}
::selection{background:#99f6e4;color:#0f172a}
section{display:none;position:absolute;inset:0;margin:auto;width:min(100vw,177.78vh);height:min(56.25vw,100vh);background:#fff;padding:2.9% 4% 4.6%;overflow:hidden;font-size:min(1.38vw,2.45vh);font-variant-numeric:tabular-nums;line-height:1.38}
section.ativo{display:block}
body.todos section{display:block!important;position:relative;inset:auto;margin:0 auto 6px;width:1600px;height:900px;font-size:22px}
body.todos section.capa{display:flex!important}
section.capa.ativo{display:flex}
section.capa{flex-direction:column;justify-content:center;padding-left:6%;padding-right:6%}
h1{font-size:3em;line-height:1.04;margin:0 0 .35em;letter-spacing:-.025em;max-width:16em;text-wrap:balance}
h2{font-size:1.62em;line-height:1.14;margin:0;letter-spacing:-.015em;text-wrap:balance;max-width:30em}
h3{font-size:1em;margin:0 0 .35em;line-height:1.25}
p{margin:.3em 0}ul,ol{margin:.2em 0;padding-left:1.2em}li{margin:.24em 0}
code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.86em;background:#f1f5f9;padding:.05em .3em;border-radius:4px}
.sub{font-size:1.25em;color:#334155;max-width:34em;margin:0 0 .6em}
.prov{display:inline-block;font-size:.6em;vertical-align:middle;color:#475569;border:1px solid #cbd5e1;border-radius:999px;padding:.15em .6em;margin-left:.3em}
.byline{color:#475569;font-size:.92em;margin:0 0 2.2em}
.pauta{display:grid;grid-template-columns:repeat(5,1fr);gap:1em;padding:0;margin:0;list-style:none;counter-reset:p;max-width:62em}
.pauta li{counter-increment:p;border-top:2px solid #0f172a;padding-top:.5em;font-size:.95em;line-height:1.3}
.pauta li::before{content:counter(p);display:block;font-weight:750;font-size:1.3em;color:#0f766e;margin-bottom:.15em}
.motivo{position:absolute;right:6%;top:9%;width:13%;opacity:.95}
header{display:flex;justify-content:space-between;align-items:flex-start;gap:1.2em;margin-bottom:.7em}
.selos{display:flex;flex-direction:column;align-items:flex-end;gap:.32em;flex:none}
.selo{font-size:.66em;font-weight:700;letter-spacing:.02em;padding:.42em .8em;border-radius:999px;white-space:nowrap}
.selo.cat{background:#0f172a;color:#fff}.selo.sus{background:#ccfbf1;color:#134e4a}.selo.ref{background:#ffedd5;color:#9a3412}
.selo.neg{background:#e2e8f0;color:#1e293b}.selo.exp{background:#fff;color:#334155;box-shadow:inset 0 0 0 1.5px #94a3b8}.selo.and{background:#fef9c3;color:#713f12}
footer{position:absolute;left:4%;right:4%;bottom:1.3%;display:flex;justify-content:space-between;gap:2em;font-size:.64em;color:#64748b;border-top:1px solid #e2e8f0;padding-top:.45em}
.dag{color:#9a3412;font-weight:700;font-size:.7em;margin-left:.08em}
.livro{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;border-top:1px solid #cbd5e1;margin:.7em 0 .5em}
.livro>div{padding:.5em 1em .1em 0}.livro>div+div{padding-left:1em;border-left:1px solid #e2e8f0}
.livro b{display:block;font-size:1.6em;font-weight:750;letter-spacing:-.02em;line-height:1.08;white-space:nowrap}
.livro span{display:block;font-size:.8em;color:#475569;line-height:1.3;margin-top:.3em}
.livro .ok b{color:#0f766e}.livro .ref b{color:#9a3412}
.livro.duas{grid-auto-flow:row;grid-template-columns:1fr 1fr}.livro.tres{margin-top:.2em}
.livro.tres b{font-size:1.25em}
.livro.duas>div:nth-child(odd){border-left:0;padding-left:0}.livro.duas>div:nth-child(n+3){border-top:1px solid #e2e8f0;margin-top:.35em}
.livro.duas b{font-size:1.45em}
.tab.git2{font-size:.76em}.tab.git2 tr.mau td{color:#9a3412}.tab.git2 tr.meio td:last-child{color:#7c2d12}
ul.achados{padding-left:1.1em;font-size:.84em}ul.achados li{margin:.15em 0 .55em}
.cols{display:grid;grid-template-columns:var(--g,repeat(var(--n),1fr));gap:1.7em;align-items:start}
.col>h3{border-top:2px solid #0f172a;padding-top:.45em}
.col.nada>h3{border-top:0;padding-top:0}
.col>h3:not(:first-child){margin-top:.9em}
.tab th.n{text-align:right;padding-right:1.1em}
.depois{margin-top:1em}
.nw{white-space:nowrap}
.livro.pilha{grid-auto-flow:row;grid-auto-columns:auto;margin-top:0}
.livro.pilha>div+div{border-left:0;padding-left:0;border-top:1px solid #e2e8f0;margin-top:.3em}
.col.ok>h3{border-top-color:#0f766e;color:#115e59}.col.ref>h3{border-top-color:#c2410c;color:#9a3412}.col.neutra>h3{border-top-color:#94a3b8;color:#334155}
.col.antes>h3{border-top-color:#c2410c}.col.agora>h3{border-top-color:#0f766e}
.col.pergunta{background:#eff6ff;border:1px solid #bfdbfe;border-radius:10px;padding:.8em 1em}
.col.pergunta h3{border:0;padding:0;color:#1e3a8a}
.tit{font-style:italic;color:#334155;margin-bottom:.6em}
.nota{color:#475569;font-size:.84em;margin-top:.6em}
.intro{margin:0 0 .4em;color:#334155}
.eq{background:#0f172a;color:#e2e8f0;border-radius:10px;padding:.8em 1.1em;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:1.05em;line-height:1.8;margin:.6em 0}
.eq .r{color:#fdba74}.eq .g2{color:#5eead4}
.tl{display:grid;grid-template-columns:repeat(5,1fr);gap:1em;margin:.2em 0 1.1em}
.tl>div{border-top:3px solid #334155;padding-top:.45em;font-size:.8em;line-height:1.34;color:#334155}
.tl .ano{display:block;font-weight:750;color:#c2410c;font-size:1.2em}.tl b{display:block;color:#0f172a;margin-bottom:.15em}
.rec{display:inline-block;font-size:.85em;color:#9a3412;border:1px dashed #fdba74;border-radius:4px;padding:0 .35em;margin-top:.2em}
.faixa{font-size:.8em;color:#334155;background:#f8fafc;border-radius:8px;padding:.45em .8em;margin:.1em 0 .8em}
.tab{width:100%;border-collapse:collapse;font-size:.8em}
.tab th{text-align:left;font-weight:650;border-bottom:1.5px solid #0f172a;padding:.3em .5em .3em 0;color:#0f172a}
.tab td{border-bottom:1px solid #e2e8f0;padding:.34em .6em .34em 0;vertical-align:top}
.tab td.n{text-align:right;white-space:nowrap;padding-right:1.1em}
.tab td.src{color:#64748b;white-space:nowrap}
.tab.grande{font-size:.9em}.tab .rodape{color:#475569;border-bottom:0}
.tab tr.soma td{border-top:1.5px solid #0f172a;font-weight:600}
.tab.app th{width:9em;vertical-align:top;border-bottom:1px solid #e2e8f0;padding-top:.5em}.tab.app td{padding:.5em 0}
.tab.app{font-size:.86em}
ul.git{list-style:none;padding:0;font-size:.8em}ul.git li{margin:.0 0 .5em;line-height:1.32}ul.git b{display:block;font-weight:650}
.aviso{background:#fff7ed;border:1px solid #fed7aa;border-radius:10px;padding:.6em .9em;font-size:.82em;margin-top:.5em}
.aviso h3{color:#9a3412;margin-bottom:.2em}.aviso p{margin:0}
.aviso.neutro{background:#f8fafc;border-color:#e2e8f0}.aviso.neutro h3{color:#0f172a}.aviso ol{margin:0;padding-left:1.1em}.aviso li{margin:.15em 0}
.fatos .col h3{font-size:.9em;margin-bottom:.2em}.fatos p{font-size:.82em;line-height:1.33;margin:0}
ol.nao{columns:2;column-gap:2.4em;font-size:.94em;padding-left:1.5em;margin-top:.2em}ol.nao li{break-inside:avoid;margin:0 0 .55em;padding-left:.2em}
ol.nao li::marker{color:#9a3412;font-weight:700}
ol.decisoes{display:grid;grid-template-columns:1fr 1fr;gap:.9em 2.2em;padding-left:1.3em;margin-top:.3em}
ol.decisoes li::marker{font-weight:750;color:#1e3a8a}ol.decisoes h3{margin:0 0 .15em}ol.decisoes p{margin:0;color:#334155;font-size:.9em}
ol.opcoes{padding-left:1.4em}ol.opcoes li{margin:.4em 0}ol.opcoes li::marker{font-weight:750;color:#1e3a8a}
section.solto{font-size:min(1.6vw,2.84vh)}body.todos section.solto{font-size:25.5px}
.escada{display:flex;gap:1%;align-items:flex-end;height:37%;margin:.1em 0 .5em}
.deg{flex:1;border:1.5px solid var(--c);border-radius:9px;padding:.45em .65em;background:color-mix(in srgb,var(--c) 9%,#fff);display:flex;flex-direction:column}
.deg b{font-size:1.5em;color:color-mix(in srgb,var(--c) 78%,#000);line-height:1}.deg p{font-weight:600;font-size:.82em;margin:.25em 0 .1em;line-height:1.22}
.deg small{color:#475569;font-size:.76em;line-height:1.25}.deg em{margin-top:auto;font-style:normal;color:#475569;font-size:.76em}
.deg code{font-size:.95em;background:none;padding:0}
svg.g{width:100%;height:auto;display:block}
svg .ax{font-size:12.5px;fill:#475569}svg .lb{font-size:14px;font-weight:650;fill:#0f172a}svg .vl{font-size:11.5px;font-weight:700;fill:#0f172a}
svg .sm{font-size:13px;font-weight:650}svg .cel{font-size:13px;font-weight:700}
svg .halo{paint-order:stroke;stroke:#fff;stroke-width:5px;stroke-linejoin:round}
.tempo{margin:.1em 0 .8em}
#nav{display:none}
@media print{html,body{background:#fff}section{display:block!important;position:relative;page-break-after:always;width:100vw;height:56.25vw}section.capa{display:flex!important}#nav{display:none}}
"""
JS = """
if(location.search.includes('todos')){document.body.classList.add('todos');}
const s=[...document.querySelectorAll('section')];let i=0;const n=document.getElementById('nav');
function go(k){i=Math.max(0,Math.min(s.length-1,k));s.forEach((e,j)=>e.classList.toggle('ativo',j===i));n.textContent=(i+1)+' / '+s.length;history.replaceState(null,'','#'+(i+1));}
addEventListener('keydown',e=>{if(['ArrowRight','PageDown',' '].includes(e.key)){go(i+1);e.preventDefault()}if(['ArrowLeft','PageUp'].includes(e.key)){go(i-1);e.preventDefault()}if(e.key==='Home')go(0);if(e.key==='End')go(s.length-1)});
addEventListener('click',e=>{if(e.target.closest('a'))return;go(e.clientX>innerWidth/3?i+1:i-1)});
go((parseInt(location.hash.slice(1))||1)-1);
"""


# ======================================================= versão reduzida (--reduzida)
# Pedido do aluno em 2026-10-20: sem H3b, conferência do protocolo, cronograma,
# validação e apêndice. Os arquivos completos não são lidos nem regravados.
# Os textos abaixo só mudam onde a versão completa remetia a um slide removido.
if ARGS.reduzida:
    FORA = {"s_h3b", "s_auditoria", "s_cronograma", "s_validar", "s_apendice"}
    AJUSTES = [
        ("s_capa", "corpo", '<ol class="pauta">', '<ol class="pauta" style="grid-template-columns:repeat(4,1fr)">'),
        ("s_capa", "corpo", f"<li>O que falta até {dm(DEPOSITO)}</li><li>As decisões que preciso do senhor</li>", "<li>O que fica para depois</li>"),
        ("s_capa", "ressalvas", "sua validação é a primeira decisão do slide de validação.", "sua validação fica para a conversa com o orientador."),
        ("s_literatura", "ressalvas", "(slide de validação).", "(a decidir com o orientador)."),
        ("s_metodo", "ressalvas", "A cronologia dos commits está no slide de conferência do protocolo.", "A cronologia dos commits está no git e no caderno de 2026-10-18."),
        ("s_h1h2", "corpo", "antes do ponto de parada do §5.1 (desvio R-1, slide de conferência).", "antes do ponto de parada do §5.1, um desvio que ainda não foi declarado."),
        ("s_d4b", "ressalvas", "dados/toolchain/verificacao_d4b.json (apêndice).", "dados/toolchain/verificacao_d4b.json."),
        ("s_nao", "corpo", "Que H2 foi avaliada no ponto de parada pré-registrado (R-1), ou", "Que H2 foi avaliada no ponto de parada pré-registrado (a série parou em N = 30 sem desvio declarado), ou"),
    ]
    for sid, campo, a, b in AJUSTES:
        d = next(x for x in SLIDES if x["id"] == sid)
        if campo == "corpo":
            assert d["corpo"].count(a) == 1, (sid, a)
            d["corpo"] = d["corpo"].replace(a, b)
        else:
            hits = [i for i, t in enumerate(d["ressalvas"]) if a in t]
            assert len(hits) == 1, (sid, a)
            d["ressalvas"][hits[0]] = d["ressalvas"][hits[0]].replace(a, b)
    novo = {}
    for d in [x for x in SLIDES if x["id"] not in FORA]:
        novo[d["n"]] = len(novo) + 1
    REG[:] = [dict(r, slide=novo[r["slide"]]) for r in REG if r["slide"] in novo
              and not (r["slide"] == 1 and r["rotulo"] == "data de depósito")]
    SLIDES[:] = [x for x in SLIDES if x["id"] not in FORA]
    for d in SLIDES:
        d["n"] = novo[d["n"]]

total = len(SLIDES)
partes = []
for d in SLIDES:
    tem_dag = any(r["tipo"] == "caderno" and r["slide"] == d["n"] for r in REG)
    fontes = " · ".join(esc(f) for f in d["fontes"])
    nota_dag = '<span class="dag">†</span> número só no caderno de campo, sem arquivo em dados/' if tem_dag else ""
    rod = " · ".join(x for x in (f"Fontes: {fontes}" if fontes else "", nota_dag) if x)
    foot = f'<footer><span>{rod}</span><span>{d["n"]} / {total}</span></footer>'
    if d.get("cls") == "capa":
        partes.append(f'<section class="capa">{d["corpo"]}{foot}</section>')
        continue
    selos = "".join(f'<span class="selo {k}">{esc(t)}</span>' for k, t in d["selos"])
    head = f'<header><h2>{d["titulo"]}</h2>{f"<div class=selos>{selos}</div>" if selos else ""}</header>'
    partes.append(f'<section class="{d.get("cls", "")}">{head}{d["corpo"]}{foot}</section>')

CORPO = re.sub(r'(<text[^>]*?) fill="(#[0-9a-fA-F]{3,6})"', r'\1 style="fill:\2"', "".join(partes))
doc_html = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Reprodutibilidade em treino de 3DGS: TCC</title><style>{CSS}</style></head>
<body>{CORPO}<div id="nav"></div><script>{JS}</script></body></html>"""
SAIDA.write_text(doc_html, encoding="utf-8")

# =================================================================== notas
CSS_N = """
body{margin:0;background:#fff;color:#0f172a;font:17px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;font-variant-numeric:tabular-nums}
::selection{background:#99f6e4}
main{max-width:78ch;margin:0 auto;padding:3em 1.5em 5em}
h1{font-size:1.8em;line-height:1.15;margin:0 0 .3em;letter-spacing:-.015em}
h2{font-size:1.2em;margin:2.4em 0 .2em;padding-top:1em;border-top:2px solid #0f172a;line-height:1.25}
h3{font-size:.95em;margin:1.1em 0 .3em;color:#334155}
.meta{color:#475569;margin:0 0 .6em}
ol,ul{padding-left:1.3em}li{margin:.35em 0}
table{width:100%;border-collapse:collapse;font-size:.86em}
th{text-align:left;border-bottom:1.5px solid #0f172a;padding:.3em .5em .3em 0}
td{border-bottom:1px solid #e2e8f0;padding:.3em .6em .3em 0;vertical-align:top}
td.v{white-space:nowrap;font-weight:650}
.t-caderno td.v{color:#9a3412}.tipo{color:#64748b;white-space:nowrap}
code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.88em}
@media print{h2{break-before:page}}
"""
tot_s = sum(d["tempo"] for d in SLIDES)
blocos = []
for d in SLIDES:
    nums = [r for r in REG if r["slide"] == d["n"]]
    vistos, uniq = set(), []
    for r in nums:
        k = (r["valor"], r["rotulo"])
        if k not in vistos:
            vistos.add(k)
            uniq.append(r)
    tab = "".join(f'<tr class="t-{r["tipo"]}"><td class="v">{r["valor"]}</td><td>{esc(r["rotulo"])}</td><td>{esc(r["fonte"])}</td><td class="tipo">{r["tipo"]}</td></tr>' for r in uniq)
    tit = re.sub(r"<[^>]+>", "", d["titulo"])
    tempo = f"~{d['tempo']//60} min {d['tempo']%60:02d} s" if d["tempo"] else "reserva, fora do tempo"
    blocos.append(f"""<h2>{d['n']}. {tit}</h2><p class="meta">Tempo-alvo: {tempo}</p>
<h3>Ressalvas completas</h3><ol>{''.join(f'<li>{x}</li>' for x in d['ressalvas'])}</ol>
{f'<h3>Números e fontes</h3><table><tr><th>valor</th><th>o que é</th><th>fonte</th><th>tipo</th></tr>{tab}</table>' if tab else ''}""")
notas = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Notas da apresentação ao Prof. Gilvan</title><style>{CSS_N}</style></head><body><main>
<h1>Notas da apresentação ao Prof. Gilvan</h1>
<p class="meta">Gerado por <code>apresentacao/gerar_apresentacao.py</code>. {total} slides; tempo-alvo somado: {tot_s//60} min {tot_s%60:02d} s, para um limite de 20 min. Contagem de dias a partir de {dm(REF)}/{REF.year} ({'data da reunião' if ARGS.data else 'data de geração'}).</p>
<p class="meta">Tipos de fonte: <b>calculado</b> = calculado pelo gerador a partir do arquivo citado; <b>documento</b> = número que existe só em documento versionado; <b>caderno</b> = número que existe só no caderno de campo (saída de terminal ou projeção), marcado com † no slide.</p>
{''.join(blocos)}
</main></body></html>"""
SAIDA_NOTAS.write_text(notas, encoding="utf-8")

# ============================================================ conferencia
print(f"escrito: {SAIDA.name} ({total} slides, {len(doc_html)//1024} KB) e {SAIDA_NOTAS.name}; tempo-alvo {tot_s/60:.1f} min")
print(f"H1 {n_dist}/{n_exec}  D0 {h1_d0}  D4 {h_d4}")
print(f"H2 {h2_k}/{h2_n}={100*h2_frac:.2f}%  IC={np.round(100*h2_ic,2)}  N10={100*h2_por_n[10]:.1f} N20={100*h2_por_n[20]:.1f}  blocos={[round(100*x,1) for x in h2_bloco]}  D2 blocos={[round(100*x,1) for x in h2_bloco_d2]}")
for h in H3:
    print(f"  {h['a']}->{h['b']}: p={h['p']:.4f} rz={h['rz']:.3f} IC=[{h['lo']:.3f},{h['hi']:.3f}] {'SUST' if h['ok'] else 'nao'}")
print(f"  global p={p_global:.3f}  N20 D0xD3 p={p_n20:.4f} rz={rz_n20:.3f}  var IQR D3 blocos={var_d3:.2f}  IQB={ {d:[round(x,4) for x in v] for d,v in IQB.items()} }")
print(f"D3xD4 p={p34:.4f} rz={rz34:.4f} IC=[{lo34:.4f},{hi34:.4f}] | estrato p={p34s:.4f} rz={rz34s:.4f} IC=[{lo34s:.4f},{hi34s:.4f}] | N p={p34n:.2e} rz={rz34n:.5f} IC=[{lo34n:.5f},{hi34n:.5f}]")
print(f"dPSNR={dq:.4f} dT={100*dt_pct:.1f}% morton={100*morton_pct:.1f}%  S={S_ESC} p99<1 desde {P99_DESDE}  S_reg={S_REGIME} capac={ {k:round(v,2) for k,v in CAPAC.items()} }")
print(f"esp10k={ {k:round(v,3) for k,v in MAX_ESP_10K.items()} } razao denso={ {k:round(v,1) for k,v in RAZ_DENSO.items()} }")
print(f"ply: ms={mesmo_ms} byte={ident_b} fr_gauss=[{min(fr_gauss):.4f},{max(fr_gauss):.4f}] pos=[{min(fr_pos):.3f},{max(fr_pos):.3f}] esc=[{min(fr_esc):.3f},{max(fr_esc):.3f}] rot=[{min(fr_rot):.3f},{max(fr_rot):.3f}]")
print(f"onset={onset} ev={n_ev} grupo={grupo_d4} seqs={seq_d4}  TR_L={TR_L['ultimo']}->{TR_L['primeiro']} ({len(TR_L['dif'])} buf)  TR_D={TR_D['ultimo']}->{TR_D['primeiro']} {[b for _,b in TR_D['dif']]}")
print(f"F1={F1}  ler={[round(x,3) for x in ler_frac]}  img_iguais={img_iguais} recomp={[round(x,2) for x in recomp]}")
print(f"F2={F2}  CAP={CAP}  reps={reps_d4} ev={ev_d4} IC={ic_tot}  n_inst={n_inst} modal={n_modal_d4}")
print(f"INT={ {d:(v['n'],len(v['commits']),v['limpos'],v['dev0'],v['gpu'],v['emul']) for d,v in INT.items()} } AMB={len(AMB)} mesa={mesa_v} libc={libc_v}")
print(f"sim float32={sim_f} int32={sim_i}  ex=({ex_a},{ex_b})  inicio_d0={inicio_d0}  dias_dep={dias_dep} janela={janela}  serie_h={serie_h:.2f}")
print(f"TOTAL {n_dist_tot}/{n_exec_tot}  D4b hashes {len(set(H['D4b']))}/{len(H['D4b'])}  H3b {len(set(H['H3b']))}/{len(H['H3b'])}")
print(f"D3xD4b p={S4B['p']:.2e} rz={S4B['rz']:.4f} IC=[{S4B['lo']:.4f},{S4B['hi']:.4f}] | estrato rz={S4B_EST['rz']:.3f} IC=[{S4B_EST['lo']:.3f},{S4B_EST['hi']:.3f}] p={S4B_EST['p']:.1e}")
print(f"QD4b {q4b:+.4f}  med D4b {med(P['D4b']):.4f}  D4b-D4 {ganho_4b:+.4f}  rec {rec_4b:.3f}  dt_4b {100*dt_4b:.1f}%  seqs D4b {len(seqs('D4b'))}  N {n_vals('D4b')}  onset D4b {onset['D4b']}")
print(f"H3b pri p={H3P['p']:.3f} rz={H3P['rz']:.3f} IC=[{H3P['lo']:.3f},{H3P['hi']:.3f}] refutada={h3_refutada} | sec p={H3S['p']:.4f} rz={H3S['rz']:.2f} IC=[{H3S['lo']:.3f},{H3S['hi']:.3f}] aumento={h3_aumento} | ctx rz={H3C['rz']:.3f} IC=[{H3C['lo']:.3f},{H3C['hi']:.3f}] p={H3C['p']:.3f}")
print(f"H3b IQR {iqr(P['H3b']):.4f} med {med(P['H3b']):.4f}  ev {ev_h3b}  placebo {plac_ok} PSNR {np.round(P['H3b_placebo'],4)}  perm_ok {perm_ok} bit_ok {bit_ok} plac_bit {plac_bit_ok} sha {sha_ini_unico}")
print("ZER4", {k: round(v, 2) for k, v in ZER4.items()})
print("ZER4B", {k: round(v, 2) for k, v in ZER4B.items()})
print("EST4", {k: round(v, 2) for k, v in EST4.items()})
print(f"EXP_Q {EXP_Q} MAX_C0 {MAX_C0:.3g} (2^{EXP_MAX})  opa {opa_max:.3f} acima {opa_acima}/{opa_tot}")
print(f"fpar {fpar}  dif_er {dif_er}  ULP {ULP}  fr_gauss_dif {fr_gauss_dif}")
print(f"LB { {k: round(v,4) for k,v in LB.items()} }  SW4 W={SW4.statistic:.4f} p={SW4.pvalue:.4f}")
print("GIT", {k: (v.isoformat() if v else None) for k, v in GITC.items()})
print("SNAP", {k: v.isoformat() for k, v in SNAP.items()})
