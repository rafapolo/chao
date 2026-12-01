# Licença de uso comercial de cada fonte

Consulta: 2026-12 (todas as linhas). Atende ao item de licenças da seção 0 do backlog do produto
pago. É leitura de termos, **não é parecer jurídico**: o que está em "para o advogado" precisa de
um antes da primeira venda.

## Resumo

- **Não vender sem autorização escrita:** SEEG.
- **Compartilha-igual (a venda muda):** BCB no portal de dados abertos (MDCR, SCR.data), BNDES e
  INPE (PRODES e DETER). Vender é permitido, mas a base derivada pode ter de sair sob a mesma licença.
- **Vendável com atribuição:** CNUC (unidades de conservação, MMA) e CNFP (florestas públicas, SFB).
  MapBiomas também, se a resposta confirmar CC BY e não CC BY-SA.
- **Nenhuma fonte ficou em "sim" sem condição.**
- **Incerto:** todas as outras, por falta de termo próprio ou porque ele não foi lido por inteiro.
  As federais têm o amparo geral do Decreto 8.777 (art. 4º); as estaduais, o Trase e as privadas, não.

## Critérios

- **Com atribuição:** há termo ou licença da própria fonte que admite uso comercial, citando a fonte.
- **Com atribuição e compartilha-igual:** o mesmo, com licença ODbL ou CC BY-SA.
- **Não:** há texto que exige autorização prévia para comercializar.
- **Incerto:** não achei termo explícito da fonte, ele não trata de venda, ou só o vi em resumo de busca.
- **Decreto?** diz se o art. 4º do Decreto 8.777/2016 alcança o órgão. Ele reduz o risco de um
  "incerto", mas não o transforma em "sim".
- **Conferido:** *lido* (li a página ou um extrato literal dela), *API* (metadado do portal CKAN),
  *busca* (só o resumo de um buscador; abrir a página antes de confiar).

Rodapé não é licença de dado. Por isso não classifiquei nada por "CC BY-ND 3.0" dos sites gov.br
(aparece em INCRA, MTE, MDIC, MDS, Receita, INPE, SFB e outros), por "todos os direitos reservados"
do BCB, nem por `AccessConstraints NONE` de GeoServer, que é o padrão do programa. Mas o rodapé
BY-ND é mais um motivo para perguntar.

## Base legal

