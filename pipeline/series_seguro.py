"""Produtividade sem tendência, risco do município e o download em lote, para monta_pagina.py.

Produtividade (município × lavoura × ano, PAM):
  - rendimento = quantidade ÷ área. Nas temporárias a área é a PLANTADA, de 1988 em diante
    (a PAM só a pergunta desde 1988): a lavoura abandonada conta como perda, e misturar a
    colhida de antes poria um degrau falso em 1988. Área plantada com colhida e quantidade
    vazias ou zero é perda total (rendimento 0). Nas permanentes é a colhida, com DESDE_Q.
  - ano com menos de AREA_MIN ha não entra (a PAM arredonda a tonelada).
  - ano em que o território comparável (AMC) está incompleto: Σ quantidade ÷ Σ área do grupo,
    para cada membro que planta a lavoura depois; como o `porAMC` da página.
  - tendência: regressão local linear robusta (LOWESS, Cleveland 1979), janela de ±H anos com
    peso tricúbico e 2 rodadas de pesos bicúbicos (6·mediana|resíduo|), para o ano de perda não
    puxar a própria tendência. Exige N_MIN anos na série e 8 na janela.
  - desvio (%) = rendimento ÷ tendência − 1; perda = desvio ≤ LIMIAR.

Risco: nota 0–100 por componente e média ponderada dos que têm dado. Privacidade: entram só a
soma de perdas do Proagro que a ficha já mostra (município × evento × safra com 5 ou mais, lida
do código log publicado), e dado aberto do IBGE, do INPE e da Defesa Civil. NADA do crédito
(credito_*): a diferença ci_ops − Σcr_n do bloco credrs revela combinações cortadas em 23.770
município × safra, e o corte está em decisão. Por isso a concentração do crédito ficou fora.
"""
import gzip

import numpy as np
import polars as pl

from culturas_meta import DESDE_Q

ANO_T, AREA_MIN, N_MIN, H, LIMIAR = 1988, 10, 15, 10, -30
SERIES_MIN = 100   # lavoura com menos séries que isso não entra

# chave, nome, peso, período, unidade, como se lê, regra da ausência
COMPONENTES = [
    ("proagro", "Perda no Proagro", 30, "safras 2014–2025", "% da lavoura temporária por ano",
     "área com perda comprovada ÷ área plantada das lavouras temporárias de 2016 a 2025 (a segurada não é pública; antes de 2016 o Proagro quase não tem célula)",
     "sem célula publicada (menos de 5 perdas, ou sem Proagro): fica sem nota, não com zero"),
    ("seca", "Anos secos", 25, "2000–2019", "% dos anos",
     "anos com chuva abaixo de 80% da média do próprio município (SISAM, modelo); não vê a seca de 2020 em diante",
     "o SISAM cobre todos os municípios"),
    ("desm", "Desmatamento", 15, "2021–2025", "% do município por ano",
     "incremento do PRODES por ano ÷ área do município",
     "sem polígono no ano é zero medido: o PRODES cobre todos os biomas"),
    ("des", "Desastres (S2iD)", 15, "retrato de 2026", "reconhecimentos vigentes",
     "reconhecimentos da Defesa Civil (S2iD) ainda vigentes; a fonte não guarda os anos anteriores",
     "sem reconhecimento vigente: fica sem nota, não com zero, porque depende de o município pedir; quem tem fica acima dos que não têm"),
    ("fogo", "Focos de calor", 15, "2021–2025", "focos por 1.000 km² por ano",
     "focos do satélite de referência do INPE",
     "sem foco é zero medido: o satélite cobre o país"),
]
assert sum(c[2] for c in COMPONENTES) == 100
COMP_MIN, PESO_MIN = 3, 55


