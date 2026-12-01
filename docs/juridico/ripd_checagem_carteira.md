> **RASCUNHO — revisar com advogado antes de usar**

# Relatório de impacto: checagem de carteira

Campos entre `[colchetes]` estão por preencher. Os artigos são da Lei nº 13.709/2018 (LGPD),
conferidos em 2026-12-01 no [texto compilado do Planalto](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm).
O texto é paráfrase, não transcrição.

## 1. O que é este documento

O relatório de impacto (RIPD) é documentação **do controlador** (art. 5º, XVII). Na checagem de
carteira, o cliente decide o uso da lista e é o controlador (art. 5º, VI); `[EMPRESA]` processa
a lista em nome dele e é operadora (art. 5º, VII). Este texto descreve a operação para o cliente
usar no RIPD dele.

`[EMPRESA]` é controladora de dois conjuntos:
- os dados de conta, contrato e cobrança;
- as cópias das bases públicas que citam pessoas (Lista Suja, autos e embargos).

O conteúdo mínimo segue o art. 38, parágrafo único: tipos de dados, metodologia de coleta e de
segurança, medidas e salvaguardas.

## 2. A operação

| Item | Descrição |
|---|---|
| Entrada | Lista do cliente: CPF, CNPJ, código do CAR ou polígono, um por linha. Nome, telefone, renda e valor de crédito não são pedidos, e a coluna que vier a mais é descartada na leitura |
| Cruzamento | Só com camadas públicas: embargos, PRODES/DETER, terra indígena, unidade de conservação, florestas públicas, assentamentos e Lista Suja |
| Saída | Por item: cada apontamento, a fonte e a data da fonte |
| Onde roda | Computador de `[EMPRESA]`, sem servidor exposto à internet |
| Canal de envio | `[definir: canal cifrado]`. E-mail aberto não serve |
| Titulares | Produtores rurais pessoa física, sócios, proprietários de imóvel. Dados de empresa, por si, não são dado pessoal |
| Dado sensível (art. 5º, II) | Nenhum é pedido |
| Volume | `[itens por lista, listas por mês]` |

O crédito por imóvel do SICOR **não entra**: não é consultado, mostrado nem vendido.

CAR e polígono são tratados como dado pessoal quando levam a uma pessoa natural.

## 3. Ciclo de vida

1. O cliente envia a lista e o resumo criptográfico do arquivo.
2. A lista é gravada em pasta cifrada, fora de cópia de segurança e de sincronização em nuvem.
3. O cruzamento roda e gera o relatório.
4. O relatório é entregue pelo mesmo canal e o cliente confirma o recebimento.
5. Lista, relatório e intermediários são apagados em até `[7]` dias da entrega, ou antes, a pedido
   (arts. 15 e 16).
6. Se o contrato prever monitoramento, a lista fica guardada durante a vigência, com revisão a cada `[6]`
   meses, e é apagada no fim.

**O que fica.** O registro das operações (art. 37) guarda: cliente, data, quantidade de itens,
camadas e versão de cada uma, data do apagamento e um código de integridade do arquivo. Nunca
guarda CPF, CNPJ, CAR ou polígono. O código é HMAC com chave própria, e não hash puro: o hash de
uma lista curta de CPFs pode ser descoberto por tentativa.

## 4. Base legal

Cabe ao controlador escolher. Hipóteses a discutir com o advogado:
- obrigação legal ou regulatória do cliente (art. 7º, II), se for instituição sujeita às normas de
  crédito rural. O texto do MCR está **a conferir**;
- proteção do crédito (art. 7º, X);
- legítimo interesse (art. 7º, IX, e art. 10), com teste de balanceamento próprio.

Para as bases públicas, `[EMPRESA]` precisa respeitar a finalidade, a boa-fé e o interesse público
que justificaram a publicação (art. 7º, § 3º) e, em novo uso, ter propósito legítimo e específico
e preservar os direitos do titular (art. 7º, § 7º).

## 5. Necessidade e proporcionalidade (art. 6º)

- **Finalidade e adequação:** a lista só serve à checagem contratada. Não vira base, não treina
  modelo, não é comparada com a de outro cliente.
- **Necessidade:** um identificador por linha basta.
- **Qualidade:** cada apontamento traz a fonte e a data, e o relatório avisa o que a fonte não cobre.
- **Transparência:** a política de privacidade descreve o serviço. Avisar os titulares cabe ao
  controlador (art. 9º).
- **Não discriminação:** não há nota, ranking nem recomendação de negar crédito.

## 6. Riscos e medidas

| Risco | Prob. | Dano | Medida | Resta |
|---|---|---|---|---|
| Vazamento da lista | baixa | alto | pasta cifrada, uma pessoa com acesso, fora de backup, apagamento rápido | `[avaliar]` |
| Apontamento errado (homônimo, polígono deslocado, base velha) | média | alto | casar por CPF/CNPJ ou CAR e nunca só por nome; mostrar fonte, data e sobreposição; canal de contestação | `[avaliar]` |
| Cliente negar crédito só pelo relatório | média | alto | termo exige revisão humana; o relatório não decide (art. 20) | `[avaliar]` |
| Lista usada para outro fim | baixa | alto | contrato, registro por operação | `[avaliar]` |
| Cliente enviar dado que não podia | média | médio | declaração de base legal no contrato; descarte de coluna a mais | `[avaliar]` |
| Agregado da carteira revelar grupo cortado do mapa aberto | média | alto | corte de 5 e teste de resíduo contra o já publicado (`pipeline/residuo.py`) | `[avaliar]` |
| Arquivo apagado continuar recuperável | média | médio | disco cifrado e descarte da chave do lote | `[avaliar]` |
| Incidente sem reação | baixa | alto | roteiro: conter, avisar o cliente em `[24]` h, preservar evidência; o controlador comunica à ANPD e ao titular quando houver risco ou dano relevante (art. 48) | `[avaliar]` |

## 7. Direitos do titular (arts. 18 a 20)

O titular pede ao controlador. O pedido que chegar a `[EMPRESA]` é repassado ao cliente em `[2]`
dias úteis. A declaração completa de acesso tem prazo de até 15 dias do pedido (art. 19, II). Depois do
apagamento, `[EMPRESA]` responde que não tem mais a lista; o relatório está com o cliente. Sobre
as bases públicas, atende como controladora e indica o órgão de origem para a correção.

## 8. A fazer antes do primeiro cliente

- [ ] Escolher e testar o canal de envio e o apagamento.
- [ ] Indicar o encarregado (art. 41) ou confirmar se há dispensa aplicável.
- [ ] Se algum fornecedor tratar dado fora do Brasil, ver a transferência internacional (art. 33).
- [ ] Conferir o prazo da ANPD para comunicar incidente.
- [ ] Conferir a licença de cada fonte para uso comercial.
- [ ] Preencher o risco que resta e a decisão de prosseguir.

Responsável: `[nome]`. Revisão: a cada `[12]` meses ou quando o tratamento mudar. Versão 0, 2026-12-01.
