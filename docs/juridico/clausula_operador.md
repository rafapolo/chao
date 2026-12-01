> **RASCUNHO — revisar com advogado antes de usar**

# Modelo de cláusula: operador de dados pessoais (LGPD, art. 39)

Anexo ao contrato. Campos entre `[colchetes]` por preencher. Artigos da Lei nº 13.709/2018 conferidos
em 2026-12-01 no [Planalto](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm).

**1. Papéis.** `[CLIENTE]` é Controlador e `[EMPRESA]` é Operadora dos dados pessoais da lista enviada
para a checagem (art. 5º, VI e VII).

**2. Instruções.** A Operadora trata os dados só segundo as instruções documentadas do Controlador: este
anexo, a proposta e os pedidos por escrito (art. 39). Avisa, sem demora, se entender que uma instrução
viola a lei, e pode suspendê-la até a resposta. O Controlador verifica se as instruções e as
normas são cumpridas.

**3. Objeto e dados.** Cruzamento de CPF, CNPJ, CAR ou polígono com camadas públicas. Titulares:
produtores, proprietários e sócios. Não se enviam dados sensíveis. O Controlador declara ter base legal
(art. 7º) e ter informado os titulares (art. 9º).

**4. Vedações.** A Operadora não usa a lista para fim próprio, não a junta com a de outro cliente, não a
cede, não treina modelo com ela e não a cruza com crédito por imóvel.

**5. Segurança e sigilo.** Medidas técnicas e administrativas do Apêndice (arts. 46 e 47). Quem acessa a
lista assume dever de sigilo, que continua depois do contrato.

**6. Suboperadores.** Só com autorização prévia e escrita, com as mesmas obrigações. Hoje:
`[nenhum / lista]`. Transferência internacional só com autorização e nas hipóteses do art. 33.

**7. Registro.** Cada parte mantém registro das operações (art. 37). O da Operadora guarda data, quantidade de
itens, versão das camadas, código de integridade do arquivo (HMAC) e data de apagamento, sem os
identificadores.

**8. Titulares.** A Operadora repassa o pedido do titular em `[2]` dias úteis e ajuda o Controlador a
responder (arts. 18 a 20). Não responde direto sem instrução, salvo obrigação legal.

**9. Incidente.** A Operadora avisa em até `[24]` horas de saber do incidente, com: natureza dos dados, titulares
afetados, medidas de segurança, riscos, motivo de demora e medidas de mitigação, no que souber. Cabe ao Controlador comunicar à
ANPD e aos titulares (art. 48).

**10. Relatório de impacto.** A Operadora fornece as informações do serviço para o RIPD do Controlador (arts. 5º, XVII,
e 38).

**11. Fim do tratamento.** Entregue o relatório, ou encerrado o monitoramento, a Operadora apaga lista,
relatório e intermediários em até `[7]` dias e emite declaração de apagamento. Guarda só o que a lei
autorizar (arts. 15 e 16).

**12. Verificação.** O Controlador pode pedir evidências, uma vez por ano ou após incidente, com aviso de `[10]`
dias úteis e respeito ao sigilo de outros clientes.

**13. Responsabilidade.** Cada parte responde pelo dano que causar ao violar a lei. A Operadora responde
solidariamente se descumprir a lei ou as instruções lícitas do Controlador, nos termos e com as exclusões
dos arts. 42 e 43. Regresso e limite entre as partes: `[definir]`.

**14. Vigência.** Dura enquanto houver dado tratado. Sigilo, registro e responsabilidade continuam.

## Apêndice: medidas de segurança

- [ ] Canal de envio cifrado: `[qual]`
- [ ] Disco e pasta cifrados; chave por lote
- [ ] Acesso de uma pessoa, com segundo fator
- [ ] Lista fora de backup, sincronização e histórico do git
- [ ] Apagamento por lote, com declaração
- [ ] Roteiro de incidente testado em `[data]`

Versão 0, 2026-12-01.
