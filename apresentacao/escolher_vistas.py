#!/usr/bin/env python3
"""
Escolhe, por regra fixada antes de olhar qualquer imagem, as duas vistas de
validação para a comparação visual entre séries, e gera os mapas de dispersão.

Roda NA UBUNTU, só lendo arquivos; não grava nada no remoto. Tudo sai por um
tar em stdout; o progresso vai para stderr. Uso, a partir do Mac:

  ssh fabio@192.168.0.13 '~/code/tcc/.venv/bin/python -' \
      < apresentacao/escolher_vistas.py > /tmp/tcc_vistas.tar

Regra (fixada em 2026-10-22, antes de ver as imagens):
- instrumento: desvio-padrão amostral por pixel (ddof=1) entre TODAS as
  execuções de uma série, na mesma vista, sobre os PNG de validação, média dos
  3 canais. Os PNG têm 16 bits por canal: o desvio sai em unidades de 0-65535
  (dividir por 257 para níveis de 8 bits). Usar todas as execuções evita escolher pares;
- vista "extrema": a de maior desvio médio por pixel em D0 (pior caso);
- vista "típica": a de desvio médio por pixel mais próximo da mediana das 24
  vistas em D0 (empate: menor índice);
- escala de cor comum por vista: p99,5 do mapa de D0 naquela vista;
- recorte: janela de 1/4 da largura e da altura com maior desvio médio em D0,
  calculada por imagem integral (critério objetivo, não visual).
Limitação declarada: o mapa mostra onde as execuções discordam, não o erro contra
a referência; a escala é por vista, então mapas de vistas diferentes não se comparam.
(Correção de 2026-10-22: a primeira versão supunha PNG de 8 bits; são de 16.)
"""
import io
import json
import sys
import tarfile
import time
from pathlib import Path

import cv2
import numpy as np

BASE = Path.home() / "tcc-runs" / "series"
SERIES = ["D0", "D3", "D4", "D4b", "H3b"]
MAPAS = ["D0", "D3", "D4", "D4b", "H3b"]          # mapas gerados para as vistas escolhidas
T0 = time.time()

def log(*a):
    print(f"[{time.time() - T0:6.1f}s]", *a, file=sys.stderr, flush=True)

def runs(serie):
    out = []
    for rd in sorted(BASE.glob(f"{serie}/run*")):
        g = sorted(rd.glob("*_garden"))
        if len(g) != 1:
            raise SystemExit(f"{rd}: esperado 1 diretório *_garden, achados {len(g)}")
        out.append(g[0])
    return out

def ler_png(p):
    im = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise SystemExit(f"falha ao ler {p}")
    return im[:, :, :3].astype(np.float64)          # BGR; a ordem não muda o desvio

RUNS = {s: runs(s) for s in SERIES}
EVAL = {s: [json.load(open(g / "eval.json")) for g in RUNS[s]] for s in SERIES}
nviews = len(EVAL["D0"][0]["images"])
gt_nomes = [Path(im["im_train"]).name for im in EVAL["D0"][0]["images"]]
for s in SERIES:
    for e in EVAL[s]:
        assert [Path(im["im_train"]).name for im in e["images"]] == gt_nomes, f"vistas diferentes em {s}"
        assert [Path(im["im_render"]).name for im in e["images"]] == [f"val_{v:05d}.png" for v in range(nviews)]
log("séries:", {s: len(RUNS[s]) for s in SERIES}, "vistas:", nviews)

def std_mapa(serie, v):
    n, soma, soma2 = 0, None, None
    for g in RUNS[serie]:
        x = ler_png(g / f"val_{v:05d}.png")
        if soma is None:
            soma, soma2 = np.zeros_like(x), np.zeros_like(x)
        soma += x
        soma2 += x * x
        n += 1
    var = (soma2 - soma * soma / n) / (n - 1)
    return np.sqrt(np.clip(var, 0, None)).mean(axis=2).astype(np.float32)

def resumo_mapa(m):
    return dict(media=float(m.mean()), p50=float(np.percentile(m, 50)), p99=float(np.percentile(m, 99)),
                maximo=float(m.max()), frac_zero=float((m == 0).mean()))

# 1) D0 em todas as vistas: a regra usa só D0
mapas_d0, stats = {}, {s: {} for s in SERIES}
for v in range(nviews):
    mapas_d0[v] = std_mapa("D0", v)
    stats["D0"][v] = resumo_mapa(mapas_d0[v])
log("D0 pronto")
media_d0 = np.array([stats["D0"][v]["media"] for v in range(nviews)])
v_ext = int(np.argmax(media_d0))
mediana = float(np.median(media_d0))
v_tip = int(min(range(nviews), key=lambda v: (abs(media_d0[v] - mediana), v)))
log(f"regra: extrema = vista {v_ext}, típica = vista {v_tip} (mediana {mediana:.3f})")

