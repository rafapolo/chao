# Plano de negócio: vender acesso ao Chão

Aberto em 2026-12-01. As funcionalidades estão em [`produto_pago.md`](produto_pago.md).

Decidido em 2026-12-01:
- **Primeiro segmento:** cooperativas de crédito (plano Carteira) e prefeituras e Emater
  (plano Município e o piloto da Emater-Rio).
- **Servidor:** VPS com haloy.
- **Empresa:** ME no Simples Nacional, com contador.

Por isso, a demo da semana 3–8 é a checagem de carteira, não a de polígono EUDR.

**Atualizado no fim de 2026-12-01** (detalhes em [`handoff_2026-12-01.md`](handoff_2026-12-01.md)):
- A demo da checagem de carteira existe: `pipeline/checa_carteira.py` (15 s por 1.000 CARs).
  Por enquanto sem servidor: o cliente manda a lista e recebe a pasta de resultado.
- **Licenças** (`docs/licencas.md`): nenhuma fonte ficou liberada sem condição. SEEG e Trase
  saem de tudo o que é vendido; PRODES e DETER (CC BY-SA) e SCR.data e BNDES (ODbL) pedem
  atribuição e compartilha-igual. Perguntar ao advogado se um laudo a um cliente aciona isso.
- O Chão é MIT (código) e CC BY-SA 4.0 (o que é próprio): concorrentes podem reusar com
  crédito. O que se vende é o serviço, a atualização e a confiança, como já dizia a seção 3.
- Monitoramento é rodar de novo com `--desde`, não aviso automático.


Preço, receita e disposição a pagar abaixo são **hipóteses**, a confirmar nas entrevistas
da seção 6. Nenhuma saiu de conversa com cliente.

## 1. Resumo

O Chão junta, num lugar só e já limpas, as bases públicas do campo brasileiro por município,
de 1974 a 2025:
- produção;
- uso da terra;
- crédito;
- desmatamento, fogo e embargos;
- clima;
- mercado e trabalho;
- o imóvel do CAR.

Bancos, tradings e seguradoras gastam esse trabalho de limpeza e cruzamento toda vez, ou
pagam caro a quem o faz.

O que vendemos é o **trabalho em cima do dado**, não o dado, que é público:
- checagem de carteira e de fornecedor;
- monitoramento;
- API;
- séries limpas;
- relatórios.

O mapa continua aberto e de graça: é a vitrine e a prova de qualidade.

## 2. O problema de quem paga

| Comprador | Dor | Por que paga agora |
|---|---|---|
| Banco, cooperativa de crédito, fintech agro | Provar que não financia imóvel sem CAR, embargado, em TI/UC ou com desmatamento ilegal | Seção 9 do capítulo 2 do Manual de Crédito Rural, endurecida desde 2021 (Resolução BCB 140/2021, CMN 5.193/2024, CMN 5.268/2025; texto vigente **a conferir**). Multa e reputação |
| Trading, exportador, frigorífico | Provar ao comprador europeu que a origem não desmatou depois de 31/12/2020 | EUDR: grandes e médios a partir de 30/12/2026, micro e pequenos em 30/06/2027 |
| Seguradora e resseguradora | Precificar risco por município e cultura sem série limpa e longa | Subvenção do PSR, perdas climáticas crescentes |
| Consultoria ESG, certificadora | Montar relatório de território do zero a cada cliente | Tempo de analista |
| Prefeitura, secretaria estadual | Não tem analista de dados; precisa de plano e de prestação de contas | Orçamento pequeno, mas recorrente |
| Emater, cooperativa de produção | Responder "o que plantar aqui" com dado | Não paga; dá legitimidade e casos de uso |

Tamanho, com números que o próprio Chão mede:
- O crédito rural do SICOR somou R$ 422 bi em 2023/24, e cada operação passa pela checagem
  socioambiental.
- O CAR tem 716 M ha cadastrados, e são 5.570 municípios.

