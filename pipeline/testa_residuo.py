#!/usr/bin/env python3
"""Casos sintéticos de residuo.py: python3 testa_residuo.py (não lê dados/)."""
import polars as pl

from residuo import residuo, residuo_registros

C = ["ops"]
fino = lambda *l: pl.DataFrame(l, schema=["m", "produto", "ops"], orient="row")
grosso = lambda *l: pl.DataFrame(l, schema=["m", "ops"], orient="row")
pares = lambda d: list(d.select("combinacao", "sentido", "residuo").iter_rows())

testes = []
def teste(f):
    testes.append(f)
    return f


@teste
def novo_grosso_vaza():
    # A: 20 no total, 18 publicadas nas finas: sobram 2
    assert pares(residuo(grosso(("A", 20)), {"v1": fino(("A", "soja", 10), ("A", "milho", 8))}, C)) == [("m=A", "novo − publicado", 2)]


@teste
def novo_fino_vaza():
    assert pares(residuo(fino(("A", "soja", 10), ("A", "milho", 8)), {"v1": grosso(("A", 20))}, C)) == [("m=A", "publicado − novo", 2)]


@teste
def nao_vaza():
    pub = {"v1": fino(("A", "soja", 10), ("A", "milho", 10), ("B", "soja", 10), ("D", "soja", 9))}
    # resíduo 0 (A), resíduo 5 (B), sem fina publicada (C), sem grosso publicado (D)
    assert residuo(grosso(("A", 20), ("B", 15), ("C", 30)), pub, C).is_empty()


@teste
def bordas_do_corte():
    for falta, vaza in [(0, 0), (1, 1), (4, 1), (5, 0)]:
        assert residuo(grosso(("A", 20 + falta)), {"v1": fino(("A", "soja", 20))}, C).height == vaza, falta


@teste
def o_proprio():
    r = residuo(grosso(("A", 3), ("B", 5)), {}, C)
    assert r["publicado"].to_list() == ["(o próprio)"] and r["combinacao"].to_list() == ["m=A"]


@teste
def versao_nos_dois_sentidos():
    r = residuo(grosso(("A", 12), ("B", 10), ("C", 10)), {"antes": grosso(("A", 10), ("B", 13), ("C", 10))}, C)
    assert pares(r) == [("m=A", "novo − publicado", 2), ("m=B", "publicado − novo", 3)]


@teste
def varios_publicados():
    # contra v1 não vaza; contra v2 vaza. Cada um é medido sozinho
    r = residuo(grosso(("A", 20)), {"v1": grosso(("A", 20)), "v2": grosso(("A", 17))}, C)
    assert r["publicado"].to_list() == ["v2"]


@teste
def chave_de_outro_tipo_inteiro_casa():
    a = pl.DataFrame({"safra": [2020], "ops": [20]}, schema={"safra": pl.Int64, "ops": pl.Int64})
    b = pl.DataFrame({"safra": [2020], "ops": [18]}, schema={"safra": pl.Int32, "ops": pl.UInt32})
    assert residuo(a, {"v1": b}, C)["residuo"].to_list() == [2]


@teste
def sem_chave_em_comum_quebra():
    try:
        residuo(grosso(("A", 20)), {"v1": pl.DataFrame({"i": [1], "ops": [9]})}, C)
    except ValueError:
        return
    raise AssertionError("devia recusar agregados sem chave em comum")


REG = lambda linhas: pl.DataFrame(linhas, schema=["cel", "op", "imovel", "novo", "publicado"], orient="row")
UN = {"ops": ["op"], "imoveis": ["imovel"]}


@teste
def registros_como_a_grade():
    # célula grande com 10 operações e 10 imóveis; a pequena publicada tem 7: sobram 3
    reg = REG([("G", i, i, True, i < 7) for i in range(10)])
    r = residuo_registros(reg, ["cel"], UN)
    assert r.rows() == [("G", "novo − publicado", 3, 3)]
    # a pequena publicada com 5: sobram 5, não vaza; e com tudo publicado sobra 0
    assert residuo_registros(REG([("G", i, i, True, i < 5) for i in range(10)]), ["cel"], UN).is_empty()
    assert residuo_registros(REG([("G", i, i, True, True) for i in range(10)]), ["cel"], UN).is_empty()


@teste
def registros_contam_imovel_distinto():
    # 6 operações de 1 imóvel só: passa em operações e vaza em imóveis
    reg = REG([("G", i, i, True, True) for i in range(6)] + [("G", 10 + i, 99, True, False) for i in range(6)])
    assert residuo_registros(reg, ["cel"], UN).rows() == [("G", "novo − publicado", 6, 1)]


@teste
def registros_veem_membro_trocado():
    # entra 1, sai 1: a contagem empata e a função de agregados não vê; a de registros vê
    reg = REG([("G", i, i, i > 0, i < 10) for i in range(11)])
    agreg = lambda col: pl.DataFrame({"cel": ["G"], "ops": [reg.filter(pl.col(col))["op"].n_unique()]})
    assert residuo(agreg("novo"), {"antes": agreg("publicado")}, C).is_empty()
    assert residuo_registros(reg, ["cel"], UN)["sentido"].to_list() == ["novo − publicado", "publicado − novo"]


for f in testes:
    f()
print(f"resíduo: {len(testes)} casos passam")
