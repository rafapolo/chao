# Produto pago: o que cada comprador pediria

Aberto em 2026-12-01. O plano de venda está em [`plano_de_negocio.md`](plano_de_negocio.md).

**Estado em 2026-12-01, à noite:** a maior parte foi feita e publicada (commit `55f1b90`,
no ar). O que foi feito, o que ficou e o que mudou está em
[`handoff_2026-12-01.md`](handoff_2026-12-01.md). Itens marcados `[x]` abaixo foram feitos
nesse dia; a licença mudou o plano (SEEG e Trase fora de tudo o que é vendido ou
redistribuído; PRODES, DETER, SCR.data e BNDES com compartilha-igual).

Regra do produto: **o mapa aberto continua aberto e de graça.** Cobra-se o que dá trabalho
e não cabe num mapa público:
- consulta por lista do cliente;
- monitoramento;
- API e download em lote;
- relatório pronto;
- séries limpas.

Cada item traz:
- **Já temos**: o bloco ou parquet de `pipeline/dados/` que serve de base;
- **Falta**: o dado ou a infraestrutura que ainda não existe;
- **Paga**: a disposição a pagar estimada (alta / média / baixa). É hipótese, a validar
  nas entrevistas do plano.

## 0. Travas que valem para tudo

- [x] **Licença de uso comercial de cada fonte.** O produto revende trabalho derivado de dado
  público, então é preciso ler os termos de cada fonte e anotar o que permite: IBGE, BCB
  (SICOR, ESTBAN, SCR), INPE (PRODES, DETER, queimadas), IBAMA, ICMBio, INCRA, SFB (CAR,
  CNFP), MapBiomas, Trase, SEEG, Comex, MTE (Lista Suja), RAIS/CAGED e CadÚnico.
  - Anotar o resultado em `docs/licencas.md`, com o link da fonte.
  - Se alguma tiver cláusula "não comercial" ou "compartilha igual", ela fica só no mapa
    aberto, ou a venda dela muda.
- [x] **Diferença contra o que já está publicado.** Todo agregado pago (outra grade, outro
  recorte, soma por carteira) pode ser subtraído do mapa aberto e revelar uma célula cortada.
  É o mesmo caso de `celulas_publicadas.py` e do `imovel_ce_corta`.
  - Antes de liberar qualquer agregado novo, medir o resíduo contra tudo o que já foi
    publicado.
  - Pôr esse teste na suíte de privacidade.
- [x] **Crédito do SICOR por imóvel não se vende nem se mostra, nem a banco.** Ele fica no
  beelink (`~/bragro_tmp/imovel/`), e só voltam somas com 5 ou mais operações e 5 ou mais
  imóveis.
  - O produto por imóvel só cruza a **lista que o cliente traz** (CAR, CPF/CNPJ, polígono)
    com camadas **públicas**: embargos, PRODES/DETER, TI/UC, florestas públicas,
    assentamentos e Lista Suja.
- [x] **LGPD:** fazer o relatório de impacto (RIPD), os termos de uso, a política de
  privacidade e o registro do que o cliente envia.
  - A lista do cliente é dado pessoal (CPF de produtor). Ela é apagada ao fim do
    processamento, salvo contrato.

## 1. Infraestrutura (adiada)

**Decidido em 2026-12-01: por enquanto, sem servidor e sem build separado.**
- Tudo entra na página e no pipeline que já existem.
- A checagem de carteira é um script local (`pipeline/checa_carteira.py`), e o resultado
  vai ao cliente como arquivo.
- Os itens abaixo ficam para quando houver cliente pagante.

Hoje a página é estática no GitHub Pages, sem servidor. O pago precisaria de um.

- [ ] **Servidor de API** fora do beelink, que é máquina de casa: um VPS com deploy pelo
  haloy (skills `dockerize` e `haloy-config`).
  - O servidor lê parquet com DuckDB local, cópia dos agregados de `pipeline/dados/`.
  - Sem S3 e sem BigQuery (regra do `../rodado/AGENTS.md`).
  - O cruzamento por polígono do cliente precisa das camadas públicas em geometria no
    servidor: PRODES/DETER, embargos, TI/UC, CNFP e assentamentos. Medir quanto pesam.
- [ ] **Contas e chaves de API**, com limite de uso por plano e registro de cada consulta (o
  que foi pedido, qual versão do dado respondeu).
- [ ] **Cobrança:** assinatura mensal e anual, nota fiscal de serviço e boleto ou Pix
  (empresa brasileira compra assim).
- [ ] **Versão do dado em cada resposta:** a data de cada fonte (o `dataset_freshness.yaml`
  do rodado já tem isso). Auditoria e EUDR pedem para saber "com que dado você afirmou isso".
- [x] **Download em lote:** parquet e CSV das séries município × ano que o mapa já usa
  (`SERIES`), com o dicionário das colunas e as armadilhas de cada uma (o CLAUDE.md já as
  descreve).

## 2. Bancos, cooperativas de crédito e fintechs agro (paga: alta)