## 3. Concorrência e diferencial

Já vendem checagem socioambiental e EUDR no Brasil:
- Agrotools;
- Serasa Experian Agro;
- TerraMagna;
- Traive;
- certificadoras.

O MapBiomas dá o alerta de graça. Não sabemos os preços deles: levantar nas entrevistas.

O diferencial do Chão:
- **Amplitude:** 15 fontes e 50 anos juntos, com as armadilhas de cada uma documentadas.
  Concorrente de checagem costuma ter só desmatamento e embargo.
- **Transparência:** cada número diz de que fonte e de que versão veio, e o mapa aberto
  deixa qualquer um conferir. Auditoria valoriza isso.
- **Custo:** uma operação enxuta, que pode cobrar menos de cooperativa e de prefeitura.
- **Contexto do município:** produção, clima, crédito e gente ao lado do alerta, o que o
  concorrente de checagem não mostra.

Não é diferencial: um dado exclusivo. Tudo é público, e um concorrente com dinheiro copia
a junção.

## 4. Produto e preço (hipóteses)

| Plano | Para quem | O que leva | Preço (hipótese) |
|---|---|---|---|
| **Aberto** | Todos | O mapa de hoje, as páginas de cultura, CSVs das culturas | Grátis |
| **Município** | Prefeitura, secretaria | Painel e relatório anual do município, alerta de fogo e desmatamento | R$ 3–8 mil/ano |
| **Pro** | Consultoria, pesquisa, jornalismo, agtech | Download em lote (parquet/CSV), API com limite, relatório com marca, mapa embutível | R$ 1–3 mil/mês |
| **Carteira** | Cooperativa de crédito, banco, fintech | Checagem de lista de CAR ou CPF/CNPJ e monitoramento com aviso | Por imóvel: R$ 2–10 a checagem, R$ 0,50–2/mês monitorado; mínimo de R$ 3–5 mil/mês |
| **EUDR** | Trading, exportador, frigorífico | Diligência por polígono, relatório com prova (versão e hash), GeoJSON para o TRACES | Por polígono, como a Carteira; ou pacote anual |
| **Projeto** | Estado, banco grande, fundação | Painel ou estudo sob encomenda | R$ 30–150 mil por projeto |

Para custear o mapa aberto, sem venda: editais de dados abertos e de clima (FAPERJ,
Instituto Clima e Sociedade, fundações, Fundo Amazônia).

Limite fixo do produto (ver `produto_pago.md`, seção 0):
- Crédito do SICOR por imóvel não se vende.
- Todo agregado pago passa pela conta de diferença contra o que já foi publicado.

## 5. Como vender

**Canais:**
- **Venda direta** para cooperativas de crédito (Sicredi e Sicoob têm centenas de
  singulares, cada uma decide a própria compra), fintechs agro e tradings médias.
  Começa por e-mail frio com uma checagem de amostra **feita com a lista pública do
  próprio cliente** (municípios onde ele opera, nunca dado dele que não recebemos).
- **Parcerias:** a Emater-Rio, por um Acordo de Cooperação Técnica, sem dinheiro; e
  consultorias ESG que revendem o relatório.
- **Conteúdo:** o mapa aberto, as páginas de cultura (já indexadas pelo sitemap) e notas
  curtas com um achado por mês (como "o morango de Nova Friburgo rende R$ 111/m²"), para
  jornalismo e LinkedIn.
- **Eventos:** feiras e congressos de crédito rural, cooperativismo e agro (lista a
  levantar).
- **Compra pública:** dispensa de licitação nos valores pequenos (conferir o teto do ano
  com contador), ata de registro de preço de consórcio de municípios.

**Argumento de venda por comprador**, em uma linha:
- Cooperativa: "a checagem do MCR da sua carteira inteira, com a fonte de cada impedimento,
  por menos do que um analista."