def lowess(Y, h=H, rodadas=2):
    """Y: séries × anos, com NaN. Devolve a tendência, no mesmo formato."""
    t = np.arange(Y.shape[1], dtype=float)
    tem = np.isfinite(Y)
    y0 = np.where(tem, Y, 0.0)
    rob = tem.astype(float)
    for rodada in range(rodadas + 1):
        fit = np.full(Y.shape, np.nan)
        for k in range(Y.shape[1]):
            x = t - k
            nucleo = np.clip(1 - (np.abs(x) / (h + 1)) ** 3, 0, None) ** 3
            w = rob * nucleo
            s, sx, sxx = w.sum(1), (w * x).sum(1), (w * x * x).sum(1)
            sy, sxy = (w * y0).sum(1), (w * x * y0).sum(1)
            det = s * sxx - sx * sx
            ok = (tem[:, nucleo > 0].sum(1) >= 8) & (det > 1e-9)
            fit[ok, k] = (sxx[ok] * sy[ok] - sx[ok] * sxy[ok]) / det[ok]
        if rodada == rodadas:
            return fit
        res = np.where(tem, np.abs(Y - fit), np.nan)
        # série sem nenhum ano ajustado não tem mediana: fica NaN, e cai no inf abaixo
        esc = np.full((len(Y), 1), np.nan)
        algum = np.isfinite(res).any(1)
        esc[algum, 0] = 6 * np.nanmedian(res[algum], axis=1)
        # série quase constante: sem escala para pesar, todos os anos valem 1
        esc = np.where(esc > 1e-9, esc, np.inf)
        rob = np.where(np.isfinite(res), np.clip(1 - (np.nan_to_num(res, nan=0) / esc) ** 2, 0, None) ** 2, 0.0)


def produtividade(culturas, itens, amc_de, inst, ids):
    """Linhas (item, id_municipio, ano, tend, desvio), ordenadas. `amc_de`: município → grupo;
    `inst`: município → primeiro ano com dado."""
    desde = {f"P|{p}": a for p, a in DESDE_Q.items()}
    d = (culturas.filter(pl.col("item").is_in(list(itens)) & pl.col("id_municipio").is_in(ids))
         .with_columns(pl.col("item").replace_strict(desde, default=0, return_dtype=pl.Int64).alias("desde"),
                       pl.col("item").str.starts_with("T|").alias("temp"))
         .filter(pl.when("temp").then(pl.col("ano") >= ANO_T).otherwise(pl.col("ano") >= pl.col("desde")))
         .with_columns(pl.when("temp").then("plantada").otherwise("area").alias("ha"),
                       # plantou e não colheu nada: quantidade 0, não falta de dado
                       pl.when(pl.col("q").is_null() & pl.col("temp") & (pl.col("area").fill_null(0) == 0)).then(0.0)
                       .otherwise("q").alias("q"))
         .filter((pl.col("ha") > 0) & pl.col("q").is_not_null())
         .select("item", "id_municipio", "ano", "ha", "q"))
    g = pl.DataFrame({"id_municipio": ids, "g": [amc_de[m] for m in ids], "inst": [int(inst[m]) for m in ids]})
    g = g.with_columns(pl.col("inst").max().over("g").alias("inst_g"), pl.len().over("g").alias("n_g"))
    d = d.join(g, on="id_municipio").with_columns(
        ((pl.col("n_g") > 1) & (pl.col("ano") < pl.col("inst_g"))).alias("incompleto"))
    proprio = d.filter(~pl.col("incompleto")).select("item", "id_municipio", "ano", "ha", "q")
    grupo = d.filter("incompleto").group_by("item", "g", "ano").agg(pl.col("ha").sum(), pl.col("q").sum())
    # o total do grupo vale para cada membro que planta a lavoura depois de existir
    membros = proprio.select("item", "id_municipio").unique().join(g.select("id_municipio", "g"), on="id_municipio")
    rep = membros.join(grupo, on=["item", "g"]).select("item", "id_municipio", "ano", "ha", "q")
    d = (pl.concat([proprio, rep]).filter(pl.col("ha") >= AREA_MIN)
         .with_columns((pl.col("q") / pl.col("ha")).alias("rend"))
         .filter((pl.len().over("item", "id_municipio") >= N_MIN) & (pl.col("rend").sum().over("item", "id_municipio") > 0)))
    d = d.filter(pl.col("id_municipio").n_unique().over("item") >= SERIES_MIN).sort("item", "id_municipio", "ano")
    assert d.select("item", "id_municipio", "ano").is_unique().all()
    d = d.with_columns((pl.struct("item", "id_municipio").rle_id()).alias("s"))
    a0, a1 = int(d["ano"].min()), int(d["ano"].max())
    Y = np.full((int(d["s"].max()) + 1, a1 - a0 + 1), np.nan)
    li, co = d["s"].to_numpy(), (d["ano"] - a0).to_numpy()
    Y[li, co] = d["rend"].to_numpy()
    fit = lowess(Y)
    # reta que desce até perto de zero: razão sem sentido
    piso = 0.1 * np.nanmedian(Y, axis=1, keepdims=True)
    fit = np.where(fit > piso, fit, np.nan)
    d = d.with_columns(pl.Series("tend", fit[li, co]), pl.Series("desvio", (Y / fit - 1)[li, co] * 100))
    d = d.filter(pl.col("tend").is_finite() & (pl.col("tend") > 0))
    return d.with_columns(pl.col("desvio").round(0).clip(-100, 300).cast(pl.Int32)).select(
        "item", "id_municipio", "ano", "rend", "tend", "desvio")


