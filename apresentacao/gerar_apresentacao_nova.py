#!/usr/bin/env python3
"""
Apresentação nova ao Prof. Gilvan (2026-10-22), em forma de história, para
responder às perguntas que ele fez em 20/out:
  1. defina/estabeleça bem o problema;  2. mostre/ilustre o problema;
  3. trabalhos relacionados, com foco;  4. metodologia;
  5. a medida em dB não mascararia o ganho?

Não lê nem grava as apresentações anteriores (apresentacao-gilvan*.html,
apresentacao.html, notas-gilvan*.html); usa a mesma estética.

Regras herdadas do gerador anterior:
- número que vem de dados/ é calculado aqui (função `c`);
- número que só existe em documento versionado entra por `doc`;
- número que só existe no caderno de campo entra por `cad` e leva adaga;
- cada número fica registrado nas notas, com a fonte.

Uso:   python3 apresentacao/gerar_apresentacao_nova.py [--data AAAA-MM-DD]
Saída: apresentacao/apresentacao-gilvan-nova.html  (setas, espaço ou clique; ?todos empilha)
       apresentacao/notas-gilvan-nova.html         (fala, ressalvas, números e fontes)
"""
import argparse, base64, datetime as dt, html, io, itertools, json, math, re
from pathlib import Path
import numpy as np
from scipy.stats import fligner
from PIL import Image
from matplotlib import colormaps

ap = argparse.ArgumentParser()
ap.add_argument("--data", help="data da reunião, AAAA-MM-DD")
ARGS = ap.parse_args()

AQUI = Path(__file__).resolve().parent
DADOS = AQUI.parent / "pivo-reprodutibilidade-3dgs" / "dados"
VISTAS = AQUI / "imagens" / "vistas"
SAIDA = AQUI / "apresentacao-gilvan-nova.html"
SAIDA_NOTAS = AQUI / "notas-gilvan-nova.html"
SERIES = ["D0", "D1", "D2", "D3", "D4", "D4b", "H3b", "H3b_placebo"]
SEED, B, LIM = 20260909, 10000, 0.10          # pre-registro §5.2 e §6

# ======================================================= registro de números
REG, _SL = [], [0]

def _r(txt, rot, fonte, tipo):
    REG.append(dict(slide=_SL[0], valor=txt, rotulo=rot, fonte=fonte, tipo=tipo))
    return txt

def c(txt, rot, fonte):
    return _r(txt, rot, fonte, "calculado")

def doc(txt, rot, fonte):
    return _r(txt, rot, fonte, "documento")

# ================================================================ formatação
SUP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")

def br(x, nd=2):
    s = f"{abs(x):,.{nd}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("−" if x < 0 and float(s.replace(".", "").replace(",", ".")) != 0 else "") + s

def ib(x):
    return br(x, 0)

def pct(x, nd=1):
    return br(100 * x, nd) + "%"

def sci(x, nd=1):
    e = math.floor(math.log10(abs(x)))
    m = x / 10 ** e
    if round(m, nd) >= 10:
        m, e = m / 10, e + 1
    return f"{br(m, nd)}·10{str(e).translate(SUP)}"

def vezes(rz):
    f = 1 / rz
    return (ib(f) if f >= 10 else br(f, 1)) + "×"

def dm(d):
    return f"{d.day:02d}/{['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'][d.month-1]}"

esc = lambda s: html.escape(s, quote=False)
ul = lambda xs: "<ul>" + "".join(f"<li>{x}</li>" for x in xs) + "</ul>"

# ===================================================================== dados
def carregar(s):
    runs = []
    for rd in sorted((DADOS / s).glob("run*")):
        ev = json.load(open(rd / "eval.json"))
        tr = json.load(open(rd / "train.json"))
        ims = ev["images"]
        runs.append(dict(idx=int(rd.name[3:]), psnr=ev["mean"]["psnr"], ssim=ev["mean"]["ssim"],
                         lpa=ev["mean"]["lpips_alex"], t=tr["time_elapsed"],
                         vista=[im["psnr"] for im in ims],
                         nomes=[im["im_train"].split("/")[-1] for im in ims],
                         mse=float(np.mean([10 ** (-im["psnr"] / 10) for im in ims]))))
    hashes = [l.split("\t")[3] for l in open(DADOS / s / "manifest.tsv") if l.split("\t")[1:2] == ["splat.ply"]]
    return runs, hashes

R, H = {}, {}
for s in SERIES:
    R[s], H[s] = carregar(s)
arr = lambda s, k: np.array([r[k] for r in R[s]], float)
P = {s: arr(s, "psnr") for s in SERIES}
MSE = {s: arr(s, "mse") for s in SERIES}
SS = {s: arr(s, "ssim") for s in SERIES}
LA = {s: arr(s, "lpa") for s in SERIES}
T = {s: arr(s, "t") for s in SERIES}
IDX = {s: np.array([r["idx"] for r in R[s]]) for s in SERIES}
NOMES = R["D0"][0]["nomes"]
assert all(r["nomes"] == NOMES for s in SERIES for r in R[s]), "vistas em ordem diferente entre execuções"
assert all(len(H[s]) == len(R[s]) for s in SERIES)

iqr = lambda v: float(np.subtract(*np.percentile(v, [75, 25])))
med = lambda v: float(np.median(v))

def boot(x, y, rng):
    bs = []
    for _ in range(B):
        ix = iqr(rng.choice(x, len(x)))
        bs.append(iqr(rng.choice(y, len(y))) / ix if ix > 0 else np.nan)
    return np.nanpercentile(bs, [2.5, 97.5])

def s52(x, y, rng=None):
    """§5.2: Fligner, razão IQR(y)/IQR(x), IC 95% bootstrap; gerador novo de seed 20260909 se rng não vier"""
    lo, hi = boot(x, y, rng if rng is not None else np.random.default_rng(SEED))
    return dict(p=fligner(x, y).pvalue, rz=iqr(y) / iqr(x), lo=lo, hi=hi)

# ---- H1
h_tot = [h for s in SERIES for h in H[s]]
n_tot, n_dist = len(h_tot), len(set(h_tot))
d0_hash = H["D0"]

# ---- H2 (como no gerador anterior e no caderno de 2026-09-22)
pares = list(itertools.combinations(P["D0"], 2))
h2_k, h2_n = sum(abs(a - b) >= LIM for a, b in pares), len(pares)
_rng = np.random.default_rng(SEED)
_fr = []
for _ in range(B):
    smp = _rng.choice(P["D0"], len(P["D0"]))
    dd = np.abs(smp[:, None] - smp[None, :])[np.triu_indices(len(smp), 1)]
    _fr.append(np.mean(dd >= LIM))
h2_ic = np.percentile(_fr, [2.5, 97.5])
ampl_d0 = float(np.ptp(P["D0"]))

# ---- H3.1–H3.3: gerador encadeado na ordem do caderno de 2026-09-22
_rng = np.random.default_rng(SEED)
H3 = {}
for a, b in [("D0", "D1"), ("D1", "D2"), ("D2", "D3"), ("D0", "D3")]:
    H3[(a, b)] = s52(P[a], P[b], _rng)
H03 = H3[("D0", "D3")]

# ---- D3 -> D4, D3 -> D4b, H3b (geradores novos, como no gerador anterior)
S34 = s52(P["D3"], P["D4"])
S4B = s52(P["D3"], P["D4b"])
dq4 = med(P["D4"]) - med(P["D3"])
q4b = med(P["D4b"]) - med(P["D3"])
dt_4b_d0 = med(T["D4b"]) / med(T["D0"]) - 1
dt_4b_d3 = med(T["D4b"]) / med(T["D3"]) - 1

# ---- pergunta do dB (exploratório, 2026-10-22)
METR = [("PSNR (dB)", P, "pré-registrada"), ("MSE (linear)", MSE, "exploratória"),
        ("SSIM", SS, "exploratória"), ("LPIPS", LA, "exploratória")]
CONTR = [("D0", "D3"), ("D3", "D4b")]
MX = {}
for nome, M, _ in METR:
    for a, b in CONTR:
        MX[(nome, a, b)] = H03 if (M is P and (a, b) == ("D0", "D3")) else (S4B if M is P else s52(M[a], M[b]))
mse_010 = 10 ** (LIM / 10) - 1

# ---- mapas de dispersão por pixel (apresentacao/escolher_vistas.py, rodado em 2026-10-22)
RES = json.load(open(VISTAS / "resumo.json"))
SM = RES["std_media_por_vista"]
rz_px = np.array(SM["D4b"]) / np.array(SM["D0"])
rz_px3 = np.array(SM["D3"]) / np.array(SM["D0"])
ESC = RES["escolhidas"]
NV = lambda papel, s: ESC[papel]["std_media"][s] / 257          # 16 bits -> níveis de 8 bits

# ---- mecanismo: exemplo e simulação (iguais aos do gerador anterior)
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

REF = dt.date.fromisoformat(ARGS.data) if ARGS.data else None
data_txt = f"reunião de {dm(REF)}/{REF.year}" if REF else "outubro de 2026"

# ================================================================== imagens
def webp(nome, w=1000):
    im = Image.open(VISTAS / nome).convert("RGB")
    im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "WEBP", quality=84, method=6)
    return "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()