- Trading: "o polígono do fornecedor contra PRODES e DETER depois de 2020, com a prova da
  versão do dado, pronto para o TRACES."
- Seguradora: "50 anos de produtividade por município e cultura, limpos, com as perdas
  marcadas."
- Prefeitura: "o retrato do campo do seu município, comparado com os vizinhos, todo ano."

## 6. Os primeiros 90 dias

| Semanas | O quê | Pronto quando |
|---|---|---|
| 1–2 | Licença comercial de cada fonte (`produto_pago.md` §0); abrir a empresa; termos e LGPD | Lista de fontes vendáveis; CNPJ |
| 1–4 | **20 entrevistas**: 6 cooperativas de crédito, 4 tradings ou exportadores (café e cacau também), 3 seguradoras, 4 consultorias ESG, 3 prefeituras ou secretarias. Perguntar quanto pagam hoje, a quem, e o que falta | Disposição a pagar medida por segmento; decide qual plano vem primeiro |
| 2–6 | **Piloto com a Emater-Rio** na Região Serrana: "o que plantar aqui" para Nova Friburgo e os vizinhos | Acordo assinado e uma página pública do piloto |
| 3–8 | **Demonstração de checagem por polígono**: o protótipo do `baixa_imovel.py` com polígono enviado, num servidor pequeno | Demo que roda em reunião |
| 6–12 | **Primeiro cliente pago**: uma cooperativa de crédito ou uma trading média, em piloto pago de 3 meses com desconto | Contrato assinado |
| 8–12 | Inscrição em um edital de financiamento | Proposta enviada |

## 7. Empresa, custos e receita

- **Forma jurídica:** ME no Simples Nacional. O CNAE (tratamento de dados, desenvolvimento
  ou licenciamento de software) e o anexo do Simples ficam a conferir com contador; MEI não
  cobre a atividade.
- **Custos fixos (hipótese):** servidor de R$ 200–500/mês, contador de R$ 300–600/mês,
  domínio, e-mail e emissor de nota, seguro de responsabilidade civil quando houver cliente
  de carteira. Total de R$ 1–2 mil/mês, sem salário.
- **Receita do ano 1, cenário ilustrativo** (não é previsão):
  - 1 cooperativa no plano Carteira a R$ 4 mil/mês;
  - 3 clientes Pro a R$ 1,5 mil/mês;
  - 5 municípios a R$ 5 mil/ano;
  - 1 projeto de R$ 60 mil.

  Somados, dão cerca de R$ 190 mil/ano. Metade disso já paga o tempo de uma pessoa e a
  infraestrutura.

## 8. Riscos

| Risco | O que fazer |
|---|---|
| O dado é público: um concorrente com dinheiro copia a junção | Vender serviço, velocidade de atualização e confiança, não a base |
| Licença de alguma fonte veda uso comercial | Seção 0 do backlog antes de cobrar; a fonte fica só no aberto |
| Vazamento por diferença entre o pago e o aberto | Teste de resíduo obrigatório em todo agregado novo |
| LGPD: lista de CPF do cliente | Apagar após processar, RIPD, contrato de operador de dados |
| Uma pessoa só: doença, férias, gargalo | Documentação (CLAUDE.md, tasks) e um parceiro técnico ou comercial |
| O beelink é máquina de casa | Produção num VPS; o beelink só extrai |
| Erro num laudo usado para negar crédito ou barrar carga | Laudo diz a fonte e a versão; contrato limita a responsabilidade; seguro |
| EUDR adiada de novo ou afrouxada | Não depender só dela: a Carteira do MCR é regra brasileira e já vale |

## 9. Métricas

- Entrevistas feitas e disposição a pagar declarada, por segmento.
- Pilotos e clientes pagos; receita recorrente mensal.
- Imóveis e polígonos checados por mês; tempo de resposta da checagem.
- Visitas ao mapa aberto e às páginas de cultura (vitrine).
- Defasagem de cada fonte entre a publicação e a entrada no Chão.
