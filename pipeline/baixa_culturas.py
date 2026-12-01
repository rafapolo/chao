#!/usr/bin/env python3
"""O que as páginas de cultura (monta_culturas.py) precisam e o producao.parquet não tem.

Três diferenças de propósito em relação a baixa_producao.py, que serve ao mapa:
  - área colhida em todos os anos, sem trocar para a plantada em 1988 (a plantada vem
    à parte, e das temporárias sai a área perdida);
  - vai até o último ano da PAM (2025, com 14 culturas que estreiam nele);
  - a quantidade das permanentes entra desde 1974 onde a unidade não mudou (quem corta
    as frutas antes de 2001 é o monta_culturas.py).
O IPCA médio do ano traz o valor a R$ do último ano da PAM.
"""
import polars as pl

from beelink import roda

if __name__ != "__main__":
    raise ImportError("baixa_culturas.py é um script: rode python3 baixa_culturas.py")

df = roda("culturas", """
COPY (
  SELECT 'T|' || produto AS item, ano, id_municipio, area_plantada::DOUBLE AS plantada,
         area_colhida::DOUBLE AS area, quantidade_produzida AS q,
         CASE WHEN ano >= 1994 THEN valor_producao END AS valor
  FROM br_ibge_pam.lavoura_temporaria
  WHERE coalesce(area_colhida, 0) > 0 OR coalesce(area_plantada, 0) > 0
  UNION ALL
  SELECT 'P|' || produto, ano, id_municipio, NULL, area_colhida::DOUBLE, quantidade_produzida,
         CASE WHEN ano >= 1994 THEN valor_producao END
  FROM br_ibge_pam.lavoura_permanente
  WHERE produto NOT IN ('Café (em grão) Arábica', 'Café (em grão) Canephora') AND coalesce(area_colhida, 0) > 0
  ORDER BY 1, 2, 3
) TO '{saida}' (FORMAT parquet);
""")
ipca = roda("ipca", """
COPY (SELECT ano, avg(indice) AS indice, count(*) AS meses FROM br_ibge_ipca.mes_brasil GROUP BY 1 ORDER BY 1) TO '{saida}' (FORMAT parquet);
""")

ano = df["ano"].max()
t = lambda item, a, col: df.filter((pl.col("item") == item) & (pl.col("ano") == a))[col].sum()
for item, a, col, ref in [("T|Soja (em grão)", 2025, "area", 47_621_662), ("P|Algodão arbóreo (em caroço)", 1977, "area", 2_562_220)]:
    v = t(item, a, col); print(f"{item} {a}: {v:,.0f} (ref {ref:,})"); assert 0.95 * ref < v < 1.05 * ref
assert df.group_by(["item", "ano", "id_municipio"]).len()["len"].max() == 1, "município repetido"
assert ipca.filter(pl.col("ano") == ano)["meses"][0] == 12
print(f"{df['item'].n_unique()} culturas, {df['ano'].min()}–{ano}")