O motivo é regulatório. A seção 9 do capítulo 2 do Manual de Crédito Rural (impedimentos
sociais, ambientais e climáticos, criada pela Resolução BCB 140/2021 e alterada desde então;
a última citada é a Resolução CMN 5.268/2025, texto **a conferir** no MCR) proíbe crédito a
imóvel sem CAR, com embargo, em TI/UC, entre outros casos.

- [x] **Checagem de carteira:** o cliente envia uma lista de CARs (ou polígonos) e recebe, por
  imóvel, cada impedimento que as camadas públicas apontam e a fonte de cada um.
  - Já temos: a lógica de `baixa_imovel.py` (embargos IBAMA, ICMBio e SEMA-MT; PRODES/DETER
    por polígono; TI/UC; CNFP; SIGEF; assentamentos).
  - Falta: a infraestrutura da seção 1 e o status do CAR (ativo, pendente, cancelado) no
    `br_sfb_sicar`. Conferir se o espelho tem a coluna.
- [ ] **Monitoramento da carteira:** aviso (e-mail ou webhook) quando sai um alerta novo do
  DETER, um embargo ou uma inclusão na Lista Suja em imóvel da carteira.
  - Já temos: DETER por polígono no rodado.
  - Falta: um agendador que atualize as fontes. Hoje o DETER entra quando o rodado roda.
- [x] **Checagem de CPF/CNPJ** na Lista Suja e nos autos do IBAMA.
  - Já temos: `listasuja`.
  - Falta: autos do IBAMA por CPF/CNPJ (hoje `ibama_mun` é só a soma).
  - Falta: `br_me_cnpj` do rodado, para ligar o CNPJ à empresa e aos sócios.
- [x] **Plausibilidade do pedido de crédito:** dado um município, uma cultura e uma área,
  conferir se a produtividade e o valor por ha batem com a série da PAM.
  - Já temos: `culturas`, `producao`, `calendario` (datas de plantio do SICOR).
  - Falta: o ZARC (zoneamento agrícola de risco climático do MAPA), que diz se a cultura é
    zoneada no município e em que janela.
  - Fonte nova: entra no rodado com as armadilhas medidas, e só depois no Chão.
- [x] **Risco do município** para política de crédito: sinistralidade do Proagro, desastres,
  seca, fogo, desmatamento recente e concentração de crédito.
  - Já temos: `proagro_mun`, `desastres`, `clima_ano`, `fogo_mun`, `prodes_mun`,
    `credito_*`.
  - Falta: o índice em si (pesos documentados e explicáveis, sem caixa-preta).
- **Pagaria ainda mais:** a integração com o sistema do banco (API em lote, SLA), e o
  relatório no formato que a auditoria interna e o BC pedem.

## 3. Tradings, exportadores e frigoríficos: EUDR (paga: alta, com prazo)

A EUDR (regulamento europeu antidesmatamento) vale para operadores grandes e médios a partir
de **30/12/2026** e para micro e pequenos a partir de 30/06/2027 (Regulamento (UE)
2025/2650, conferido em 2026-12-01). Ela exige provar que a origem não teve desmatamento
depois de 31/12/2020 e que a produção seguiu a lei do país. Soja, café, cacau, carne bovina,
madeira, borracha e dendê.

- [x] **Diligência por polígono de fornecedor:** o cliente envia GeoJSON, KML ou SHP e recebe,
  por polígono, o desmatamento depois de 31/12/2020 (PRODES e DETER, com área e data), os
  embargos, TI/UC e florestas públicas.
  - Já temos: as mesmas camadas da seção 2.
  - Falta: um relatório por polígono com a versão do dado e o hash do arquivo (prova).
- [x] **Saída no formato do TRACES** (sistema de informação da UE): GeoJSON com as regras de
  geometria deles. Conferir a especificação atual.
- [ ] **Exposição da cadeia por município de origem:** quanto de cada commodity sai de onde,
  para quem, e com que desmatamento.
  - Já temos: `trase`, `trase_pais`, `comex`, `logistica`, `prodes_mun`.
- [ ] **Trabalho escravo na cadeia:** Lista Suja por CNPJ do fornecedor e por município
  (`listasuja`). A EUDR pede legalidade, o que inclui direitos trabalhistas.
- **Pagaria ainda mais:** cobertura completa de café, cacau e gado (a de soja já é boa),
  rastreio de fornecedor indireto (bezerro), em português e inglês, e laudo de terceiro
  revisado por gente.

## 4. Seguradoras e resseguradoras rurais (paga: média–alta)

- [x] **Série de produtividade por município × cultura**, sem tendência e com os anos de perda
  marcados.
  - Já temos: `culturas` (1974–2025), `producao`.
  - Falta: tirar a tendência (método documentado) e unir os municípios desmembrados pela AMC
    (`amc`), como a página já faz.
- [ ] **Perdas por evento:** Proagro por evento × município × safra (`proagro_mun`, já com o
  corte de 5), desastres do S2iD (`desastres`) e Garantia-Safra (`gsafra`).
- [ ] **Clima:** chuva e temperatura por ano e a normal (`clima_ano`, `clima_normal`,
  `estacoes`).
  - Falta: índices de seca padrão (SPI) e dados em grade, não só por estação.
