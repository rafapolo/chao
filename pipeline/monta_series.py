"""O download em lote: site/series/, com um CSV por assunto (município × ano), o dicionário das
colunas e a página que os lista. Chamado por monta_pagina.py, com os mesmos números dos blocos.

CSV em gzip (.csv.gz), `;` entre as colunas, ponto decimal, UTF-8. Abertos, os arquivos somam
93 MB; em gzip, 20,7 MB (o orçamento é 30 MB), metade na produtividade. O gzip sai sem data, para o mesmo dado dar os
mesmos bytes."""
import html
import json
import re

import numpy as np
import polars as pl

import series_seguro as seg

# arquivo -> (título, fonte, armadilha)
ARQ = {
    "produtividade": ("Produtividade sem tendência", "IBGE, PAM",
                      "Nas temporárias, quantidade ÷ área plantada, de 1988 em diante; nas permanentes, ÷ colhida. Ano com menos de 10 ha não entra. "
                      "Antes de o município existir, vale o território comparável (AMC). A tendência dos últimos anos muda quando entra ano novo."),
    "risco": ("Risco do município", "IBGE, BCB (Proagro), INPE, SISAM, S2iD",
              "Sem valor não é risco zero. Cada componente tem o próprio período. A nota é posição entre os municípios, não probabilidade."),
    # SEEG e Trase ficam só no mapa: a licença não deixa redistribuir sem falar com eles (docs/licencas.md)
    "mercado": ("Exportação", "Comex Stat", "O Comex é a sede fiscal da empresa, não o município que produz."),
    "gente": ("Trabalho e famílias", "RAIS, CAGED, CadÚnico, CGU, IBGE, MTE",
              "A RAIS não vê o emprego informal. Seguro-Defeso só com 5 ou mais pescadores. Na Lista Suja (le_), ausência é não ter caso na lista desde 2020, não zero histórico."),
    "censo_agro": ("Censo Agropecuário 2017", "IBGE", "Onde há 1 ou 2 informantes o IBGE não publica (X): sem valor, não zero."),
    "imovel": ("Imóvel (CAR)", "SFB (SICAR), INPE, MapBiomas, INCRA, SEMAS-PA",
               "CAR é autodeclarado e se sobrepõe. Sem as medidas de crédito e de perda no Proagro, que ficam só no mapa."),
    "economia": ("PIB dos municípios", "IBGE", "R$ correntes; o setor só vai até 2021."),
    "clima": ("Clima", "SISAM (INPE)", "Modelo, não pluviômetro: serve para comparar um ano com outro. Vai de 2000 a 2019."),
    "desmatamento": ("Desmatamento", "PRODES (INPE)", "km². Ano sem linha ou sem valor: nenhum polígono. O incremento começa em 2002 (2001 é artefato)."),
    "fogo": ("Focos de calor", "INPE, satélite de referência", "Foco não é área queimada. O último ano está incompleto."),
    "garantia_safra": ("Garantia-Safra", "Portal da Transparência (CGU)", "Pelo ano do pagamento; R$ correntes."),
}
MANUAL = {
    ("produtividade", "lavoura"): ("Lavoura (nome do mapa)", ""),
    ("produtividade", "rendimento"): ("Quantidade ÷ área", "kg/ha (mil frutos: frutos/ha)"),
    ("produtividade", "tendencia"): ("Tendência local (LOWESS robusto, janela de ±10 anos)", "kg/ha (mil frutos: frutos/ha)"),
    ("produtividade", "desvio"): ("Rendimento ÷ tendência − 1", "%"),
    ("produtividade", "perda"): ("1 se o desvio é de −30% ou menos", "0 ou 1"),
    ("risco", "rk"): ("Índice de risco: média ponderada dos componentes com dado", "0–100"),
    ("economia", "pib"): ("PIB", "R$"), ("economia", "va"): ("Valor adicionado total", "R$"),
    ("economia", "va_agro"): ("Valor adicionado da agropecuária", "R$"),
    ("clima", "chuva_mm"): ("Chuva no ano", "mm"), ("clima", "temp_media"): ("Temperatura média", "°C"),
    ("clima", "temp_max"): ("Temperatura da tarde", "°C"), ("clima", "dias_sem_chuva"): ("Dias com menos de 1 mm", "dias"),
    ("desmatamento", "incremento"): ("Desmatado no ano PRODES (ago–jul)", "km²"), ("desmatamento", "acumulado"): ("Desmatado acumulado", "km²"),
    ("fogo", "focos"): ("Focos no ano", "focos"),
    ("garantia_safra", "agricultores"): ("Agricultores pagos", "agricultores"), ("garantia_safra", "valor"): ("Pago no ano", "R$"),
    ("censo_agro", "ce_area"): ("Área dos estabelecimentos", "ha"), ("censo_agro", "ce_efam"): ("Estabelecimentos da agricultura familiar", "estabelecimentos"),
}
MANUAL.update({("censo_agro", "ce_" + k): (f"% de produtores: {n}", "%") for k, n in [
    ("arre", "arrendatário"), ("parc", "parceiro"), ("como", "comodatário"), ("ocup", "ocupante"), ("asse", "assentado sem título"), ("sem", "sem área")]})
