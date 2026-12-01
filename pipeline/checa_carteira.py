#!/usr/bin/env python3
"""Checagem de carteira: a lista do cliente (CAR, CPF/CNPJ ou polígonos) contra as camadas
públicas do espelho, sem servidor. O cruzamento roda no beelink; a saída é uma pasta local.

    python3 checa_carteira.py carteira.csv        --saida ~/checagens/banco-x
    python3 checa_carteira.py fornecedores.geojson --saida ~/checagens/trading-y   # ou .kml, .shp, .zip
    python3 checa_carteira.py carteira.csv --saida ~/checagens/banco-x-dez --desde ~/checagens/banco-x

Entrada
  CSV (`,` ou `;`) com cabeçalho: `car` e/ou `cpf_cnpj`, e opcionais `id` e `produtor`. Uma
  coluna só, sem cabeçalho, é reconhecida pelo conteúdo. O código do CAR vale com ou sem hífens.
  GeoJSON, KML e SHP (o .shp com os irmãos ao lado, ou um .zip): polígonos ou, em GeoJSON e KML,
  pontos. O ponto vira um círculo da área da propriedade `Area` (ha; 4 se ausente). Propriedades
  lidas, se houver: id, car, cpf_cnpj, produtor. O `car` de um polígono vale como referência:
  o cruzamento usa o polígono do arquivo. O mesmo id em dois polígonos é recusado.

Saída (a pasta não pode existir com conteúdo; permissão 700)
  imoveis.csv            um item por linha, com as áreas (união, sem contar sobreposição duas vezes)
  achados.csv            um achado por linha: fonte, versão do dado, data, área, classe, chave
  intersecoes.geojson    a geometria de cada achado dentro do item
  traces*.geojson        geolocalização da EUDR (Type I), em partes de até 25 MB
  relatorio.html         imprimível
  novidades.csv          só com --desde: o que é novo, o que mudou de classe, o que saiu
  manifesto.json(.sha256) sha256 da entrada e das saídas, versão de cada fonte, commit do script

Classe do achado: `impedimento` (a camada aponta restrição direta), `verificar` (data ou
localização não permite afirmar, ou a restrição depende do caso) e `contexto`. É triagem por
camada pública, não parecer jurídico: ninguém leu o MCR nem o auto de infração por você.

**Nada do SICOR** entra aqui, nem agregado (trava da seção 0 de tasks/produto_pago.md): um
`assert` em `roda_sql` recusa o SQL que o cite. A lista do cliente é dado pessoal: sobe para uma
pasta própria (~/bragro_tmp/carteira_<uuid>/, 700, inclusive o temp do DuckDB), nunca dentro do
texto do SQL, e é apagada num `finally` (também em SIGTERM e SIGHUP). Se o beelink cair no meio,
o script diz qual pasta ficou. A saída local tem CPF e polígono do cliente: fora do git.

Armadilhas (medidas em 2026-12-01; as das fontes estão nos gotchas do rodado)
  - A foto do CAR é a de 2025-10-15: CAR inscrito depois "não foi achado", o que é `verificar`,
    e o status pode ter mudado. O CAR público não tem CPF: cruzar documento exige a lista.
  - PRODES: a data é a da imagem em que o corte foi *visto*; ele aconteceu entre a imagem anterior
    e essa. Só é "sim" depois de 31/12/2020 com imagem posterior e ano PRODES >= 2022 (o ano 2021
    vai de ago/2020 a jul/2021); depois de 22/07/2008, com ano >= 2011 (fora da Amazônia a série
    era bienal). O resto da fronteira é "a confirmar". Há `image_date` trocado (Cerrado, até 10
    anos depois do ano): data e ano em desacordo também dão "a confirmar".
  - DETER: `view_date` é o dia do aviso, não o do corte; até 31/03/2021 é "a confirmar". Não
    existe na Mata Atlântica, Caatinga e Pampa. Degradação, corte seletivo, mineração e queimada saem como
    `verificar`/`contexto`, fora da soma de desmatamento.
  - PRODES marca supressão de vegetação *nativa* (no Cerrado, também campo e savana); a EUDR fala
    de *floresta* (FAO). Desmatamento no PRODES não é automaticamente perda de floresta da EUDR, nem
    ilegal no Código Florestal (a supressão pode ter autorização, que não está no espelho).
  - UC: a malha do geobr vai até 2019. As mais novas só aparecem no CNFP 2025 (tipo A), que por
    isso também é cruzado; a mesma terra pode sair nas duas camadas.
  - Embargo do IBAMA sem polígono vira ponto (`verificar`: ~56% dos pontos caem num CAR). SEMA-MT: a área
    desembargada do mesmo termo é subtraída, como em baixa_imovel.py; os sistemas `sema` e
    `siga` podem repetir o mesmo embargo. Embargo e auto por CPF/CNPJ podem ser de outra
    fazenda: `verificar`. LDI do Pará não tem data de embargo.
  - CNPJ casa pelo número inteiro e, na falta, pela raiz (filial/matriz): `raiz do CNPJ`.
  - As regras do MCR mudam (o corte do PRODES no crédito, por exemplo) e não estão aqui: só os dois
    cortes pedidos. TI em estudo ou delimitada, UC de uso sustentável e CNFP tipo A saem `verificar`
    (APA, `contexto`).
  - Lista Suja por município é contexto do município, não do imóvel. Fora dela (dois anos) o
    empregador pode ter saído: o histórico do espelho só tem os retratos coletados desde 2026-09.
  - Interseção abaixo de 0,01 ha é descartada; abaixo de 1 ha e de 0,5% do item sai como borda
    (`verificar`): as malhas não têm precisão para mais que isso. Interseção que falha não some:
    sai sem área, como `verificar`.
  - `dataset_freshness.yaml` não traz nenhuma destas tabelas: a versão é a do catálogo do espelho
    (coleta e atualização) com o max(data) calculado na hora e a `versao` do PRODES.
  - --desde compara pela chave do achado. PRODES usa o uuid do INPE: numa versão nova do PRODES o mesmo
    polígono pode trocar de uuid e aparecer como novo. O `OGC_FID` do DETER muda a cada coleta, então a
    chave é bioma, dia, classe e centroide. Sem fonte atualizada não há novidade: o relatório diz
    quais fontes mudaram. O item sem id usa o CAR, o documento ou o hash do polígono.
  - TRACES (conferido em 2026-12-01 na "GeoJSON File Description" da UE, atualizada em 2026-08-17):
    WGS 84, 6 casas, sem furos, só Point/Polygon, ProductionPlace e ProducerCountry, Area só
    no ponto. O furo do CAR é resolvido partindo o polígono, sem perder nem incluir área. Suposição
    nossa: um Feature por parte (o MultiPolygon é aceito, mas a descrição é vaga). A área é a
    do item inteiro: se o talhão é menor que o CAR, o cliente deve mandar o talhão.
    O arquivo traz todos os itens com geometria, mesmo com impedimento, e não é a declaração (DDS).

  - IBAMA: 1.952 termos válidos têm `seq_tad` nulo (1.431 com polígono): a chave cai para o
    `num_tad`. Com `NOT IN`, um nulo só apagava todos os embargos por ponto.

Conferido em 2026-12-01 contra os parquets de baixa_imovel.py (só embargo, desmat, terra e incra),
em 57 CARs com achado conhecido: TI, UC, CNFP, LDI, SIGEF, assentamento, embargo (polígono e ponto),
PRODES e DETER batem; a diferença é uma TI repetida, que lá soma duas vezes e aqui é união.

Tempo no beelink, medido em 2026-12-01 com 4 threads e 8 GB: 12 s (40 CARs), 13 s (200), 15 s
(1.000 CARs de MT, PA e RJ; 17 s com as saídas). Quase tudo é fixo (a varredura das camadas); cada
1.000 imóveis a mais custa perto de 3 s.
Os mesmos 999 imóveis devolvidos como polígono (o traces.geojson lido de volta) levam 15 s e dão as
mesmas áreas (diferença máxima 0,05 ha, das 6 casas decimais).
"""
import argparse
import csv
import hashlib
import html
import io
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET
from datetime import date, datetime
from pathlib import Path

import polars as pl
import shapely
from shapely.geometry import Point, Polygon, box, mapping, shape
from shapely.ops import unary_union

from beelink import DUCKDB, REMOTO

EUDR = date(2020, 12, 31)
CODIGO = date(2008, 7, 22)
CATALOGO = "/home/polo/rodado/_rodado_metadata/catalog.parquet"
MAX_TRACES = 24_000_000   # o limite da UE é 25 MB
RE_CAR = re.compile(r"^([A-Z]{2})-?(\d{7})-?([0-9A-F]{32})$")