# 2) as outras séries: resumo em todas as vistas, mapa guardado só nas escolhidas
mapas = {v_ext: {"D0": mapas_d0[v_ext]}, v_tip: {"D0": mapas_d0[v_tip]}}
for s in SERIES[1:]:
    for v in range(nviews):
        m = std_mapa(s, v)
        stats[s][v] = resumo_mapa(m)
        if v in mapas:
            mapas[v][s] = m
    log(s, "pronto")

# 3) PSNR por vista, dos eval.json, para conferência
psnr = {s: np.array([[im["psnr"] for im in e["images"]] for e in EVAL[s]]) for s in SERIES}
amp_psnr = {s: (psnr[s].max(0) - psnr[s].min(0)).tolist() for s in SERIES}

def corr_postos(a, b):
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])

def recorte(m, fw=4):
    h, w = m.shape
    ch, cw = h // fw, w // fw
    I = np.pad(m.astype(np.float64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    S = I[ch:, cw:] - I[:-ch, cw:] - I[ch:, :-cw] + I[:-ch, :-cw]
    y, x = np.unravel_index(int(np.argmax(S)), S.shape)
    return int(x), int(y), int(cw), int(ch)

tar = tarfile.open(fileobj=sys.stdout.buffer, mode="w|")

def poe(nome, dados):
    ti = tarfile.TarInfo(nome)
    ti.size = len(dados)
    ti.mtime = int(time.time())
    tar.addfile(ti, io.BytesIO(dados))

def png(im):
    ok, b = cv2.imencode(".png", im)
    assert ok
    return b.tobytes()

escolhidas = {}
for papel, v in (("extrema", v_ext), ("tipica", v_tip)):
    vmax = float(np.percentile(mapas[v]["D0"], 99.5))
    x, y, cw, ch = recorte(mapas[v]["D0"])
    escolhidas[papel] = dict(vista=v, gt=gt_nomes[v], vmax=vmax, recorte=dict(x=x, y=y, w=cw, h=ch),
                             psnr_mediana={s: float(np.median(psnr[s][:, v])) for s in SERIES},
                             psnr_amplitude={s: amp_psnr[s][v] for s in SERIES},
                             std_media={s: stats[s][v]["media"] for s in SERIES},
                             std_frac_zero={s: stats[s][v]["frac_zero"] for s in SERIES})
    gt = cv2.imread(str(Path.home() / "360_v2" / "garden" / "images_4" / gt_nomes[v]), cv2.IMREAD_COLOR)
    rd = cv2.imread(str(RUNS["D0"][0] / f"val_{v:05d}.png"), cv2.IMREAD_COLOR)
    if gt is not None and gt.shape[:2] != rd.shape[:2]:
        gt = cv2.resize(gt, (rd.shape[1], rd.shape[0]), interpolation=cv2.INTER_AREA)
    pre = f"{papel}_v{v:02d}"
    if gt is not None:
        poe(f"{pre}_gt.png", png(gt))
        poe(f"{pre}_gt_recorte.png", png(gt[y:y + ch, x:x + cw]))
    poe(f"{pre}_render_D0_run000.png", png(rd))
    poe(f"{pre}_render_D0_run000_recorte.png", png(rd[y:y + ch, x:x + cw]))
    for s in MAPAS:
        u8 = np.clip(mapas[v][s] / vmax * 255.0, 0, 255).astype(np.uint8)
        cm = cv2.applyColorMap(u8, cv2.COLORMAP_INFERNO)
        poe(f"{pre}_std_{s}.png", png(cm))
        poe(f"{pre}_std_{s}_recorte.png", png(cm[y:y + ch, x:x + cw]))
    log(papel, "imagens prontas")

resumo = dict(
    gerado_em=time.strftime("%Y-%m-%dT%H:%M:%S%z"), host="fabio-desktop", regra=__doc__.split("Regra")[1].split("Limitação")[0].strip(),
    limitacao="PNG de 16 bits por canal; desvio em unidades de 0-65535; escala de cor por vista",
    n_execucoes={s: len(RUNS[s]) for s in SERIES}, vistas=nviews, gt_nomes=gt_nomes,
    std_media_por_vista={s: [stats[s][v]["media"] for v in range(nviews)] for s in SERIES},
    std_frac_zero_por_vista={s: [stats[s][v]["frac_zero"] for v in range(nviews)] for s in SERIES},
    amplitude_psnr_por_vista=amp_psnr,
    correlacao_postos_std_x_amplitude_D0=corr_postos(media_d0, np.array(amp_psnr["D0"])),
    mediana_std_media_D0=mediana, escolhidas=escolhidas)
poe("resumo.json", json.dumps(resumo, ensure_ascii=False, indent=1).encode())
tar.close()
log("fim")