MANUAL.update({("censo_agro", "ce_" + k): (f"% com orientação técnica de: {n}", "%") for k, n in [
    ("ogov", "governo"), ("oprop", "própria"), ("ocoop", "cooperativa"), ("ointeg", "empresa integradora")]})
for k, nome, peso, per, un, como, aus in seg.COMPONENTES:
    MANUAL[("risco", "rk_" + k)] = (f"Nota: {nome.lower()} (peso {peso}, {per}; {aus})", "0–100")
    MANUAL[("risco", "rv_" + k)] = (f"Valor por trás da nota: {como} ({per}), em milésimos", "milésimos de " + un)


def medidas(tpl):
    """As medidas de SERIES no template: chave -> (nome, unidade)."""
    return {m[0]: (m[1], m[2]) for m in re.findall(r"\['(\w+)', '([^']+)', '([^']*)'\]", tpl[tpl.index("const SERIES = {"):])}


def larga(series, ids):
    """[(coluna, m, ano, valor)] -> uma linha por município × ano."""
    out = None
    for chave, m, ano, v in series:
        d = pl.DataFrame({"m": np.asarray(m, dtype=np.int32), "ano": np.asarray(ano, dtype=np.int32), chave: np.asarray(v, dtype=float)})
        # inteiro sai sem ".0"
        d = d.with_columns(pl.col(chave).fill_nan(None))
        if d[chave].drop_nulls().is_empty() or (d[chave] % 1 == 0).all():
            d = d.with_columns(pl.col(chave).cast(pl.Int64))
        out = d if out is None else out.join(d, on=["m", "ano"], how="full", coalesce=True)
    cols = [c for c in out.columns if c not in ("m", "ano")]
    return (out.sort("m", "ano").with_columns(pl.Series("id_municipio", [ids[m] for m in out.sort("m", "ano")["m"]]))
            .select("id_municipio", "ano", *cols))