IMGS = {}
for papel in ("tipica", "extrema"):
    v = ESC[papel]["vista"]
    for k, arq in (("gt", "gt"), ("d0", "std_D0"), ("d4b", "std_D4b")):
        IMGS[f"{papel}-{k}"] = webp(f"{papel}_v{v:02d}_{arq}.png")
IMG_CSS = "".join(f".im-{k}{{background-image:url({u})}}" for k, u in IMGS.items())
_lut = colormaps["inferno"](np.linspace(0, 1, 11))[:, :3]
INFERNO = ",".join(f"rgb({int(round(r*255))},{int(round(g*255))},{int(round(b_*255))}) {i*10}%" for i, (r, g, b_) in enumerate(_lut))

def figura(papel, paineis, rotulos):
    """paineis: lista de (chave, título, legenda). Mesma escala de cor para todos os mapas da vista."""
    k = len(paineis)
    vmax = ESC[papel]["vmax"] / 257
    o = [f'<div class="fig" style="--k:{k}">']
    for i, (ch, tit, leg) in enumerate(paineis):
        col = i + 1
        o.append(f'<h4 style="grid-column:{col};grid-row:1">{tit}</h4>')
        o.append(f'<div class="im im-{papel}-{ch}" style="grid-column:{col};grid-row:2" role="img" aria-label="{esc(rotulos[i])}"></div>')
        o.append(f'<p class="leg" style="grid-column:{col};grid-row:3">{leg}</p>')
    rot_topo = "topo da escala de cor, vista " + str(ESC[papel]["vista"])
    o.append(f'<div class="cbt" style="grid-column:{k+1};grid-row:1">σ</div>')
    o.append(f'<div class="cb" style="grid-column:{k+1};grid-row:2;background:linear-gradient(to top,{INFERNO})">'
             f'<span style="top:0">{c(ib(vmax), rot_topo, "p99,5 do mapa de D0; resumo.json")}</span>'
             f'<span style="top:50%">{ib(vmax/2)}</span><span style="top:100%">0</span></div>')
    o.append("</div>")
    return "".join(o)

# ===================================================================== SVG
COR = {"D0": "#c2410c", "D1": "#d97706", "D2": "#b7791f", "D3": "#64748b", "D4": "#0f766e", "D4b": "#0369a1", "H3b": "#7c3aed"}
CINZA = "#cbd5e1"

def svg_ganhos():
    W, Hh, ml, mr = 1000, 330, 390, 30
    x = P["D0"]
    lo, hi = x.min() - 0.008, x.max() + 0.03
    tx = lambda v: ml + (v - lo) / (hi - lo) * (W - ml - mr)
    y0 = 50
    o = [f'<svg viewBox="0 0 {W} {Hh}" class="g" role="img" aria-label="PSNR das 30 execuções de D0 e ganhos publicados na mesma escala">']
    o.append(f'<text x="{ml-18}" y="{y0+6}" text-anchor="end" class="lb">30 execuções idênticas</text>')
    for v in x:
        o.append(f'<circle cx="{tx(v):.1f}" cy="{y0}" r="8" fill="{COR["D0"]}" fill-opacity=".45"/>')
    xa, xb = tx(x.min()), tx(x.max())
    o.append(f'<path d="M{xa:.1f},{y0+20} v8 H{xb:.1f} v-8" fill="none" stroke="#0f172a" stroke-width="1.6"/>')
    o.append(f'<text x="{(xa+xb)/2:.1f}" y="{y0+50}" text-anchor="middle" class="lb">{c(br(ampl_d0,2), "amplitude de PSNR em D0", "dados/D0/run*/eval.json")} dB entre a pior e a melhor</text>')
    lit = [("gsplat, recurso novo", 0.03), ("gsplat, “paridade” declarada", 0.05), ("Mip-Splatting × 3DGS retreinado", 0.09),
           ("gsplat, recurso novo", 0.11), ("gsplat, recurso novo", 0.18)]
    y = 150
    o.append(f'<text x="{ml-18}" y="{y-16}" text-anchor="end" class="ax">ganhos publicados, na mesma régua:</text>')
    for k, (nome, d) in enumerate(lit):
        doc(f"+{br(d)} dB", f"ganho publicado: {nome}", "pre-registro §6 (levantamento de 2026-08-26, conferido em 18/out)")
        yy = y + k * 34
        o.append(f'<text x="{ml-18}" y="{yy+15}" text-anchor="end" class="ax">+{br(d)} dB · {esc(nome)}</text>')
        o.append(f'<rect x="{xa:.1f}" y="{yy}" width="{tx(x.min()+d)-xa:.1f}" height="20" rx="3" fill="#334155"/>')
    o.append(f'<line x1="{xb:.1f}" x2="{xb:.1f}" y1="{y0+30}" y2="{y+4*34+26}" stroke="{COR["D0"]}" stroke-width="1.6" stroke-dasharray="5 4"/>')
    o.append("</svg>")
    return "".join(o)

ESC_COLS = ["D0", "D1", "D2", "D3", "D4", "D4b"]
_todos = np.concatenate([P[s] for s in ESC_COLS])
Y_LO = math.floor((_todos.min() - 0.03) * 20) / 20
Y_HI = math.ceil((_todos.max() + 0.02) * 20) / 20

def svg_escada(fase):
    W, Hh, ml, mr, mt, mb = 1000, 350, 84, 16, 12, 64
    ty = lambda v: mt + (Y_HI - v) / (Y_HI - Y_LO) * (Hh - mt - mb)
    cw = (W - ml - mr) / len(ESC_COLS)
    o = [f'<svg viewBox="0 0 {W} {Hh}" class="g" role="img" aria-label="PSNR de cada execução, por degrau da escada">']
    for v in np.arange(math.ceil(Y_LO * 10 - 1e-9) / 10, Y_HI + 1e-9, 0.1):
        o.append(f'<line x1="{ml}" x2="{W-mr}" y1="{ty(v):.1f}" y2="{ty(v):.1f}" stroke="#eef2f7"/>')
        o.append(f'<text x="{ml-10}" y="{ty(v)+5:.1f}" text-anchor="end" class="ax">{br(v,1)}</text>')
    o.append(f'<text x="18" y="{(mt+Hh-mb)/2:.0f}" transform="rotate(-90 18 {(mt+Hh-mb)/2:.0f})" text-anchor="middle" class="ax">PSNR (dB)</text>')
    if fase == 2:
        y3 = ty(med(P["D3"]))
        o.append(f'<line x1="{ml+cw*3.1:.1f}" x2="{W-mr:.1f}" y1="{y3:.1f}" y2="{y3:.1f}" stroke="{COR["D3"]}" stroke-width="1.5" stroke-dasharray="6 4"/>')
        o.append(f'<text x="{ml+cw*4.5:.1f}" y="{y3-10:.1f}" text-anchor="middle" class="ax halo">mediana de D3</text>')
    rng = np.random.default_rng(7)
    for i, s in enumerate(ESC_COLS):
        cx = ml + cw * (i + .5)
        oculto = fase == 1 and s in ("D4", "D4b")
        apagado = fase == 2 and s in ("D0", "D1", "D2")
        cor = COR[s]
        if oculto:
            o.append(f'<rect x="{cx-cw*.36:.1f}" y="{mt+8}" width="{cw*.72:.1f}" height="{Hh-mt-mb-16}" rx="10" fill="#f8fafc" stroke="#e2e8f0" stroke-dasharray="5 5"/>')
            o.append(f'<text x="{cx:.0f}" y="{(mt+Hh-mb)/2+12:.0f}" text-anchor="middle" style="font-size:40px;fill:#cbd5e1;font-weight:700">?</text>')
        else:
            op = .28 if apagado else 1
            q1, q3 = np.percentile(P[s], [25, 75])
            o.append(f'<rect x="{cx-cw*.34:.1f}" y="{ty(q3):.1f}" width="{cw*.68:.1f}" height="{max(ty(q1)-ty(q3),2):.1f}" fill="{cor}" fill-opacity="{.16*op:.2f}"/>')
            o.append(f'<line x1="{cx-cw*.38:.1f}" x2="{cx+cw*.38:.1f}" y1="{ty(med(P[s])):.1f}" y2="{ty(med(P[s])):.1f}" stroke="{cor}" stroke-opacity="{op}" stroke-width="2.5"/>')
            for v in P[s]:
                o.append(f'<circle cx="{cx+rng.uniform(-cw*.27,cw*.27):.1f}" cy="{ty(v):.1f}" r="5.5" fill="{cor}" fill-opacity="{.7*op:.2f}"/>')
        tc = "#94a3b8" if oculto or apagado else "#0f172a"
        o.append(f'<text x="{cx:.0f}" y="{Hh-38}" text-anchor="middle" class="lb" style="fill:{tc}">{s}</text>')
        if not oculto:
            o.append(f'<text x="{cx:.0f}" y="{Hh-14}" text-anchor="middle" class="ax">IQR {c(br(iqr(P[s]),3), f"IQR de PSNR de {s}", f"dados/{s}/run*/eval.json")} · N {len(P[s])}</text>')
    if fase == 2:
        x4, x4b = ml + cw * 4.5, ml + cw * 5.5
        o.append(f'<text x="{x4:.0f}" y="{ty(P["D4"].max())-20:.1f}" text-anchor="middle" class="vl halo" style="fill:#9a3412;font-size:20px">{c(br(dq4,2), "PSNR mediano D4 − D3", "eval.json")} dB</text>')
        o.append(f'<text x="{x4b:.0f}" y="{ty(P["D4b"].min())+34:.1f}" text-anchor="middle" class="vl halo" style="fill:{COR["D4b"]};font-size:20px">{br(q4b,2)} dB</text>')
    o.append("</svg>")
    return "".join(o)