# camada -> (tabela do espelho, nome no relatório, expressão da data mais nova)
IB = "try_strptime(dat_embargo, '%Y-%m-%d %H:%M:%S')::DATE"
FONTES = {
    "car": ("br_sfb_sicar.area_imovel", "SICAR / CAR (SFB)", "data_extracao"),
    "embargo_ibama": ("br_ibama_embargos_novo.termo_embargo", "IBAMA: termos de embargo", IB),
    "embargo_icmbio": ("br_icmbio_embargos.termo_embargo", "ICMBio: embargos", "data"),
    "embargo_sema_mt": ("br_sema_mt_embargos.areas_embargadas", "SEMA-MT: áreas embargadas", "data_embargo"),
    "embargo_ldi_pa": ("br_semas_pa_ldi.areas_embargadas", "SEMAS-PA: Lista de Desmatamento Ilegal", "dt_geracao"),
    "auto_ibama": ("br_ibama_autos.auto_infracao", "IBAMA: autos de infração", "dat_hora_auto_infracao::DATE"),
    "prodes": ("br_inpe_prodes_acumulado.desmatamento_poligono", "INPE: PRODES", "image_date"),
    "deter": ("br_inpe_deter.avisos_poligono", "INPE: DETER", "view_date"),
    "ti": ("br_geobr_mapas.terra_indigena", "FUNAI/geobr: terras indígenas", None),
    "uc": ("br_geobr_mapas.unidade_conservacao", "MMA/geobr: unidades de conservação", "data_ultima"),
    "cnfp": ("br_sfb_cnfp.florestas_publicas", "SFB: Cadastro Nacional de Florestas Públicas 2025", None),
    "assentamento": ("br_incra_acervo.assentamentos_poligono", "INCRA: assentamentos", None),
    "sigef": ("br_incra_acervo.sigef_poligono", "INCRA: parcelas do SIGEF", None),
    "lista_suja": ("br_mte_listasuja.empregadores", "MTE: Lista Suja", "data_inclusao"),
    "lista_suja_mun": ("br_mte_listasuja.empregadores_municipio", "MTE: Lista Suja, município derivado do texto", "data_coleta"),
}
ROTULO = {
    "car": "situação do CAR", "embargo_ibama": "embargo do IBAMA", "embargo_icmbio": "embargo do ICMBio",
    "embargo_sema_mt": "embargo da SEMA-MT", "embargo_ldi_pa": "desmatamento ilegal (LDI, Pará)",
    "auto_ibama": "auto de infração do IBAMA", "prodes": "desmatamento (PRODES)", "deter": "aviso do DETER",
    "ti": "terra indígena", "uc": "unidade de conservação", "cnfp": "floresta pública (CNFP)",
    "assentamento": "assentamento", "sigef": "parcela do SIGEF", "lista_suja": "Lista Suja",
    "lista_suja_mun": "Lista Suja no município", "car_sobreposto": "CAR sobre o polígono",
}


# ---------- área: cilíndrica equivalente sobre o elipsoide WGS 84 (latitude autálica) ----------
_A, _E2 = 6378137.0, 0.0066943799901413165
_E = math.sqrt(_E2)
_QP = (1 - _E2) * (1 / (1 - _E2) - math.log((1 - _E) / (1 + _E)) / (2 * _E))


def _plano(xy):
    import numpy as np
    s = np.sin(np.radians(xy[:, 1]))
    q = (1 - _E2) * (s / (1 - _E2 * s * s) - np.log((1 - _E * s) / (1 + _E * s)) / (2 * _E))
    return np.column_stack([_A * np.radians(xy[:, 0]), _A * q / 2])


def hectares(g):
    return 0.0 if g is None or g.is_empty else shapely.transform(g, _plano).area / 1e4


assert abs(_QP - 1.9955310875) < 1e-6


def poligonal(g):
    """Só a parte poligonal, válida e em 2D."""
    if g is None or g.is_empty:
        return None
    g = shapely.make_valid(shapely.force_2d(g))
    partes = [p for p in shapely.get_parts(g, return_index=False) if p.geom_type in ("Polygon", "MultiPolygon")]
    g = unary_union(partes) if partes else None
    return None if g is None or g.is_empty else g


# ---------- entrada ----------
def so_car(v):
    m = RE_CAR.match(re.sub(r"[\s.]", "", str(v or "")).upper())
    return "-".join(m.groups()) if m else None


def so_doc(v):
    """CPF (11) ou CNPJ (14) só com dígitos. A planilha come os zeros à esquerda: repõe, e o
    dígito verificador decide entre CPF e CNPJ."""
    d = re.sub(r"\D", "", str(v or ""))
    if not d or len(d) > 14 or len(d) < 8:
        return None
    for n in (11, 14):
        if len(d) <= n and _dv(d.zfill(n)):
            return d.zfill(n)
    return None


def _dv(d):
    if len(set(d)) == 1:
        return False
    base = len(d) - 2
    for k in (base, base + 1):
        pesos = range(k + 1, 1, -1) if len(d) == 11 else [(k - 1 - i) % 8 + 2 for i in range(k)]
        r = sum(int(x) * p for x, p in zip(d[:k], pesos)) * (10 if len(d) == 11 else 1) % 11
        dig = (r % 10) if len(d) == 11 else (0 if r < 2 else 11 - r)
        if dig != int(d[k]):
            return False
    return True


NOMES = {
    "car": {"car", "cod_car", "codigo_car", "cod_imovel", "id_imovel", "num_car", "numero_car"},
    "doc": {"cpf_cnpj", "cpfcnpj", "cpf", "cnpj", "documento", "doc"},
    "id": {"id", "id_cliente", "codigo", "nome_imovel", "name"},
    "produtor": {"produtor", "fornecedor", "producername", "nome"},
}


def acha_coluna(colunas, campo):
    return [c for c in colunas if c.strip().lower().replace(" ", "_").replace("/", "_") in NOMES[campo]]


def campo(linha, nome):
    for c in acha_coluna(linha.keys(), nome):
        if str(linha[c] or "").strip():
            return str(linha[c]).strip()
    return None


def le_csv(p):
    bruto = p.read_bytes()
    try:
        texto = bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = bruto.decode("latin-1")
    sep = ";" if texto.splitlines()[0].count(";") > texto.splitlines()[0].count(",") else ","
    linhas = [l for l in csv.reader(io.StringIO(texto), delimiter=sep) if any(x.strip() for x in l)]
    cab = linhas[0]
    if not (acha_coluna(cab, "car") or acha_coluna(cab, "doc")):
        if not (so_car(cab[0]) or so_doc(cab[0])):
            sys.exit("CSV sem coluna `car` ou `cpf_cnpj` reconhecida")
        linhas = [["valor"] + [f"c{i}" for i in range(1, len(cab))]] + linhas
        cab = linhas[0]
    itens, ruins = [], []
    for n, l in enumerate(linhas[1:], 1):
        d = dict(zip(cab, l))
        vcar, vdoc = campo(d, "car"), campo(d, "doc")
        if "valor" in d:
            vcar, vdoc = (d["valor"], None) if so_car(d["valor"]) else (None, d["valor"])
        car, doc = so_car(vcar), so_doc(vdoc)
        if (vcar and not car) or (vdoc and not doc) or not (car or doc):
            ruins.append({"linha": n, "motivo": "código do CAR ou documento inválido (confira dígitos e formato)",
                          "valor": vcar if vcar and not car else vdoc})
        if car or doc:
            itens.append({"id": campo(d, "id") or car or doc, "car": car, "doc": doc, "produtor": campo(d, "produtor"),
                          "geom": None, "ponto": None, "tipo": "car" if car else "documento"})
    # linha repetida sai; o mesmo id com outro car/documento (um produtor, vários imóveis) ganha sufixo
    vistos, sai = set(), []
    usados = {}
    for i in itens:
        k = (i["id"], i["car"], i["doc"])
        if k in vistos:
            continue
        vistos.add(k)
        usados.setdefault(i["id"], []).append(i)
    for grupo in usados.values():
        for i in grupo:
            if len(grupo) > 1:
                i["id"] = f"{i['id']}/{i['car'] or ''}{'/' if i['car'] and i['doc'] else ''}{i['doc'] or ''}"
            sai.append(i)
    return sai, ruins


def de_feicoes(feicoes, ruins):
    itens = []
    for n, (g, prop) in enumerate(feicoes, 1):
        ponto = None
        if g is not None and g.geom_type == "Point":
            ponto = shapely.force_2d(g)
            try:
                area = float(next((prop[k] for k in prop if k.lower() == "area"), 4) or 4)
            except (TypeError, ValueError):
                area = 4.0
            raio = math.sqrt(max(area, 0.01) * 1e4 / math.pi) / 111195
            c = ponto.buffer(1, quad_segs=32)
            g = shapely.transform(c, lambda xy: (xy - [ponto.x, ponto.y]) * [raio / math.cos(math.radians(ponto.y)), raio]
                                  + [ponto.x, ponto.y])
            ponto = (ponto, area)
        g = poligonal(g)
        x0, y0, x1, y1 = g.bounds if g is not None else (999,) * 4
        if not (-75 < x0 and x1 < -28 and -35 < y0 and y1 < 7):
            ruins.append({"linha": n, "motivo": "sem polígono nem ponto, ou fora do Brasil (coordenadas em graus, longitude primeiro?)",
                          "valor": campo(prop, "id")})
            continue
        marca = hashlib.md5(shapely.to_wkb(shapely.set_precision(g, 1e-6))).hexdigest()[:10]
        itens.append({"id": campo(prop, "id") or so_car(campo(prop, "car")) or f"pol-{marca}", "car": so_car(campo(prop, "car")),
                      "doc": so_doc(campo(prop, "doc")), "produtor": campo(prop, "produtor"),
                      "geom": g, "ponto": ponto, "tipo": "ponto" if ponto else "poligono"})
    ids = [i["id"] for i in itens]
    rep = sorted({x for x in ids if ids.count(x) > 1})
    if rep:
        sys.exit(f"id repetido entre os polígonos: {rep[:5]} — dê um id único a cada um")
    return itens