def escreve(web, tpl, ids, nomes, ufs, grupos, pdv, nome_item):
    dire = web / "series"
    dire.mkdir(exist_ok=True)
    med = medidas(tpl)
    tabelas = {"produtividade": pdv.select(
        "id_municipio", "ano", pl.col("item").replace_strict(nome_item).alias("lavoura"),
        pl.Series("rendimento", seg.signif(pdv["rend"].to_numpy() * 1000, 4)).round(0).cast(pl.Int64),
        pl.Series("tendencia", seg.signif(pdv["tend"].to_numpy() * 1000, 4)).round(0).cast(pl.Int64),
        "desvio", (pl.col("desvio") <= seg.LIMIAR).cast(pl.Int8).alias("perda"))}
    tabelas.update({k: larga(v, ids) for k, v in grupos.items()})
    assert set(tabelas) == set(ARQ)
    linhas, tam, aberto = [], {}, 0
    feitos = {"dicionario.csv", "municipios.csv", "index.html"}
    for k in ARQ:
        t, (titulo, fonte, armad) = tabelas[k], ARQ[k]
        cols = t.columns[2:] if k != "produtividade" else t.columns[3:]
        if k == "produtividade":
            linhas.append((f"{k}.csv.gz", "lavoura", *MANUAL[(k, "lavoura")], "", fonte, ""))
        for c in cols:
            nome, un = MANUAL.get((k, c)) or med[c]   # KeyError = coluna sem descrição: ponha em MANUAL
            x = t.filter(pl.col(c).is_not_null())["ano"]
            linhas.append((f"{k}.csv.gz", c, nome, un, f"{x.min()}–{x.max()}", fonte, armad))
        arq = dire / f"{k}.csv.gz"
        feitos.add(arq.name)
        aberto += seg.escreve_csv(t, arq, True)
        tam[k] = (arq.stat().st_size, t.height)
    dic = pl.DataFrame(linhas, schema=["arquivo", "coluna", "descricao", "unidade", "periodo", "fonte", "armadilha"], orient="row")
    dic.write_csv(dire / "dicionario.csv", separator=";")
    pl.DataFrame({"id_municipio": ids, "municipio": nomes, "uf": ufs}).write_csv(dire / "municipios.csv", separator=";")
    for velho in dire.iterdir():
        if velho.name not in feitos:
            velho.unlink()
    total = sum(b for b, _ in tam.values())
    mb = lambda b: f"{b / 1e6:.1f}".replace(".", ",") + " MB"
    milhar = lambda n: f"{n:,}".replace(",", ".")
    lis = "".join(f'<li><a href="{k}.csv.gz" download><b>{html.escape(t)}</b></a> <small>{mb(tam[k][0])} · {milhar(tam[k][1])} linhas</small>'
                  f"<br><small>{html.escape(f)}. {html.escape(a)}</small></li>" for k, (t, f, a) in ARQ.items())
    esq = json.dumps({"@context": "https://schema.org", "@type": "Dataset", "name": "Chão: séries município × ano", "inLanguage": "pt-BR",
                      "description": "Séries por município e ano do mapa Chão, em CSV, com dicionário das colunas.",
                      "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": f"https://rodado.xyz/plataformas/chao/series/{k}.csv.gz"} for k in ARQ]},
                     ensure_ascii=False)
    pesos = "".join(f"<li><b>{html.escape(n)}</b>, peso {p} ({html.escape(per)}): {html.escape(como)}. {html.escape(aus[0].upper() + aus[1:])}.</li>"
                    for _, n, p, per, _, como, aus in seg.COMPONENTES)
    (dire / "index.html").write_text(f'''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Séries do campo brasileiro em CSV, por município e ano</title>
<meta name="description" content="Produtividade sem tendência, risco, exportação, clima, desmatamento e mais, por município e ano, em CSV com dicionário.">
<link rel="canonical" href="https://rodado.xyz/plataformas/chao/series/">
<link rel="icon" type="image/svg+xml" href="../favicon.svg"><link rel="stylesheet" href="../cultura/c.css">
<script type="application/ld+json">{esq}</script></head><body style="--cor:#d9702e">
<header class="topo"><div class="w"><a href="../" class="marca"><svg class="logo" viewBox="0 0 32 32" width="26" height="26" aria-hidden="true"><rect width="32" height="32" rx="7" fill="#121211"/><path d="M16 27.5V14.5" stroke="#c3c2b7" stroke-width="2.4" stroke-linecap="round"/><path d="M16 16c0-6.2 3.6-9.8 10.2-9.8 0 6.4-3.7 9.8-10.2 9.8z" fill="#b9a43f"/><path d="M16 20.5c0-5.2-3-8.3-8.8-8.3 0 5.2 3.1 8.3 8.8 8.3z" fill="#26bf9e"/></svg><b>Chão</b></a><a href="../cultura/">Todas as culturas</a></div></header>
<main><div class="w"><nav class="mig" aria-label="Caminho"><a href="../">Chão</a> › Séries em CSV</nav>
<h1>Séries por município e ano, em CSV</h1>
<p class="lead">Os números do mapa, um arquivo por assunto: {mb(total)} comprimidos ({mb(aberto)} abertos). Ponto e vírgula entre as colunas, ponto decimal, UTF-8, em gzip. O <a href="dicionario.csv" download>dicionário das colunas</a> traz unidade, período, fonte e armadilha de cada uma; <a href="municipios.csv" download>municipios.csv</a> liga o código do IBGE ao nome.</p>
<p>Os valores têm 3 algarismos, a precisão do mapa (4 na produtividade e no clima). Nenhum dado de crédito rural entra aqui.</p>
<ul>{lis}</ul>
<h2>Produtividade sem tendência</h2>
<p>O rendimento de cada lavoura em cada município, dividido pela tendência: uma regressão local robusta (LOWESS, janela de ±{seg.H} anos, peso tricúbico, 2 rodadas de pesos bicúbicos), para a melhora da técnica não esconder a perda nem a perda puxar a tendência. <b>Ano de perda</b>: {abs(seg.LIMIAR)}% ou mais abaixo. Precisa de {seg.N_MIN} anos com {seg.AREA_MIN} ha ou mais. Lavoura plantada e não colhida conta como rendimento zero.</p>
<h2>Risco do município</h2>
<p>Cada componente vira uma nota de 0 a 100 (a posição do município entre os do país), e o índice é a média ponderada dos que têm dado, com {seg.COMP_MIN} componentes e {seg.PESO_MIN}% do peso no mínimo. É uma ordem entre municípios, não uma probabilidade, e os pesos são uma escolha, que se pode refazer com as colunas.</p>
<ul>{pesos}</ul></div></main>
<footer><div class="w">Chão: o campo brasileiro, município a município. <a href="../">Abrir o mapa interativo</a>.</div></footer>
</body></html>
''')
    for k, (b, n) in tam.items():
        print(f"    {k:15s} {n:9,} linhas  {b / 1e6:5.2f} MB".replace(",", "."))
    print(f"    total {total / 1e6:.1f} MB em gzip, {aberto / 1e6:.0f} MB abertos")
