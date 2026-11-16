#!/usr/bin/env python3
"""Converte a monografia em Markdown (../*.md) para LaTeX abnTeX2 (gerado/*.tex).

O Markdown continua sendo a fonte de verdade: nada em gerado/ deve ser editado
à mão. Para mudar texto, edite o .md e rode de novo.

Uso, de dentro de monografia/latex/:

    python3 md2abntex.py                 # gera gerado/*.tex
    tectonic -X compile tcc.tex --keep-intermediates --keep-logs
    python3 md2abntex.py --verificar     # confere a numeração do PDF contra o .md

A verificação lê o tcc.aux e compara o número que o LaTeX atribuiu a cada
capítulo, seção, figura, quadro e tabela com o número escrito no Markdown.
Como as remissões no texto ("Tabela 4", "seção 4.8.2") são texto literal,
qualquer divergência tornaria uma remissão errada; por isso a verificação falha
com código de saída 1 se encontrar uma.
"""

import re
import sys
import pathlib

AQUI = pathlib.Path(__file__).resolve().parent
MD = AQUI.parent
OUT = AQUI / "gerado"
BRASAO = "brasao - Editado.png"  # em monografia/figuras/, fornecido pelo autor

CAPITULOS = [
    "01-introducao.md",
    "02-fundamentacao.md",
    "03-trabalhos-relacionados.md",
    "04-metodologia.md",
    "05-resultados.md",
    "06-discussao.md",
    "07-conclusao.md",
]
APENDICES = [
    "apendice-a-desvios.md",
    "apendice-b-normalidade.md",
]
# O material suplementar (suplementar/S1-S4) fica só no repositório, fora do PDF.

AVISOS = []


def aviso(msg):
    AVISOS.append(msg)
    print("AVISO:", msg, file=sys.stderr)


# ---------------------------------------------------------------------------
# Conversão em linha
# ---------------------------------------------------------------------------

SUPCHARS = "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺"
SUPMAP = str.maketrans(SUPCHARS, "0123456789−+")
SUBCHARS = "₀₁₂₃₄₅₆₇₈₉"
SUBMAP = str.maketrans(SUBCHARS, "0123456789")
MATHMAP = {
    "×": r"\times ",
    "−": "-",
    "≥": r"\geq ",
    "≤": r"\leq ",
    "≈": r"\approx ",
    "→": r"\to ",
    "Δ": r"\Delta ",
    "α": r"\alpha ",
    "·": r"\cdot ",
    "±": r"\pm ",
}
ESPECIAIS = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "&": r"\&",
    "%": r"\%",
    "#": r"\#",
    "_": r"\_",
    "$": r"\$",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


def esc_texto(s):
    return "".join(ESPECIAIS.get(c, c) for c in s)


RE_HEX_LONGO = re.compile(r"[0-9a-fA-F]{16,}")


def cortes_codigo(s):
    """Índices antes dos quais um trecho `código` pode quebrar de linha.

    Depois de / _ . - = , :, entre minúscula e maiúscula (camelCase) e, em
    sequências hexadecimais longas (hashes SHA-1/SHA-256), a cada 8
    caracteres. Palavras comuns não são partidas.
    """
    cortes = {i + 1 for i, c in enumerate(s[:-1]) if c in "/_.-=,:"}
    cortes |= {i for i in range(1, len(s)) if s[i].isupper() and s[i - 1].islower()}
    for m in RE_HEX_LONGO.finditer(s):
        cortes |= set(range(m.start() + 8, m.end(), 8))
    return cortes


def segmentos_codigo(s):
    pos = [0] + sorted(cortes_codigo(s)) + [len(s)]
    return [s[a:b] for a, b in zip(pos, pos[1:]) if b > a]


def esc_codigo(s):
    """Trecho `código`: tt, com \\allowbreak nos pontos de cortes_codigo."""
    cortes = cortes_codigo(s)
    out = []
    for i, c in enumerate(s):
        if i in cortes:
            out.append(r"\allowbreak{}")
        out.append(ESPECIAIS.get(c, c))
    return r"\code{" + "".join(out) + "}"


def matematica(s):
    s = s.replace("\\|", "|")
    s = re.sub(
        f"[{SUPCHARS}]+",
        lambda m: "^{" + m.group(0).translate(SUPMAP).replace("−", "-") + "}",
        s,
    )
    for k, v in MATHMAP.items():
        s = s.replace(k, v)
    return s


def aspas(s):
    """Aspas retas -> tipográficas, decidindo abertura pelo caractere anterior."""
    out = []
    for c in s:
        if c == '"':
            ant = out[-1] if out else ""
            abre = ant == "" or ant.isspace() or ant in "([{—–/"
            out.append("“" if abre else "”")
        else:
            out.append(c)
    return "".join(out)