def le_geojson(p, ruins):
    j = json.loads(p.read_text("utf-8-sig"))
    crs = str(((j.get("crs") or {}).get("properties") or {}).get("name", ""))
    if crs and not re.search(r"CRS84|4326|4674", crs):
        sys.exit(f"GeoJSON em {crs}: converta para WGS 84 (EPSG:4326)")
    fs = j["features"] if j.get("type") == "FeatureCollection" else [j if j.get("type") == "Feature" else
                                                                     {"geometry": j, "properties": {}}]
    return de_feicoes([(shape(f["geometry"]) if f.get("geometry") else None, f.get("properties") or {}) for f in fs], ruins)


def le_kml(p, ruins):
    if b"<!ENTITY" in p.read_bytes():
        sys.exit("KML com entidades XML: recusado")
    def local(e): return e.tag.rsplit("}", 1)[-1]
    def coords(e):
        return [tuple(map(float, t.split(",")[:2])) for c in e.iter() if local(c) == "coordinates" for t in (c.text or "").split()]
    fs = []
    for pm in (e for e in ET.parse(p).getroot().iter() if local(e) == "Placemark"):
        prop, gs = {}, []
        for e in pm.iter():
            if local(e) == "name" and "id" not in prop and (e.text or "").strip():
                prop["id"] = e.text.strip()
            elif local(e) == "Data":
                prop[e.get("name", "")] = next((x.text for x in e if local(x) == "value"), None)
            elif local(e) == "SimpleData":
                prop[e.get("name", "")] = e.text
            elif local(e) == "Polygon":
                fora = [coords(x) for x in e if local(x) == "outerBoundaryIs"]
                furo = [coords(x) for x in e if local(x) == "innerBoundaryIs"]
                if fora and len(fora[0]) >= 4:
                    gs.append(shapely.make_valid(Polygon(fora[0], [f for f in furo if len(f) >= 4])))
            elif local(e) == "Point":
                gs.append(Point(coords(e)[0]))
        pol = [g for g in gs if g.geom_type != "Point"]
        fs.append((unary_union(pol) if pol else gs[0] if gs else None, prop))
    return de_feicoes(fs, ruins)


# ---------- beelink ----------
class Beelink:
    """A pasta da checagem no beelink: só dela se lê e só nela se escreve."""

    def __init__(self):
        self.dir = f"{REMOTO}/carteira_{uuid.uuid4().hex[:12]}"
        self.tempos = {}

    def __enter__(self):
        for s in (signal.SIGTERM, signal.SIGHUP):
            signal.signal(s, lambda *_: sys.exit("interrompido"))
        subprocess.run(["ssh", "beelink", f"mkdir -p {REMOTO} && mkdir -m 700 {self.dir}"], check=True)
        self.local = Path(tempfile.mkdtemp(prefix="carteira_"))
        return self

    def __exit__(self, *_):
        shutil.rmtree(self.local, ignore_errors=True)
        assert re.fullmatch(r"/home/polo/bragro_tmp/carteira_[0-9a-f]{12}", self.dir)
        r = subprocess.run(["ssh", "beelink", f"test -f {self.dir}/pid && kill -9 $(cat {self.dir}/pid) 2>/dev/null; "
                            f"sleep 0.5; rm -rf {self.dir} && test ! -e {self.dir}"])
        print(f"temporários do beelink apagados ({self.dir})" if r.returncode == 0 else
              f"ATENÇÃO: não consegui apagar beelink:{self.dir}; há dado do cliente lá. Apague à mão.", file=sys.stderr)

    def sobe(self, arquivo, nome):
        subprocess.run(["scp", "-q", str(arquivo), f"beelink:{self.dir}/{nome}"], check=True)

    def roda_sql(self, nome, sql):
        assert "sicor" not in sql.lower() and "br_bcb" not in sql.lower(), "SICOR não entra na checagem por imóvel"
        t = time.time()
        # como beelink._executa, mas com o pid anotado: interromper aqui não mata o DuckDB de lá
        for tentativa in range(6):   # outro processo pode estar escrevendo no banco do espelho
            p = subprocess.run(["ssh", "beelink", f"echo $$ > {self.dir}/pid; exec {DUCKDB} -bail -csv"], capture_output=True, text=True,
                               input="SET enable_progress_bar=false;\nLOAD spatial;\nSET geometry_always_xy = true;\n"
                                     f"SET threads = 4; SET memory_limit = '8GB'; SET temp_directory = '{self.dir}/tmp';\n" + sql)
            if "Could not set lock" not in p.stdout + p.stderr:
                break
            print(f"[{nome}] banco do espelho ocupado; tento de novo em 20 s")
            time.sleep(20)
        erro = "\n".join(l for l in p.stderr.splitlines() if "Loading resources" not in l).strip()
        if p.returncode != 0 or "Error" in p.stdout or "Error" in erro:
            sys.exit(f"[{nome}] falhou:\n{p.stdout[-2000:]}\n{erro[-2000:]}")
        sai = p.stdout.strip()
        self.tempos[nome] = round(time.time() - t, 1)
        print(f"[{nome}] {self.tempos[nome]} s")
        return sai

    def baixa(self, nome):
        subprocess.run(["scp", "-q", f"beelink:{self.dir}/{nome}.parquet", str(self.local / f"{nome}.parquet")], check=True)
        return pl.read_parquet(self.local / f"{nome}.parquet")


def le_shp(p, ruins, bee):
    if p.suffix.lower() == ".zip":
        bee.sobe(p, "entrada.zip")
        alvo = f"/vsizip/{bee.dir}/entrada.zip"
    else:
        irmaos = {ext: next((q for q in (p.with_suffix(ext), p.with_suffix(ext.upper())) if q.exists()), None)
                  for ext in (".shp", ".shx", ".dbf", ".prj", ".cpg")}
        for ext, q in irmaos.items():
            if q:
                bee.sobe(q, f"entrada{ext}")
        if not irmaos[".prj"]:
            sys.exit("SHP sem .prj: não dá para saber o sistema de coordenadas")
        alvo = f"{bee.dir}/entrada.shp"
    crs = bee.roda_sql("crs", f"SELECT layers[1].geometry_fields[1].crs.auth_code c, length(layers[1].geometry_fields[1].crs.wkt) w, len(layers) n FROM ST_Read_Meta('{alvo}');")
    cod, tem, n = crs.splitlines()[-1].split(",")
    if tem in ("NULL", "0", "") or n != "1":
        sys.exit("SHP sem sistema de coordenadas, ou zip com mais de uma camada")
    # em grau (4326, 4674) não muda nada; o resto passa por ST_Transform
    wkt = f"(SELECT layers[1].geometry_fields[1].crs.wkt FROM ST_Read_Meta('{alvo}'))"
    g = "geom" if cod in ("4326", "4674") else f"ST_Transform(geom::GEOMETRY, {wkt}, 'EPSG:4326')"
    bee.roda_sql("shp", f"COPY (SELECT * EXCLUDE (geom), ST_AsWKB({g}) AS wkb_ FROM ST_Read('{alvo}')) TO '{bee.dir}/shp.parquet';")
    df = bee.baixa("shp")
    return de_feicoes([(shapely.from_wkb(r.pop("wkb_")), r) for r in df.to_dicts()], ruins)


def digitos(c):
    d = f"regexp_replace({c}, '[^0-9]', '', 'g')"
    return f"CASE WHEN length({d}) BETWEEN 12 AND 13 THEN lpad({d}, 14, '0') WHEN length({d}) BETWEEN 8 AND 10 THEN lpad({d}, 11, '0') ELSE {d} END"


