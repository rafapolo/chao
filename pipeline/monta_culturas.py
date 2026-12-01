#!/usr/bin/env python3
"""Uma página estática por cultura da PAM: site/cultura/<slug>/, mais o índice
(site/cultura/), os CSVs e site/sitemap.xml. Roda depois de baixa_culturas.py e não
depende de monta_pagina.py ter rodado (só lê FAMILIAS de lá e as cores do template).

Cada seção só existe se a cultura tem o dado. As frases são montadas com os números da
própria cultura. Saída determinística: sem data de hoje, ordenação com desempate.

Privacidade: do SICOR só entram somas das células que passam o corte de 5 de
monta_pagina.py (calendário: município × cultura; Proagro: município × cultura × evento ×
safra), nunca o total cru, que menos o publicado revelaria o que foi cortado.
"""
import ast
import html
import io
import json
import re
import shutil
import unicodedata
from pathlib import Path

import numpy as np
import polars as pl
import shapely
from PIL import Image, ImageDraw, ImageFont

from culturas_meta import CULTURAS, DESDE_Q, LSPA, MAPBIOMAS, SICOR

S = Path(__file__).parent
D = S / "dados"
SITE = S.parent / "site"
SAI = SITE / "cultura"
BASE = "https://rodado.xyz/plataformas/chao/"
MIN_CELULA = 5
MIN_SECAO = 30        # operações ou perdas, no país, para a seção do SICOR aparecer
MAPA_ATE = int(pl.read_parquet(D / "producao.parquet", columns=["ano"])["ano"].max())   # último ano do mapa interativo
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
UFS = {"11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO", "21": "MA", "22": "PI", "23": "CE",
       "24": "RN", "25": "PB", "26": "PE", "27": "AL", "28": "SE", "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP",
       "41": "PR", "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF"}
NOME_UF = {"RO": "Rondônia", "AC": "Acre", "AM": "Amazonas", "RR": "Roraima", "PA": "Pará", "AP": "Amapá", "TO": "Tocantins",
           "MA": "Maranhão", "PI": "Piauí", "CE": "Ceará", "RN": "Rio Grande do Norte", "PB": "Paraíba", "PE": "Pernambuco",
           "AL": "Alagoas", "SE": "Sergipe", "BA": "Bahia", "MG": "Minas Gerais", "ES": "Espírito Santo", "RJ": "Rio de Janeiro",
           "SP": "São Paulo", "PR": "Paraná", "SC": "Santa Catarina", "RS": "Rio Grande do Sul", "MS": "Mato Grosso do Sul",
           "MT": "Mato Grosso", "GO": "Goiás", "DF": "Distrito Federal"}
esc = html.escape

src = (S / "monta_pagina.py").read_text()
FAMILIAS = ast.literal_eval(re.search(r"^FAMILIAS = (\[.*?^\])", src, re.S | re.M).group(1))
FAM = {p: f for f, ps in FAMILIAS for p in ps}
CORES = dict(re.findall(r"--f(\d+): (#[0-9a-f]{6})", (S / "template.html").read_text()))
COR_FAM = {f: CORES[str(i + 1)] for i, (f, _) in enumerate(FAMILIAS)}
assert set(FAM) == set(CULTURAS)


# ---------- números e frases ----------
def n0(v, d=0):
    return f"{v:,.{d}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def grande(v):
    """Número por extenso curto: 47,6 milhões, 538 mil, 7.976."""
    for lim, nome, um in ((1e12, "trilhões", "trilhão"), (1e9, "bilhões", "bilhão"), (1e6, "milhões", "milhão")):
        if v >= lim * .9995:
            x = v / lim
            t = n0(x, 1 if x < 100 else 0).removesuffix(",0")
            return f"{t} {um if x < 1.95 else nome}"
    if v >= 1e4:
        return n0(v / 1e3) + " mil"
    return n0(v) if v >= 10 or v == int(v) else n0(v, 1)


def de_un(v):   # "47,6 milhões de ha", "538 mil ha"
    return grande(v) + (" de" if re.search(r"(lh|milh|bilh|trilh)", grande(v)) else "")


def reais(v):
    return "R$ " + grande(v)


def pct(v, d=0):
    if v and abs(v) < .1 and d == 0:
        d = 1
    if 0 < v < .0005:
        return "≈0%"
    return n0(v * 100, d) + "%"


def varia(a, b):
    """'cresceu 12%' / 'caiu 30%' / 'ficou estável' / 'mais que triplicou'."""
    if not a:
        return "surgiu"
    r = b / a
    if r >= 10:
        return f"foi multiplicada por {n0(r)}"
    if r >= 2:
        return f"foi multiplicada por {n0(r, 1)}"
    if abs(r - 1) < .02:
        return "ficou estável"
    if r < .005:
        return "caiu mais de 99%"
    return f"cresceu {pct(r - 1)}" if r > 1 else f"caiu {pct(1 - r)}"