def inline(s):
    prot = []

    def proteger(x):
        prot.append(x)
        return f"\x00{len(prot) - 1}\x00"

    # 1. marcadores [TO DO: ...] (conteúdo convertido recursivamente)
    def _conf(m):
        interno = m.group(1)
        if "[" in interno:
            aviso(f"colchete aninhado em TO DO: {interno[:60]}")
        return proteger(r"\confirmar{" + inline(interno) + "}")

    s = re.sub(r"\[TO DO:\s*([^\]]*)\]", _conf, s)

    # 2. URLs nuas
    def _url(m):
        url = m.group(0)
        resto = ""
        while url and url[-1] in ".,;:)":
            resto = url[-1] + resto
            url = url[:-1]
        return proteger(r"\url{" + url + "}") + resto

    s = re.sub(r"https?://[^\s]+", _url, s)

    # 3. código e matemática
    s = re.sub(r"`([^`]+)`", lambda m: proteger(esc_codigo(m.group(1))), s)
    s = re.sub(
        r"(?<!\\)\$([^$]+?)(?<!\\)\$",
        lambda m: proteger("$" + matematica(m.group(1)) + "$"),
        s,
    )

    # 4. escapes do Markdown
    s = re.sub(r"\\([|*_\[\]#`$])", lambda m: proteger(esc_texto(m.group(1))), s)

    # 5. texto comum
    s = aspas(s)
    s = esc_texto(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", s)
    s = re.sub(r"\*(.+?)\*", r"\\emph{\1}", s)
    if "*" in s:
        aviso(f"asterisco solto: {s[:80]}")
    s = re.sub(
        f"[{SUPCHARS}]+",
        lambda m: r"\textsuperscript{" + m.group(0).translate(SUPMAP) + "}",
        s,
    )
    s = re.sub(
        f"[{SUBCHARS}]+",
        lambda m: r"\textsubscript{" + m.group(0).translate(SUBMAP) + "}",
        s,
    )

    # 6. restaura os trechos protegidos
    while "\x00" in s:
        s = re.sub(r"\x00(\d+)\x00", lambda m: prot[int(m.group(1))], s)
    return s


def texto_plano(s):
    """Aproximação do texto impresso, para estimar larguras de coluna."""
    s = re.sub(r"\$([^$]+)\$", lambda m: re.sub(r"\\[a-zA-Z]+|[{}^_]", "", m.group(1)), s)
    s = re.sub(r"\[TO DO:\s*", "[TO DO: ", s)
    return s.replace("`", "").replace("*", "").replace("\\|", "|")


# Larguras de texto, em pt a 10 pt. Usa as métricas reais da Times New Roman
# (fontTools) quando disponíveis; senão, médias por caractere. Latin Modern
# Mono é monoespaçada: 0,525 em por caractere.
PT_TEXTO, PT_NEGRITO, PT_MONO = 4.8, 5.2, 5.25
_FONTES = {}


def _metricas(negrito):
    if negrito in _FONTES:
        return _FONTES[negrito]
    arq = pathlib.Path("/System/Library/Fonts/Supplemental") / (
        "Times New Roman Bold.ttf" if negrito else "Times New Roman.ttf"
    )
    try:
        from fontTools.ttLib import TTFont

        f = TTFont(str(arq))
        cmap, hmtx, upm = f.getBestCmap(), f["hmtx"].metrics, f["head"].unitsPerEm
        _FONTES[negrito] = (cmap, hmtx, upm)
    except Exception:
        _FONTES[negrito] = None
    return _FONTES[negrito]


def largura_texto(txt, negrito=False):
    m = _metricas(negrito)
    if m is None:
        return len(txt) * (PT_NEGRITO if negrito else PT_TEXTO)
    cmap, hmtx, upm = m
    tot = 0
    for c in txt:
        g = cmap.get(ord(c))
        tot += hmtx[g][0] if g in hmtx else upm // 2
    return tot * 10.0 / upm


def medir(celula, negrito):
    """(largura total, maior trecho inquebrável) em pt, a 10 pt.

    Quebras possíveis: espaços, depois de hífen e, em código, nos pontos de
    cortes_codigo (os mesmos em que esc_codigo insere \\allowbreak).
    """
    total, maior = 0.0, 0.0
    for parte in re.split(r"(`[^`]+`)", celula):
        if parte.startswith("`"):
            conteudo = parte.strip("`")
            total += len(conteudo) * PT_MONO + largura_texto(" ", negrito)
            for seg in segmentos_codigo(conteudo):
                maior = max(maior, len(seg) * PT_MONO)
        elif parte:
            txt = texto_plano(parte)
            total += largura_texto(txt, negrito)
            for t in txt.split():
                for seg in re.split(r"(?<=-)", t):
                    maior = max(maior, largura_texto(seg, negrito))
    return total, maior


# ---------------------------------------------------------------------------
# Blocos
# ---------------------------------------------------------------------------

RE_LEGENDA = re.compile(r"^(Figura|Quadro|Tabela) ([0-9]+|[A-F]\.[0-9]+) – (.+)$")
RE_ALINEA = re.compile(r"^([a-z]{1,2})\) (.*)$")
RE_IMAGEM = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$")


def blocos(texto):
    out, cur = [], []
    for linha in texto.split("\n"):
        if linha.strip() == "":
            if cur:
                out.append(cur)
                cur = []
        else:
            cur.append(linha.rstrip())
    if cur:
        out.append(cur)
    # cabeçalho grudado no parágrafo seguinte vira dois blocos
    res = []
    for b in out:
        if b[0].startswith("#") and len(b) > 1:
            res.append([b[0]])
            res.append(b[1:])
        else:
            res.append(b)
    return res


def celulas(linha):
    partes = re.split(r"(?<!\\)\|", linha.strip())
    return [c.strip() for c in partes[1:-1]]


def larguras(linhas, escala, pad_pt, util_pt=453.0, so_natural=False):
    """Largura do conteúdo de cada coluna, em pt; None se não couber.

    escala: 1.0 para 10 pt, 0.8 para 8 pt. Cada coluna recebe ao menos a largura
    do seu maior trecho inquebrável; o espaço restante vai para as colunas que
    ainda não comportam o conteúdo inteiro numa linha, em proporção à falta.
    """
    n = len(linhas[0])
    nat, tok = [0.0] * n, [0.0] * n
    for idx, r in enumerate(linhas):
        if idx == 1:
            continue  # linha |---|
        for k in range(n):
            t, m = medir(r[k], negrito=idx == 0)
            if idx > 0:
                nat[k] = max(nat[k], t * escala)
            tok[k] = max(tok[k], m * escala + 1.0)
    nat = [max(a, b) for a, b in zip(nat, tok)]
    disp = util_pt - n * pad_pt - (n + 1) * 0.4
    if sum(tok) > disp:
        return None
    if sum(nat) <= disp:
        w = [x * disp / sum(nat) for x in nat]
    elif so_natural:
        return None
    else:
        w = list(tok)
        resto = disp - sum(w)
        for _ in range(50):
            dem = [max(nat[k] - w[k], 0.0) for k in range(n)]
            if resto <= 1e-6 or sum(dem) == 0:
                break
            tot = sum(dem)
            dado = 0.0
            for k in range(n):
                inc = min(dem[k], resto * dem[k] / tot)
                w[k] += inc
                dado += inc
            resto -= dado
    return w


def tabela_tex(tipo, num, titulo, linhas):
    """Tabela (booktabs, sem fios verticais) ou quadro (grade completa)."""
    n = len(linhas[0])
    for r in linhas:
        if len(r) != n:
            raise SystemExit(f"{tipo} {num}: linha com {len(r)} células, esperado {n}")
    # Tentativas, da preferida à última: conteúdo inteiro em uma linha por
    # célula com espaçamento normal; idem com espaçamento entre colunas
    # reduzido; quebrando texto com espaçamento normal; idem reduzido; 8 pt.
    normal = r"\ABNTEXfontereduzida"
    estreito = r"\ABNTEXfontereduzida\setlength{\tabcolsep}{3pt}"
    tentativas = [
        (normal, 12.0, 1.0, True),
        (estreito, 6.0, 1.0, True),
        (normal, 12.0, 1.0, False),
        (estreito, 6.0, 1.0, False),
        (r"\scriptsize\setlength{\tabcolsep}{3pt}", 6.0, 0.8, False),
    ]
    f = None
    for tamanho, pad, esc, so_nat in tentativas:
        f = larguras(linhas, esc, pad, so_natural=so_nat)
        if f is not None:
            break
    if f is None:
        aviso(f"{tipo} {num}: trechos inquebráveis não cabem nem em 8 pt")
        f = [(453.0 - n * pad) / n] * n
    quadro = tipo == "Quadro"
    sep = "|" if quadro else ""
    fio = r"-\arrayrulewidth" if quadro else ""
    # cada coluna ocupa a fração (conteúdo + 2 tabcolsep) / largura útil
    spec = sep + sep.join(
        rf">{{\RaggedRight\arraybackslash}}p{{\dimexpr {(x + pad) / 453.0:.4f}\linewidth-2\tabcolsep{fio}\relax}}"
        for x in f
    ) + sep

    def linha_tex(r, negrito=False):
        cs = []
        for c in r:
            t = inline(c.replace("\\|", "|"))
            if negrito:
                # cabeçalho: sem hifenização (a largura já comporta cada palavra)
                t = r"\hyphenpenalty=10000\relax\textbf{" + t + "}"
            if t.startswith("["):
                t = "{}" + t
            cs.append(t)
        return " & ".join(cs) + r" \\"

    cab = linha_tex(linhas[0], negrito=True)
    corpo = linhas[2:]
    leg = r"\quadrocaption" if quadro else r"\tabelacaption"
    # Espaço mínimo antes da tabela: legenda + cabeçalho + primeira linha +
    # "(continua)". O longtable só confere se cabe uma linha da primeira fila;
    # se a fila for mais alta, ele quebra a página antes do cabeçalho e deixa
    # o cabeçalho de continuação acima da legenda. \Needspace* evita isso.
    escala = 0.8 if "scriptsize" in tamanho else 1.0
    larg = [x for x in f]

    def linhas_celula(c, k, negrito=False):
        tot, _ = medir(c, negrito)
        return max(1, -(-int(tot * escala * 1.1) // max(int(larg[k]), 1)))

    alt_cab = max(linhas_celula(c, k, True) for k, c in enumerate(linhas[0]))
    alt_l1 = max(linhas_celula(c, k) for k, c in enumerate(corpo[0])) if corpo else 1
    alt_leg = max(1, -(-int((len(titulo) + 12) * PT_TEXTO * 1.1) // 445))
    precisa = (alt_leg + alt_cab + alt_l1 + 1) * 12.0 * escala + 24.0
    # Tabela curta: reservar a altura inteira, para que a quebra de página não
    # deixe uma ou duas linhas sozinhas na página seguinte.
    alt_corpo = sum(max(linhas_celula(c, k) for k, c in enumerate(r)) for r in corpo)
    inteira = (alt_leg + alt_cab + alt_corpo + 1) * 12.0 * escala * 1.15 + 24.0
    if inteira <= 300.0:
        precisa = max(precisa, inteira)
    o = [rf"\begin{{tabelamd}}{{{precisa:.0f}pt}}", tamanho]
    if quadro:
        o.append(r"\setlength{\extrarowheight}{2pt}")
    o.append(rf"\begin{{longtable}}{{{spec}}}")
    # A legenda vai dentro do cabeçalho da primeira página, para nunca se
    # separar da tabela. O longtable já incrementou o contador table ao
    # começar; numa Tabela, desfaz-se esse passo antes da legenda; num Quadro,
    # depois do \end{longtable}.
    ajuste = r"\addtocounter{table}{-1}" if not quadro else ""
    o.append(
        rf"\multicolumn{{{n}}}{{@{{}}l@{{}}}}{{\begin{{minipage}}[b]{{0.99\linewidth}}"
        rf"{ajuste}{leg}{{{inline(titulo)}}}\label{{md:{tipo}:{num}}}\end{{minipage}}}} \\[2pt]"
    )
    if quadro:
        o += [r"\hline", cab, r"\hline", r"\endfirsthead"]
        o += [rf"\multicolumn{{{n}}}{{r}}{{\textit{{(continuação)}}}} \\", r"\hline", cab, r"\hline", r"\endhead"]
        o += [rf"\multicolumn{{{n}}}{{r}}{{\textit{{(continua)}}}} \\", r"\endfoot", r"\endlastfoot"]
        for r in corpo:
            o += [linha_tex(r), r"\hline"]
    else:
        o += [r"\toprule", cab, r"\midrule", r"\endfirsthead"]
        o += [rf"\multicolumn{{{n}}}{{r}}{{\textit{{(continuação)}}}} \\", r"\toprule", cab, r"\midrule", r"\endhead"]
        o += [rf"\multicolumn{{{n}}}{{r}}{{\textit{{(continua)}}}} \\", r"\endfoot", r"\bottomrule", r"\endlastfoot"]
        for r in corpo:
            o.append(linha_tex(r))
    o.append(r"\end{longtable}")
    if quadro:
        o.append(r"\addtocounter{table}{-1}")
    return o


def converter_corpo(texto, nome, esperado):
    """Converte um capítulo ou apêndice. `esperado` é '4' ou 'A'."""
    bs = blocos(texto)
    out = []
    i = 0
    eh_apendice = esperado.isalpha()
    contagem = [0, 0]  # seção, subseção

    def proximo(j):
        return bs[j] if j < len(bs) else None

    while i < len(bs):
        b = bs[i]
        p = b[0]

        # --- cabeçalhos
        m = re.match(r"^(#{1,3}) (.*)$", p)
        if m:
            nivel, resto = len(m.group(1)), m.group(2).strip()
            if nivel == 1:
                if eh_apendice:
                    mm = re.match(r"^APÊNDICE ([A-F]) – (.+)$", resto)
                    if not mm or mm.group(1) != esperado:
                        raise SystemExit(f"{nome}: título de apêndice inesperado: {resto}")
                    num, titulo = mm.group(1), mm.group(2)
                else:
                    mm = re.match(r"^(\d+) (.+)$", resto)
                    if not mm or mm.group(1) != esperado:
                        raise SystemExit(f"{nome}: título de capítulo inesperado: {resto}")
                    num, titulo = mm.group(1), mm.group(2)
                out.append(rf"\chapter{{{inline(titulo)}}}\label{{md:sec:{num}}}")
            else:
                mm = re.match(r"^([0-9A-F]+(?:\.\d+)+) (.+)$", resto)
                if not mm:
                    raise SystemExit(f"{nome}: cabeçalho sem número: {resto}")
                num, titulo = mm.group(1), mm.group(2)
                partes = num.split(".")
                if len(partes) != nivel or partes[0] != esperado:
                    raise SystemExit(f"{nome}: número {num} incompatível com nível {nivel}")
                if nivel == 2:
                    contagem = [contagem[0] + 1, 0]
                    if int(partes[1]) != contagem[0]:
                        raise SystemExit(f"{nome}: seção {num} fora de sequência")
                    cmd = "section"
                else:
                    contagem[1] += 1
                    if int(partes[1]) != contagem[0] or int(partes[2]) != contagem[1]:
                        raise SystemExit(f"{nome}: subseção {num} fora de sequência")
                    cmd = "subsection"
                out.append(rf"\{cmd}{{{inline(titulo)}}}\label{{md:sec:{num}}}")
            i += 1
            continue

        # --- equação destacada
        if p.startswith("$$"):
            conteudo = "\n".join(b).strip()
            if not (conteudo.startswith("$$") and conteudo.endswith("$$")):
                raise SystemExit(f"{nome}: bloco $$ malformado")
            corpo = conteudo[2:-2].strip()
            if r"\tag{" not in corpo:
                aviso(f"{nome}: equação sem \\tag")
            out.append("\n".join([r"\begin{equation*}", matematica(corpo), r"\end{equation*}"]))
            i += 1
            continue

        # --- legenda + objeto + fonte/nota
        m = RE_LEGENDA.match(p)
        if m and len(b) == 1:
            tipo, num, titulo = m.groups()
            obj = proximo(i + 1)
            if obj is None:
                raise SystemExit(f"{nome}: legenda {tipo} {num} sem objeto")
            j = i + 2
            fontes, notas = [], []
            while j < len(bs) and re.match(r"^(Fonte|Nota):", bs[j][0]):
                txt = " ".join(bs[j])
                rot, corpo = txt.split(":", 1)
                (fontes if rot == "Fonte" else notas).append(corpo.strip())
                j += 1
            if not fontes:
                aviso(f"{nome}: {tipo} {num} sem Fonte")
            if tipo == "Figura":
                mi = RE_IMAGEM.match(obj[0])
                if not mi:
                    raise SystemExit(f"{nome}: Figura {num} sem imagem logo abaixo")
                arq = pathlib.Path(mi.group(2)).name
                if not (MD / "figuras" / arq).exists():
                    raise SystemExit(f"{nome}: imagem inexistente {arq}")
                fig = [
                    r"\begin{figure}[htbp]",
                    rf"\caption{{{inline(titulo)}}}\label{{md:Figura:{num}}}",
                    r"\centering",
                    rf"\includegraphics[width=\linewidth,height=0.66\textheight,keepaspectratio]{{{arq}}}",
                ]
                fig += [rf"\fonte{{{inline(t)}}}" for t in fontes]
                fig += [rf"\nota{{{inline(t)}}}" for t in notas]
                fig.append(r"\end{figure}")
                out.append("\n".join(fig))
            else:
                if not all(l.startswith("|") for l in obj):
                    raise SystemExit(f"{nome}: {tipo} {num} sem tabela logo abaixo")
                linhas = [celulas(l) for l in obj]
                tab = tabela_tex(tipo, num, titulo, linhas)
                tab += [rf"\fonte{{{inline(t)}}}" for t in fontes]
                tab += [rf"\nota{{{inline(t)}}}" for t in notas]
                tab.append(r"\end{tabelamd}")
                out.append("\n".join(tab))
            i = j
            continue

        if p.startswith("|"):
            raise SystemExit(f"{nome}: tabela sem legenda: {p[:60]}")
        if RE_IMAGEM.match(p):
            raise SystemExit(f"{nome}: imagem sem legenda: {p[:60]}")
        if re.match(r"^(Fonte|Nota):", p):
            raise SystemExit(f"{nome}: Fonte/Nota fora de legenda: {p[:60]}")

        # --- citação/destaque
        if p.startswith(">"):
            paras = [[]]
            for l in b:
                l = re.sub(r"^>\s?", "", l)
                if l.strip() == "":
                    paras.append([])
                else:
                    paras[-1].append(l)
            out.append(r"\begin{quote}")
            out.append("\n\n".join(inline(" ".join(x)) for x in paras if x))
            out.append(r"\end{quote}")
            i += 1
            continue

        # --- alíneas consecutivas viram uma lista
        if RE_ALINEA.match(p):
            out.append(r"\begin{alineasmd}")
            while i < len(bs) and RE_ALINEA.match(bs[i][0]):
                bb = bs[i]
                letra, txt = RE_ALINEA.match(bb[0]).groups()
                linhas_al, subs = [txt], []
                for l in bb[1:]:
                    ms = re.match(r"^\s+– (.*)$", l)
                    if ms:
                        subs.append(ms.group(1))
                    elif subs:
                        subs[-1] += " " + l.strip()
                    else:
                        linhas_al.append(l.strip())
                out.append(rf"\item[{letra})] " + inline(" ".join(linhas_al)))
                if subs:
                    out.append(r"\begin{alineasmd}")
                    out += [r"\item[–] " + inline(s) for s in subs]
                    out.append(r"\end{alineasmd}")
                i += 1
            out.append(r"\end{alineasmd}")
            continue

        # --- parágrafo
        if any(re.match(r"^\s+– ", l) for l in b):
            aviso(f"{nome}: subalínea fora de alínea: {p[:60]}")
        out.append(inline(" ".join(l.strip() for l in b)))
        i += 1

    return "\n\n".join(out) + "\n"


# ---------------------------------------------------------------------------
# Pré-textuais
# ---------------------------------------------------------------------------

def secoes_pretextuais(texto):
    sec, atual = {}, None
    for b in blocos(texto):
        m = re.match(r"^# (.+)$", b[0])
        if m:
            atual = m.group(1).strip()
            sec[atual] = []
        else:
            sec[atual].append(b)
    return sec


def para(b):
    return " ".join(l.strip() for l in b)


def citacao_paras(b):
    paras = [[]]
    for l in b:
        l = re.sub(r"^>\s?", "", l)
        if l.strip() == "":
            paras.append([])
        else:
            paras[-1].append(l.strip())
    return [" ".join(x) for x in paras if x]


def resumo_tex(blocos_resumo, titulo, rotulo_ingles=False):
    texto = [para(b) for b in blocos_resumo]
    chave = [t for t in texto if re.match(r"^(Palavras-chave|Keywords):", t)]
    corpo = [t for t in texto if t not in chave]
    if len(chave) != 1 or len(corpo) != 1:
        raise SystemExit(f"{titulo}: esperado um parágrafo e uma linha de palavras-chave")
    rot, kw = chave[0].split(":", 1)
    nucleo = [
        r"\noindent " + inline(corpo[0]),
        "",
        r"\vspace{\onelineskip}",
        r"\noindent\textbf{" + rot + ":} " + inline(kw.strip()),
    ]
    if rotulo_ingles:
        nucleo = [r"\begin{otherlanguage*}{english}"] + nucleo + [r"\end{otherlanguage*}"]
    return [rf"\begin{{resumo}}[{titulo}]"] + nucleo + [r"\end{resumo}"]


def converter_pretextuais(texto):
    s = secoes_pretextuais(texto)
    o = []

    # Capa
    capa = [para(b) for b in s["CAPA"]]
    k = next(i for i, t in enumerate(capa) if t.startswith("CURSO"))
    inst, autor, titulo = capa[: k + 1], capa[k + 1], capa[k + 2]
    notas_titulo, cidade, ano = capa[k + 3 : -2], capa[-2], capa[-1]
    brasao = MD / "figuras" / BRASAO
    if brasao.exists():
        topo = rf"\includegraphics[height=2.2cm]{{{BRASAO}}}\par\vspace{{0.5\onelineskip}}"
    else:
        aviso(f"brasão não encontrado em figuras/{BRASAO}")
        topo = r"\confirmar{brasão da UFC}\par\vspace{0.5\onelineskip}"
    o += [
        r"\begin{capa}",
        r"\centering\bfseries",
        topo,
        r" \\ ".join(inline(t) for t in inst) + r"\par",
        r"\vspace{3\onelineskip}",
        inline(autor) + r"\par",
        r"\vfill",
        inline(titulo) + r"\par",
    ]
    o += [r"\vspace{0.5\onelineskip}" + inline(t) + r"\par" for t in notas_titulo]
    o += [r"\vfill", inline(cidade) + r" \\ " + inline(ano) + r"\par", r"\end{capa}", ""]

    # Folha de rosto
    fr = s["FOLHA DE ROSTO"]
    autor_fr, titulo_fr = para(fr[0]), para(fr[1])
    natureza = citacao_paras(fr[2])
    cidade_fr, ano_fr = para(fr[3]), para(fr[4])
    if titulo_fr != titulo:
        raise SystemExit("título da folha de rosto difere do da capa")
    o += [
        r"\begin{folhaderosto}",
        r"\begin{center}",
        inline(autor_fr) + r"\par",
        r"\vspace*{\fill}",
        inline(titulo_fr) + r"\par",
        r"\vspace*{\fill}",
        r"\end{center}",
        r"\hfill\begin{minipage}{8cm}\SingleSpacing",
        "\n\n\\vspace{\\onelineskip}\n".join(inline(t) for t in natureza),
        r"\end{minipage}\par",
        r"\vspace*{\fill}",
        r"\begin{center}",
        inline(cidade_fr) + r" \\ " + inline(ano_fr),
        r"\end{center}",
        r"\end{folhaderosto}",
        "",
    ]

    # Ficha catalográfica
    ficha = para(s["FICHA CATALOGRÁFICA"][0])
    o += [
        r"\begin{fichacatalografica}",
        r"\vspace*{\fill}",
        r"\begin{center}",
        r"\fbox{\begin{minipage}{12.5cm}\vspace{1em}",
        inline(ficha),
        r"\vspace{1em}\end{minipage}}",
        r"\end{center}",
        r"\end{fichacatalografica}",
        r"\clearpage",
        "",
    ]

    # Folha de aprovação
    fa = s["FOLHA DE APROVAÇÃO"]
    autor_fa, titulo_fa = para(fa[0]), para(fa[1])
    nat_fa = citacao_paras(fa[2])
    aprovada = para(fa[3])
    if para(fa[4]) != "BANCA EXAMINADORA":
        raise SystemExit("folha de aprovação: esperado BANCA EXAMINADORA")
    membros = fa[5:]
    o += [
        r"\begin{folhadeaprovacao}",
        r"\OnehalfSpacing",
        r"\begin{center}",
        inline(autor_fa) + r"\par",
        r"\vspace*{\fill}",
        inline(titulo_fa) + r"\par",
        r"\vspace*{\fill}",
        r"\end{center}",
        r"\hfill\begin{minipage}{8cm}\SingleSpacing",
        "\n\n".join(inline(t) for t in nat_fa),
        r"\end{minipage}\par",
        r"\vspace*{\fill}",
        r"\noindent " + inline(aprovada),
        r"\vspace*{\fill}",
        r"\begin{center}BANCA EXAMINADORA\end{center}",
    ]
    for mb in membros:
        # "(membro da banca a definir)" vira só a linha de assinatura, em branco
        if para(mb).startswith("(membro da banca"):
            o.append(r"\assinatura{\mbox{}}")
        else:
            o.append(r"\assinatura{" + r" \\ ".join(inline(l.strip()) for l in mb) + "}")
    o += [r"\end{folhadeaprovacao}", ""]

    # Dedicatória, agradecimentos e epígrafe (opcionais, NBR 14724)
    if "DEDICATÓRIA" in s:
        o += [
            r"\begin{dedicatoria}",
            r"\vspace*{\fill}",
            r"\hfill\begin{minipage}{8cm}\RaggedRight",
            "\n\n".join(inline(para(b)) for b in s["DEDICATÓRIA"]),
            r"\end{minipage}",
            r"\end{dedicatoria}",
            "",
        ]
    if "AGRADECIMENTOS" in s:
        o += [r"\begin{agradecimentos}[AGRADECIMENTOS]"]
        o += [inline(para(b)) + "\n" for b in s["AGRADECIMENTOS"]]
        o += [r"\end{agradecimentos}", ""]
    if "EPÍGRAFE" in s:
        o += [
            r"\begin{epigrafe}",
            r"\vspace*{\fill}",
            # sem hifenização: a epígrafe pode estar em outra língua, e os
            # padrões do português quebrariam a palavra no lugar errado
            r"\hfill\begin{minipage}{8cm}\RaggedLeft\itshape\hyphenpenalty=10000\exhyphenpenalty=10000\relax",
            "\n\n".join(inline(para(b)) for b in s["EPÍGRAFE"]),
            r"\end{minipage}",
            r"\end{epigrafe}",
            "",
        ]
    if "ELEMENTOS OPCIONAIS" in s:
        opc = para(s["ELEMENTOS OPCIONAIS"][0])
        o += [
            r"\clearpage\thispagestyle{empty}",
            r"\vspace*{\fill}",
            r"\begin{center}" + inline(opc) + r"\end{center}",
            r"\vspace*{\fill}",
            r"\clearpage",
            "",
        ]

    # Resumo e abstract
    o += resumo_tex(s["RESUMO"], "RESUMO") + [""]
    o += resumo_tex(s["ABSTRACT"], "ABSTRACT", rotulo_ingles=True) + [""]

    # Listas (geradas pelo LaTeX; as listas do .md são só conferência)
    o += [
        r"\pdfbookmark[0]{\listfigurename}{lof}",
        r"\listoffigures*",
        r"\cleardoublepage",
        r"\pdfbookmark[0]{\listofquadrosname}{loq}",
        r"\listofquadros*",
        r"\cleardoublepage",
        r"\pdfbookmark[0]{\listtablename}{lot}",
        r"\listoftables*",
        r"\cleardoublepage",
        "",
    ]

    # Siglas
    tab = [b for b in s["LISTA DE ABREVIATURAS E SIGLAS"] if b[0].startswith("|")][0]
    linhas = [celulas(l) for l in tab][2:]
    o.append(r"\begin{siglas}")
    o += [rf"\item[{inline(a)}] {inline(b)}" for a, b in linhas]
    o += [r"\end{siglas}", ""]

    # Sumário
    o += [r"\pdfbookmark[0]{\contentsname}{toc}", r"\tableofcontents*", r"\cleardoublepage", ""]
    return "\n".join(o) + "\n"


def converter_referencias(texto):
    bs = blocos(texto)
    if bs[0] != ["# REFERÊNCIAS"]:
        raise SystemExit("referencias.md: esperado '# REFERÊNCIAS' na primeira linha")
    o = [
        r"\chapter*{REFERÊNCIAS}\phantomsection\addcontentsline{toc}{chapter}{REFERÊNCIAS}%"
        "\n" r"\begin{referenciasmd}",
    ]
    for b in bs[1:]:
        ref = inline(para(b))
        # DOI como \url, para permitir quebra de linha dentro dele
        ref = re.sub(r"DOI: (10\.\S+?)(\.?)(?=\s|$)", r"DOI: \\url{\1}\2", ref)
        o.append(ref + r"\par")
    o.append(r"\end{referenciasmd}")
    return "\n\n".join(o) + "\n"


# ---------------------------------------------------------------------------
# Verificação contra o .aux
# ---------------------------------------------------------------------------

def verificar():
    aux = AQUI / "tcc.aux"
    if not aux.exists():
        raise SystemExit("tcc.aux não encontrado; compile com --keep-intermediates")
    rotulos = dict(
        # memoir grava {{\M@TitleReference {num}{título}}{página}...}
        re.findall(
            r"\\newlabel\{md:([^}]*)\}\{\{(?:\\M@TitleReference\s*\{)?([^}]*)\}",
            aux.read_text(encoding="utf-8"),
        )
    )
    if not rotulos:
        raise SystemExit("nenhum rótulo md: no tcc.aux")
    erros = []
    for rot, num in sorted(rotulos.items()):
        esperado = rot.split(":", 1)[1] if rot.count(":") == 1 else rot.split(":")[2]
        if num != esperado:
            erros.append(f"{rot}: LaTeX numerou {num}")
    tipos = {}
    for rot in rotulos:
        tipos[rot.split(":")[0]] = tipos.get(rot.split(":")[0], 0) + 1
    print("rótulos conferidos:", ", ".join(f"{k}={v}" for k, v in sorted(tipos.items())))
    if erros:
        print("DIVERGÊNCIAS:\n  " + "\n  ".join(erros))
        sys.exit(1)
    print("numeração do LaTeX idêntica à do Markdown")


def main():
    if "--verificar" in sys.argv:
        verificar()
        return
    OUT.mkdir(exist_ok=True)
    (OUT / "pretextuais.tex").write_text(
        converter_pretextuais((MD / "00-pre-textuais.md").read_text(encoding="utf-8")),
        encoding="utf-8",
    )
    corpo = []
    for n, arq in enumerate(CAPITULOS, 1):
        tex = converter_corpo((MD / arq).read_text(encoding="utf-8"), arq, str(n))
        alvo = OUT / arq.replace(".md", ".tex")
        alvo.write_text(tex, encoding="utf-8")
        corpo.append(rf"\input{{gerado/{alvo.name}}}")
    (OUT / "textuais.tex").write_text("\n".join(corpo) + "\n", encoding="utf-8")
    (OUT / "referencias.tex").write_text(
        converter_referencias((MD / "referencias.md").read_text(encoding="utf-8")),
        encoding="utf-8",
    )
    ap = []
    for letra, arq in zip("ABCDEFGH", APENDICES):
        tex = converter_corpo((MD / arq).read_text(encoding="utf-8"), arq, letra)
        alvo = OUT / arq.replace(".md", ".tex")
        alvo.write_text(tex, encoding="utf-8")
        ap.append(rf"\input{{gerado/{alvo.name}}}")
    (OUT / "apendices.tex").write_text("\n".join(ap) + "\n", encoding="utf-8")
    print(f"gerado em {OUT.relative_to(AQUI)}/ ({len(CAPITULOS)} capítulos, {len(APENDICES)} apêndices)")
    if AVISOS:
        print(f"{len(AVISOS)} aviso(s)", file=sys.stderr)


if __name__ == "__main__":
    main()
