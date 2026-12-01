#!/usr/bin/env python3
"""Teste de resíduo: o que a diferença entre um agregado novo e o que já está publicado revela.

Generaliza a etapa `grade` de baixa_imovel.py e celulas_publicadas.py. Um agregado que passa
o corte de MIN_CELULA pode vazar assim mesmo: subtraído de outro já publicado, ele devolve um
grupo com 1 a 4 operações, imóveis ou pessoas. Rode isto antes de liberar qualquer agregado
novo (outra grade, outro recorte, soma por carteira), contra **todas** as versões já
publicadas, porque o que saiu não volta.

Dois modos:

- `residuo`: só com as contagens dos agregados. Serve para contagem **aditiva**, em que cada
  unidade cai num único grupo de cada agregado (operação, gleba, perda).
- `residuo_registros`: com os registros (roda onde eles estão: no beelink, ou num parquet que não
  sai de lá). É o exato, e o único que serve para contagem **distinta** (imóvel, tomador:
  o mesmo imóvel em duas células conta duas vezes na soma), para recortes que não encaixam
  um no outro (célula × município) e para duas versões com a mesma contagem e membros
  trocados (1 entrou, 1 saiu: a diferença das contagens é 0, a dos valores revela os dois).

O que nenhum dos dois cobre: a combinação de três ou mais agregados que se cruzam. Se um
cliente pode somar vários publicados, junte-os antes num só (`pl.concat`, se disjuntos; nos
registros, a união das marcas) e teste a união além de cada um.

    python3 residuo.py      # confere os pares publicados que os parquets de dados/ permitem

Os testes estão em testa_residuo.py (a suíte do bun os roda em testes/residuo.test.ts).
"""
import sys
from pathlib import Path

import polars as pl

MIN = 5


def _pequeno(e, minimo):
    return e.is_between(1, minimo - 1)


def residuo(novo, publicados, contagens, minimo=MIN):
    """Combinações cujo resíduo contra o publicado tem 1 a `minimo`-1 unidades.

    novo: DataFrame com as chaves e as colunas de `contagens`; só as linhas que se quer publicar.
    publicados: {nome: DataFrame} no mesmo formato, só com as linhas que saíram. As chaves de
      cada um são as colunas que não estão em `contagens`; deixe de fora as de valor.
    contagens: colunas de contagem aditiva, presentes em todos.

    Cada par é somado nas chaves em comum. Se o novo é mais grosso, o resíduo é novo − Σ publicados;
    se é mais fino, publicado − Σ novos; com as mesmas chaves, a diferença de versão nos dois
    sentidos (vale o módulo). Se nenhum contém o outro (município × cultura contra
    município × programa), a diferença das somas mistura o que cada lado cortou: o resultado só
    aponta suspeitos, e quem decide é `residuo_registros`. Grupo que um dos lados não publica
    fica de fora: não há o que subtrair. A linha do novo que sozinha não passa o corte sai
    com publicado = "(o próprio)".

    Devolve as chaves como texto em `combinacao`, mais publicado, sentido, contagem e residuo,
    em ordem determinística. Vazio = não vaza.
    """
    sai = []

    def junta(df, chaves, nome):
        for c in contagens:
            d = df.filter(_pequeno(pl.col("r_" + c).abs(), minimo))
            sai.append(d.select(
                pl.concat_str([pl.format(k + "={}", pl.col(k).cast(pl.String).fill_null("∅")) for k in chaves], separator=" ").alias("combinacao"),
                pl.lit(nome).alias("publicado"),
                pl.when(pl.col("r_" + c) > 0).then(pl.col("_mais")).otherwise(pl.col("_menos")).alias("sentido"),
                pl.lit(c).alias("contagem"), pl.col("r_" + c).abs().cast(pl.Int64).alias("residuo")))

    def chaves_de(df, nome):
        falta = set(contagens) - set(df.columns)
        if falta:
            raise ValueError(f"{nome}: sem a contagem {sorted(falta)}")
        return [c for c in df.columns if c not in contagens]

    cn = chaves_de(novo, "novo")
    junta(novo.with_columns(*[pl.col(c).cast(pl.Int64).alias("r_" + c) for c in contagens],
                            pl.lit("novo").alias("_mais"), pl.lit("novo").alias("_menos")), cn, "(o próprio)")
    for nome, pub in publicados.items():
        cp = chaves_de(pub, nome)
        comuns = [c for c in cn if c in cp]
        if not comuns:
            raise ValueError(f"{nome}: nenhuma chave em comum com o novo")

        def soma(df, pref):
            return df.group_by(comuns).agg(pl.col(c).cast(pl.Int64).sum().alias(pref + c) for c in contagens)
        # a chave pode vir com outro tipo inteiro (safra i32 num, i64 no outro)
        tipos = {c: pl.Int64 if novo.schema[c].is_integer() and pub.schema[c].is_integer() else novo.schema[c] for c in comuns}
        # strict=False esconderia chave que não converte (viraria nulo e não casaria): quebra
        par = (soma(novo.cast(tipos), "n_").join(soma(pub.cast(tipos), "p_"), on=comuns, how="inner", nulls_equal=True)
               .with_columns(*[(pl.col("n_" + c) - pl.col("p_" + c)).alias("r_" + c) for c in contagens],
                             pl.lit("novo − publicado").alias("_mais"), pl.lit("publicado − novo").alias("_menos")))
        junta(par, comuns, nome)
    return pl.concat(sai).sort(["publicado", "contagem", "combinacao", "sentido"])