def posto(v, abaixo=0):
    """Percentil 0–100 (empate no posto médio) entre os que têm valor; `abaixo`: quantos
    municípios sem valor contam abaixo de quem tem (ver a nota do componente)."""
    s = pl.Series(v)
    n = s.drop_nulls().len() + abaixo
    return ((s.rank("average") + abaixo - 0.5) * 100 / n).round(0).cast(pl.Int32)


def risco(brutos, nmun):
    """brutos: chave → lista por município (None = sem dado). Devolve df m, rk, rk_*, rv_*."""
    cols = {"m": list(range(nmun))}
    for k, *_ in COMPONENTES:
        v = brutos[k]
        assert len(v) == nmun
        # quem tem desastre reconhecido fica acima de quem não tem (que fica sem nota): senão um
        # reconhecimento só valeria menos que nenhum. No Proagro não: sem célula publicada pode ser
        # só falta de segurado, e qualquer perda pequena viraria nota de 78 para cima (medido)
        falta = sum(x is None for x in v) if k == "des" else 0
        cols["rv_" + k] = pl.Series(v, dtype=pl.Float64)
        cols["rk_" + k] = posto(cols["rv_" + k], falta)
    df = pl.DataFrame(cols)
    peso = sum(pl.when(pl.col("rk_" + k).is_not_null()).then(p).otherwise(0) for k, _, p, *_ in COMPONENTES)
    soma = sum(pl.col("rk_" + k).fill_null(0) * p for k, _, p, *_ in COMPONENTES)
    n = sum(pl.col("rk_" + k).is_not_null().cast(pl.Int32) for k, *_ in COMPONENTES)
    return df.with_columns(pl.when((n >= COMP_MIN) & (peso >= PESO_MIN)).then((soma / peso).round(0)).cast(pl.Int32).alias("rk"),
                           pl.lit(2025).alias("ano"))


def decod(c, k=200.0):
    """O valor que o código log16 publicado devolve (0 = sem dado)."""
    c = np.asarray(c, dtype=float)
    return np.where(c > 0, np.expm1((c - 1) / k), np.nan)


def signif(v, n=3):
    """n algarismos significativos: o CSV não diz mais que o passo de 0,5% da página."""
    # pela notação científica: multiplicar e dividir por potência de 10 deixa 12300,000000000002
    return np.array([float(f"{x:.{n - 1}e}") if np.isfinite(x) else np.nan for x in np.asarray(v, dtype=float)])


def escreve_csv(df, arq, compacta):
    """`;` entre as colunas, ponto decimal, UTF-8. Devolve o tamanho aberto."""
    cru = df.write_csv(separator=";").encode()
    arq.write_bytes(gzip.compress(cru, 9, mtime=0) if compacta else cru)
    return len(cru)