def html_escada():
    itens = [("D0", "código original", "é a referência"),
             ("D1", "+ ordem das imagens fixa", "o código original não semeia o embaralhamento"),
             ("D2", "+ kernel do backward fixo", "escolha automática de kernel"),
             ("D3", "+ sem reordenação Morton", "a permutação e 6 somas atômicas"),
             ("D4", "+ soma em inteiro (ponto fixo)", "as 9 somas atômicas em float do backward"),
             ("D4b", "D4 com a escala da cônica refeita", "a escala de D4, que zerava gradientes")]
    o = ['<div class="escada">']
    for i, (s, a, b) in enumerate(itens):
        pre = {"D0": "", "D4b": "corrige: "}.get(s, "tira: ")
        o.append(f'<div class="deg" style="--c:{COR[s]};height:{58+i*8.4:.1f}%"><b>{s}</b><p>{esc(a)}</p>'
                 f'<small>{pre}{esc(b)}</small>'
                 f'<em>N = {c(str(len(R[s])), f"execuções de {s}", f"dados/{s}/run*")}</em></div>')
    o.append("</div>")
    return "".join(o)

# =================================================================== slides
SLIDES = []

def add(fn):
    _SL[0] = len(SLIDES) + 1
    d = fn()
    d["n"], d["id"] = _SL[0], fn.__name__
    SLIDES.append(d)
    return fn

@add
def s_capa():
    return dict(cls="capa", kicker="", titulo="Capa", tempo=20, fontes=[], selos=[], corpo=f"""
<h1>Reprodutibilidade em treino de 3D&nbsp;Gaussian&nbsp;Splatting</h1>
<p class="sub">Se eu treinar o mesmo modelo duas vezes, obtenho o mesmo resultado?</p>
<p class="byline">TCC · Engenharia de Computação · UFC · Orientador: Prof. Gilvan · {data_txt}</p>
<ol class="pauta"><li>O problema</li><li>Trabalhos relacionados</li><li>Metodologia</li><li>Resultados</li><li>O dB mascara o ganho?</li></ol>""",
        fala="Vou contar o trabalho como uma história, na ordem das perguntas que o senhor fez: o problema, o que já existe, como medi, o que encontrei e, no fim, a pergunta sobre o dB, que levou a um achado novo.",
        ressalvas=["A pauta segue as cinco perguntas do orientador de 20/out, na ordem em que foram feitas."])

@add
def s_gancho():
    chips = "".join(f'<code class="hash">{h[:8]}</code>' for h in d0_hash)
    return dict(kicker="O problema", titulo="Treinei o mesmo modelo 30 vezes e obtive 30 modelos diferentes", tempo=45,
                fontes=["dados/D0/manifest.tsv", "dados/*/manifest.tsv"], selos=[("cat", "H1 · confirmada")], corpo=f"""
<div class="hashes">{chips}</div>
<p class="frase">Mesma cena, mesma configuração, mesmo código, mesma máquina. Cada código acima é a impressão digital (SHA-256) do modelo treinado: {c(str(len(set(d0_hash))), "hashes distintos em D0", "dados/D0/manifest.tsv")} de {c(str(len(d0_hash)), "execuções de D0", "dados/D0/manifest.tsv")} são diferentes.</p>
<p class="nota">Em todas as séries do trabalho: {c(str(n_dist), "hashes distintos, todas as séries", "dados/*/manifest.tsv")} modelos distintos em {c(str(n_tot), "execuções medidas, todas as séries", "dados/*/run*")} execuções.</p>""",
        fala="Comecei com um teste simples: rodar o mesmo treino 30 vezes, sem mudar nada. Se o treino fosse reprodutível, os 30 arquivos seriam idênticos. Não há dois iguais. Nas 153 execuções do trabalho inteiro, também não.",
        ressalvas=["O hash é do splat.ply final. Hash distinto prova que os modelos diferem em pelo menos um bit, não que diferem muito: o tamanho da diferença vem nos próximos slides.",
                   "Em D0 o embaralhamento das imagens não é semeado pelo código original; por isso o slide diz 'mesma configuração' e não 'mesma seed'. De D1 em diante a ordem é fixa, e os hashes continuam todos distintos.",
                   "Os 153 incluem D0–D4 (130), D4b (10), H3b (10) e o controle placebo (3)."])

@add
def s_imagem_problema():
    e = ESC["tipica"]
    fig = figura("tipica", [("gt", "Foto de referência", f"vista {e['vista']} de 24, a de dispersão típica"),
                            ("d0", f"Onde as {len(R['D0'])} execuções discordam", "preto: o pixel sai igual em todas")],
                 ["foto de referência do jardim", "mapa de desvio-padrão por pixel entre as 30 execuções de D0"])
    return dict(kicker="O problema, em imagem", titulo="Os 30 modelos discordam sobretudo no fundo da cena", tempo=50, cls="figura",
                fontes=["imagens de validação de D0 (máquina de treino)", "apresentacao/escolher_vistas.py"], selos=[], corpo=f"""
{fig}
<p class="frase">A cor mede quanto cada pixel muda de uma execução para outra (desvio-padrão, em níveis de cinza de 0 a 255). Em média, {c(br(NV("tipica","D0"),1), "σ médio por pixel, D0, vista típica", "resumo.json (std_media/257)")} níveis; no fundo, passa de {ib(e["vmax"]/257)}.</p>""",
        fala="Para ver onde os modelos diferem, calculei, pixel a pixel, o desvio-padrão entre as 30 renderizações da mesma vista. A mesa, que aparece bem em todas as fotos, quase não muda. O que muda é o fundo: céu, folhagem distante, a casa. São regiões pouco observadas, onde o treino tem mais liberdade.",
        ressalvas=["Vista escolhida por regra fixada antes de ver as imagens: a de σ médio mais próximo da mediana das 24 vistas em D0 (apresentacao/escolher_vistas.py).",
                   "Escala de cor: 0 até o percentil 99,5 do mapa de D0 nessa vista; acima disso satura (0,5% dos pixels).",
                   "Os PNG de validação têm 16 bits por canal; o σ foi convertido para níveis de 8 bits dividindo por 257.",
                   "'Regiões pouco observadas' é interpretação visual, não medida."])

@add
def s_ganhos():
    return dict(kicker="Por que isso importa", titulo="A variação tem o tamanho dos ganhos que os artigos publicam", tempo=60,
                fontes=["dados/D0/run*/eval.json", "pre-registro §6"], selos=[("sus", "H2 · sustentada, margem estreita")], corpo=f"""
{svg_ganhos()}
<p class="frase">Sem mudar nada, {c(str(h2_k), "pares de D0 com |ΔPSNR| ≥ 0,10 dB", "dados/D0/run*/eval.json")} dos {c(str(h2_n), "pares de D0", "C(30,2)")} pares de execuções diferem 0,10&nbsp;dB ou mais: {c(pct(h2_k/h2_n,0), "fração H2", "idem")} (IC 95%: {c(pct(h2_ic[0],0), "IC 95% de H2, inferior", "bootstrap, seed 20260909")} a {c(pct(h2_ic[1],0), "IC 95% de H2, superior", "idem")}).</p>""",
        fala="Por que isso importa? Porque artigos da área apresentam ganhos de 0,03 a 0,18 dB. O próprio gsplat declara paridade com uma diferença de 0,05 dB. A variação entre as minhas 30 execuções idênticas é de 0,19 dB: qualquer um desses ganhos cabe dentro dela.",
        ressalvas=["Os ganhos publicados são médias sobre as cenas do Mip-NeRF 360; a variação aqui é de uma cena (garden). A comparação é de ordem de grandeza.",
                   "Os ganhos vêm do levantamento de 26/ago (pre-registro §6), conferidos nas fontes em 18/out: gsplat, Tabelas 1 e 2; Mip-Splatting, Tabela 4.",
                   "O IC de H2 não exclui 5%: a margem é estreita. O critério pré-registrado é a fração observada (≥ 5%), e o IC não pode virar critério depois de ver os dados.",
                   "R-1: H2 foi avaliada em N = 30, antes do ponto de parada do §5.1 (largura do IC da mediana ≤ 0,02 dB ou N = 50). Desvio ainda não declarado no pré-registro."])

@add
def s_definicao():
    return dict(kicker="O problema, definido", titulo="Uma diferença entre métodos só significa algo se for maior que a variação do próprio treino", tempo=60,
                fontes=["pre-registro §3, §5.2, §6"], selos=[], cls="solto", corpo=f"""
<div class="defs">
<div><h3>Execução idêntica</h3><p>mesma cena, configuração, commit, máquina e ambiente de software</p></div>
<div><h3>Dispersão</h3><p>quanto o PSNR varia entre execuções idênticas, medida pelo intervalo interquartil (IQR)</p></div>
<div><h3>Relevante</h3><p>quando pares de execuções idênticas diferem {doc("0,10 dB", "limiar de relevância", "pre-registro §6")} ou mais, a ordem dos ganhos publicados</p></div></div>
<div class="perguntas">
<p class="tit-q">Pergunta do trabalho</p>
<ol><li><b>Quanto</b> o treino do 3DGS varia entre execuções idênticas?</li>
<li><b>Por quê</b> ele varia?</li>
<li><b>Dá para remover</b> a causa sem perder qualidade?</li></ol></div>""",
        fala="Então o problema, dito com precisão: uma comparação entre dois métodos só quer dizer algo se a diferença for maior que a variação do próprio treino. Para medir isso, preciso de três definições, e o trabalho responde a três perguntas: quanto varia, por quê e se dá para remover a causa.",
        ressalvas=["IQR em vez de desvio-padrão: o plano estatístico é não-paramétrico (pre-registro §5.2).",
                   "O PSNR é a média das 24 imagens de validação da cena garden, em precisão total do eval.json (pre-registro §3)."])