def sql_cruza(D):
    """Um SQL só: o item, as camadas por polígono e as listas por documento, em `ach`."""
    def camada(nome, origem, chave, data, ano, situacao, detalhe, onde="TRUE", geo="t.geometria"):
        return f"""INSERT INTO ach SELECT c.id, '{nome}', ({chave})::VARCHAR, 'polígono', ({data})::DATE, ({ano})::INTEGER,
  ({situacao})::VARCHAR, ({detalhe})::VARCHAR, try(ST_AsWKB(ST_Intersection(c.g, ST_MakeValid({geo}))))
  FROM c JOIN {origem} t ON ST_Intersects(c.g, {geo}) WHERE {onde};
"""

    def por_doc(nome, origem, doc, chave, data, situacao, detalhe, onde="TRUE"):
        return f"""INSERT INTO ach
  SELECT i.id, '{nome}', ({chave})::VARCHAR, CASE WHEN t.doc_ = i.doc THEN 'CPF/CNPJ' ELSE 'raiz do CNPJ' END, ({data})::DATE, NULL,
    ({situacao})::VARCHAR, ({detalhe})::VARCHAR, NULL
  FROM item i JOIN (SELECT *, {digitos(doc)} doc_ FROM {origem}) t
    ON left(t.doc_, 8) = left(i.doc, 8) AND (t.doc_ = i.doc OR (length(t.doc_) = 14 AND length(i.doc) = 14))
  WHERE i.doc IS NOT NULL AND {onde};
"""
    tad = "coalesce(seq_tad, concat_ws('-', 'num', num_tad, ser_tad))"   # há seq_tad nulo: com NOT IN, um nulo só apagava todos os pontos
    ib_dia = f"CASE WHEN {IB} BETWEEN DATE '1980-01-01' AND current_date THEN {IB} END"   # há ano 2925
    ib_sit = "CASE WHEN sit_desembargo = 'S' THEN 'desembargado' ELSE 'vigente' END"
    ib_des = "try_strptime(dat_desembargo, '%Y-%m-%d %H:%M:%S')::DATE"
    ib_det = f"concat_ws(' · ', 'termo ' || concat_ws('-', num_tad, ser_tad), 'processo ' || num_processo, tipo_area, 'desembargado em ' || {ib_des})"
    x, y = ("try_cast(replace(num_%s_tad, ',', '.') AS DOUBLE)" % k for k in ("longitude", "latitude"))
    ic_sit = """CASE WHEN julgamento ILIKE '%mantido%' OR julgamento ILIKE '%homologado%' THEN 'vigente'
      WHEN julgamento ILIKE '%anulad%' OR julgamento ILIKE '%cancelad%' THEN 'auto anulado ou cancelado' ELSE 'vigente' END"""
    ic_chave = "coalesce(numero_emb, '') || ':' || coalesce(serie, '')"
    ic_det = "concat_ws(' · ', 'embargo ' || concat_ws('-', numero_emb, serie), nome_uc, 'processo ' || processo, julgamento)"
    sm_chave = "concat_ws('|', camada, trim(termo_embargo), data_embargo, auto_infracao"
    sm_det = "concat_ws(' · ', 'termo ' || trim(termo_embargo), 'sistema ' || camada, 'processo ' || processo, situacao)"
    s = f"""
CREATE TEMP TABLE item AS SELECT * EXCLUDE (wkb), ST_GeomFromWKB(wkb)::GEOMETRY g0 FROM '{D}/itens.parquet';
CREATE TEMP TABLE car AS
  SELECT upper(id_imovel) car, id_municipio, area area_car, status, condicao, data_extracao, data_atualizacao_car, ST_MakeValid(geometria) g
  FROM br_sfb_sicar.area_imovel
  WHERE upper(id_imovel) IN (SELECT car FROM item WHERE car IS NOT NULL)
  QUALIFY row_number() OVER (PARTITION BY upper(id_imovel) ORDER BY data_atualizacao_car DESC, status, area, ST_AsHEXWKB(geometria)) = 1;
CREATE TEMP TABLE c AS
  SELECT i.id, i.tipo, i.doc, i.car, coalesce(i.g0, car.g)::GEOMETRY('OGC:CRS84') g, car.id_municipio, area_car, status, condicao,
         data_extracao, data_atualizacao_car
  FROM item i LEFT JOIN car USING (car);
CREATE TEMP TABLE mun AS
  SELECT c.id, min(m.id_municipio) id_municipio FROM c JOIN br_geobr_mapas.municipio m ON ST_Intersects(m.geometria, ST_PointOnSurface(c.g))
  WHERE c.id_municipio IS NULL AND c.g IS NOT NULL GROUP BY 1;
CREATE TEMP TABLE r AS
  SELECT c.* REPLACE (coalesce(c.id_municipio, mun.id_municipio) AS id_municipio), d.nome AS municipio, d.sigla_uf
  FROM c LEFT JOIN mun USING (id) LEFT JOIN br_bd_diretorios_brasil.municipio d ON d.id_municipio = coalesce(c.id_municipio, mun.id_municipio);
COPY (SELECT * EXCLUDE (g), ST_AsWKB(g) wkb FROM r ORDER BY id) TO '{D}/resolvido.parquet';
-- daqui em diante, só o que o cruzamento usa: as camadas têm colunas com os mesmos nomes
CREATE OR REPLACE TEMP TABLE c AS SELECT id, tipo entrada_, g FROM c WHERE g IS NOT NULL;
CREATE TEMP TABLE ach (id VARCHAR, camada VARCHAR, chave VARCHAR, metodo VARCHAR, data DATE, ano INTEGER, situacao VARCHAR, detalhe VARCHAR, wkb BLOB);

-- IBAMA: o termo repete com geometrias diferentes: todas contam. Sem polígono válido, o ponto
CREATE TEMP TABLE ib AS
  SELECT DISTINCT ON (seq_tad, num_tad, ser_tad, geom_area_embargada) *, try(ST_MakeValid(ST_GeomFromText(geom_area_embargada)))::GEOMETRY('OGC:CRS84') pol,
         CASE WHEN {x} BETWEEN -74 AND -28 AND {y} BETWEEN -34 AND 6 THEN ST_Point({x}, {y})::GEOMETRY('OGC:CRS84') END pt
  FROM br_ibama_embargos_novo.termo_embargo WHERE sit_cancelado = 'N'
  ORDER BY seq_tad, num_tad, ser_tad, geom_area_embargada, dat_ult_alteracao DESC NULLS LAST;
CREATE TEMP TABLE com_pol AS SELECT DISTINCT {tad} tad FROM ib WHERE pol IS NOT NULL;
{camada("embargo_ibama", "ib", tad, ib_dia, "NULL", ib_sit, ib_det, "t.pol IS NOT NULL", "t.pol")}
INSERT INTO ach SELECT c.id, 'embargo_ibama', {tad}, 'ponto', {ib_dia}, NULL, {ib_sit}, {ib_det}, NULL
  FROM c JOIN ib t ON ST_Intersects(c.g, t.pt) WHERE t.pt IS NOT NULL AND NOT EXISTS (SELECT 1 FROM com_pol p WHERE p.tad = {tad.replace('seq_tad', 't.seq_tad').replace('num_tad', 't.num_tad').replace('ser_tad', 't.ser_tad')});
{por_doc("embargo_ibama", "br_ibama_embargos_novo.termo_embargo", "cpf_cnpj_embargado", tad, ib_dia, ib_sit, ib_det, "sit_cancelado = 'N'")}
{camada("embargo_icmbio", "br_icmbio_embargos.termo_embargo", ic_chave, "CASE WHEN data <= current_date THEN data END", "NULL", ic_sit, ic_det)}
{por_doc("embargo_icmbio", "br_icmbio_embargos.termo_embargo", "cpf_cnpj", ic_chave, "CASE WHEN data <= current_date THEN data END", ic_sit, ic_det)}
-- SEMA-MT: menos a área desembargada do mesmo termo que toca o polígono (como em baixa_imovel.py)
CREATE TEMP TABLE sm AS
  SELECT row_number() OVER () rn, t.*, ST_MakeValid(t.geometria) g FROM br_sema_mt_embargos.areas_embargadas t
  WHERE geometria IS NOT NULL AND EXISTS (SELECT 1 FROM c WHERE ST_Intersects(c.g, t.geometria));
CREATE TEMP TABLE sl AS
  SELECT sm.rn, ST_Union_Agg(ST_MakeValid(d.geometria)) g FROM sm JOIN br_sema_mt_embargos.areas_desembargadas d
    ON trim(coalesce(d.T_EMBARGO, d.NUMERO_TERMO_EMBARGO)) = trim(sm.termo_embargo) AND trim(sm.termo_embargo) <> ''
   AND ST_Intersects(d.geometria, sm.g) GROUP BY 1;
CREATE TEMP TABLE sr AS
  SELECT sm.* EXCLUDE (geometria, g), CASE WHEN sl.rn IS NULL THEN sm.g ELSE coalesce(try(ST_MakeValid(ST_Difference(sm.g, sl.g))), sm.g) END geometria,
         ST_Area(sm.g) ga FROM sm LEFT JOIN sl USING (rn);
DELETE FROM sr WHERE ST_IsEmpty(geometria) OR ST_Area(geometria) < 0.01 * ga;
{camada("embargo_sema_mt", "sr", sm_chave + ", round(ST_X(ST_Centroid(t.geometria)), 3), round(ST_Y(ST_Centroid(t.geometria)), 3))", "CASE WHEN data_embargo <= current_date THEN data_embargo END", "NULL", "'vigente'", sm_det)}
{por_doc("embargo_sema_mt", "br_sema_mt_embargos.areas_embargadas", "cpf_cnpj", sm_chave + ", round(ST_X(ST_Centroid(t.geometria)), 3), round(ST_Y(ST_Centroid(t.geometria)), 3))", "CASE WHEN data_embargo <= current_date THEN data_embargo END", "'vigente'", sm_det)}
{camada("embargo_ldi_pa", "br_semas_pa_ldi.areas_embargadas", "concat_ws('|', lista, codigo, cod, ano_desmat, round(ST_X(ST_Centroid(t.geometria)), 3), round(ST_Y(ST_Centroid(t.geometria)), 3))", "NULL", "ano_desmat", "'na lista'", "concat_ws(' · ', 'lista ' || lista, coalesce(codigo, cod), status)", "ano_desmat <= year(current_date)")}
{por_doc("auto_ibama", "br_ibama_autos.auto_infracao", "cpf_cnpj_infrator", "concat_ws('-', num_auto_infracao, ser_auto_infracao)", "dat_hora_auto_infracao", "tipo_infracao", "concat_ws(' · ', 'auto ' || concat_ws('-', num_auto_infracao, ser_auto_infracao), municipio || '/' || uf, 'processo ' || num_processo)", "coalesce(sit_cancelado, 'N') <> 'S'")}
{camada("prodes", "br_inpe_prodes_acumulado.desmatamento_poligono", "bioma_arquivo || ':' || uuid", "image_date", "year", "class_name", "concat_ws(' · ', 'bioma ' || bioma_arquivo, 'ano PRODES ' || year, versao)", "main_class = 'DESMATAMENTO'")}
{camada("deter", "br_inpe_deter.avisos_poligono", "concat_ws('|', bioma_arquivo, view_date, classe, round(ST_X(ST_Centroid(t.geometria)), 4), round(ST_Y(ST_Centroid(t.geometria)), 4))", "view_date", "year(view_date)", "classe", "'bioma ' || bioma_arquivo")}
{camada("ti", "br_geobr_mapas.terra_indigena", "id_terra_indigena", "NULL", "NULL", "fase", "terra_indigena || ' · ' || fase")}
{camada("uc", "br_geobr_mapas.unidade_conservacao", "id_unidade_conservacao", "NULL", "ano_criacao", "sigla_grupo || ':' || categoria", "concat_ws(' · ', unidade_conservacao, categoria, esfera)")}
{camada("cnfp", "br_sfb_cnfp.florestas_publicas", "concat_ws('|', codigo, nome, round(t.area_ha))", "NULL", "NULL", "tipo", "concat_ws(' · ', nome, categoria, tipo)")}
{camada("assentamento", "br_incra_acervo.assentamentos_poligono", "cd_sipra", "NULL", "NULL", "NULL", "cd_sipra")}
{camada("sigef", "br_incra_acervo.sigef_poligono", "parcela_co", "NULL", "NULL", "NULL", "concat_ws(' · ', 'parcela ' || parcela_co, 'imóvel INCRA ' || codigo_imo)")}
INSERT INTO ach SELECT c.id, 'car_sobreposto', t.id_imovel || ':' || t.status, 'polígono', t.data_extracao, NULL, t.status,
  t.id_imovel || ' · ' || t.condicao, try(ST_AsWKB(ST_Intersection(c.g, ST_MakeValid(t.geometria))))
  FROM c JOIN br_sfb_sicar.area_imovel t ON ST_Intersects(c.g, t.geometria) WHERE c.entrada_ IN ('poligono', 'ponto');
{por_doc("lista_suja", "br_mte_listasuja.empregadores", "cpf_cnpj", "concat_ws('|', t.doc_, data_inclusao, ano_acao_fiscal, estabelecimento)", "data_inclusao", "'na lista'", "concat_ws(' · ', estabelecimento, 'ação fiscal de ' || ano_acao_fiscal, trabalhadores_envolvidos || ' trabalhadores', nota)")}
INSERT INTO ach SELECT DISTINCT i.id, 'lista_suja', 'saiu|' || concat_ws('|', t.doc_, data_inclusao, ano_acao_fiscal, estabelecimento), 'CPF/CNPJ',
    data_inclusao, NULL::INTEGER, 'já saiu da lista', concat_ws(' · ', estabelecimento, 'ação fiscal de ' || ano_acao_fiscal), NULL::BLOB
  FROM item i JOIN (SELECT *, {digitos("cpf_cnpj")} doc_ FROM br_mte_listasuja.empregadores_historico) t ON t.doc_ = i.doc
  WHERE NOT EXISTS (SELECT 1 FROM br_mte_listasuja.empregadores e WHERE {digitos("e.cpf_cnpj")} = t.doc_);
-- município: só os casos da lista vigente; sem documento na saída
INSERT INTO ach SELECT r.id, 'lista_suja_mun', concat_ws('|', r.id_municipio, md5(t.cpf_cnpj), t.ano_acao_fiscal, md5(t.estabelecimento)), 'município',
    max(t.data_coleta), any_value(t.ano_acao_fiscal)::INTEGER, 'na lista', any_value(concat_ws(' · ', t.estabelecimento, 'ação fiscal de ' || t.ano_acao_fiscal)), NULL
  FROM r JOIN br_mte_listasuja.empregadores_municipio t USING (id_municipio)
  WHERE t.cpf_cnpj IN (SELECT cpf_cnpj FROM br_mte_listasuja.empregadores) AND left(t.cnae, 2) IN ('01', '02', '03')
  GROUP BY r.id, r.id_municipio, t.cpf_cnpj, t.ano_acao_fiscal, t.estabelecimento;
COPY (SELECT * FROM ach ORDER BY ALL) TO '{D}/achados.parquet';
COPY (
  WITH k AS (SELECT dataset || '.' || "table" tabela, scrape_date, updated_at, source_url, original_source_url, hash_logico FROM '{CATALOGO}'),
  m AS ({" UNION ALL ".join(f"SELECT '{n}' camada, '{t}' tabela, (SELECT max({e}) FILTER (WHERE {e} <= (SELECT updated_at[:10]::DATE FROM k WHERE tabela = '{t}')) FROM {t})::VARCHAR dado_ate" if e else f"SELECT '{n}', '{t}', NULL::VARCHAR" for n, (t, _, e) in FONTES.items())})
  SELECT m.*, k.* EXCLUDE (tabela), CASE WHEN m.camada = 'prodes' THEN (SELECT string_agg(DISTINCT bioma_arquivo || ' ' || versao, ', ' ORDER BY bioma_arquivo || ' ' || versao) FROM br_inpe_prodes_acumulado.desmatamento_poligono) END versao
  FROM m LEFT JOIN k USING (tabela)
) TO '{D}/fontes.parquet';
"""
    return s