| Norma | O que diz | Link |
|---|---|---|
| Lei 12.527/2011 (LAI), art. 8º, § 3º, III | Sítios oficiais devem permitir acesso automatizado "em formatos abertos, estruturados e legíveis por máquina". Trata de **acesso**; não achei nela regra de reuso. Art. 31, § 2º: quem obtém informação pessoal responde por uso indevido | [Planalto](https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2011/lei/l12527.htm) |
| Decreto 8.777/2016, art. 2º, III | Dado aberto: "sob licença aberta que permita sua livre utilização, consumo ou cruzamento", com a única exigência de "creditar a autoria ou a fonte" | [Planalto](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm) |
| Decreto 8.777/2016, art. 1º, VII, e art. 3º, IV | Objetivo de "fomentar novos negócios"; "permissão irrestrita de reuso das bases de dados publicadas em formato aberto" | mesmo link |
| Decreto 8.777/2016, **art. 4º, na redação do Decreto 9.903/2019** | Dados do Executivo federal "são de livre utilização pelos Poderes Públicos e pela sociedade". § 1º autoriza o uso gratuito das bases cujo titular é a União. § 2º: o governo indica o titular e as condições quando o direito é de terceiro | [Planalto](https://www.planalto.gov.br/ccivil_03/_Ato2019-2022/2019/Decreto/D9903.htm) |
| Resolução CGINDA 2, de 24/03/2017 | Termos do dados.gov.br: uso para qualquer finalidade, inclusive "atividades lucrativas", citada a fonte, **salvo** termo ou licença específica do conjunto | [PDF](https://www.gov.br/governodigital/pt-br/legislacao/resolucaocginda22432017pdf.pdf) |
| Lei 9.610/1998, art. 7º, XIII e § 2º; art. 87 | Protege a base por seleção e organização, mas a proteção "não abarca os dados ou materiais em si mesmos". O art. 87 dá direitos sobre a "forma de expressão da estrutura" | [Planalto](https://www.planalto.gov.br/ccivil_03/leis/l9610.htm) |
| Lei 13.709/2018 (LGPD), art. 7º, §§ 3º e 7º | Dado pessoal de acesso público: considerar finalidade, boa-fé e interesse público; novo uso exige propósito legítimo e específico | [Planalto](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm) |

Limites:
- O decreto vale para a administração federal direta, autárquica e fundacional. Não menciona
  estados nem empresas públicas (o BNDES é empresa pública).
- A resolução vale para o que está no dados.gov.br. Não confirmei quais fontes do Chão constam
  lá: o catálogo só abre com JavaScript. Também não confirmei se ela segue vigente.

## Tabela por fonte

"CI" = compartilha-igual; "NC" = não comercial. "n/a" = não achei termo.

| Fonte | Licença ou termo | Permite venda? | Atribuição | CI / NC | Decreto? | Conferido | Vendável no produto pago? | Link |
|---|---|---|---|---|---|---|---|---|
| IBGE: PAM, PPM, PEVS, Censo Agro, LSPA, PIB, população, IPCA, CNEFE | Página da biblioteca: dados de publicações com fonte exclusiva IBGE "podem ser utilizados por terceiros em publicações", citando o IBGE. Não fala de venda. O site recusou a leitura automática | não diz | sim | não / não achei | sim (fundação) | busca | **incerto** (risco baixo) | [IBGE](https://biblioteca.ibge.gov.br/biblioteca-servicos.html) |
| IBGE: malhas, setor, áreas urbanizadas, biomas, sedes (via geobr) | Mesma situação do IBGE. O repositório do geobr não declara licença que a API do GitHub reconheça; ela seria do código, não da malha | não diz | sim | não achei | sim (IBGE) | busca, API | **incerto** (risco baixo) | [geobr](https://github.com/ipeaGIT/geobr) |
| BCB: MDCR (Matriz do Crédito Rural) | ODbL 1.0 | sim (ODbL 3.1) | sim | **CI** / não | sim (autarquia especial, a confirmar) | lido | **com atribuição e CI** | [BCB](https://dadosabertos.bcb.gov.br/dataset/matrizdadoscreditorural) |
| BCB: SICOR, tabelas e microdados (operação, gleba, Proagro, o que o Chão usa) | n/a. Não é o conjunto MDCR, e a ODbL dele não se estende sozinha | n/a | sim, por cautela | ODbL por analogia? | idem | lido (ausência) | **incerto**; tratar como CI | [portal](https://dadosabertos.bcb.gov.br/) |
| BCB: ESTBAN | n/a. Não achei no portal CKAN (busca vazia) | n/a | sim, por cautela | ODbL por analogia? | idem | lido (ausência) | **incerto**; tratar como CI | [portal](https://dadosabertos.bcb.gov.br/dataset/?q=estban) |
| BCB: SCR.data | ODbL 1.0 | sim | sim | **CI** / não | idem | API | **com atribuição e CI** | [BCB](https://dadosabertos.bcb.gov.br/dataset/scr_data) |
| BNDES: desembolsos | ODbL 1.0 | sim | sim | **CI** / não | não (empresa pública) | API | **com atribuição e CI** | [BNDES](https://dadosabertos.bndes.gov.br/dataset/desembolsos) |
| INPE: PRODES e DETER (TerraBrasilis) | CC BY-SA 4.0 ("Programa de monitoramento dos biomas brasileiros"). O DETER é citado como experimental | sim | sim: Assis et al. 2019 e o item "Como citar" do BiomasBR | **CI** / não | sim | lido | **com atribuição e CI** | [termo](https://terrabrasilis.dpi.inpe.br/citacoes-e-licenca-de-uso/) |
| INPE: queimadas (focos) | n/a na página de dados abertos | n/a | por cautela | n/a | sim | lido (ausência) | **incerto** | [INPE](https://data.inpe.br/queimadas/dados-abertos/) |
| INPE: SISAM | n/a | n/a | por cautela | n/a | sim | busca (nada) | **incerto** | [Queimadas](https://data.inpe.br/queimadas/) |
| INMET: BDMEP | Dados públicos e gratuitos; responsabilidade do usuário. Sem licença. A política de privacidade não trata de dado | não diz | por cautela | n/a | sim | busca; política lida | **incerto** | [BDMEP](https://portal.inmet.gov.br/servicos/bdmep-dados-historicos) |
| IBAMA: embargos e autos * | Catálogo: "Outra (Aberta)", sem o texto da licença. O site recusou a leitura automática | provável | por cautela | n/a | sim | busca | **incerto** (risco baixo na licença; LGPD à parte) | [embargos](https://dadosabertos.ibama.gov.br/dataset/fiscalizacao-termo-de-embargo), [autos](https://dadosabertos.ibama.gov.br/dataset/fiscalizacao-auto-de-infracao) |
| ICMBio: embargos * | n/a | n/a | por cautela | n/a | sim | busca (nada) | **incerto** | [ICMBio](https://www.gov.br/icmbio/pt-br) |
| MMA: CNUC (unidades de conservação) | Creative Commons Atribuição (versão não informada) | sim | sim | não / não | sim | API | **com atribuição** | [MMA](https://dados.mma.gov.br/dataset/unidadesdeconservacao) |
| FUNAI: terras indígenas | "poderão ser reproduzidos desde que citada a fonte"; não cita venda nem adaptação | não diz | sim | não diz | sim (fundação) | lido | **incerto** (risco baixo) | [FUNAI](https://www.gov.br/funai/pt-br/atuacao/terras-indigenas/geoprocessamento-e-mapas) |
| INCRA: SIGEF, SNCI, assentamentos * | n/a. O acervo não abriu à leitura | n/a | por cautela | n/a | sim | busca (nada) | **incerto** | [INCRA](https://www.gov.br/incra/pt-br) |
| SFB: SICAR / CAR (imóvel, APP, RL) * | n/a para o polígono do imóvel. CC BY vale para o painel agregado e para as bases de referência, que são outros conjuntos. A IN MMA 3/2014 (resumo de busca) exige termo de sigilo para dado pessoal ou sigiloso | n/a | por cautela | n/a | sim | API; IN por busca | **incerto** | [consulta](https://consulta.car.gov.br/), [painel CC BY](https://dados.florestal.gov.br/dataset/painel-da-regularizacao-ambiental-rural) |
| SFB: CNFP (florestas públicas) | Creative Commons Atribuição (versão não informada) | sim | sim | não / não | sim | API | **com atribuição** | [SFB](https://dados.florestal.gov.br/dataset/cadastro-nacional-de-florestas-publicas-cnfp) |
| SEMA-MT: áreas embargadas e desembargadas * | n/a | n/a | por cautela | n/a | **não** (estado) | lido (ausência no portal de transparência) | **incerto** | [SEMA-MT](https://www.sema.mt.gov.br/transparencia/) |
| SEMAS-PA: LDI * | A LDI se destina à "consulta pelos órgãos públicos estaduais e público em geral"; sem licença no trecho lido | n/a | por cautela | n/a | **não** (estado) | lido em parte | **incerto** | [LDI](https://monitoramento.semas.pa.gov.br/ldi/) |
| MapBiomas (estatísticas, coleção 11) | Duas versões: a FAQ do Brasil traz "CC BY 4.0"; outras páginas, um factsheet e um e-mail no wiki do OSM dizem CC BY-SA. A marca não pode ter uso comercial | sim nas duas (uma FAQ diz "inclusive para uso comercial", busca) | sim: formato da FAQ e Souza et al. 2020 | **CI em conflito** / não | não (rede privada) | FAQ lida; o resto, busca | **com atribuição**, se for CC BY; **com CI**, se for BY-SA. Confirmar antes | [FAQ](https://brasil.mapbiomas.org/faq/), [marca](https://brasil.mapbiomas.org/en/?p=904) |
| Trase | CC BY 4.0 cobre gráficos, mapas e representações do site; "Licensing is determined for each individual data set". Uso comercial: "please get in touch with us at info@trase.earth". Parte do insumo é comprada de terceiros | **só após contato** | sim, com link | não achei | não | lido | **incerto**: não vender antes da resposta | [termos](https://trase.earth/terms-of-use), [soja](https://trase.earth/open-data/datasets/supply-chains-brazil-soy) |
| SEEG | O relatório da coleção 13 diz que não é licença para reinterpretar ou revender; comercializar exige autorização prévia e expressa do Observatório do Clima. Outra publicação (metano) é CC BY 4.0. A da plataforma, não achei | **não sem autorização** | sim | restrição comercial | não | busca (o PDF recusou a leitura) | **não**, salvo autorização do OC | [relatório](https://seeg.eco.br/wp-content/uploads/2026/03/SEEG13-relatorio-analitico-BR.pdf), [metano](https://seeg.eco.br/wp-content/uploads/2026/08/SEEG13-solucoes-metano-digital.pdf) |
| MDIC: Comex Stat | n/a | n/a | por cautela | n/a | sim | lido (ausência) | **incerto** | [MDIC](https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta) |
| MTE: Lista Suja * | n/a. A portaria vigente citada na página é a MTE/MDHC/MIR 18/2024, cujo texto não li | n/a | por cautela | n/a | sim | lido (ausência) | **incerto** | [MTE](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/inspecao-do-trabalho/areas-de-atuacao/combate-ao-trabalho-escravo-e-analogo-ao-de-escravo) |
| MTE: RAIS e CAGED (não identificados) | A página de dados abertos fala em "uso livre sem restrição de licenças", sem nomear RAIS ou CAGED | provável | por cautela | n/a | sim | lido | **incerto** (risco baixo) | [dados abertos](https://www.gov.br/trabalho-e-emprego/pt-br/acesso-a-informacao/dados-abertos) |
| MDS: CadÚnico (indicador por município) | A página fala em "uso livre sem restrição de licenças", sem nomear o conjunto | provável | por cautela | n/a | sim | lido | **incerto** (risco baixo) | [MDS](https://www.gov.br/mds/pt-br/acesso-a-informacao/dados-abertos) |
| CGU: Garantia-Safra e Seguro-Defeso * | A API do Portal da Transparência seria de uso livre pelo Decreto 8.777; não achei licença dos downloads | provável | por cautela | n/a | sim | busca | **incerto** (risco baixo) | [API](https://portaldatransparencia.gov.br/api-de-dados) |
| Sedec / S2iD: desastres | n/a. O site recusou a leitura | n/a | por cautela | n/a | sim | não lido | **incerto** | [S2iD](https://s2id.mi.gov.br/) |
| Receita: CAFIR | n/a na página de dados abertos | n/a | por cautela | n/a | sim | lido (ausência) | **incerto** | [Receita](https://www.gov.br/receitafederal/pt-br/acesso-a-informacao/dados-abertos) |
| Receita: CNPJ * | Igual ao CAFIR. O pipeline ainda **não usa** | n/a | por cautela | n/a | sim | lido (ausência) | **incerto** | [Receita](https://www.gov.br/receitafederal/pt-br/acesso-a-informacao/dados-abertos) |
| Base dos Dados (espelho de parte das tabelas) | § 6.1 dos termos: a propriedade intelectual é de terceiros e segue "suas respectivas políticas de uso". Os termos descrevem uma assinatura com dados exclusivos | não diz | recomendada | não | não | lido | vale a licença da fonte original; conferir se alguma tabela veio do plano pago | [termos](https://basedosdados.org/terms) |

\* Tem ou pode ter CPF, CNPJ ou nome. Licença aberta não dispensa a LGPD.

O CNEFE é do IBGE, não da Receita.

## O que muda na venda das fontes compartilha-igual

ODbL 1.0 ([texto](https://opendatacommons.org/licenses/odbl/1-0/)) e CC BY-SA 4.0
([texto](https://creativecommons.org/licenses/by-sa/4.0/legalcode.en)) permitem cobrar. O que
muda é o que o comprador recebe:

| Entrega | Consequência provável (a confirmar) |
|---|---|
| Download em lote ou API com tabela derivada (ODbL 4.4) | A base derivada sai sob ODbL, e o comprador pode redistribuí-la |
| Relatório, mapa ou laudo com ODbL (*Produced Work*, 4.5 e 4.6) | Não precisa ser ODbL, mas leva aviso de origem e oferta da base derivada, ou das alterações, em formato legível por máquina |
| Base coletiva com tabelas separadas (ODbL 4.5) | Só a parte ODbL fica sob ODbL. Vale guardar cada fonte em tabela própria |
| Material adaptado de PRODES/DETER (CC BY-SA 3(b)) | Se compartilhado com o público, a mesma licença; sem termo que tire direito do comprador (2(a)(5)(C)) |
| Checagem de carteira entregue a um cliente | Pode não ser "público" no sentido da licença. É a pergunta mais importante para o plano Carteira |

**Para o advogado:**
1. O compartilha-igual alcança somas factuais por município, dado o art. 7º, § 2º, e o art. 87 da
   Lei 9.610 e a seção 8(a) da CC BY-SA 4.0?
2. Entregar o resultado a um único cliente conta como uso público (ODbL) ou *Share* (CC BY-SA)?
3. Uma linha que cruza PRODES e crédito herda as duas licenças ao mesmo tempo? Elas são compatíveis?

Até a resposta: guardar cada fonte em tabela própria, não misturar PRODES/DETER com ODbL num só
download e deixar essas fontes fora do download em lote pago.

## O que falta perguntar

Na ordem do produto (Carteira primeiro). Via Fala.BR para os federais; e-SIC do estado para SEMA-MT
e SEMAS-PA. O texto-base: "o conjunto X pode ser reutilizado em produto comercial, com adaptação e
citação da fonte? Sob que licença, e com que forma de citação?"

| Órgão | Pergunta a mais |
|---|---|
| INPE | CC BY-SA vale para o dado bruto ou para o portal? Exige que um relatório pago saia em BY-SA? Focos e SISAM têm licença? |
| IBAMA | O que é "Outra (Aberta)"? Uso de CPF/CNPJ em checagem de terceiros? |
| ICMBio | Licença dos embargos e dos polígonos |
| SEMA-MT, SEMAS-PA | Há licença ou norma estadual de dados abertos para as áreas embargadas e a LDI? |
| SFB (SICAR) | Licença do polígono do imóvel e termo de uso do download; o alcance do termo de sigilo |
| INCRA | Licença de SIGEF, SNCI e assentamentos; nome do titular |
| FUNAI | "Reproduzidos" inclui adaptação e uso comercial? |
| MTE | Lista Suja em checagem paga: há limite na portaria? Licença de RAIS e CAGED |
| BCB | Licença das tabelas do SICOR e do ESTBAN; a ODbL da MDCR vale para elas? |
| MapBiomas | CC BY 4.0 ou CC BY-SA para as estatísticas da coleção 11? |
| SEEG / Observatório do Clima | Autorização para uso comercial dos dados municipais |
| Trase (info@trase.earth) | Autorização comercial e quais colunas vêm de dado comprado |
| IBGE | Uso comercial dos agregados do SIDRA e das malhas |
| BNDES, INMET, MDIC, MDS, CGU, Sedec, Receita | Confirmar a licença do conjunto; no BNDES, o alcance da ODbL |

## Antes de publicar no Zenodo

`CITATION.cff` e `.zenodo.json` estão prontos, **sem licença**: o repositório não tem `LICENSE`, e
as fontes compartilha-igual limitam a escolha.
- O dono escolhe a licença do código e a dos dados (podem ser diferentes) e a acrescenta nos dois arquivos.
- **Não ligue a integração com o GitHub antes disso**: um depósito aberto pede licença, e o padrão
  do Zenodo pode não ser o que o dono quer.
- Um depósito público de **dados** com SEEG e Trase redistribui essas fontes. Depositar só o código,
  ou tirar os dois blocos, até a resposta.
- `version` é a última tag do repositório (`v2026.10.26`); ajustar à da publicação.
- As obras que o INPE, o MapBiomas e o Trase pedem para citar estão nas referências dos dois arquivos.