@add
def s_mecanismo():
    return dict(kicker="Por que acontece", titulo="Na GPU, a ordem das somas muda a cada execução, e em float32 a ordem muda o resultado", tempo=60,
                fontes=["numpy float32 neste gerador", "pre-registro §11.3"], selos=[], cls="solto", corpo=f"""
<div class="cols" style="--n:2">
<div class="col nada">
<div class="eq"><div>(16.777.216 + 1) + 1 = <b class="r">{c(ib(float(ex_a)), "(2^24+1)+1 em float32", "numpy float32")}</b></div>
<div>16.777.216 + (1 + 1) = <b class="g2">{c(ib(float(ex_b)), "2^24+(1+1) em float32", "numpy float32")}</b></div></div>
<p class="nota">Os mesmos três números, em float32. Muda só a ordem.</p></div>
<div class="col nada">
<p>No treino, milhares de threads somam gradientes no mesmo endereço de memória (adição atômica). A ordem depende de qual thread chega primeiro, e isso muda a cada execução.</p>
<div class="livro"><div class="ref"><b>{c(str(sim_f), "somas float32 distintas na simulação", "gerador, seed 0")}</b><span>resultados diferentes ao somar os mesmos {c(ib(SIM_N), "valores na simulação", "gerador")} números em {c(str(SIM_ORD), "ordens na simulação", "gerador")} ordens, em float32</span></div>
<div class="ok"><b>{c(str(sim_i), "somas int32 distintas na simulação", "gerador, seed 0")}</b><span>resultado, com os mesmos números convertidos para inteiro</span></div></div>
<p>Em inteiro a ordem não importa. Essa é a ideia da intervenção.</p></div></div>""",
        fala="O motivo é aritmético. Em float32, somar na ordem A ou na ordem B pode dar resultados diferentes; o exemplo da esquerda mostra isso com três números. No treino, milhares de threads somam no mesmo endereço, e quem chega primeiro muda a cada execução. Em inteiro, a soma não depende da ordem. Daí veio a intervenção que testei.",
        ressalvas=["A simulação é ilustrativa: valores sorteados (normal, σ = 10⁻⁶, seed 0, escala 2⁴⁰ no inteiro), não gradientes reais. Outra seed dá outra contagem em float32; em inteiro dá sempre 1.",
                   "A associatividade da soma inteira com estouro vem da composição de duas cláusulas da especificação SPIR-V (OpAtomicIAdd e OpIAdd). A especificação Vulkan não foi conferida (pre-registro §11.3).",
                   "No VkSplat há 9 sítios de soma atômica em float32 por implementação do backward (pre-registro, inventário)."])

@add
def s_relacionados():
    S, N_, A, X = '<span class="ck s">sim</span>', '<span class="ck n">não</span>', '<span class="ck a">só afirma</span>', '<span class="ck x">—</span>'
    linhas = [("Repositório oficial do 3DGS, issue #89 (2023)", "mantenedor: “there will always be SOME randomness caused by GPU scheduling”", N_, A, N_),
              ("nerfstudio, issue #2996 (2024)", "mantenedor atribui aos atômicos de ponto flutuante", N_, A, N_),
              ("NerfBaselines v2 (2025)", f"σ de ±{doc('0,02', 'σ de PSNR do 3DGS no NerfBaselines v2', 'caderno 2026-09-21 (Tabela 2 do artigo)')} dB em {doc('4', 'treinos por método no NerfBaselines v2', 'caderno 2026-09-21')} treinos", S, N_, N_),
              ("FreeTimeGS++ v3 (2026, 4DGS)", f"{doc('10', 'execuções no FreeTimeGS++ v3', 'caderno 2026-09-21')} execuções; causa: “small stochastic differences”", S, N_, N_),
              (None, "Fora do 3DGS", "", "", ""),
              ("Redes neurais: Zhuang et al. (2021); Summers e Dinneen (2021)", "medem a variação e o custo de treino determinístico", S, S, S),
              ("Soma reprodutível: Demmel e Nguyen (2013); Collange et al. (2015)", "algoritmos de soma independente da ordem", X, X, S),
              ("Este trabalho (3DGS)", f"{n_tot} execuções, escada de ablação, soma inteira no backward", S, S, S)]
    tr = []
    for nome, det, a, b, cc in linhas:
        if nome is None:
            tr.append(f'<tr class="sep"><td colspan="4">{det}</td></tr>')
            continue
        cls = ' class="eu"' if nome.startswith("Este") else ""
        tr.append(f'<tr{cls}><td><b>{nome}</b><span>{det}</span></td><td>{a}</td><td>{b}</td><td>{cc}</td></tr>')
    return dict(kicker="Trabalhos relacionados", titulo="No 3DGS, a variação já foi notada e medida. Falta isolar a causa e intervir nela", tempo=75,
                fontes=["PLANO.md §2.1.1, §2.1.3", "caderno 2026-09-21 e 2026-10-18", "bibliografia/fichamento.md B.3, B.6, C.2, C.3"], selos=[], corpo=f"""
<table class="rel"><tr><th></th><th>Mede a variação</th><th>Isola a causa</th><th>Intervém na causa</th></tr>{''.join(tr)}</table>
<p class="nota">A soma em ponto fixo não é método novo. A contribuição é aplicá-la ao backward do 3DGS e medir o efeito, com a causa isolada por ablação.</p>""",
        fala="O que já existe? Dentro do 3DGS, quatro trabalhos são os mais próximos. Os dois primeiros notam o fenômeno e apontam uma causa, mas não medem. Os dois seguintes medem a variação, mas não investigam a causa. Fora do 3DGS, há os dois ingredientes: em redes neurais, a variação foi medida e atribuída, e em computação numérica há somas que não dependem da ordem. O trabalho junta as duas coisas no backward do 3DGS.",
        ressalvas=["Issue #89: a conta que responde (Snosixtyboo) assina 'Bernhard' e é COLLABORATOR do repositório; que seja Kerbl é inferência, por isso o slide diz 'mantenedor'. A issue foi fechada sem correção.",
                   "nerfstudio #2996: a atribuição é do mantenedor maturk (COLLABORATOR), sem medição. Citações reconferidas na fonte primária em 18/out.",
                   "NerfBaselines v2 e FreeTimeGS++ v3: zero ocorrências de 'atomic', 'nondetermin', 'determinis', 'associativ' e 'floating point' no HTML do arXiv (caderno). O NerfBaselines v2 não declara o protocolo de seed; a v1 dizia fixar seeds.",
                   "O σ de ±0,02 dB do NerfBaselines é na média das 9 cenas do Mip-NeRF 360, não por cena.",
                   "A busca de originalidade não cobriu IEEE Xplore, ACM DL, Eurographics e OpenReview. 'Falta isolar a causa' vale para os trabalhos encontrados.",
                   "VkSplat (Chen; Ibrahim; Liu, 2026) não está na tabela: reporta 5 execuções com IC de 90%, mas no código o embaralhamento não é semeado; não verifiquei se o artigo discute a causa.",
                   "Zhuang et al. (2021) medem overhead de 196% a 746% para eliminar o não-determinismo em diferentes GPUs. Summers e Dinneen (2021): 'even one-bit changes in initial parameters result in models converging to vastly different values' (venue ICML 2021 não confirmado por DOI)."])

@add
def s_escada():
    return dict(kicker="Metodologia", titulo="Escada de ablação: tirar uma fonte de variação por vez e medir de novo", tempo=60,
                fontes=["pre-registro §3.1, §11.12", "dados/*/run*/env.json"], selos=[], corpo=f"""
{html_escada()}
<p class="faixa">Igual em todos os degraus: cena garden (Mip-NeRF 360), {doc('30.000', 'passos de treino', 'pre-registro §3')} passos, mesma configuração, RX 9070 XT com Vulkan, VkSplat (Chen; Ibrahim; Liu, 2026). Cada degrau é um commit.</p>""",
        fala="Para descobrir a causa, montei uma escada. Cada degrau tira uma fonte de variação e mantém as anteriores: fixar a ordem das imagens, fixar o kernel, desligar uma reordenação. Só no D4 entra a soma em inteiro. Se a dispersão cair num degrau, a fonte daquele degrau importava.",
        ressalvas=["Os degraus são cumulativos: D3 contém D1 e D2; D4 contém D3. D4b é filho de D4 e muda só a cônica (escala 2³⁰ e limite por termo de 2¹⁸ − 1, pre-registro §11.12.3).",
                   "D4 cobre a variante per-splat do backward, que D2 fixa (pre-registro §3.1).",
                   "D0–D2 têm dois estratos de ambiente (20 + 10 execuções) e D3 tem três (10 + 10 + 10). D4 e D4b correram com o ambiente congelado desde 21/set.",
                   "Densificação ADC; RADV/Mesa 25.2.8 em todas as séries."])