# ---------- classificação ----------
def depois(corte, camada, dia, ano):
    """'sim' / 'a confirmar' / 'não': o corte é posterior à data de referência?"""
    if dia is None:
        return "a confirmar"
    if camada == "deter":
        if dia <= corte:
            return "não"
        return "a confirmar" if (dia - corte).days <= 90 else "sim"
    seguro = {EUDR: 2022, CODIGO: 2011}[corte]   # primeiro ano PRODES inteiro depois do corte
    if dia > corte and ano >= seguro:
        return "sim"
    return "a confirmar" if dia > corte or ano > corte.year else "não"


DESM = re.compile(r"^(DESMATAMENTO|SUPRESS)")


def classifica(a):
    """(classe, depois de 2020, depois de 2008) de um achado."""
    c, sit = a["camada"], a["situacao"] or ""
    d20 = d08 = None
    if c in ("prodes", "deter") and (c == "prodes" or DESM.match(sit)):
        d20, d08 = depois(EUDR, c, a["data"], a["ano"]), depois(CODIGO, c, a["data"], a["ano"])
    if c.startswith("embargo"):
        if sit not in ("vigente", "na lista"):
            k = "contexto"
        else:
            k = "impedimento" if a["metodo"] == "polígono" else "verificar"
        if sit == "auto anulado ou cancelado":
            k = "verificar"
    elif c == "auto_ibama":
        k = "verificar"
    elif c == "prodes" or d20:
        k = "impedimento" if d20 == "sim" else "verificar" if d08 != "não" else "contexto"
    elif c == "deter":   # degradação, corte seletivo, mineração: verificar; queimada: contexto
        k = "contexto" if "QUEIMADA" in sit else "verificar"
    elif c == "ti":
        k = "verificar" if sit in ("Em Estudo", "Delimitada") else "impedimento"
    elif c == "uc":
        k = "impedimento" if sit.startswith("PI") else "contexto" if re.search(r"prote[çc][ãa]o ambiental", sit, re.I) else "verificar"
    elif c == "cnfp":
        k = "impedimento" if sit == "TIPO B" else "verificar"
    elif c == "lista_suja":
        k = "verificar" if a["metodo"] != "CPF/CNPJ" else "impedimento" if sit == "na lista" else "contexto"
    elif c == "car":
        k = {"CA": "impedimento", "SU": "impedimento", "AT": "contexto"}.get(sit, "verificar")
    elif c == "car_sobreposto":
        k = "verificar" if sit in ("CA", "SU") else "contexto"
    else:
        k = "contexto"
    return k, d20, d08


CAMPOS = ["id", "camada", "classe", "situacao", "data", "ano", "area_ha", "fracao_item", "depois_2020_12_31", "depois_2008_07_22",
          "borda", "metodo", "detalhe", "fonte", "dado_ate", "coleta", "chave"]