def lista(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " e " + xs[-1]


def slug(s):   # o mesmo de template.html, para o link ao mapa
    s = "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()
    return re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", s))


# ---------- dados ----------
dados = pl.read_parquet(D / "culturas.parquet").with_columns(pl.col("item").str.slice(2).alias("p"), pl.col("item").str.slice(0, 1).alias("g"))
ULT = int(dados["ano"].max())
dados = dados.with_columns(pl.when(pl.col("ano") >= pl.col("p").replace_strict(DESDE_Q, default=0)).then("q").alias("q"))
malha = pl.read_parquet(D / "malha.parquet", columns=["id_municipio", "nome", "sigla_uf", "wkb"])
NOME = dict(malha.select("id_municipio", pl.col("nome") + " (" + pl.col("sigla_uf") + ")").iter_rows())
# instalado em 2025, depois da malha de 2022: entra nos números, sem polígono e sem link
SEM_MALHA = {"5101837": ("Boa Esperança do Norte", "MT")}
NOME |= {i: f"{n} ({u})" for i, (n, u) in SEM_MALHA.items()}
SO_NOME = dict(malha.select("id_municipio", "nome").iter_rows()) | {i: n for i, (n, _) in SEM_MALHA.items()}
faltam = set(dados["id_municipio"].unique()) - set(NOME)
assert not faltam, faltam
ip = dict(pl.read_parquet(D / "ipca.parquet").select("ano", "indice").iter_rows())
dados = dados.with_columns((pl.col("valor") * 1000 * pl.col("ano").map_elements(lambda a: ip[ULT] / ip[a] if a >= 1994 else None, return_dtype=pl.Float64)).alias("real"))
colh = dados.filter(pl.col("area") > 0)
TOTAL_ULT = colh.filter(pl.col("ano") == ULT)["area"].sum()
rank_ult = (colh.filter(pl.col("ano") == ULT).group_by("p").agg(pl.col("area").sum()).sort(["area", "p"], descending=[True, False]))
RANK = {p: i + 1 for i, p in enumerate(rank_ult["p"])}

cal = pl.read_parquet(D / "calendario.parquet")
tot_cal = cal.filter(pl.col("fase") == "plantio").group_by(["id_municipio", "produto"]).agg(pl.col("operacoes").sum().alias("tot"))
cal = cal.join(tot_cal.filter(pl.col("tot") >= MIN_CELULA), on=["id_municipio", "produto"])
pro = pl.read_parquet(D / "proagro_mun.parquet").filter(pl.col("perdas") >= MIN_CELULA)
lspa = pl.read_parquet(D / "lspa_bruto.parquet")
LS_MES = lspa["mes"].max()
mapb = pl.read_parquet(D / "mapbiomas.parquet").filter(pl.col("classe").is_in(list(MAPBIOMAS.values()))).group_by("classe", "ano").agg(pl.col("area_ha").sum())
trans = pl.read_parquet(D / "transicao.parquet")
trase = pl.read_parquet(D / "trase.parquet").filter(pl.col("produto") == "soja")

# ---------- geometria: uma vez só ----------
KX = np.cos(np.radians(14.5))
X0, X1, Y0, Y1 = -74.2, -34.6, -33.9, 5.4


def aneis(wkb, tol):
    g = shapely.simplify(shapely.from_wkb(wkb), tol)
    return [np.asarray(p.exterior.coords)[:, :2] for p in getattr(g, "geoms", [g]) if not p.is_empty]


POLI = {i: aneis(w, .006) for i, w in malha.select("id_municipio", "wkb").iter_rows()}
reg = pl.read_parquet(D / "regioes.parquet").filter(pl.col("tipo") == "uf").sort("nome")
DIV = [a for w in reg["wkb"] for a in aneis(w, .01)]
RAMPA = ["#3d2417", "#5e3218", "#86431a", "#b3561d", "#d9702e", "#f0985c", "#fbc59a"]


def desenha(valores, lado=960):
    """Mapa do Brasil pintado por valor, em PIL, e as quebras usadas (quantis)."""
    sup = lado * 2
    esc_ = sup / max((X1 - X0) * KX, Y1 - Y0)
    w, h = int((X1 - X0) * KX * esc_), int((Y1 - Y0) * esc_)
    im = Image.new("RGB", (w, h), "#121211")
    dr = ImageDraw.Draw(im)
    pt = lambda a: list(zip(((a[:, 0] - X0) * KX * esc_).tolist(), ((Y1 - a[:, 1]) * esc_).tolist()))
    vs = np.array(sorted(valores.values()))
    k = min(7, len(set(vs.tolist())))
    q = sorted(set(np.quantile(vs, np.linspace(0, 1, k + 1)[1:-1]).tolist())) if k > 1 else []
    ramp = RAMPA[-(len(q) + 1):]
    for i, ans in POLI.items():
        v = valores.get(i)
        c = "#232321" if v is None else ramp[int(np.searchsorted(q, v, side="right"))]
        for a in ans:
            if len(a) > 2:
                dr.polygon(pt(a), fill=c)
    for a in DIV:
        dr.line(pt(a), fill="#55554f", width=2, joint="curve")
    return im.resize((w // 2, h // 2), Image.LANCZOS), q, ramp


def fonte(t, peso=0):
    for arq in ("/System/Library/Fonts/HelveticaNeue.ttc", "/System/Library/Fonts/Helvetica.ttc"):
        if Path(arq).exists():
            return ImageFont.truetype(arq, t, index=1 if peso else 0)
    return ImageFont.load_default(t)


# ---------- SVG ----------
W, H = 640, 250


def svg_serie(ident, anos, vals, cor, un, rot):
    """Linha com área; o eixo tem escala única a partir do zero. O hover vem de c.js."""
    pts = [(a, v) for a, v in zip(anos, vals) if v is not None]
    if len(pts) < 2:
        return ""
    a0, a1, mx = pts[0][0], pts[-1][0], max(v for _, v in pts) or 1
    L, R, T, B = 8, 8, 40, 34
    x = lambda a: L + (a - a0) / (a1 - a0) * (W - L - R)
    y = lambda v: T + (1 - v / mx) * (H - T - B)
    # ano sem dado quebra a linha, em vez de ligar por cima
    segs, seg = [], [pts[0]]
    for p in pts[1:]:
        if p[0] - seg[-1][0] > 1:
            segs.append(seg); seg = []
        seg.append(p)
    segs.append(seg)
    ln = "".join("M" + "L".join(f"{x(a):.1f} {y(v):.1f}" for a, v in s) for s in segs)
    ar = "".join(f"M{x(s[0][0]):.1f} {H - B}L" + "L".join(f"{x(a):.1f} {y(v):.1f}" for a, v in s) + f"L{x(s[-1][0]):.1f} {H - B}Z" for s in segs)
    am, vm = max(pts, key=lambda p: (p[1], -p[0]))
    xm = x(am)
    anc = "start" if xm < 150 else "end" if xm > W - 150 else "middle"
    marcas = [a for a in range(a0, a1 + 1) if a % 10 == 0 and x(a) > 30 and x(a) < W - 30]
    eixo = "".join(f'<text x="{x(a):.1f}" y="{H - 8}" text-anchor="middle">{a}</text>' for a in marcas)
    d = esc(json.dumps([[a, float(f"{v:.5g}")] for a, v in pts], separators=(",", ":")), quote=True)
    return (f'<svg class="serie" id="{ident}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(rot)}" data-s="{d}" data-un="{esc(un)}" '
            f'data-g="{L},{R},{T},{B},{mx:.6g}"><line class="base" x1="{L}" x2="{W - R}" y1="{H - B}" y2="{H - B}"/>'
            f'<path d="{ar}" fill="{cor}" opacity=".16"/><path d="{ln}" fill="none" stroke="{cor}" stroke-width="2" stroke-linejoin="round"/>'
            f'<circle cx="{xm:.1f}" cy="{y(vm):.1f}" r="4" fill="{cor}"/><text class="pico" x="{xm:.1f}" y="{y(vm) - 12:.1f}" text-anchor="{anc}">{am}: {grande(vm)}</text>{eixo}</svg>')


def tabela(cab, linhas, classe=""):
    h = "".join(f"<th scope=col{' class=n' if c.startswith('#') else ''}>{c.lstrip('#')}</th>" for c in cab)
    b = "".join("<tr>" + "".join(f"<td{' class=n' if cab[i].startswith('#') else ''}>{c}</td>" for i, c in enumerate(l)) + "</tr>" for l in linhas)
    return f'<div class="rola"><table class="{classe}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def barra(f):
    return f'<span class="bar"><i style="width:{max(f, 0) * 100:.1f}%"></i></span>'


CSS = """
:root{color-scheme:dark;--fundo:#121211;--painel:#1a1a19;--linha:#2e2e2b;--ink:#f0efec;--ink2:#c3c2b7;--ink3:#9b9a91;--acento:#f0985c}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:60px}
body{margin:0;background:var(--fundo);color:var(--ink);font:16px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif;overflow-wrap:break-word}
a{color:var(--acento);text-underline-offset:3px}a:focus-visible,input:focus-visible,summary:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.w{max-width:1040px;margin:0 auto;padding:0 20px}
.topo{border-bottom:1px solid var(--linha)}.topo .w{display:flex;gap:16px;align-items:center;min-height:52px;justify-content:space-between}
.topo a{text-decoration:none;color:var(--ink);padding:10px 0}.topo b{font-size:18px}.marca{display:flex;align-items:center;gap:8px}.marca .logo{flex:none;display:block}
.mig{font-size:14px;color:var(--ink3);margin:22px 0 0}.mig a{color:var(--ink2);display:inline-block;padding:3px 0}
h1{font-size:clamp(28px,5vw,44px);line-height:1.12;margin:8px 0 10px;text-wrap:balance}h2{font-size:24px;line-height:1.25;margin:0 0 8px}h3{font-size:16px;margin:0 0 4px}
.sci{color:var(--ink3);margin:0 0 14px}.lead{font-size:18px;color:var(--ink2);max-width:68ch;margin:0 0 22px}
.kpis{display:flex;flex-wrap:wrap;gap:1px;background:var(--linha);border:1px solid var(--linha);border-radius:10px;overflow:hidden;margin:0 0 26px}.kpis div{flex:1 1 200px;min-width:0}
.kpis div{background:var(--painel);padding:14px 16px 13px}.kpis dt{font-size:12.5px;color:var(--ink3);letter-spacing:.02em;text-transform:uppercase}.kpis dd{margin:4px 0 0;font-size:24px;font-weight:650;line-height:1.15;white-space:nowrap;font-variant-numeric:tabular-nums}.kpis dd span{font-size:15px;font-weight:500;color:var(--ink2);margin-left:4px}.kpis dd+dd{margin:0;white-space:normal}.kpis small{display:block;margin-top:4px;font-size:13px;font-weight:400;color:var(--ink3);white-space:normal;line-height:1.35}
nav.sec{position:sticky;top:0;background:var(--fundo);border-bottom:1px solid var(--linha);z-index:2}
nav.sec .w{display:flex;gap:4px;overflow-x:auto;scrollbar-width:none}nav.sec a{white-space:nowrap;padding:13px 10px;color:var(--ink2);text-decoration:none;font-size:14px}nav.sec a:hover{color:var(--ink)}
section{padding:34px 0;border-bottom:1px solid var(--linha)}section>p{max-width:70ch;margin:0 0 16px;color:var(--ink2)}section p b{color:var(--ink)}
.g2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,430px),1fr));gap:22px;align-items:start}.card{background:var(--painel);border:1px solid var(--linha);border-radius:10px;padding:16px;min-width:0}
.card p{margin:0 0 8px;font-size:14px;color:var(--ink3)}svg.serie{width:100%;height:auto;display:block;touch-action:pan-y}svg text{fill:var(--ink3);font:18px system-ui,sans-serif}svg .pico{fill:var(--ink);font-weight:600}svg .base{stroke:var(--linha)}
svg .cur line{stroke:var(--ink3)}svg .cur text{fill:var(--ink);font-weight:600}
table{border-collapse:collapse;width:100%;font-size:15px;font-variant-numeric:tabular-nums}th{font-size:13px;font-weight:500;color:var(--ink3);text-align:left}th,td{padding:7px 10px 7px 0;border-bottom:1px solid var(--linha);vertical-align:middle}.n{text-align:right}
.rola{overflow-x:auto}.bar{display:block;width:110px;max-width:100%;height:6px;background:#2a2a27;border-radius:4px;overflow:hidden;margin-top:3px}.bar i{display:block;height:100%;background:var(--cor);border-radius:4px}
details{margin:12px 0}summary{cursor:pointer;color:var(--ink2);padding:8px 0;font-size:15px}
.mapa{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:26px;align-items:center}.mapa img{width:100%;height:auto;display:block}
.esc{list-style:none;padding:0;margin:14px 0;font-size:14px;color:var(--ink2)}.esc i{display:inline-block;width:16px;height:16px;border-radius:3px;margin-right:9px;vertical-align:-3px}
.bt{display:inline-block;background:var(--acento);color:#1a0f07;text-decoration:none;padding:11px 18px;border-radius:8px;font-weight:650;margin:4px 8px 4px 0}.bt.s{background:none;color:var(--ink);border:1px solid var(--linha)}
input[type=search]{width:100%;max-width:420px;font:inherit;padding:11px 14px;border-radius:8px;border:1px solid #55554f;background:var(--painel);color:var(--ink)}#achou{margin:10px 0 18px}
.cal{display:grid;grid-template-columns:84px repeat(12,minmax(0,1fr));gap:3px;font-size:13px;color:var(--ink2);align-items:center}.cal span{text-align:center}.cal i{height:34px;border-radius:4px;background:#232321;position:relative;overflow:hidden;display:block}.cal i b{position:absolute;left:0;right:0;bottom:0;background:var(--cor)}
.heat td{text-align:right}.heat td:first-child{text-align:left}.heat td.v{border:2px solid var(--painel);border-radius:5px;padding:6px 8px}
.faq h3{margin:18px 0 4px;font-size:17px}.faq p{margin:0;color:var(--ink2);max-width:70ch}
.irmas{display:flex;flex-wrap:wrap;gap:8px;list-style:none;padding:0;margin:12px 0}.irmas a{display:block;padding:9px 14px;border:1px solid var(--linha);border-radius:20px;color:var(--ink);text-decoration:none;font-size:15px}.irmas a:hover{border-color:var(--ink3)}
.notas{font-size:14px;color:var(--ink3)}.notas li{margin:5px 0}footer{padding:26px 0 50px;font-size:14px;color:var(--ink3)}
.lista{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,230px),1fr));gap:12px;list-style:none;padding:0;margin:14px 0}.lista a{display:block;background:var(--painel);border:1px solid var(--linha);border-radius:10px;padding:13px 15px;text-decoration:none;color:var(--ink);height:100%}.lista a:hover{border-color:var(--ink3)}.lista small{color:var(--ink3);display:block}.lista svg{width:100%;height:34px;display:block;margin-top:6px}
[hidden]{display:none!important}
@media(max-width:640px){.mapa{grid-template-columns:1fr}.cal{grid-template-columns:62px repeat(12,minmax(0,1fr));gap:2px;font-size:12px}.cal .m{font-size:0}.cal .m::first-letter{font-size:12px;text-transform:uppercase}.kpis div{flex-basis:140px;padding:12px 13px}.kpis dd{font-size:20px}.kpis dd span{font-size:13px}section{padding:26px 0}th,td{padding-right:8px;font-size:14px}.some{display:none}svg text{font-size:25px}.uf th:last-child,.uf td:last-child{display:none}.uf .bar{width:76px}.uf td{font-size:13px}.heat td.v{padding:6px 4px;font-size:13px}}@media(min-width:641px){.so-cel{display:none}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
"""

JS = r"""
(()=>{const nf=new Intl.NumberFormat('pt-BR',{maximumFractionDigits:1}),NS='http://www.w3.org/2000/svg';
const g=v=>v>=1e9?nf.format(v/1e9)+' bi':v>=1e6?nf.format(v/1e6)+' mi':v>=1e4?nf.format(Math.round(v/1e3))+' mil':nf.format(v);
document.querySelectorAll('svg.serie').forEach(s=>{const d=JSON.parse(s.dataset.s),[L,R,T,B,mx]=s.dataset.g.split(',').map(Number),W=640,H=250,a0=d[0][0],a1=d[d.length-1][0];
const c=document.createElementNS(NS,'g');c.setAttribute('class','cur');c.innerHTML='<line y1="'+T+'" y2="'+(H-B)+'"/><text y="20"/>';c.style.display='none';s.append(c);
const pico=s.querySelector('.pico');
const mostra=e=>{const r=s.getBoundingClientRect(),a=a0+((e.clientX-r.left)/r.width*W-L)/(W-L-R)*(a1-a0);
const p=d.reduce((m,q)=>Math.abs(q[0]-a)<Math.abs(m[0]-a)?q:m),x=L+(p[0]-a0)/(a1-a0)*(W-L-R),t=c.lastChild;
c.firstChild.setAttribute('x1',x);c.firstChild.setAttribute('x2',x);t.setAttribute('x',x);t.setAttribute('text-anchor',x<190?'start':x>W-190?'end':'middle');
const un=s.dataset.un;t.textContent=p[0]+': '+(un.startsWith('R$')?'R$ '+g(p[1])+un.slice(2):g(p[1])+' '+un);c.style.display='';pico.style.display='none'};
const some=()=>{c.style.display='none';pico.style.display=''};
s.addEventListener('pointermove',mostra);s.addEventListener('pointerdown',mostra);s.addEventListener('pointerleave',some)});
const b=document.getElementById('busca'),o=document.getElementById('achou');if(b){let linhas;const sa=s=>s.normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();
const le=()=>linhas||(linhas=fetch(b.dataset.csv).then(r=>{if(!r.ok)throw 0;return r.text()}).then(t=>t.trim().split('\n').slice(1).map((l,i)=>[i+1,...l.split(';')])));
b.addEventListener('focus',()=>{le().catch(()=>{linhas=0})},{once:true});
b.addEventListener('input',async()=>{const q=sa(b.value.trim());if(q.length<2){o.textContent='';return}
let ls;try{ls=await le()}catch{linhas=0;o.textContent='Não deu para buscar a lista agora. Tente de novo.';return}
if(sa(b.value.trim())!==q)return;const r=ls.filter(l=>sa(l[2]).includes(q)).slice(0,8);o.textContent='';
if(!r.length){o.textContent='Nenhum município com esse nome colheu em '+b.dataset.ano+'.';return}
const u=document.createElement('ul');r.forEach(l=>{const li=document.createElement('li');li.textContent=l[2]+' ('+l[3]+'): '+nf.format(+l[4])+' ha'+(l[5]?', '+nf.format(+l[5])+' '+b.dataset.un:'')+'. '+l[0]+'º em área no Brasil.';u.append(li)});o.append(u)})}
const f=document.getElementById('filtro');if(f){const sa=s=>s.normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();f.addEventListener('input',()=>{const q=sa(f.value.trim());document.querySelectorAll('[data-nome]').forEach(li=>{li.hidden=!sa(li.dataset.nome).includes(q)});document.querySelectorAll('section[data-fam]').forEach(s=>{s.hidden=!s.querySelector('[data-nome]:not([hidden])')})})}
})();
"""


def pagina(titulo, desc, url, corpo, ld, og, prof, cor="#d9702e"):
    r = "../" * prof
    j = json.dumps(ld, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(titulo)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="theme-color" content="#121211">
<meta property="og:type" content="article"><meta property="og:locale" content="pt_BR"><meta property="og:site_name" content="Chão">
<meta property="og:title" content="{esc(titulo)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}">
<meta property="og:image" content="{og}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/svg+xml" href="{r}favicon.svg">
<link rel="stylesheet" href="{r}cultura/c.css">
<script type="application/ld+json">{j}</script>
</head><body style="--cor:{cor}">
<header class="topo"><div class="w"><a href="{r}" class="marca"><svg class="logo" viewBox="0 0 32 32" width="26" height="26" aria-hidden="true"><rect width="32" height="32" rx="7" fill="#121211"/><path d="M16 27.5V14.5" stroke="#c3c2b7" stroke-width="2.4" stroke-linecap="round"/><path d="M16 16c0-6.2 3.6-9.8 10.2-9.8 0 6.4-3.7 9.8-10.2 9.8z" fill="#b9a43f"/><path d="M16 20.5c0-5.2-3-8.3-8.8-8.3 0 5.2 3.1 8.3 8.8 8.3z" fill="#26bf9e"/></svg><b>Chão</b></a><a href="{r}cultura/">Todas as culturas</a></div></header>
{corpo}
<footer><div class="w">Chão: o campo brasileiro, município a município. <a href="{r}">Abrir o mapa interativo</a>.</div></footer>
<script src="{r}cultura/c.js" defer></script>
</body></html>
"""


def salva_img(im, arq, fmt, **kw):
    b = io.BytesIO()
    im.save(b, fmt, **kw)
    arq.write_bytes(b.getvalue())


# ---------- montagem ----------
shutil.rmtree(SAI, ignore_errors=True)
SAI.mkdir(parents=True)
(SAI / "c.css").write_text(CSS.strip() + "\n")
(SAI / "c.js").write_text(JS.strip() + "\n")
resumo, urls = [], []
SLUG = {p: slug(v[0]) for p, v in CULTURAS.items()}
assert len(set(SLUG.values())) == len(SLUG) == 83
for p, (nome, art, sci, outros) in CULTURAS.items():
    sl, cor, fam = SLUG[p], COR_FAM[FAM[p]], FAM[p]
    Da, Na = "d" + art, "n" + art
    nm = nome[0].lower() + nome[1:]
    dire = SAI / sl
    dire.mkdir()
    url = f"{BASE}cultura/{sl}/"
    d = colh.filter(pl.col("p") == p)
    temp = d["g"][0] == "T"
    un = "mil frutos" if "*" in p else "t"
    un_l = "mil frutos" if "*" in p else "toneladas"
    br = d.group_by("ano").agg(pl.col("area").sum(), pl.col("q").sum().alias("q"), pl.col("q").count().alias("nq"),
                               pl.col("real").sum(), pl.col("valor").sum(), pl.len().alias("n")).sort("ano")
    br = br.with_columns(pl.when((pl.col("nq") > 0) & (pl.col("q") > 0)).then("q").alias("q"), pl.when(pl.col("real") > 0).then("real").alias("real"))
    anos = br["ano"].to_list()
    L = {r["ano"]: r for r in br.iter_rows(named=True)}
    a0, a1 = anos[0], anos[-1]
    viva, unico = a1 == ULT, len(anos) == 1
    u = L[a1]
    fator = 1 if un != "t" else 1000
    rend_un = "kg/ha" if un == "t" else "mil frutos/ha"
    rend = lambda r: r["q"] / r["area"] * fator if r["q"] else None
    pico = max(L.values(), key=lambda r: (r["area"], -r["ano"]))
    mu = d.filter(pl.col("ano") == a1).with_columns(pl.col("id_municipio").str.slice(0, 2).replace_strict(UFS).alias("uf")).sort(["area", "id_municipio"], descending=[True, False])
    nmu = mu.height
    uf = mu.group_by("uf").agg(pl.col("area").sum(), pl.col("q").sum(), pl.len().alias("n")).sort(["area", "uf"], descending=[True, False])
    topo_uf = uf.row(0, named=True)
    m1 = mu.row(0, named=True)
    lk = lambda i: f'<a href="../../?c={sl}&amp;a={min(ar, MAPA_ATE)}&amp;mun={i}">{esc(NOME[i])}</a>' if a0 <= MAPA_ATE and i not in SEM_MALHA else esc(NOME[i])
    secs = []   # (id, rótulo, html)

    # --- lead ---
    tempo = "ocupa" if viva else "ocupava"
    lead = (f"Em {a1}, o Brasil colheu <b>{de_un(u['area'])} hectares</b> de {nm}" + (f" e produziu <b>{de_un(u['q'])} {un_l}</b>" if u["q"] else "")
            + f", em {n0(nmu)} município{'s' if nmu > 1 else ''}. {'O maior produtor em área é' if viva else 'A maior área estava em'} <b>{esc(NOME[m1['id_municipio']])}</b>, e "
            + f"{'o estado com mais área é' if viva else 'o estado com mais área era'} <b>{NOME_UF[topo_uf['uf']]}</b>, com {pct(topo_uf['area'] / u['area'])} do país.")
    if not viva:
        lead += f" É o último ano com colheita na pesquisa municipal do IBGE: a série vai de {a0} a {a1}."
    elif unico:
        lead += f" {'A' if art == 'a' else 'O'} {nm} entrou na pesquisa municipal do IBGE em {ULT}, então ainda não há série histórica."
    else:
        lead += (f" O recorde de área é de {pico['ano']}, com {de_un(pico['area'])} hectares." if pico["ano"] != a1 else f" É o recorde da série, que começa em {a0}.")

    def kv(v, unid="", ant=""):
        """número grande e unidade menor: 47,6 + mi ha; inteiro abaixo de 10 mil sem abreviar"""
        for lim, div, suf in ((1e9, 1e9, "bi"), (1e6, 1e6, "mi"), (1e4, 1e3, "mil")):
            if v >= lim * .9995:
                x = v / div
                return f"{ant}{n0(x, 1 if x < 100 and suf != 'mil' else 0).removesuffix(',0')}<span>{(suf + ' ' + unid).strip()}</span>"
        return f"{ant}{n0(v, 0 if v >= 100 or v == int(v) else 1)}<span>{unid}</span>"
    pa = u["area"] / TOTAL_ULT
    k = [("Área colhida", kv(u["area"], "ha"), (f"{pct(pa, 1) if pa >= .0005 else 'menos de 0,1%'} da área de lavouras, {a1}" if viva else f"em {a1}, o último ano"))]
    if u["q"]:
        k.append(("Produção", kv(u["q"], un), f"em {a1}"))
        k.append(("Rendimento", kv(rend(u), rend_un), "média do país"))
    if u["real"]:
        k.append(("Valor", kv(u["real"], "", "R$ "), f"ao produtor, {a1}" + ("" if viva else f", em R$ de {ULT}")))
    k.append(("Municípios", kv(nmu), f"com colheita em {a1}"))
    if viva:
        k.append(("Posição", f"{RANK[p]}ª<span>de {len(RANK)}</span>", "entre as culturas, em área"))
    else:
        k.append(("Recorde", kv(pico["area"], "ha"), f"em {pico['ano']}"))
    kpis = "<dl class=kpis>" + "".join(f"<div><dt>{a}</dt><dd>{b}</dd><dd><small>{c}</small></dd></div>" for a, b, c in k) + "</dl>"

    # --- série ---
    if not unico:
        a_ref = max(a0, a1 - 10)
        tx = f"De {a_ref} a {a1}, a área {Da} {nm} {varia(L[a_ref]['area'], u['area']) if a_ref in L else 'mudou'}."
        if a0 != a_ref:
            tx += f" Desde {a0}, {varia(L[a0]['area'], u['area'])} ({grande(L[a0]['area'])} ha naquele ano)."
        q1 = [r for r in L.values() if r["q"]]
        if len(q1) > 1:
            tx += f" O recorde de produção é de {max(q1, key=lambda r: (r['q'], -r['ano']))['ano']}."
            ra, rb = rend(q1[0]), rend(q1[-1])
            tx += f" O rendimento médio foi de {n0(ra, 0 if ra >= 100 else 1)} {rend_un} em {q1[0]['ano']} e de {n0(rb, 0 if rb >= 100 else 1)} em {q1[-1]['ano']}."
        cards = []
        def card(t, s, svg):
            if svg:
                cards.append(f'<div class="card"><h3>{t}</h3><p>{s}</p>{svg}</div>')
        todos = list(range(a0, a1 + 1))
        g = lambda f: [f(L[a]) if a in L else None for a in todos]
        card("Área colhida", "hectares por ano", svg_serie("s-area", todos, g(lambda r: r["area"]), cor, "ha", f"Área colhida {Da} {nm} no Brasil, {a0} a {a1}"))
        card("Produção", f"{un_l} por ano", svg_serie("s-q", todos, g(lambda r: r["q"]), cor, un, f"Produção {Da} {nm} no Brasil"))
        card("Rendimento", f"{'quilos' if un == 't' else un} por hectare colhido", svg_serie("s-r", todos, g(rend), cor, rend_un, f"Rendimento {Da} {nm} no Brasil"))
        card("Valor da produção", f"corrigido pelo IPCA, em R$ de {ULT}", svg_serie("s-v", todos, g(lambda r: r["real"]), cor, "R$", f"Valor da produção {Da} {nm}"))
        card("Preço médio ao produtor", f"valor dividido pela quantidade, R$ de {ULT} por {'tonelada' if un == 't' else 'mil frutos'}", svg_serie("s-p", todos, g(lambda r: r["real"] / r["q"] if r["real"] and r["q"] else None), cor, "R$/" + un, f"Preço médio {Da} {nm}"))
        card("Municípios que colhem", "quantos por ano", svg_serie("s-n", todos, g(lambda r: r["n"]), cor, "municípios", f"Municípios que colhem {nm}"))
        tb = tabela(["Ano", "#Área (ha)", f"#Produção ({un})", f"#{rend_un}", f"#Valor (R$ mi de {ULT})", "#Municípios"],
                    [(r["ano"], n0(r["area"]), n0(r["q"]) if r["q"] else "–", n0(rend(r), 0 if rend(r) >= 100 else 1) if r["q"] else "–", n0(r["real"] / 1e6, 1) if r["real"] else "–", n0(r["n"])) for r in reversed(list(L.values()))])
        secs.append(("historia", "História", f"<h2>{a0} a {a1}: a história {Da} {nm} no Brasil</h2><p>{tx}</p><div class=g2>{''.join(cards)}</div><details><summary>Ver a tabela ano a ano</summary>{tb}</details>"))

    # cultura que acabou: mapa, estados, municípios e perguntas são os do auge
    ar = a1 if viva else pico["ano"]
    ult_mu = mu
    if not viva:
        u = pico
        mu = d.filter(pl.col("ano") == ar).with_columns(pl.col("id_municipio").str.slice(0, 2).replace_strict(UFS).alias("uf")).sort(["area", "id_municipio"], descending=[True, False])
        nmu, m1 = mu.height, mu.row(0, named=True)
        uf = mu.group_by("uf").agg(pl.col("area").sum(), pl.col("q").sum(), pl.len().alias("n")).sort(["area", "uf"], descending=[True, False])
        topo_uf = uf.row(0, named=True)
    auge = "" if viva else f", no auge ({ar})"

    # --- mapa ---
    vals = dict(zip(mu["id_municipio"], mu["area"]))
    im, qb, ramp = desenha(vals)
    salva_img(im, dire / "mapa.webp", "WEBP", quality=80, method=6)
    lim = [mu["area"].min(), *qb, mu["area"].max()]
    faixa = lambda x, y: n0(x) if n0(x) == n0(y) else f"{n0(x)} a {n0(y)}"
    cls = "".join(f'<li><i style="background:{c}"></i>{faixa(lim[i], lim[i + 1])} ha</li>' for i, c in reversed(list(enumerate(ramp))))
    metade, ac = 0, 0.0
    for v in mu["area"]:
        ac += v; metade += 1
        if ac >= u["area"] / 2:
            break
    dez = mu["area"].head(10).sum() / u["area"]
    concentra = (f"{'Um único município responde' if metade == 1 else f'{n0(metade)} municípios respondem'} por metade da área, e os dez maiores por {pct(dez)}." if nmu > 10 else "")
    abre = (f'<a class="bt" href="../../?c={sl}&amp;a={min(ar, MAPA_ATE)}">Abrir no mapa interativo</a>' if a0 <= MAPA_ATE else "")
    secs.append(("onde", "Onde", f"<h2>Onde se {'planta' if viva else 'plantava'} {nm}{auge}</h2><p>{concentra} No mapa, cada município está pintado pela área colhida em {ar}; os em cinza não colheram.</p>"
                 f'<div class="mapa"><img src="mapa.webp" width="{im.width}" height="{im.height}" loading="lazy" alt="Mapa do Brasil com a área colhida de {esc(nm)} por município em {ar}. Maior área: {esc(NOME[m1["id_municipio"]])}."><div><h3>Hectares colhidos em {ar}</h3><ul class=esc>{cls}<li><i style="background:#232321"></i>sem colheita</li></ul>{abre}</div></div>'))

    # --- estados ---
    mxu = uf["area"][0]
    tu = tabela(["Estado", "#Área (ha)", "#% do país", f"#Produção ({un})", "#Municípios"],
                [(NOME_UF[r["uf"]] + f'<span>{barra(r["area"] / mxu)}</span>', n0(r["area"]), pct(r["area"] / u["area"], 1), n0(r["q"]) if u["q"] else "–", n0(r["n"])) for r in uf.iter_rows(named=True)], "uf")
    heat = ""
    if len(anos) > 12:
        marcos = sorted({a for a in (*range(1975, a1, 10), a1) if a in L})
        dz = d.filter(pl.col("ano").is_in(marcos)).with_columns(pl.col("id_municipio").str.slice(0, 2).replace_strict(UFS).alias("uf")).group_by("uf", "ano").agg(pl.col("area").sum())
        sh = {(r[0], r[1]): r[2] / L[r[1]]["area"] for r in dz.iter_rows()}
        escol = sorted({x for x, _ in sh}, key=lambda x: (-max(sh.get((x, a), 0) for a in marcos), x))[:8]
        escol.sort(key=lambda x: (-sh.get((x, marcos[-1]), 0), x))
        rgb = tuple(int(cor[i:i + 2], 16) for i in (1, 3, 5))
        def cel(x, a):
            v = sh.get((x, a), 0)
            return f'<td class="v" style="background:rgba({rgb[0]},{rgb[1]},{rgb[2]},{.06 + min(v, 1) * .5:.2f})">{pct(v) if v >= .0005 else "–"}</td>'
        heat = "<h3>Parte de cada estado na área do país</h3><div class=rola><table class=heat><thead><tr><th scope=col>Estado</th>" + "".join(f"<th scope=col class=n>{a}</th>" for a in marcos) + "</tr></thead><tbody>" + "".join(f'<tr><td><span class=some>{NOME_UF[x]}</span><abbr class=so-cel title="{NOME_UF[x]}">{x}</abbr></td>' + "".join(cel(x, a) for a in marcos) + "</tr>" for x in escol) + "</tbody></table></div>"
        lid = [(a, max((x for x, b in sh if b == a), key=lambda x: (sh[(x, a)], x))) for a in marcos]
        muda = (f" {NOME_UF[lid[0][1]]} liderava em {lid[0][0]}; em {a1}, é {NOME_UF[lid[-1][1]]}." if lid[0][1] != lid[-1][1] else f" {NOME_UF[lid[0][1]]} tinha a maior área em {lid[0][0]} e também em {a1}.")
    else:
        muda = ""
    tres = lista(f"{NOME_UF[r['uf']]} ({pct(r['area'] / u['area'])})" for r in uf.head(3).iter_rows(named=True))
    secs.append(("estados", "Estados", f"<h2>Estados que mais {'plantam' if viva else 'plantavam'} {nm}{auge}</h2><p>{'Em área, a ordem é ' if uf.height > 1 else 'Só um estado colheu: '}{tres}.{muda}</p><div class=g2><div class=card>{tu}</div>" + (f"<div class=card>{heat}</div>" if heat else "") + "</div>"))

    # --- municípios ---
    def linhas(df_, n=20):
        return [(f"{i + 1}º", lk(r["id_municipio"]), n0(r["area"]), n0(r["q"]) if r["q"] is not None and u["q"] else "–", n0(r["q"] / r["area"] * fator, 0 if fator == 1000 else 1) if r["q"] else "–") for i, r in enumerate(df_.head(n).iter_rows(named=True))]
    tm = tabela(["", "Município", "#Área (ha)", f"#Produção ({un})", f"#{rend_un}"], linhas(mu))
    extra = []
    if u["q"]:
        mq = mu.filter(pl.col("q") > 0).sort(["q", "id_municipio"], descending=[True, False])
        if mq.height and mq["id_municipio"][0] != m1["id_municipio"]:
            extra.append(f"Em produção, o primeiro {'é' if viva else 'era'} <b>{esc(NOME[mq['id_municipio'][0]])}</b>, com {de_un(mq['q'][0])} {un_l}.")
        piso = max(10.0, float(mu["area"].quantile(.75)))
        mr = mu.filter((pl.col("area") >= piso) & (pl.col("q") > 0)).with_columns((pl.col("q") / pl.col("area")).alias("r")).sort(["r", "id_municipio"], descending=[True, False])
        if mr.height >= 5:
            extra.append(f"O maior rendimento declarado entre os de {n0(piso)} ha ou mais {'é' if viva else 'era'} de <b>{esc(NOME[mr['id_municipio'][0]])}</b>: {n0(mr['r'][0] * fator, 0 if fator == 1000 else 1)} {rend_un}.")
    if nmu > 20:
        extra.append(f"Na outra ponta, {n0(mu.filter(pl.col('area') <= 10).height)} municípios colheram 10 hectares ou menos.")
    busca = (f'<label for="busca"><b>Procure um município</b></label><br><input id="busca" type="search" autocomplete="off" placeholder="Nome do município" data-csv="municipios-{ar}.csv" data-ano="{ar}" data-un="{un}"><div id="achou" aria-live="polite"></div>' if nmu > 20 else "")
    hist = ""
    if not unico:
        ht = d.group_by("id_municipio").agg(pl.col("q").sum(), pl.col("q").count().alias("nq"), pl.len().alias("n"), pl.col("area").max().alias("mx"), pl.col("ano").sort_by(["area", "ano"], descending=[True, False]).first().alias("am"), pl.col("ano").max().alias("fim"))
        ht = ht.sort(["mx", "id_municipio"], descending=[True, False]).head(10)
        hist = "<details><summary>Maiores áreas já colhidas num ano, em toda a série</summary>" + tabela(["Município", "#Recorde (ha)", "#Ano do recorde", "#Anos com colheita", "#Última colheita"], [(lk(r["id_municipio"]), n0(r["mx"]), r["am"], r["n"], r["fim"]) for r in ht.iter_rows(named=True)]) + "</details>"
    if not viva and a1 != ar:
        hist = f"<div class=card style='margin-top:20px'><h3>As últimas colheitas, em {a1}</h3>" + tabela(["", "Município", "#Área (ha)", f"#Produção ({un})", f"#{rend_un}"], [(f"{i + 1}º", lk(r["id_municipio"]), n0(r["area"]), n0(r["q"]) if r["q"] is not None else "–", n0(r["q"] / r["area"] * fator, 0 if fator == 1000 else 1) if r["q"] else "–") for i, r in enumerate(ult_mu.head(8).iter_rows(named=True))]) + "</div>" + hist
    secs.append(("municipios", "Municípios", f"<h2>Municípios que mais {'plantam' if viva else 'plantavam'} {nm}{auge}</h2><p><b>{esc(NOME[m1['id_municipio']])}</b> {'tem' if viva else 'tinha'} a maior área, {de_un(m1['area'])} hectares. {' '.join(extra)}</p>{busca}<div class=card>{tm}</div>{hist}"))

    # --- quem ganhou e quem perdeu ---
    if not unico and a1 - 10 in L and viva:
        v0 = dict(d.filter(pl.col("ano") == a1 - 10).select("id_municipio", "area").iter_rows())
        dif = sorted(((vals.get(i, 0) - v0.get(i, 0), i) for i in set(vals) | set(v0)), key=lambda t: (-t[0], t[1]))
        ga, pe = [t for t in dif[:8] if t[0] > 0], [t for t in reversed(dif[-8:]) if t[0] < 0]
        ent, sai = len(set(vals) - set(v0)), len(set(v0) - set(vals))
        f_ = lambda ts: tabela(["Município", f"#{a1 - 10}", f"#{a1}", "#Diferença (ha)"], [(lk(i), n0(v0.get(i, 0)), n0(vals.get(i, 0)), ("+" if t > 0 else "−") + n0(abs(t))) for t, i in ts])
        secs.append(("mudanca", "Mudança", f"<h2>O que mudou em dez anos</h2><p>Entre {a1 - 10} e {a1}, {n0(ent)} municípios passaram a colher {nm} e {n0(sai)} deixaram de colher. São {n0(sum(t > 0 for t, _ in dif))} com mais área e {n0(sum(t < 0 for t, _ in dif))} com menos.</p><div class=g2><div class=card><h3>Onde mais cresceu</h3>{f_(ga)}</div><div class=card><h3>Onde mais encolheu</h3>{f_(pe)}</div></div>"))

    # --- safra do ano corrente ---
    if p in LSPA and viva:
        lq = lspa.filter(pl.col("produto").is_in(LSPA[p])).group_by("safra", "variavel").agg(pl.col("valor").sum())
        lv = {(r[0][-4:], r[1]): r[2] for r in lq.iter_rows()}
        s0, s1 = str(ULT), str(ULT + 1)
        if lv.get((s1, "Área colhida")) and lv.get((s1, "Produção")):
            mes = f"{MESES[int(LS_MES[4:]) - 1]}/{LS_MES[:4]}"
            # sem os dois anos no mesmo levantamento não há comparação
            comp = f" Na mesma pesquisa, a produção de {s0} foi de {grande(lv[(s0, 'Produção')])} {un}: {'alta' if lv[(s1, 'Produção')] >= lv[(s0, 'Produção')] else 'queda'} de {pct(abs(lv[(s1, 'Produção')] / lv[(s0, 'Produção')] - 1), 1)}." if lv.get((s0, "Produção")) and un == "t" else ""
            secs.append(("safra", f"Safra {s1}", f"<h2>A safra de {s1}</h2><p>O levantamento mensal do IBGE (LSPA, {mes}) estima <b>{de_un(lv[(s1, 'Área colhida')])} hectares</b> colhidos e <b>{de_un(lv[(s1, 'Produção')])} toneladas</b> de {nm} em {s1}.{comp} É estimativa, muda a cada mês e não é a mesma pesquisa da série acima.</p>"))

    # --- perdas ---
    if temp and not unico:
        pd_ = dados.filter((pl.col("p") == p) & (pl.col("ano") >= 1988)).group_by("ano").agg(pl.col("plantada").sum(), pl.col("area").sum()).sort("ano").filter(pl.col("plantada") > 0)
        pr = [(a, max(0, 1 - c / b)) for a, b, c in pd_.iter_rows()]
        if len(pr) > 5:
            pio = sorted(pr, key=lambda t: (-t[1], t[0]))[:3]
            med = float(np.mean([v for _, v in pr]))
            px = ""
            if p in SICOR:
                ev = pro.filter(pl.col("produto").is_in(SICOR[p])).group_by("evento").agg(pl.col("perdas").sum()).sort(["perdas", "evento"], descending=[True, False])
                tt = ev["perdas"].sum()
                if tt >= MIN_SECAO:
                    px = f"<div class=card><h3>Por que se perde</h3><p>comprovações de perda no Proagro, por causa (só grupos de {MIN_CELULA} ou mais no município, na safra)</p>" + tabela(["Causa", "#Perdas", "#Parte"], [(e + f"<span>{barra(v / tt)}</span>", n0(v), pct(v / tt)) for e, v in ev.iter_rows()]) + "</div>"
            sv = svg_serie("s-perda", [a for a, _ in pr], [v * 100 for _, v in pr], cor, "% da área", f"Área plantada e não colhida {Da} {nm}")
            secs.append(("perdas", "Perdas", f"<h2>Quanto se planta e não se colhe</h2><p>Na média de {pr[0][0]} a {pr[-1][0]}, {pct(med, 1)} da área plantada não foi colhida. Os piores anos foram {lista(f'{a} ({pct(v, 1)})' for a, v in pio)}.</p><div class=g2><div class=card><h3>Área perdida</h3><p>% da área plantada que não foi colhida</p>{sv}</div>{px}</div>"))

    # --- calendário: só temporárias (na perene a data do custeio não é plantio) ---
    if temp and p in SICOR and p != "Cana-de-açúcar":
        c_ = cal.filter(pl.col("produto").is_in(SICOR[p])).group_by("fase", "mes").agg(pl.col("operacoes").sum())
        ct = {(f, m): v for f, m, v in c_.iter_rows()}
        tp, tc = sum(v for (f, _), v in ct.items() if f == "plantio"), sum(v for (f, _), v in ct.items() if f == "colheita")
        if tp >= MIN_SECAO and tc >= MIN_SECAO:
            mxp = max(v / (tp if f == "plantio" else tc) for (f, _), v in ct.items())
            lin = lambda f, t: f"<span style='text-align:left'>{f.capitalize()}</span>" + "".join(f'<i role="img" aria-label="{MESES[m - 1]}: {pct(ct.get((f, m), 0) / t)}" title="{MESES[m - 1]}: {pct(ct.get((f, m), 0) / t)}"><b style="height:{ct.get((f, m), 0) / t / mxp * 100:.0f}%"></b></i>' for m in range(1, 13))
            melhores = lambda f: lista(MESES[m - 1] for m in sorted(sorted(range(1, 13), key=lambda m: (-ct.get((f, m), 0), m))[:3]))
            secs.append(("calendario", "Calendário", f"<h2>Quando se planta e se colhe {nm}</h2><p>Nos contratos de custeio, os meses com mais plantio são <b>{melhores('plantio')}</b>, e os com mais colheita, <b>{melhores('colheita')}</b>. É a soma do país e de todas as safras do ano; a época muda de uma região para outra.</p><div class=card><div class=cal><span></span>{''.join(f'<span class=m>{m}</span>' for m in MESES)}{lin('plantio', tp)}{lin('colheita', tc)}</div></div>"))

    # --- satélite e origem da terra ---
    if p in MAPBIOMAS:
        cl = MAPBIOMAS[p]
        mb = dict(mapb.filter(pl.col("classe") == cl).sort("ano").select("ano", "area_ha").iter_rows())
        am = [a for a in sorted(mb) if a in L]
        tr = trans.filter(pl.col("para") == cl).group_by("decada_fim", "de").agg(pl.col("area_ha").sum()).sort("decada_fim", "de")
        ot = ""
        if tr.height:
            dec = sorted(tr["decada_fim"].unique())
            td = {(a, b): v for a, b, v in tr.iter_rows()}
            des = sorted({b for _, b in td}, key=lambda b: (-td.get((dec[-1], b), 0), b))
            som = {a: sum(td.get((a, b), 0) for b in des) for a in dec}
            ot = f"<div class=card><h3>De onde veio a área nova</h3><p>uso anterior da terra que virou {'cana' if cl == 'Cana' else nm} em cada década, pelo satélite</p>" + tabela(["Antes era", *[f"#{a - 10}–{a}" for a in dec]], [(b, *[pct(td.get((a, b), 0) / som[a]) if som[a] else "–" for a in dec]) for b in des]) + "</div>"
        if am:
            ax = am[-1]
            secs.append(("satelite", "Satélite", f"<h2>O que o satélite vê</h2><p>O MapBiomas enxerga {de_un(mb[ax])} hectares de {cl.lower()} em {ax}; o IBGE registra {de_un(L[ax]['area'])} {'hectares colhidos' if p != 'Arroz (em casca)' else 'hectares colhidos de arroz'}. As duas medidas diferem: o satélite conta cada pedaço de terra uma vez, e o IBGE soma safras no mesmo ano.</p><div class=g2><div class=card><h3>Área vista do alto</h3><p>hectares por ano, MapBiomas coleção 11</p>{svg_serie('s-sat', sorted(mb), [mb[a] for a in sorted(mb)], cor, 'ha', f'Área de {cl.lower()} vista pelo satélite')}</div>{ot}</div>"))

    # --- exportação (só a soja tem Trase) ---
    if p == "Soja (em grão)":
        ta = int(trase["ano"].max())
        te0 = trase.filter(pl.col("ano") == ta)
        te = te0.filter(pl.col("id_municipio").is_in(list(NOME))).sort(["t", "id_municipio"], descending=[True, False])
        tsum = trase.group_by("ano").agg(pl.col("t").sum()).sort("ano")
        secs.append(("exportacao", "Exportação", f"<h2>Soja exportada, pelo município que produziu</h2><p>O Trase liga a exportação ao município de origem. Em {ta}, último ano da base, foram {de_un(te0['t'].sum())} toneladas, {pct(te['t'].sum() / te0['t'].sum())} com município identificado, e a maior origem foi <b>{esc(NOME[te['id_municipio'][0]])}</b>.</p><div class=g2><div class=card><h3>Exportação</h3><p>toneladas por ano</p>{svg_serie('s-exp', tsum['ano'].to_list(), tsum['t'].to_list(), cor, 't', 'Soja exportada por ano')}</div><div class=card><h3>Maiores origens em {ta}</h3>" + tabela(["Município", "#Toneladas"], [(lk(i), n0(t)) for i, t in te.select("id_municipio", "t").head(8).iter_rows()]) + "</div></div>"))

    # --- perguntas ---
    faq = [(f"Qual município {'mais planta' if viva else 'mais plantava'} {nm} no Brasil?", f"{NOME[m1['id_municipio']]}, com {de_un(m1['area'])} hectares colhidos em {ar}."),
           (f"Qual estado {'mais planta' if viva else 'mais plantava'} {nm}?", f"{NOME_UF[topo_uf['uf']]}, com {de_un(topo_uf['area'])} hectares em {ar}, {pct(topo_uf['area'] / u['area'])} da área do país.")]
    if u["q"]:
        faq.append((f"Quanto {'o Brasil produz' if viva else 'se produzia'} de {nm}?", f"{grande(u['q'])} {'de ' if 'milh' in grande(u['q']) or 'bilh' in grande(u['q']) else ''}{un_l} em {ar}, numa área de {de_un(u['area'])} hectares. O rendimento médio foi de {n0(rend(u), 0 if rend(u) >= 100 else 1)} {rend_un}."))
    if u["real"]:
        faq.append((f"Quanto vale a produção {Da} {nm}?", f"{reais(u['real'])} em {ar}" + (f", em reais de {ULT}." if not viva else ", no preço pago ao produtor.")))
    if not unico:
        faq.append((f"Quando a área {Da} {nm} foi maior?", f"Em {pico['ano']}, com {de_un(pico['area'])} hectares colhidos."))
    secs.append(("perguntas", "Perguntas", f"<h2>Perguntas sobre {art} {nm}</h2><div class=faq>" + "".join(f"<h3>{a}</h3><p>{esc(b)}</p>" for a, b in faq) + "</div>"))

    # --- dados e notas ---
    notas = [f"Área é a <b>colhida</b>, em todos os anos. Fonte: IBGE, Produção Agrícola Municipal (PAM), {a0}–{a1}, soma dos municípios.",
             f"O valor começa em 1994 e está em reais de {ULT}, corrigido pelo IPCA médio do ano. O preço é o valor dividido pela quantidade: uma média, não uma cotação.",
             "Municípios na malha atual. Antes de um desmembramento, o dado está no município de origem, com o território da época."]
    if DESDE_Q.get(p) == 2001:
        notas.append("Produção e rendimento começam em 2001: antes, o IBGE contava as frutas em outra unidade.")
    if DESDE_Q.get(p) == 2002:
        notas.append("Produção e rendimento do café começam em 2002, quando a medida passou de café em coco para beneficiado. Arábica e canephora estão somados.")
    if p == "Caju":
        notas.append("A quantidade de caju até 1987 está em frutos, e fica de fora. Desde 1988 o IBGE publica a castanha de caju, que tem página própria.")
    if p == "Castanha de caju":
        notas.append("Até 1987 o IBGE publicava “caju”, que tem página própria; as duas séries não são emendadas.")
    if "*" in p:
        notas.append("A quantidade está em mil frutos, não em toneladas.")
    if "perdas" in [s[0] for s in secs]:
        notas.append("Área não colhida = plantada menos colhida. A plantada só existe desde 1988.")
    if set(SEM_MALHA) & set(mu["id_municipio"]):
        notas.append("Boa Esperança do Norte (MT), instalado em 2025 a partir de Sorriso e Nova Ubiratã, entra nos números, mas não no mapa, que usa a malha de 2022. A queda dos dois municípios de origem em 2025 tem isso.")
    if not viva:
        notas.append("Fim de série é o fim do registro com colheita na PAM, não prova de que a cultura sumiu do país.")
    br.select("ano", pl.col("area").alias("area_colhida_ha"), pl.col("q").alias("quantidade_" + slug(un).replace("-", "_")), pl.when(pl.col("ano") >= 1994).then(pl.col("real")).round(0).alias(f"valor_reais_de_{ULT}"), pl.col("n").alias("municipios")).write_csv(dire / "brasil.csv", separator=";")
    mun_csv = mu.select("id_municipio", pl.col("id_municipio").replace_strict(SO_NOME).alias("municipio"), "uf", pl.col("area").cast(pl.Int64).alias("area_colhida_ha"), pl.col("q").cast(pl.Int64).alias("quantidade_" + slug(un).replace("-", "_")))
    assert not mun_csv["municipio"].str.contains(";").any()
    mun_csv.write_csv(dire / f"municipios-{ar}.csv", separator=";")
    # sem a seção de dados (pedido): os CSV ficam publicados para a busca de município e o Dataset do JSON-LD

    # o mapa abre a página, logo abaixo dos números: é o que se procura primeiro
    secs.sort(key=lambda x: x[0] != "onde")
    irm = [q for q in CULTURAS if FAM[q] == fam and q != p]
    fam_html = (f"<section><h2>Outras culturas: {fam.lower()}</h2><ul class=irmas>" + "".join(f'<li><a href="../{SLUG[q]}/">{esc(CULTURAS[q][0])}</a></li>' for q in irm) + "</ul></section>" if irm else "")
    titulo = f"{nome}: área, produção e maiores municípios do Brasil" + (f" ({a0}–{a1})" if not unico else f" ({a1})")
    if len(titulo) > 66:
        titulo = f"{nome} no Brasil: área, produção e municípios ({a0}–{a1})" if not unico else f"{nome} no Brasil: área, produção e municípios ({a1})"
    lk_txt = f"{'Em' if viva else 'No auge, em'} {ar}: {de_un(u['area'])} ha" + (f", {de_un(u['q'])} {un}" if u["q"] else "") + f", {n0(nmu)} município{'s' if nmu > 1 else ''}. Maior área: {NOME[m1['id_municipio']]}. "
    if not viva:
        lk_txt += f"Última colheita: {a1}. "
    desc = f"{nome} no Brasil. {lk_txt}" + ("Mapa, estados, ranking, série histórica e CSV." if not unico else "Mapa, estados, ranking e CSV.")
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Chão", "item": BASE}, {"@type": "ListItem", "position": 2, "name": "Culturas", "item": BASE + "cultura/"}, {"@type": "ListItem", "position": 3, "name": nome, "item": url}]},
        {"@type": "Dataset", "name": f"{nome} no Brasil: área colhida, produção e municípios, {a0}–{a1}", "description": f"Área colhida, quantidade e valor {Da} {nm} no Brasil, de {a0} a {a1}, com os municípios produtores em {ar}. Compilado da Produção Agrícola Municipal (IBGE).",
         "url": url, "inLanguage": "pt-BR", "isAccessibleForFree": True, "temporalCoverage": f"{a0}/{a1}", "spatialCoverage": {"@type": "Place", "name": "Brasil"}, "keywords": [nome, *outros, "agricultura", "produção agrícola", "municípios"],
         "variableMeasured": ["área colhida (ha)", f"quantidade produzida ({un})", "valor da produção (R$)"], "creator": {"@type": "Organization", "name": "Chão", "url": BASE},
         "isBasedOn": "https://sidra.ibge.gov.br/pesquisa/pam", "image": url + "mapa.webp",
         "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": url + "brasil.csv"}, {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": url + f"municipios-{ar}.csv"}]}]}
    sub = " · ".join(x for x in [f"<i>{sci}</i>" if sci else "", "também: " + esc(", ".join(outros)) if outros else ""] if x)
    corpo = (f'<main><div class="w"><nav class="mig" aria-label="Caminho"><a href="../../">Chão</a> › <a href="../">Culturas</a> › {esc(nome)}</nav><h1>{esc(nome)} no Brasil</h1>' + (f'<p class="sci">{sub}</p>' if sub else "") + f'<p class="lead">{lead}</p>{kpis}</div>'
             + '<nav class="sec" aria-label="Seções"><div class="w">' + "".join(f'<a href="#{i}">{r}</a>' for i, r, _ in secs) + '</div></nav><div class="w">' + "".join(f'<section id="{i}">{h}</section>' for i, _, h in secs) + fam_html + "</div></main>")
    (dire / "index.html").write_text(pagina(titulo, desc, url, corpo, ld, url + "og.jpg", 2, cor))

    # --- imagem de compartilhamento ---
    og = Image.new("RGB", (1200, 630), "#121211")
    mp = im.resize((int(im.width * 590 / im.height), 590), Image.LANCZOS)
    og.paste(mp, (1200 - mp.width - 10, 20))
    dr = ImageDraw.Draw(og)
    t = 76
    while dr.textlength(nome, font=fonte(t, 1)) > 590 and t > 36:
        t -= 2
    dr.rectangle((60, 120, 120, 128), fill=cor)
    dr.text((60, 150), nome, font=fonte(t, 1), fill="#f0efec")
    dr.text((60, 265), f"{grande(u['area'])} {'de ' if 'milh' in grande(u['area']) else ''}ha em {ar}", font=fonte(38), fill="#f0efec")
    dr.text((60, 322), f"{n0(nmu)} município{'s' if nmu > 1 else ''}", font=fonte(32), fill="#c3c2b7")
    dr.text((60, 366), "Maior área: " + NOME[m1["id_municipio"]], font=fonte(26), fill="#c3c2b7")
    dr.text((60, 530), "Chão", font=fonte(34, 1), fill="#8d8c84")
    salva_img(og, dire / "og.jpg", "JPEG", quality=80, optimize=True)
    resumo.append((p, nome, sl, fam, L[a1]["area"], a0, a1, nmu, [L[a]["area"] if a in L else None for a in range(a0, a1 + 1)]))
    urls.append((url, url + "mapa.webp"))
    print(f"{nome}: {len(secs)} seções, {(dire / 'index.html').stat().st_size / 1024:.0f} KB")


# ---------- índice ----------
def faisca(vs, cor):
    ok = [(i, v) for i, v in enumerate(vs) if v is not None]
    if len(ok) < 2:
        return ""
    mx = max(v for _, v in ok)
    return f'<svg viewBox="0 0 200 34" preserveAspectRatio="none" aria-hidden="true"><path d="M' + "L".join(f"{i / (len(vs) - 1) * 200:.0f} {32 - v / mx * 30:.1f}" for i, v in ok) + f'" fill="none" stroke="{cor}" stroke-width="2" vector-effect="non-scaling-stroke"/></svg>'


blocos = ""
for f, _ in FAMILIAS:
    it = sorted((r for r in resumo if r[3] == f), key=lambda r: (-r[4] if r[6] == ULT else 0, r[1]))
    blocos += f'<section data-fam><h2>{f}</h2><ul class=lista>' + "".join(f'<li data-nome="{esc(" ".join([r[1], *CULTURAS[r[0]][3]]))}"><a href="{r[2]}/"><b>{esc(r[1])}</b><small>{grande(r[4])} ha em {r[6]}</small>{faisca(r[8], COR_FAM[f])}</a></li>' for r in it) + "</ul></section>"
tit = f"As 83 culturas do Brasil: área, produção e mapa de cada uma"
des = f"Soja, milho, café, mandioca, açaí, algodão arbóreo e mais 77 culturas: série histórica desde 1974, mapa por município, estados e ranking, com CSV."
corpo = f'<main><div class="w"><nav class="mig" aria-label="Caminho"><a href="../">Chão</a> › Culturas</nav><h1>As 83 culturas do Brasil</h1><p class="lead">Uma página para cada cultura da pesquisa municipal do IBGE, de 1974 a {ULT}: onde se planta, quanto se colhe, quem lidera e o que mudou. Em {ULT}, {len(RANK)} delas tiveram colheita, em {de_un(TOTAL_ULT)} hectares.</p><label for="filtro"><b>Procure uma cultura</b></label><br><input id="filtro" type="search" autocomplete="off" placeholder="Nome da cultura">{blocos}</div></main>'
ld = {"@context": "https://schema.org", "@graph": [
    {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Chão", "item": BASE}, {"@type": "ListItem", "position": 2, "name": "Culturas", "item": BASE + "cultura/"}]},
    {"@type": "CollectionPage", "name": tit, "url": BASE + "cultura/", "inLanguage": "pt-BR", "description": des}]}
(SAI / "index.html").write_text(pagina(tit, des, BASE + "cultura/", corpo, ld, BASE + "cultura/soja/og.jpg", 1))

(SITE / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
    + f"<url><loc>{BASE}</loc></url>\n<url><loc>{BASE}cultura/</loc></url>\n" + "".join(f"<url><loc>{a}</loc><image:image><image:loc>{b}</image:loc></image:image></url>\n" for a, b in sorted(urls)) + "</urlset>\n")
print(f"{len(urls)} páginas, {sum(f.stat().st_size for f in SAI.rglob('*') if f.is_file()) / 1e6:.1f} MB")