@add
def s_regras():
    linhas = [("Existe variação?", "H1", "execuções idênticas dão modelos diferentes", "refutada se as 30 de D0 tiverem o mesmo hash"),
              ("Ela importa?", "H2", "a variação tem a ordem dos ganhos publicados", "sustentada se ≥ 5% dos pares de D0 diferirem ≥ 0,10 dB"),
              ("O degrau reduz?", "H3", "cada degrau reduz a dispersão", "sustentada se o teste de Fligner-Killeen rejeitar (p < 0,05) e o IC 95% da razão de IQR ficar todo abaixo de 1"),
              ("A soma inteira elimina?", "H3.4", "D4 e D4b dão modelos idênticos", "refutada se houver hashes distintos")]
    tr = "".join(f"<tr><td class='q'>{q}</td><td><b>{h}</b> · {a}</td><td>{x}</td></tr>" for q, h, a, x in linhas)
    return dict(kicker="Metodologia", titulo="As regras de decisão ficaram em commit antes de qualquer teste", tempo=55,
                fontes=["pre-registro §5.2, §6, §11.12.6"], selos=[], cls="solto", corpo=f"""
<table class="tab regras"><tr><th>Pergunta</th><th>Hipótese</th><th>Critério</th></tr>{tr}</table>
<p class="faixa">H1, H2 e D4b: critério escrito antes da série. H3: escrito depois de ver os descritivos parciais e antes de qualquer teste, como o pré-registro declara. IC bootstrap com {doc('10.000', 'reamostragens bootstrap', 'pre-registro §5.2')} reamostragens. Os outros desvios estão nas notas.</p>""",
        fala="E para não me enganar com os dados, escrevi as regras antes de testar: cada pergunta tem uma hipótese e um critério, guardados em commit. A comparação entre degraus usa a razão do IQR, com intervalo de confiança por bootstrap. Onde a ordem não foi a ideal, isso está declarado.",
        ressalvas=["O teste do §5.2 (Fligner-Killeen + IC bootstrap da razão de IQR) foi especificado depois de ver os descritivos de D0–D3 em N = 10 e N = 20; declarado no próprio pré-registro.",
                   "Os parâmetros de D4 foram fixados depois de ver a dispersão de D0–D3; declarado no §11.3.",
                   "R-1 (não declarado): H2 avaliada em N = 30, antes do ponto de parada do §5.1. R-2 (não declarado): pelo §5.1, D4 devia ir a N = 20.",
                   "H3b usa D4b como base, e não D4 como dizia o §6 (desvio D-11); 'substancialmente menor' foi operado pelo §5.2 (D-12)."])

@add
def s_d0d3():
    h = H03
    return dict(kicker="Resultados", titulo="Tirar as fontes óbvias não reduziu a dispersão do PSNR médio", tempo=45,
                fontes=["dados/D0–D3/run*/eval.json", "pre-registro §5.2"], selos=[("neg", "H3.1–H3.3 · não estabelecidas")], corpo=f"""
{svg_escada(1)}
<p class="frase">De D0 para D3, o IQR cai para {c(br(h['rz'],2), 'razão de IQR D3/D0', 'dados/D0, D3/run*/eval.json')} do original, mas o IC 95% vai de {c(br(h['lo'],2), 'IC inf D0→D3', 'bootstrap encadeado, seed 20260909')} a {c(br(h['hi'],2), 'IC sup D0→D3', 'idem')} e inclui 1: a redução não se estabelece. <span class="gancho">Guarde este resultado: ele volta na pergunta do dB.</span></p>""",
        fala="O primeiro resultado foi negativo. Fixei a ordem das imagens, o kernel, desliguei a reordenação, e a dispersão do PSNR médio ficou praticamente onde estava. Pelo critério que eu tinha fixado, nenhum desses degraus reduz a dispersão. Vou voltar a esse resultado no fim.",
        ressalvas=[f"Fligner D0×D3: p = {br(h['p'],3)}. Nenhuma das comparações D0→D1, D1→D2, D2→D3 se sustenta pelo §5.2.",
                   "Excluir 1 em D0→D3 pediria N ≈ 95 por degrau (projeção por 1/√N do caderno de 2026-09-22), cerca de 90 h de máquina. Reportado como não estabelecido por falta de poder.",
                   "O IQR de D3 varia muito entre blocos de 10 execuções; a própria medida de dispersão oscila na ordem do efeito procurado."])

@add
def s_d4():
    return dict(kicker="Resultados", titulo="Somar em inteiro reduziu a dispersão 8 vezes, depois de corrigida a escala", tempo=70,
                fontes=["dados/D3, D4, D4b/run*/eval.json", "dados/conica/", "pre-registro §5.2, §11.12"],
                selos=[("sus", "D3→D4b · sustentada"), ("ref", "H3.4 · refutada")], corpo=f"""
{svg_escada(2)}
<div class="cols" style="--n:2;gap:2.4em">
<p class="frase"><b>D4</b>, primeira versão: a dispersão cai, mas o PSNR também, porque a escala do ponto fixo zerava a maior parte do gradiente de uma das variáveis (a cônica).</p>
<p class="frase"><b>D4b</b>, escala refeita: IQR {c(br(S4B['rz'],2), 'razão de IQR D4b/D3', 'dados/D3, D4b/run*/eval.json')} do de D3 (IC 95% de {c(br(S4B['lo'],2), 'IC inf D3→D4b', 'bootstrap, seed 20260909')} a {c(br(S4B['hi'],2), 'IC sup D3→D4b', 'idem')}), mesmo PSNR (diferença de {c(br(abs(q4b),2), '|mediana D4b − mediana D3|', 'eval.json')} dB). Ainda não é idêntico: {c(str(len(set(H['D4b']))), 'hashes distintos em D4b', 'dados/D4b/manifest.tsv')} hashes distintos em {len(H['D4b'])}.</p></div>""",
        fala="Aí veio a soma em inteiro. Na primeira versão, D4, a dispersão despencou, mas o PSNR caiu 0,39 dB. Investiguei: a escala que escolhi zerava quase todo o gradiente da cônica. Refiz a escala, e o D4b manteve a dispersão baixa, oito vezes menor que a de D3, com a mesma qualidade. Mas os modelos ainda não são idênticos bit a bit.",
        ressalvas=[f"D3→D4: razão {br(S34['rz'],3)}, IC [{br(S34['lo'],3)}; {br(S34['hi'],3)}], p = {br(S34['p'],4)}; PSNR mediano {br(dq4,2)} dB.",
                   f"D3→D4b: p = {sci(S4B['p'])} (Fligner). QD4b satisfeito: |Δmediana| < 0,10 dB.",
                   "Medição densa em D3: com a escala de D4, 84% a 98% do gradiente de cônica não nulo vira zero a partir do passo 1.000, e o acumulador estoura em 6% a 13% dos passos até o 3.050.",
                   "O confundidor enfraquece em D4b mas não some: D4b ainda zera parte da cônica no regime (ver dados/conica/). Opacidade, xy e rgb ficam como em D4.",
                   "H3.4 e H3.4b refutadas: a soma inteira reduz, mas não elimina; a fonte residual não foi identificada.",
                   "R-2: pelo §5.1, D4 devia ir a N = 20 (largura do IC da mediana acima de 0,02 dB em N = 10). D4b atingiu o alvo."])

def paineis_cmp(papel, rotulo):
    e = ESC[papel]
    return [("gt", "Foto de referência", f"vista {e['vista']} de 24 ({rotulo})"),
            ("d0", f"D0, código original · {RES['n_execucoes']['D0']} execuções", "cor: desvio-padrão do pixel entre execuções"),
            ("d4b", f"D4b, soma inteira · {RES['n_execucoes']['D4b']} execuções", "mesma escala de cor")]

def livro_cmp(papel, rot, extra):
    e = ESC[papel]
    a, b = NV(papel, "D0"), NV(papel, "D4b")
    itens = [(f"{c(br(a,1), 'σ médio por pixel D0, vista ' + rot, 'resumo.json (std_media/257)')} → {c(br(b,2), 'σ médio por pixel D4b, vista ' + rot, 'resumo.json (std_media/257)')}",
              "níveis de cinza: desvio médio por pixel, de D0 para D4b", ""),
             (c(vezes(b / a), "redução de σ por pixel, vista " + rot, "resumo.json"), "menos discordância entre execuções", "ok"),
             extra(e)]
    return "".join(['<div class="livro">'] + [f'<div class="{k}"><b>{n}</b><span>{t}</span></div>' for n, t, k in itens] + ["</div>"])