def monta_achados(bruto, itens, fontes):
    geos = {i["id"]: i for i in itens}
    soma = {}
    for a in bruto:   # o mesmo polígono/termo pode vir em várias feições: uma linha por chave
        soma.setdefault((a["id"], a["camada"], a["chave"], a["metodo"]), []).append(a)
    # o embargo achado pelo polígono não se repete pelo documento
    sai = []
    for (id_, cam, chave, metodo), lista in soma.items():
        if metodo != "polígono" and (id_, cam, chave, "polígono") in soma:
            soma_pol = soma[(id_, cam, chave, "polígono")][0]
            soma_pol.setdefault("extra", set()).add(metodo)
            continue
        if metodo == "raiz do CNPJ" and (id_, cam, chave, "CPF/CNPJ") in soma:
            continue
        a = dict(lista[0])
        a["_g"], a["area_ha"], a["fracao_item"], a["borda"], falhou = None, None, None, False, False
        if metodo == "polígono":
            falhou = any(x["wkb"] is None for x in lista)
            gs = [poligonal(shapely.from_wkb(x["wkb"])) for x in lista if x["wkb"] is not None]
            gs = [g for g in gs if g is not None]
            a["_g"] = unary_union(gs) if gs else None
            ha = hectares(a["_g"])
            total = geos[id_]["area_ha"] or 0
            if not falhou and ha < 0.01:
                continue
            a["area_ha"] = None if falhou else round(ha, 4)
            a["fracao_item"] = None if falhou or not total else round(min(ha / total, 1), 5)
            a["borda"] = not falhou and ha < 1 and ha < 0.005 * total
            if not falhou and (cam == "sigef" and ha < 0.01 * total or cam == "car_sobreposto" and ha < 0.1 * total):
                continue
        a["classe"], a["depois_2020_12_31"], a["depois_2008_07_22"] = classifica(a)
        if falhou or (a["borda"] and a["classe"] == "impedimento"):
            a["classe"] = "verificar"
        if falhou:
            a["detalhe"] = f"interseção não calculada (geometria defeituosa) · {a['detalhe']}"
        sai.append(a)
    for i in itens:   # a situação do CAR é um achado como os outros
        if i["car"] and i["tipo"] == "car" or i["status"]:
            sit = i["status"] or "não encontrado"
            a = {"id": i["id"], "camada": "car", "chave": f"{i['car']}:{sit}", "metodo": "código", "data": i["data_atualizacao_car"], "ano": None,
                 "situacao": sit, "detalhe": i["condicao"] or f"CAR fora da foto de {fontes['car']['dado_ate']}", "area_ha": None,
                 "fracao_item": None, "borda": False, "_g": None}
            a["classe"], a["depois_2020_12_31"], a["depois_2008_07_22"] = classifica(a)
            sai.append(a)
    for a in sai:
        f = fontes[a["camada"] if a["camada"] != "car_sobreposto" else "car"]
        a["fonte"], a["dado_ate"], a["coleta"] = f["nome"], f["dado_ate"], f["scrape_date"]
        if a.get("extra"):
            a["metodo"] = "polígono e " + ", ".join(sorted(a["extra"]))
    ordem = {"impedimento": 0, "verificar": 1, "contexto": 2}
    sai.sort(key=lambda a: (a["id"], ordem[a["classe"]], a["camada"], str(a["data"]), a["chave"], a["metodo"]))
    return sai


def uniao(achados, filtro):
    return round(hectares(unary_union(gs)), 4) if (gs := [a["_g"] for a in achados if a["_g"] is not None and filtro(a)]) else 0.0


def resumo(i, achados):
    n = lambda f: sum(1 for a in achados if f(a))
    emb = lambda a: a["camada"].startswith("embargo") and a["situacao"] in ("vigente", "na lista")
    des = lambda a: a["camada"] in ("prodes", "deter") and a["depois_2020_12_31"]
    sem_geo = i["geom"] is None
    u = lambda f: None if sem_geo else uniao(achados, f)
    cam = lambda *c: (lambda a: a["camada"] in c)
    imp = sorted({ROTULO[a["camada"]] for a in achados if a["classe"] == "impedimento"})
    ver = sorted({ROTULO[a["camada"]] for a in achados if a["classe"] == "verificar"})
    return {
        "id": i["id"], "tipo_entrada": i["tipo"], "car": i["car"], "cpf_cnpj": i["doc"], "produtor": i["produtor"],
        "resultado": "impedimento" if imp else "verificar" if ver else "sem geometria" if sem_geo and not i["doc"] else "nada encontrado",
        "impedimentos": "; ".join(imp), "a_verificar": "; ".join(ver),
        "status_car": i["status"], "condicao_car": i["condicao"], "id_municipio": i["id_municipio"], "municipio": i["municipio"], "uf": i["sigla_uf"],
        "area_ha": None if sem_geo else round(i["area_ha"], 4), "area_declarada_car_ha": i["area_car"],
        "embargos_no_poligono": None if sem_geo else n(lambda a: emb(a) and a["metodo"].startswith("polígono")),
        "embargo_ha": u(emb), "embargos_ponto": None if sem_geo else n(lambda a: emb(a) and a["metodo"] == "ponto"),
        "embargos_cpf_cnpj": n(lambda a: emb(a) and a["metodo"] in ("CPF/CNPJ", "raiz do CNPJ")) if i["doc"] else None,
        "autos_ibama": n(cam("auto_ibama")) if i["doc"] else None,
        "lista_suja": n(lambda a: a["camada"] == "lista_suja" and a["situacao"] == "na lista") if i["doc"] else None,
        "lista_suja_no_municipio": n(cam("lista_suja_mun")) if i["id_municipio"] else None,
        "desmat_depois_2020_ha": u(lambda a: des(a) and a["depois_2020_12_31"] == "sim"),
        "desmat_2020_a_confirmar_ha": u(lambda a: des(a) and a["depois_2020_12_31"] == "a confirmar"),
        "desmat_depois_2008_ha": u(lambda a: des(a) and a["depois_2008_07_22"] == "sim"),
        "desmat_2008_a_confirmar_ha": u(lambda a: des(a) and a["depois_2008_07_22"] == "a confirmar"),
        "prodes_depois_2020_ha": u(lambda a: a["camada"] == "prodes" and a["depois_2020_12_31"] == "sim"),
        "deter_depois_2020_ha": u(lambda a: a["camada"] == "deter" and a["depois_2020_12_31"] == "sim"),
        "ultimo_alerta": max((a["data"] for a in achados if des(a) and a["data"]), default=None),
        "ti_ha": u(cam("ti")), "uc_pi_ha": u(lambda a: a["camada"] == "uc" and a["situacao"].startswith("PI")),
        "uc_us_ha": u(lambda a: a["camada"] == "uc" and not a["situacao"].startswith("PI")),
        "floresta_publica_b_ha": u(lambda a: a["camada"] == "cnfp" and a["situacao"] == "TIPO B"),
        "floresta_publica_a_ha": u(lambda a: a["camada"] == "cnfp" and a["situacao"] != "TIPO B"),
        "assentamento_ha": u(cam("assentamento")), "sigef_ha": u(cam("sigef")),
    }


# ---------- saídas ----------
def sem_furo(p):
    """Parte o polígono por uma reta que passa no furo até não sobrar furo (o TRACES os recusa)."""
    if not p.interiors:
        return [p]
    x0, y0, x1, y1 = p.bounds
    fx0, _, fx1, _ = p.interiors[0].bounds
    xm = (fx0 + fx1) / 2
    sai = []
    for b in (box(x0 - 1, y0 - 1, xm, y1 + 1), box(xm, y0 - 1, x1 + 1, y1 + 1)):
        for q in shapely.get_parts(p.intersection(b)):
            if q.geom_type == "Polygon" and q.area > 0:
                sai += sem_furo(q)
    return sai


def anel_txt(anel):
    cs = [f"[{x:.6f},{y:.6f}]" for x, y in anel.coords]
    return "[" + ",".join(cs) + "]"


def traces(itens):
    feicoes, perdas = [], []
    for i in itens:
        if i["geom"] is None:
            continue
        # nunca o CPF/CNPJ no arquivo que vai à UE: o id desempatado de le_csv o traz
        lugar = i["car"] if i["tipo"] == "car" else i["id"]
        prop = {"ProductionPlace": "item" if so_doc(lugar) else lugar, "ProducerCountry": "BR"}
        if i["produtor"]:
            prop["ProducerName"] = i["produtor"]
        if i["ponto"]:
            p, area = i["ponto"]
            geos = [f'{{"type":"Point","coordinates":[{p.x:.6f},{p.y:.6f}]}}']
            prop["Area"] = area
        else:
            # 6 casas, e a precisão pode reabrir um furo ou fundir partes: parte de novo até estabilizar
            fila, polis = list(shapely.get_parts(i["geom"])), []
            for _ in range(4):
                nova = []
                for p in fila:
                    for q in sem_furo(p):
                        nova += [x for x in shapely.get_parts(shapely.set_precision(q, 1e-6)) if x.geom_type == "Polygon" and x.area > 0]
                fila = nova
                if all(not p.interiors for p in fila):
                    break
            polis = [p for p in fila if not p.interiors and p.is_valid and len(p.exterior.coords) >= 4 and hectares(p) >= 0.0001]
            feito = hectares(unary_union(polis)) if polis else 0
            if abs(feito - i["area_ha"]) > max(0.01, 0.001 * i["area_ha"]):
                perdas.append({"id": i["id"], "area_ha": round(i["area_ha"], 4), "area_traces_ha": round(feito, 4)})
            geos = [f'{{"type":"Polygon","coordinates":[{anel_txt(shapely.geometry.polygon.orient(p).exterior)}]}}' for p in polis]
        pj = json.dumps(prop, ensure_ascii=False)
        feicoes += [f'{{"type":"Feature","properties":{pj},"geometry":{g}}}' for g in geos]
    partes, tam = [[]], 0
    for f in feicoes:
        b = len(f.encode()) + 2
        if tam + b > MAX_TRACES and partes[-1]:
            partes.append([])
            tam = 0
        partes[-1].append(f)
        tam += b
    return ['{"type":"FeatureCollection","features":[\n' + ",\n".join(p) + "\n]}\n" for p in partes if p], perdas


def seguro(v):
    """Texto de fonte pública ou do cliente que começa com = + - @ seria fórmula no Excel."""
    return "'" + v if isinstance(v, str) and v[:1] in "=+-@\t\r" else v


def grava_csv(p, linhas, campos):
    with p.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(campos)
        for l in linhas:
            w.writerow(["sim" if l.get(c) is True else "não" if l.get(c) is False else "" if l.get(c) is None else seguro(l[c]) for c in campos])