def residuo_registros(registros, por, unidades, novo="novo", publicado="publicado", minimo=MIN):
    """O resíduo exato, com os registros na mão.

    registros: uma linha por registro, com as colunas booleanas `novo` e `publicado`: se o registro
      entra numa linha que sai do novo, e se entrou numa que saiu do publicado.
      Para a grade, `publicado` é a célula pequena ter saído; para a versão nova de uma
      medida, é a marca de antes.
    por: chaves do agregado mais grosso dos dois.
    unidades: {nome: [colunas]} que identificam o que se conta, ex. {"ops": ["id_ref", "ordem"],
      "imoveis": ["id_imovel"]}.

    Em cada grupo, conta as unidades distintas dos registros que estão só no novo e as dos que
    estão só no publicado. Devolve os grupos em que alguma conta de algum dos lados tem 1 a `minimo`-1.
    Cada lado é testado sozinho: corta a mais (nunca a menos) que testar a união dos dois.
    Registros que o grupo grosso não publica não entram: deixe as duas marcas falsas.
    """
    f = registros.with_columns(pl.col(novo).fill_null(False), pl.col(publicado).fill_null(False))
    lados = []
    for sentido, filtro in [("novo − publicado", pl.col(novo) & ~pl.col(publicado)),
                            ("publicado − novo", pl.col(publicado) & ~pl.col(novo))]:
        lados.append(f.filter(filtro).group_by(por).agg(pl.struct(c).n_unique().cast(pl.Int64).alias(n) for n, c in unidades.items())
                     .with_columns(pl.lit(sentido).alias("sentido")))
    return (pl.concat(lados).filter(pl.any_horizontal(_pequeno(pl.col(n), minimo) for n in unidades))
            .select(*por, "sentido", *unidades).sort([*por, "sentido"]))


def confere():
    """Os pares publicados cujas contagens estão em dados/. Só mede e imprime: o que já saiu
    precisa de decisão sobre o que cortar, e não de um assert que pare a montagem."""
    D = Path(__file__).parent / "dados"
    le = lambda n: pl.read_parquet(D / f"{n}.parquet")
    ci = (le("credito_ind").filter(pl.col("safra").is_between(2012, 2026) & (pl.col("ops").fill_null(0) >= MIN))
          .select("id_municipio", "safra", operacoes="ops"))
    cm = le("credito_mun").filter(pl.col("operacoes") >= MIN).drop("valor", "area")
    return {"crédito: indicador do município × safra contra as combinações": (residuo(ci, {"combinações": cm}, ["operacoes"]), ci.height)}


if __name__ == "__main__":
    total = 0
    for nome, (r, n) in confere().items():
        total += r.height
        print(f"{nome}: {r.height} de {n} com resíduo de 1 a {MIN - 1}")
        if r.height:
            print(r.head(5))
    sys.exit(1 if total else 0)