@add
def s_img_tipica():
    e = ESC["tipica"]
    fig = figura("tipica", paineis_cmp("tipica", "dispersão típica"), ["foto de referência", "desvio-padrão por pixel em D0", "desvio-padrão por pixel em D4b"])
    psnr = lambda e_: (f"{c(br(e_['psnr_mediana']['D0'],2), 'PSNR mediano D0, vista típica', 'resumo.json')} → {c(br(e_['psnr_mediana']['D4b'],2), 'PSNR mediano D4b, vista típica', 'resumo.json')}",
                       "PSNR mediano desta vista, em dB: não piora", "")
    return dict(kicker="Resultados, em imagem", titulo="Com a soma inteira, os modelos quase param de discordar", tempo=50, cls="figura",
                fontes=["imagens de validação de D0 e D4b", "apresentacao/escolher_vistas.py", "imagens/vistas/resumo.json"], selos=[], corpo=f"""
{fig}
{livro_cmp("tipica", "típica", psnr)}""",
        fala="Na imagem fica evidente. À esquerda, a foto. No meio, onde as execuções do código original discordam. À direita, o mesmo mapa com a soma inteira, na mesma escala de cor: quase tudo preto. O desvio médio por pixel cai nove vezes, e o PSNR dessa vista não piora.",
        ressalvas=["D0 tem 30 execuções e D4b, 10. O desvio-padrão amostral quase não depende de N (viés de ~2% entre N = 10 e N = 30); a amplitude dependeria, por isso não é usada.",
                   f"Atribuição: o mapa de D3 fica perto do de D0 ({br(rz_px3[e['vista']],2)} do σ de D0 nesta vista). A queda acontece de D3 para D4b, que é o contraste pré-registrado.",
                   "O mapa mostra onde as execuções discordam, não o erro contra a foto.",
                   "Em D4b, só 0,004% dos pixels desta vista têm σ exatamente zero: a dispersão é pequena, não nula."])

@add
def s_img_extrema():
    e = ESC["extrema"]
    fig = figura("extrema", paineis_cmp("extrema", "maior dispersão"), ["foto de referência", "desvio-padrão por pixel em D0", "desvio-padrão por pixel em D4b"])
    todas = lambda e_: (f"{c(vezes(rz_px.max()), 'menor redução de σ por pixel nas 24 vistas', 'resumo.json')} a {c(vezes(rz_px.min()), 'maior redução de σ por pixel nas 24 vistas', 'resumo.json')}",
                        "a redução nas 24 vistas: as duas mostradas não são exceção", "ok")
    return dict(kicker="Resultados, em imagem", titulo="Na vista de pior caso, o mesmo efeito", tempo=40, cls="figura",
                fontes=["imagens de validação de D0 e D4b", "apresentacao/escolher_vistas.py", "imagens/vistas/resumo.json"], selos=[], corpo=f"""
{fig}
{livro_cmp("extrema", "extrema", todas)}""",
        fala="Esta é a vista em que o código original mais discorda, o pior caso. A escala aqui vai até 72 níveis. Com a soma inteira, sobra pouco. E não escolhi as duas vistas a dedo: nas 24, a redução fica entre sete e onze vezes.",
        ressalvas=["Escolha fixada antes de ver as imagens: maior σ médio por pixel em D0.",
                   "A escala desta vista (0 a 72 níveis) é diferente da anterior (0 a 23): não comparar cores entre os dois slides.",
                   f"PSNR mediano desta vista: D0 {br(e['psnr_mediana']['D0'],2)} dB, D4b {br(e['psnr_mediana']['D4b'],2)} dB.",
                   "No render de D0 desta vista há manchas escuras flutuando no céu, no canto superior direito, onde o mapa também é mais claro (inspeção visual, não medido)."])

@add
def s_db_metricas():
    linhas = []
    for a, b in CONTR:
        rot = "D0 → D3 · degraus simples" if a == "D0" else "D3 → D4b · soma inteira"
        cel = []
        for nome, M, tipo in METR:
            r = MX[(nome, a, b)]
            ok = r["p"] < 0.05 and r["hi"] < 1
            tag = f"{nome}, {a}→{b}"
            if ok:
                cel.append(f'<div class="m ok"><b>{c(vezes(r["rz"]), "redução de IQR " + tag, "dados/" + a + ", " + b + "/run*/eval.json")}</b><span>menos dispersão</span>'
                           f'<small>IC 95%: {vezes(r["hi"])} a {vezes(r["lo"])}</small></div>')
            else:
                cel.append(f'<div class="m neutro"><b>—</b><span>não estabelecido</span><small>o IC 95% inclui 1×</small></div>')
        linhas.append(f'<div class="rot">{rot}</div>' + "".join(cel))
    cab = '<div></div>' + "".join(f'<div class="cab">{n}<small>{t}</small></div>' for n, _, t in METR)
    return dict(kicker='A pergunta do <span class="nt">dB</span>', titulo="Em outras métricas, o ganho da soma inteira continua e o dos degraus simples aparece", tempo=60,
                fontes=["dados/D0, D3, D4b/run*/eval.json", "pre-registro §3, §5.2"], selos=[("exp", "exploratório")], corpo=f"""
<div class="metricas">{cab}{''.join(linhas)}</div>
<p class="frase">Verde: o IC 95% inteiro indica menos dispersão. O ganho do D4b não depende do dB. Já o efeito dos degraus simples só aparece em SSIM e LPIPS. O dB fica como métrica principal porque é a unidade em que os ganhos são publicados.</p>""",
        fala="Agora a pergunta do senhor: o dB não mascararia o ganho? Testei as outras métricas que o avaliador já calcula. O ganho da soma inteira aparece em todas: PSNR, MSE, SSIM e LPIPS. E os degraus simples, que no PSNR não deram nada, reduzem a dispersão em SSIM e LPIPS. Mantenho o dB como métrica principal porque é nele que a literatura publica os ganhos, mas o PSNR médio sozinho não conta a história toda.",
        ressalvas=["Só o PSNR é a métrica do critério pré-registrado. MSE, SSIM e LPIPS são reportados pelo pre-registro §3, mas o teste de dispersão sobre eles é exploratório (22/out).",
                   "Oito comparações nesta tabela. As quatro de D3→D4b e as de SSIM e LPIPS em D0→D3 têm p entre 7·10⁻⁵ e 2,3·10⁻³: passam também com Bonferroni sobre as 8.",
                   f"O MSE é a média do MSE das 24 vistas; pesa mais as vistas ruins, por isso a redução difere da do PSNR (média de logaritmos). 0,10 dB equivale a {pct(mse_010,1)} de MSE.",
                   "LPIPS-Alex, a única sob a convenção pretendida (lpips_vgg herdou um defeito de normalização, pre-registro §3).",
                   f"D0→D3 em PSNR usa o IC do bootstrap encadeado do caderno de 2026-09-22 (p = {br(H03['p'],3)}); as demais células usam gerador novo de seed 20260909.",
                   "D3 tem três estratos de ambiente; isso inflaria a dispersão de D3, não a reduziria."])

@add
def s_limites():
    itens = ["<b>Por que o D4b ainda não é idêntico bit a bit.</b> A fonte residual não foi identificada.",
             "<b>Se vale fora deste caso.</b> Uma cena, uma GPU, um driver, uma implementação.",
             "<b>Se o ganho é só da soma inteira.</b> O D4b ainda zera parte do gradiente da cônica; o confundidor diminuiu, mas não sumiu.",
             "<b>Se o achado em SSIM e LPIPS se confirma.</b> Foi encontrado depois de ver os dados."]
    return dict(kicker="Limites", titulo="O que eu ainda não sei", tempo=45, fontes=["caderno, 'O que NÃO pode ser afirmado'", "dados/*/"], selos=[], cls="solto",
                corpo=f'<ol class="limites">{"".join(f"<li>{x}</li>" for x in itens)}</ol>',
        fala="Quatro coisas que eu ainda não sei, e que não vou afirmar.",
        ressalvas=["Também não afirmo: que o trabalho descobre o não-determinismo (já reconhecido em 2023 e 2024); que o tema é inédito (busca incompleta); que um treino repetível é estável (H3b).",
                   "Candidato não testado para a fonte residual: o PR #1 do VkSplat aponta que o SSIM lê push constants no offset 12, além dos 12 bytes enviados."])

@add
def s_fecho():
    return dict(kicker="Fechamento", titulo="Respostas às três perguntas", tempo=50, fontes=["slides anteriores"], selos=[], cls="solto", corpo=f"""
<div class="respostas">
<div><span class="num">1</span><h3>Quanto varia?</h3><b>{br(ampl_d0,2)} dB</b><p>entre a pior e a melhor de 30 execuções idênticas; {pct(h2_k/h2_n,0)} dos pares diferem 0,10 dB ou mais.</p></div>
<div><span class="num">2</span><h3>Por quê?</h3><b>soma em float</b><p>Trocar só a soma reduz a dispersão 8×. Em SSIM e LPIPS, os degraus simples também ajudam (exploratório).</p></div>
<div><span class="num">3</span><h3>Dá para remover?</h3><b>reduzir, sim: {vezes(S4B['rz'])}</b><p>com a mesma qualidade e tempo mediano {c(pct(dt_4b_d0,0), 'tempo mediano D4b contra D0', 'train.json')} maior que o original. Eliminar, ainda não.</p></div></div>
<div class="decidir"><h3>Para decidir com o senhor</h3><p>Incluir SSIM e LPIPS como análises secundárias, declaradas exploratórias?</p></div>""",
        fala="Fechando com as três perguntas. Quanto varia: 0,19 dB, do tamanho dos ganhos publicados. Por quê: a soma em float, que a escada isolou. Dá para remover: dá para reduzir oito vezes sem perder qualidade, mas não para eliminar. E fica uma decisão para o senhor, que veio da sua pergunta sobre o dB.",
        ressalvas=[f"Tempo mediano: D0 {ib(med(T['D0']))} s, D3 {ib(med(T['D3']))} s, D4b {ib(med(T['D4b']))} s (train.json). D4b contra D3: {pct(dt_4b_d3,1)}. As séries correram em estratos de ambiente diferentes; o tempo é registrado sem interpretação.",
                   "'Reduzir 8×' é o contraste pré-registrado D3→D4b em PSNR."])