def le_saida(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def confere(anterior):
    """O manifesto da checagem anterior, se as saídas dela ainda batem com ele."""
    man = json.loads((anterior / "manifesto.json").read_text())
    for nome in ("achados.csv", "imoveis.csv"):
        if sha(anterior / nome) != man["saidas"][nome]["sha256"]:
            sys.exit(f"{anterior / nome} foi alterado depois da checagem (sha256 não bate com o manifesto)")
    return man


def compara(anterior, achados, itens):
    """O que é novo desde a checagem anterior, pela chave (item, camada, chave do achado)."""
    antes = {}
    for a in le_saida(anterior / "achados.csv"):
        antes[(a["id"].lstrip("'"), a["camada"], a["chave"].lstrip("'"))] = a
    ids = {i["id"].lstrip("'") for i in le_saida(anterior / "imoveis.csv")}
    agora = {}
    for a in achados:
        agora[(a["id"].lstrip("'"), a["camada"], a["chave"].lstrip("'"))] = a
    nov = []
    for k, a in agora.items():
        if k not in antes:
            nov.append({**a, "novidade": "achado novo" if k[0] in ids else "item novo na lista"})
        elif (a["classe"], a["situacao"] or "") != (antes[k]["classe"], antes[k]["situacao"].lstrip("'")):
            nov.append({**a, "novidade": f"mudou: {antes[k]['situacao']} ({antes[k]['classe']}) → {a['situacao']} ({a['classe']})"})
    ids_agora = {i["id"].lstrip("'") for i in itens}
    nov += [{**a, "novidade": "saiu da fonte"} for k, a in antes.items() if k not in agora and k[0] in ids_agora]
    return nov


def novidade_forte(a):
    return a["novidade"] != "saiu da fonte" and a["classe"] != "contexto"


CSS = """body{font:14px/1.45 -apple-system,"Segoe UI",Arial,sans-serif;color:#1b1b1b;max-width:1000px;margin:24px auto;padding:0 20px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:17px;margin:28px 0 6px;border-bottom:1px solid #999;padding-bottom:3px}h3{font-size:14px;margin:18px 0 4px;overflow-wrap:anywhere}
table{border-collapse:collapse;width:100%;font-size:12px;margin:6px 0}th,td{border:1px solid #ccc;padding:3px 6px;text-align:left;vertical-align:top;overflow-wrap:break-word}
th{background:#eee}.n{text-align:right;white-space:nowrap}.d,td.impedimento,td.verificar{white-space:nowrap}.impedimento{color:#9b1c1c;font-weight:600}.verificar{color:#7a4d00;font-weight:600}.contexto{color:#555}
.k{display:flex;gap:24px;flex-wrap:wrap}.k b{font-size:22px;display:block}code{font-size:11px;overflow-wrap:anywhere}.nota{color:#444;font-size:12px}
section{break-inside:auto}h3{break-after:avoid}tr{break-inside:avoid}thead{display:table-header-group}
@media print{body{margin:0;max-width:none;padding:0}@page{size:A4;margin:15mm}}"""


def num(v, casas=2):
    return "—" if v is None else f"{v:,.{casas}f}".replace(",", "·").replace(".", ",").replace("·", ".")


def dia(v):
    return "—" if not v else v.strftime("%d/%m/%Y") if hasattr(v, "strftime") else str(v)


def relatorio(res, achados, fontes, man, ruins, nov, man_ant, perdas):
    e = lambda v: html.escape("—" if v is None or v == "" else str(v))
    cont = {k: sum(1 for r in res if r["resultado"] == k) for k in ("impedimento", "verificar", "nada encontrado", "sem geometria")}
    por = {}
    for a in achados:
        p = por.setdefault(a["camada"], {"impedimento": [0, set()], "verificar": [0, set()], "contexto": [0, set()]})
        p[a["classe"]][0] += 1
        p[a["classe"]][1].add(a["id"])
    h = [f"<!doctype html><html lang='pt-BR'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Checagem de carteira</title><style>{CSS}</style>",
         f"<h1>Checagem de carteira</h1><div class='nota'>Gerada em {e(man['gerado_em'])} · {len(res)} itens · entrada <code>{e(man['entrada']['arquivo'])}</code> (sha256 <code>{man['entrada']['sha256']}</code>)</div>",
         "<h2>Resumo</h2><div class='k'>" + "".join(f"<div><b>{v}</b>{k}</div>" for k, v in cont.items() if v) + "</div>",
         "<table><thead><tr><th>Camada<th>Impedimento<th>A verificar<th>Contexto</tr></thead>"]
    for c in ROTULO:
        if c in por:
            h.append(f"<tr><td>{e(ROTULO[c])}" + "".join(f"<td class=n>{por[c][k][0]} em {len(por[c][k][1])} itens" for k in por[c]))
    h.append("</table><p class='nota'>“Impedimento”: a camada pública aponta restrição direta sobre o item. “A verificar”: a data ou o lugar não permite afirmar, ou a restrição depende do caso. "
             "“Nada encontrado” vale só para as camadas e datas da tabela de fontes. Esta triagem não é parecer jurídico nem substitui a conferência na fonte.</p>")
    if ruins:
        h.append("<h2>Linhas da entrada não lidas</h2><table><thead><tr><th>Linha<th>Valor<th>Motivo</tr></thead>" +
                 "".join(f"<tr><td>{r['linha']}<td>{e(r['valor'])}<td>{e(r['motivo'])}" for r in ruins) + "</table>")
    if nov is not None:
        mudou = [n for n, f in fontes.items() if (f["dado_ate"], f["updated_at"]) != (man_ant["fontes"].get(n, {}).get("dado_ate"), man_ant["fontes"].get(n, {}).get("updated_at"))]
        fortes = [a for a in nov if novidade_forte(a)]
        h.append(f"<h2>Novidades desde {e(man_ant['gerado_em'])}</h2><p class='nota'>Fontes atualizadas no período: {e('; '.join(fontes[m]['nome'] for m in mudou) or 'nenhuma — não há como haver achado novo nas camadas')}. "
                 f"{len(nov) - len(fortes)} mudanças de contexto ou saídas estão em novidades.csv.</p>")
        h.append("<table><thead><tr><th>Item<th>Novidade<th>Camada<th>Data<th>Área (ha)<th>Detalhe</tr></thead>" + "".join(
            f"<tr><td>{e(a['id'])}<td class={a['classe']}>{e(a['novidade'])}<td>{e(ROTULO[a['camada']])}<td class=d>{dia(a['data'])}<td class=n>{num(a['area_ha'])}<td>{e(a['detalhe'])}" for a in fortes) + "</table>"
            if fortes else "<p>Nenhum impedimento ou item a verificar novo.</p>")
    h.append("<h2>Itens</h2><table><thead><tr><th>Item<th>Município<th>Área (ha)<th>Resultado<th>Motivos</tr></thead>" + "".join(
        f"<tr><td>{e(r['id'])}<td>{e(r['municipio'])}{'/' + e(r['uf']) if r['uf'] else ''}<td class=n>{num(r['area_ha'])}<td class='{r['resultado'].split()[0]}'>{e(r['resultado'])}<td>{e('; '.join(x for x in (r['impedimentos'], r['a_verificar'] and 'a verificar: ' + r['a_verificar']) if x))}" for r in res) + "</table>")
    h.append("<h2>Achados por item</h2>")
    por_id = {}
    for a in achados:
        if a["classe"] != "contexto":
            por_id.setdefault(a["id"], []).append(a)
    for r in res:
        if not (la := por_id.get(r["id"])):
            continue
        h.append(f"<section><h3>{e(r['id'])}</h3><div class='nota'>CAR {e(r['status_car'])} · {e(r['condicao_car'])} · {num(r['area_ha'])} ha · desmatamento depois de 31/12/2020: {num(r['desmat_depois_2020_ha'])} ha "
                 f"(a confirmar: {num(r['desmat_2020_a_confirmar_ha'])} ha) · depois de 22/07/2008: {num(r['desmat_depois_2008_ha'])} ha (a confirmar: {num(r['desmat_2008_a_confirmar_ha'])} ha)</div>"
                 "<table><thead><tr><th>Classe<th>Camada<th>Data<th>Área (ha)<th>Depois de 31/12/2020<th>Depois de 22/07/2008<th>Como casou<th>Detalhe<th>Fonte e data do dado</tr></thead>")
        for a in la[:40]:
            h.append(f"<tr><td class={a['classe']}>{a['classe']}{' (borda)' if a['borda'] else ''}<td>{e(ROTULO[a['camada']])}: {e(a['situacao'])}<td class=d>{dia(a['data'])}<td class=n>{num(a['area_ha'])}"
                     f"<td>{e(a['depois_2020_12_31'])}<td>{e(a['depois_2008_07_22'])}<td>{e(a['metodo'])}<td>{e(a['detalhe'])}<td>{e(a['fonte'])}, dado até {e(a['dado_ate'])}, coleta {e(a['coleta'])}")
        h.append("</table>" + (f"<p class='nota'>Mais {len(la) - 40} achados em achados.csv.</p>" if len(la) > 40 else "") + "</section>")
    h.append("<h2>Fontes</h2><table><thead><tr><th>Fonte<th>Tabela no espelho<th>Dado até<th>Coleta (catálogo)<th>Atualizada no espelho<th>Versão</tr></thead>" + "".join(
        f"<tr><td>{e(f['nome'])}<td><code>{e(f['tabela'])}</code><td>{e(f['dado_ate'])}<td>{e(f['scrape_date'])}<td>{e(f['updated_at'])}<td>{e(f['versao'])}" for f in fontes.values()) + "</table>")
    h.append("""<h2>Limites</h2><ul class='nota'>
<li>O PRODES e o DETER registram quando o corte foi visto, não quando ocorreu; “a confirmar” marca o que pode ser anterior à data de referência.</li>
<li>O PRODES registra supressão de vegetação nativa. Nem toda ela é “floresta” na definição da EUDR, e pode ter sido autorizada (a autorização não está nas camadas). O DETER não cobre Mata Atlântica, Caatinga e Pampa.</li>
<li>O CAR é autodeclarado, os imóveis se sobrepõem e a foto tem a data da tabela de fontes. A malha de unidades de conservação vai até 2019; as novas só aparecem no CNFP.</li>
<li>Embargo e auto achados por CPF/CNPJ podem ser de outra área. A Lista Suja no município não diz respeito ao imóvel.</li>
<li>O CNFP não separa título válido dentro da gleba pública; a sobreposição a assentamento e a parcela do SIGEF é contexto.</li></ul>""")
    if perdas:
        h.append("<p class='nota'>No arquivo do TRACES, a área difere da do item em: " + e("; ".join(p["id"] for p in perdas)) + ".</p>")
    h.append("<p class='nota'>Este arquivo contém dados pessoais e de clientes: guarde e descarte como tal.</p></html>")
    return "\n".join(h)


# ---------- principal ----------
def main():
    ap = argparse.ArgumentParser(description="Checagem de carteira contra camadas públicas")
    ap.add_argument("entrada", type=Path)
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--desde", type=Path, help="pasta de uma checagem anterior: lista só o que é novo")
    arg = ap.parse_args()
    t0 = time.time()
    entrada, saida = arg.entrada.expanduser(), arg.saida.expanduser()
    if not entrada.is_file():
        sys.exit(f"não achei {entrada}")
    if saida.exists() and any(saida.iterdir()):
        sys.exit(f"{saida} já tem conteúdo: use outra pasta")
    if arg.desde and not (arg.desde.expanduser() / "manifesto.json").exists():
        sys.exit(f"{arg.desde} não é a saída de uma checagem (falta manifesto.json)")
    man_ant = confere(arg.desde.expanduser()) if arg.desde else None
    quem = saida.absolute()
    while not quem.exists():
        quem = quem.parent
    raiz = subprocess.run(["git", "-C", str(quem), "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True)
    if raiz.stdout.strip() == "true" and subprocess.run(["git", "-C", str(quem), "check-ignore", "-q", str(saida.absolute())]).returncode:
        sys.exit(f"{saida} está dentro de um repositório git e não é ignorada: a saída tem dado pessoal, use outra pasta")

    ruins = []
    ext = entrada.suffix.lower()
    with Beelink() as bee:
        if ext in (".csv", ".txt"):
            itens, ruins = le_csv(entrada)
        elif ext in (".geojson", ".json"):
            itens = le_geojson(entrada, ruins)
        elif ext == ".kml":
            itens = le_kml(entrada, ruins)
        elif ext in (".shp", ".zip"):
            itens = le_shp(entrada, ruins, bee)
        else:
            sys.exit(f"formato {ext} não aceito (CSV, GeoJSON, KML, SHP ou ZIP de SHP)")
        if not itens:
            sys.exit("nenhum item válido na entrada")
        print(f"{len(itens)} itens, {len(ruins)} linhas não lidas")
        pl.DataFrame({"id": [i["id"] for i in itens], "tipo": [i["tipo"] for i in itens], "car": [i["car"] for i in itens],
                      "doc": [i["doc"] for i in itens], "wkb": [shapely.to_wkb(i["geom"]) if i["geom"] is not None else None for i in itens]},
                     schema={"id": pl.String, "tipo": pl.String, "car": pl.String, "doc": pl.String, "wkb": pl.Binary}
                     ).write_parquet(bee.local / "itens.parquet")
        bee.sobe(bee.local / "itens.parquet", "itens.parquet")
        bee.roda_sql("cruzamento", sql_cruza(bee.dir))
        resolvido = {r["id"]: r for r in bee.baixa("resolvido").to_dicts()}
        bruto = bee.baixa("achados").to_dicts()
        fontes = {f["camada"]: {**f, "nome": FONTES[f["camada"]][1]} for f in bee.baixa("fontes").to_dicts()}
        tempos = bee.tempos

    # o beelink já está limpo; daqui em diante é só local
    for i in itens:
        r = resolvido[i["id"]]
        for c in ("status", "condicao", "id_municipio", "municipio", "sigla_uf", "area_car", "data_extracao", "data_atualizacao_car"):
            i[c] = r[c]
        if i["geom"] is None and r["wkb"] is not None:
            i["geom"] = poligonal(shapely.from_wkb(r["wkb"]))
        i["area_ha"] = hectares(i["geom"])
    achados = monta_achados(bruto, itens, fontes)
    por_id = {}
    for a in achados:
        por_id.setdefault(a["id"], []).append(a)
    res = [resumo(i, por_id.get(i["id"], [])) for i in itens]

    saida.mkdir(parents=True, exist_ok=True)
    saida.chmod(0o700)
    grava_csv(saida / "imoveis.csv", res, list(res[0]))
    grava_csv(saida / "achados.csv", achados, CAMPOS)
    fc = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {c: str(a[c]) if isinstance(a.get(c), date) else a.get(c) for c in CAMPOS},
         "geometry": mapping(shapely.set_precision(a["_g"], 1e-7))} for a in achados if a["_g"] is not None]}
    (saida / "intersecoes.geojson").write_text(json.dumps(fc, ensure_ascii=False), "utf-8")
    partes, perdas = traces(itens)
    for n, p in enumerate(partes, 1):
        (saida / (f"traces_{n}.geojson" if len(partes) > 1 else "traces.geojson")).write_text(p, "utf-8")
    nov = None
    if arg.desde:
        nov = compara(arg.desde.expanduser(), achados, itens)
        grava_csv(saida / "novidades.csv", nov, ["novidade"] + CAMPOS)

    aqui = Path(__file__).resolve()
    git = lambda *a: subprocess.run(["git", "-C", str(aqui.parent), *a], capture_output=True, text=True).stdout.strip()
    man = {
        "gerado_em": datetime.now().astimezone().isoformat(timespec="seconds"),
        "entrada": {"arquivo": entrada.name, "sha256": sha(entrada), "bytes": entrada.stat().st_size, "itens": len(itens), "nao_lidas": ruins},
        "script": {"arquivo": aqui.name, "sha256": sha(aqui), "commit": git("rev-parse", "HEAD"),
                   "alterado_desde_o_commit": bool(git("status", "--porcelain", "--", aqui.name))},
        "cortes": {"eudr": str(EUDR), "codigo_florestal": str(CODIGO), "area_minima_ha": 0.01},
        "traces": {"especificacao": "EUDR GeoJSON File Description (UE), página atualizada em 2026-08-17, conferida em 2026-12-01",
                   "tipo": "Type I", "area_divergente": perdas},
        "fontes": fontes, "segundos_beelink": tempos,
        "desde": {"pasta": str(arg.desde), "manifesto_sha256": sha(arg.desde.expanduser() / "manifesto.json")} if arg.desde else None,
    }
    if entrada.suffix.lower() == ".shp":   # a prova cobre também os irmãos do .shp
        man["entrada"]["irmaos"] = {q.name: sha(q) for q in sorted(entrada.parent.glob(entrada.stem + ".*")) if q.is_file()}
    (saida / "relatorio.html").write_text(relatorio(res, achados, fontes, man, ruins, nov, man_ant, perdas), "utf-8")
    man["segundos_total"] = round(time.time() - t0, 1)
    man["saidas"] = {p.name: {"sha256": sha(p), "bytes": p.stat().st_size} for p in sorted(saida.iterdir()) if p.is_file()}
    txt = json.dumps(man, ensure_ascii=False, indent=1, default=str)
    (saida / "manifesto.json").write_text(txt, "utf-8")
    (saida / "manifesto.json.sha256").write_text(f"{sha(saida / 'manifesto.json')}  manifesto.json\n")

    # ---------- conferências ----------
    so = [a for a in achados if a["classe"] != "contexto"]
    pl.Config.set_tbl_rows(60)
    print(pl.DataFrame({"camada": [a["camada"] for a in achados], "classe": [a["classe"] for a in achados], "id": [a["id"] for a in achados]},
                       schema={"camada": pl.String, "classe": pl.String, "id": pl.String})
          .group_by("camada", "classe").agg(achados=pl.len(), itens=pl.col("id").n_unique()).sort("camada", "classe"))
    print(f"{sum(r['resultado'] == 'impedimento' for r in res)} itens com impedimento · {len(so)} achados fora do contexto · {man['segundos_total']} s no total")
    if nov is not None:
        print(f"novidades: {len(nov)} ({sum(map(novidade_forte, nov))} fora do contexto)")
    print(f"{saida}/relatorio.html · sha256 do manifesto: {sha(saida / 'manifesto.json')}")


if __name__ == "__main__":
    main()