- [ ] **Previsão da safra corrente:** LSPA por UF (`lspa_uf`), já na página.
- **Pagaria ainda mais:** dados do Programa de Subvenção ao Prêmio do Seguro Rural (PSR) do
  MAPA, com apólices e sinistros por município. Fonte nova: ver se é pública e entra no
  rodado.

## 5. Consultorias ESG, certificadoras e auditorias (paga: média)

- [ ] **Relatório pronto por município, região ou bacia** em PDF, com a marca do cliente:
  uso da terra (`mapbiomas`, `transicao`), emissões (`seeg`), desmatamento, fogo, crédito,
  trabalho (`trabalho`, `listasuja`) e gente (`social`).
- [x] **Mapa embutível** (iframe) com recorte fixo, para o site ou o relatório do cliente.
- [x] **Comparação com pares:** município × vizinhos × UF × bioma, em cada indicador.

## 6. Prefeituras e secretarias estaduais de agricultura (paga: baixa a média, recorrente)

- [x] **Painel do município:** a ficha que o mapa já tem, em página própria, com comparação
  com os vizinhos e o histórico de 1974 a 2025.
- [x] **Relatório anual pronto** para o Plano Municipal de Desenvolvimento Rural, o conselho
  municipal e prestação de contas.
- [ ] **Alerta de fogo e de desmatamento** no território, para a defesa civil e o meio ambiente
  (`fogo_*`, `deter_mun`).
- Venda por dispensa de licitação, nos valores pequenos que a lei permite (conferir o teto do
  ano), ou por ata de registro de preço de consórcio de municípios.

## 7. Emater, cooperativas de produção e extensão rural (paga: baixa; vale como parceria)

Saiu da conversa sobre Lumiar (Nova Friburgo, RJ) em 2026-12-01.

- [x] **"O que plantar aqui":** para um município, as culturas por R$/m² e R$/kg ao produtor
  (PAM, média de 5 anos), o que os vizinhos plantam, a tendência de área e de preço, o
  calendário (`calendario`) e o zoneamento (ZARC, quando entrar).
  - Já temos: `culturas`, `ipca` (preço em R$ de hoje), `calendario`, `clima_normal`,
    `censo_agro` (agricultura familiar, irrigação, assistência técnica).
  - Falta: as **séries curtas**. Morango, pimentão, alface e repolho só têm 2025 (entraram
    na PAM com as 14 culturas novas do commit 77f92cf). O Censo Agro 2017 dá um ponto
    anterior para comparar.
- [ ] **Preço de varejo e de atacado**, além do preço ao produtor: Ceasa (Prohort, da Conab) *(2026-12-01: no espelho, `br_conab_mercado`; falta ligar na página)*
  e preços regionais da Conab. Mostra a margem da venda direta. Fonte nova: rodado primeiro.
- [ ] **Custo de produção** por cultura (planilhas da Conab), para trocar R$/m² bruto por *(2026-12-01: no espelho, `br_conab_mercado.custo_producao`; falta ligar)*
  margem estimada. Fonte nova.
- [ ] **Culturas fora da PAM:** cogumelo, flores, mel e hortaliças menores vêm da tabela de *(2026-12-01: no espelho, `sidra_municipio_produto`, com cogumelo; Nova Friburgo: 11 estabelecimentos, 60 t; falta ligar)*
  horticultura e de outros produtos do **Censo Agro 2017**, por município
  (`br_ibge_censo_agropecuario` no rodado). Conferir se a tabela tem cogumelo e se o recorte
  por município cabe no SIDRA.
- [ ] **Distrito, não só município:** Lumiar é distrito de Nova Friburgo, e a PAM não desce
  abaixo do município. Dá para aproximar com o setor censitário rural, o MapBiomas e o
  Censo Agro por setor, se existir. É pesquisa: antes, medir se vale.

## 8. Agtechs, pesquisa e jornalismo (paga: baixa; servem de vitrine)

- [ ] **API pública com limite gratuito** e plano pago acima dele.
- [ ] **Página de método e citação** (DOI no Zenodo para cada versão do dado), para quem cita *(2026-12-01: CITATION.cff e .zenodo.json prontos; o depósito no Zenodo não foi feito)*
  em artigo.

## Ordem (decidida em 2026-12-01)

Primeiro segmento: **cooperativas de crédito** e **prefeituras e Emater**. O servidor é um
VPS com haloy, e a empresa é uma ME no Simples, com contador.

1. Seção 0 (as travas) e seção 1 (VPS com haloy, contas, versão do dado).
2. **Checagem de carteira** e monitoramento para cooperativas de crédito (seção 2).
3. **Painel e relatório do município** (seção 6) e **"o que plantar aqui"** (seção 7), com o
   piloto da Emater-Rio na Região Serrana.
4. Depois: a diligência EUDR por polígono (seção 3). Ela usa as mesmas camadas da seção 2, e
   os micro e pequenos entram em 30/06/2027. Em seguida, download em lote e série de
   produtividade (seções 1 e 4).
5. Fontes novas no rodado: ZARC, Prohort/Conab, custo de produção, PSR, Censo Agro
   horticultura.