# =================================================================== render
CSS = """
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:#0f172a;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:#0f172a}
::selection{background:#99f6e4;color:#0f172a}
section{display:none;position:absolute;inset:0;margin:auto;width:min(100vw,177.78vh);height:min(56.25vw,100vh);background:#fff;padding:2.8% 4.2% 4.4%;overflow:hidden;font-size:min(1.5vw,2.67vh);font-variant-numeric:tabular-nums;line-height:1.38}
section.ativo{display:block}
body.todos section{display:block!important;position:relative;inset:auto;margin:0 auto 6px;width:1600px;height:900px;font-size:24px}
body.todos section.capa{display:flex!important}
section.capa.ativo{display:flex}
section.capa{flex-direction:column;justify-content:center;padding-left:6%;padding-right:6%}
section.solto{font-size:min(1.66vw,2.95vh)}body.todos section.solto{font-size:26.5px}
h1{font-size:3em;line-height:1.04;margin:0 0 .35em;letter-spacing:-.025em;max-width:16em;text-wrap:balance}
h2{font-size:1.7em;line-height:1.13;margin:0;letter-spacing:-.015em;text-wrap:balance;max-width:28em}
h3{font-size:1em;margin:0 0 .3em;line-height:1.25}
h4{font-size:.82em;margin:0 0 .35em;font-weight:650;color:#0f172a}
p{margin:.3em 0}ul,ol{margin:.2em 0;padding-left:1.2em}li{margin:.24em 0}
code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.86em}
.sub{font-size:1.35em;color:#334155;max-width:30em;margin:0 0 .6em}
.byline{color:#475569;font-size:.92em;margin:0 0 2.2em}
.pauta{display:grid;grid-template-columns:repeat(5,1fr);gap:1em;padding:0;margin:0;list-style:none;counter-reset:p;max-width:60em}
.pauta li{counter-increment:p;border-top:2px solid #0f172a;padding-top:.5em;font-size:.95em;line-height:1.3}
.pauta li::before{content:counter(p);display:block;font-weight:750;font-size:1.3em;color:#0f766e;margin-bottom:.15em}
header{display:flex;justify-content:space-between;align-items:flex-start;gap:1.2em;margin-bottom:.9em}
.nt{text-transform:none}.kicker{font-size:.66em;font-weight:750;letter-spacing:.09em;text-transform:uppercase;color:#0f766e;margin:0 0 .45em}
.selos{display:flex;flex-direction:column;align-items:flex-end;gap:.32em;flex:none;padding-top:1.2em}
.selo{font-size:.62em;font-weight:700;letter-spacing:.02em;padding:.42em .8em;border-radius:999px;white-space:nowrap}
.selo.cat{background:#0f172a;color:#fff}.selo.sus{background:#ccfbf1;color:#134e4a}.selo.ref{background:#ffedd5;color:#9a3412}
.selo.neg{background:#e2e8f0;color:#1e293b}.selo.exp{background:#fff;color:#334155;box-shadow:inset 0 0 0 1.5px #94a3b8}
footer{position:absolute;left:4.2%;right:4.2%;bottom:1.3%;display:flex;justify-content:space-between;gap:2em;font-size:.56em;color:#94a3b8;border-top:1px solid #eef2f7;padding-top:.45em}
.frase{font-size:1em;color:#1e293b;max-width:46em;margin-top:.7em}
.gancho{display:inline-block;margin-top:.3em;color:#0f766e;font-weight:650}
.nota{color:#64748b;font-size:.8em;margin-top:.6em}
.hashes{display:grid;grid-template-columns:repeat(6,1fr);gap:.55em;margin:.4em 0 .6em}
.hash{display:block;text-align:center;font-size:1.02em;padding:.5em .2em;border-radius:8px;background:#fff7ed;color:#9a3412;border:1px solid #fed7aa;letter-spacing:.04em}
.cols{display:grid;grid-template-columns:var(--g,repeat(var(--n),1fr));gap:1.8em;align-items:start}
.eq{background:#0f172a;color:#e2e8f0;border-radius:12px;padding:.9em 1.2em;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:1.12em;line-height:1.9;margin:.3em 0}
.eq .r{color:#fdba74}.eq .g2{color:#5eead4}
.livro{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;border-top:1px solid #cbd5e1;margin:.7em 0 .5em}
.livro>div{padding:.5em 1em .1em 0}.livro>div+div{padding-left:1em;border-left:1px solid #e2e8f0}
.livro b{display:block;font-size:2em;font-weight:750;letter-spacing:-.02em;line-height:1.05}
.livro span{display:block;font-size:.8em;color:#475569;line-height:1.3;margin-top:.3em}
.livro .ok b{color:#0f766e}.livro .ref b{color:#9a3412}
.defs{display:grid;grid-template-columns:repeat(3,1fr);gap:1.6em;margin:.6em 0 1.4em}
.defs>div{border-top:3px solid #0f766e;padding-top:.5em}.defs h3{font-size:1.05em;color:#115e59}.defs p{color:#334155;font-size:.92em;margin:0}
.perguntas{background:#f8fafc;border-radius:14px;padding:.9em 1.3em}
.tit-q{font-size:.72em;font-weight:750;letter-spacing:.08em;text-transform:uppercase;color:#64748b;margin:0 0 .3em}
.perguntas ol{margin:0;padding-left:1.4em;font-size:1.12em}.perguntas li{margin:.25em 0}.perguntas li::marker{font-weight:750;color:#0f766e}
table.rel{width:100%;border-collapse:collapse;font-size:.8em}
.rel th{text-align:center;font-weight:650;color:#334155;border-bottom:1.5px solid #0f172a;padding:.3em .4em;width:13%}.rel th:first-child{width:auto}
.rel td{border-bottom:1px solid #eef2f7;padding:.42em .4em;text-align:center;vertical-align:middle}
.rel td:first-child{text-align:left}.rel td b{display:block;font-weight:650}.rel td:first-child span{display:block;color:#64748b;font-size:.86em;line-height:1.25}
.rel tr.sep td{text-align:left;font-size:.74em;font-weight:750;letter-spacing:.08em;text-transform:uppercase;color:#94a3b8;padding-top:.9em;border-bottom:1px solid #e2e8f0}
.rel tr.eu td{background:#f0fdfa;border-bottom:0}.rel tr.eu td:first-child b{color:#115e59}
.ck{display:inline-block;font-size:.84em;font-weight:700;padding:.2em .7em;border-radius:999px}
.ck.s{background:#ccfbf1;color:#134e4a}.ck.n{background:#f1f5f9;color:#94a3b8}.ck.a{background:#fef3c7;color:#92400e}.ck.x{color:#cbd5e1}
.escada{display:flex;gap:1%;align-items:flex-end;height:52%;margin:.2em 0 .8em}
.deg{flex:1;border:1.5px solid var(--c);border-radius:10px;padding:.5em .7em;background:color-mix(in srgb,var(--c) 9%,#fff);display:flex;flex-direction:column}
.deg b{font-size:1.6em;color:color-mix(in srgb,var(--c) 78%,#000);line-height:1}.deg p{font-weight:650;font-size:.86em;margin:.3em 0 .15em;line-height:1.22}
.deg small{color:#475569;font-size:.74em;line-height:1.25}.deg em{margin-top:auto;font-style:normal;color:#475569;font-size:.76em}
.faixa{font-size:.84em;color:#334155;background:#f8fafc;border-radius:10px;padding:.55em .9em;margin:.6em 0 0}
.tab{width:100%;border-collapse:collapse}
.tab th{text-align:left;font-weight:650;border-bottom:1.5px solid #0f172a;padding:.3em .6em .3em 0;font-size:.8em;color:#334155}
.tab td{border-bottom:1px solid #e2e8f0;padding:.5em .8em .5em 0;vertical-align:top;font-size:.86em}
.tab.regras td.q{font-weight:700;color:#0f766e;white-space:nowrap}
svg.g{width:100%;height:auto;display:block}
svg .ax{font-size:16px;fill:#475569}svg .lb{font-size:18px;font-weight:650;fill:#0f172a}svg .vl{font-size:16px;font-weight:700;fill:#0f172a}
svg .halo{paint-order:stroke;stroke:#fff;stroke-width:5px;stroke-linejoin:round}
.fig{display:grid;grid-template-columns:repeat(var(--k),1fr) 2.6em;column-gap:.9em;row-gap:.25em;align-items:end}
section.figura .fig{margin-top:.2em}
.im{width:100%;aspect-ratio:1297/840;background-size:100% 100%;border-radius:6px;align-self:start}
.leg{font-size:.72em;color:#475569;margin:0;align-self:start}
.cbt{font-size:.8em;font-weight:650;color:#334155;text-align:left}
.cb{position:relative;width:1em;align-self:stretch;border-radius:3px;box-shadow:inset 0 0 0 1px #cbd5e1}
.cb span{position:absolute;left:1.7em;transform:translateY(-50%);font-size:.66em;color:#334155;white-space:nowrap}
.metricas{display:grid;grid-template-columns:13em repeat(4,1fr);gap:.6em;margin:.8em 0 .4em;align-items:stretch}
.metricas .cab{font-weight:700;font-size:.9em;text-align:center;align-self:end;padding-bottom:.2em}
.metricas .cab small{display:block;font-weight:500;color:#64748b;font-size:.76em}
.metricas .rot{font-weight:650;align-self:center;font-size:.92em;line-height:1.25}
.m{border-radius:12px;padding:.7em .5em;text-align:center}
.m b{display:block;font-size:2em;font-weight:750;line-height:1.05;letter-spacing:-.02em}.m span{display:block;font-size:.76em;margin-top:.15em}
.m small{display:block;font-size:.66em;color:#64748b;margin-top:.25em}
.m.ok{background:#ccfbf1;color:#134e4a}.m.neutro{background:#f1f5f9;color:#64748b}
ol.limites{counter-reset:l;list-style:none;padding:0;margin:.6em 0 0;display:grid;grid-template-columns:1fr 1fr;gap:1.1em 2.2em}
ol.limites li{counter-increment:l;border-top:2px solid #0f172a;padding-top:.5em;margin:0;color:#334155}
ol.limites li::before{content:counter(l);display:block;font-weight:750;font-size:1.3em;color:#9a3412;margin-bottom:.1em}
ol.limites b{display:block;color:#0f172a;margin-bottom:.15em}
.respostas{display:grid;grid-template-columns:repeat(3,1fr);gap:1.6em;margin:.5em 0 1.2em}
.respostas>div{border-top:3px solid #0f766e;padding-top:.55em}
.respostas .num{font-weight:750;color:#0f766e;font-size:.9em}.respostas h3{font-size:1em;margin:.1em 0 .3em}
.respostas b{display:block;font-size:1.55em;font-weight:750;letter-spacing:-.02em;line-height:1.1;margin-bottom:.25em}
.respostas p{font-size:.86em;color:#334155;margin:0}
.decidir{background:#eff6ff;border:1px solid #bfdbfe;border-radius:12px;padding:.7em 1.1em}.decidir h3{color:#1e3a8a;margin-bottom:.15em}.decidir p{margin:0}
#nav{display:none}
@media print{html,body{background:#fff}section{display:block!important;position:relative;page-break-after:always;width:100vw;height:56.25vw}section.capa{display:flex!important}}
"""
JS = """
if(location.search.includes('todos')){document.body.classList.add('todos');}
const s=[...document.querySelectorAll('section')];let i=0;const n=document.getElementById('nav');
function go(k){i=Math.max(0,Math.min(s.length-1,k));s.forEach((e,j)=>e.classList.toggle('ativo',j===i));n.textContent=(i+1)+' / '+s.length;history.replaceState(null,'','#'+(i+1));}
addEventListener('keydown',e=>{if(['ArrowRight','PageDown',' '].includes(e.key)){go(i+1);e.preventDefault()}if(['ArrowLeft','PageUp'].includes(e.key)){go(i-1);e.preventDefault()}if(e.key==='Home')go(0);if(e.key==='End')go(s.length-1)});
addEventListener('click',e=>{if(e.target.closest('a'))return;go(e.clientX>innerWidth/3?i+1:i-1)});
go((parseInt(location.hash.slice(1))||1)-1);
"""

total = len(SLIDES)
partes = []
for d in SLIDES:
    fontes = " · ".join(esc(f) for f in d["fontes"])
    foot = f'<footer><span>{"Fontes: " + fontes if fontes else ""}</span><span>{d["n"]} / {total}</span></footer>'
    if d.get("cls") == "capa":
        partes.append(f'<section class="capa">{d["corpo"]}{foot}</section>')
        continue
    selos = "".join(f'<span class="selo {k}">{esc(t)}</span>' for k, t in d["selos"])
    kick = f'<p class="kicker">{d["kicker"]}</p>' if d.get("kicker") else ""
    head = f'<header><div>{kick}<h2>{d["titulo"]}</h2></div>{f"<div class=selos>{selos}</div>" if selos else ""}</header>'
    partes.append(f'<section class="{d.get("cls", "")}">{head}{d["corpo"]}{foot}</section>')

doc_html = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Reprodutibilidade em treino de 3DGS: TCC</title><style>{CSS}{IMG_CSS}</style></head>
<body>{"".join(partes)}<div id="nav"></div><script>{JS}</script></body></html>"""
SAIDA.write_text(doc_html, encoding="utf-8")

# ===================================================================== notas
CSS_N = """
body{margin:0;background:#fff;color:#0f172a;font:17px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:78ch;margin:0 auto;padding:3em 1.5em 5em}
h1{font-size:1.8em;line-height:1.15;margin:0 0 .3em}
h2{font-size:1.2em;margin:2.4em 0 .2em;padding-top:1em;border-top:2px solid #0f172a;line-height:1.25}
h3{font-size:.95em;margin:1.1em 0 .3em;color:#334155}
.meta{color:#475569;margin:0 0 .6em}.fala{background:#f0fdfa;border-left:3px solid #0f766e;padding:.6em .9em;margin:.6em 0}
ol,ul{padding-left:1.3em}li{margin:.35em 0}
table{width:100%;border-collapse:collapse;font-size:.86em}
th{text-align:left;border-bottom:1.5px solid #0f172a;padding:.3em .5em .3em 0}
td{border-bottom:1px solid #e2e8f0;padding:.3em .6em .3em 0;vertical-align:top}
td.v{white-space:nowrap;font-weight:650}.tipo{color:#64748b;white-space:nowrap}
code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.88em}
@media print{h2{break-before:page}}
"""
tot_s = sum(d["tempo"] for d in SLIDES)
blocos = []
for d in SLIDES:
    vistos, uniq = set(), []
    for r in (r for r in REG if r["slide"] == d["n"]):
        k = (r["valor"], r["rotulo"])
        if k not in vistos:
            vistos.add(k)
            uniq.append(r)
    tab = "".join(f'<tr><td class="v">{r["valor"]}</td><td>{esc(r["rotulo"])}</td><td>{esc(r["fonte"])}</td><td class="tipo">{r["tipo"]}</td></tr>' for r in uniq)
    tit = re.sub(r"<[^>]+>", "", d["titulo"])
    blocos.append(f"""<h2>{d['n']}. {tit}</h2><p class="meta">{d.get('kicker') or 'Abertura'} · ~{d['tempo']} s</p>
<div class="fala"><b>Fala.</b> {d['fala']}</div>
<h3>Se perguntarem / ressalvas</h3><ol>{''.join(f'<li>{x}</li>' for x in d['ressalvas'])}</ol>
{f'<h3>Números e fontes</h3><table><tr><th>valor</th><th>o que é</th><th>fonte</th><th>tipo</th></tr>{tab}</table>' if tab else ''}""")
notas = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Notas: apresentação nova ao Prof. Gilvan</title><style>{CSS_N}</style></head><body><main>
<h1>Notas da apresentação nova ao Prof. Gilvan</h1>
<p class="meta">Gerado por <code>apresentacao/gerar_apresentacao_nova.py</code>. {total} slides; tempo-alvo somado: {tot_s//60} min {tot_s%60:02d} s.</p>
<p class="meta">Tipos de fonte: <b>calculado</b> = calculado pelo gerador a partir do arquivo citado; <b>documento</b> = número que existe só em documento versionado.</p>
{''.join(blocos)}
</main></body></html>"""
SAIDA_NOTAS.write_text(notas, encoding="utf-8")

# ============================================================== conferência
print(f"escrito: {SAIDA.name} ({total} slides, {len(doc_html)//1024} KB) e {SAIDA_NOTAS.name}; tempo-alvo {tot_s/60:.1f} min")
print(f"H1 {n_dist}/{n_tot}  D0 {len(set(d0_hash))}/{len(d0_hash)}  H2 {h2_k}/{h2_n}  IC {np.round(100*h2_ic,2)}  ampl {ampl_d0:.4f}")
print(f"D0->D3 rz={H03['rz']:.3f} IC=[{H03['lo']:.3f},{H03['hi']:.3f}] p={H03['p']:.4f}")
print(f"D3->D4 rz={S34['rz']:.3f} IC=[{S34['lo']:.3f},{S34['hi']:.3f}] p={S34['p']:.4f} dq={dq4:.4f}")
print(f"D3->D4b rz={S4B['rz']:.3f} IC=[{S4B['lo']:.3f},{S4B['hi']:.3f}] p={S4B['p']:.2e} q={q4b:.4f}")
for (nome, a, b), r in MX.items():
    print(f"  {nome:13s} {a}->{b}: rz={r['rz']:.3f} IC=[{r['lo']:.3f},{r['hi']:.3f}] p={r['p']:.2e}")
print(f"px D4b/D0 [{rz_px.min():.3f},{rz_px.max():.3f}] mediana {np.median(rz_px):.3f}; D3/D0 tipica {rz_px3[ESC['tipica']['vista']]:.3f} extrema {rz_px3[ESC['extrema']['vista']]:.3f}")
print(f"sim {sim_f}/{sim_i} ex {ex_a},{ex_b}  tempo D0 {med(T['D0']):.0f} D3 {med(T['D3']):.0f} D4b {med(T['D4b']):.0f}  dt {100*dt_4b_d0:.1f}% / {100*dt_4b_d3:.1f}%")
