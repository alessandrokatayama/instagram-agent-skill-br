---
name: ig-crise
description: >-
  Guia de crise e reputação no Instagram: classifica a severidade do
  problema, dá o checklist de resposta em 1 hora e em 24 horas, diz o que
  nunca fazer numa crise e cobre os cuidados da LGPD ao lidar com dados de
  quem reclamou. Use quando algo der errado em público, um post viralizar
  pelo motivo errado, ou um cliente expuser a conta.
---

# ig-crise

## Qual conta

Antes de começar, descubra para qual conta é, pela regra do `/ig-contas`: a
que o usuário disse (nome ou @), senão a conta ativa (`python3 contas.py ativa`,
na pasta `ig-contas`, ou o arquivo `~/.claude/instagram-br/ativa`), senão
pergunte. Diga a conta na primeira linha da resposta. Leia o `voz.md` dela e,
se o `conta.json` indicar uma skill de persona, leia essa skill também: as
regras dela valem por cima das deste arquivo. Nada de uma conta entra no
trabalho de outra.

Crise no Instagram não se resolve com post bonito: se resolve com
resposta rápida, verdadeira e no lugar certo. Esta skill não apaga
comentário, não bloqueia crítico e não inventa desculpa — ela organiza a
resposta.

## Classificação de severidade

Classifique antes de responder. A severidade decide a velocidade e quem
precisa estar na conversa.

- **Nível 1 — ruído**: um ou dois comentários negativos isolados, sem
  compartilhamento. Responda no próprio comentário, com calma, e siga.
- **Nível 2 — reclamação pública**: cliente insatisfeito com print,
  story marcando a conta ou post com engajamento crescendo. Responda em
  até 1 hora e leve a conversa para o direct.
- **Nível 3 — viralização negativa**: o post está sendo compartilhado
  por contas maiores, chegando comentário em massa ou imprensa. Acione
  quem decide na empresa antes de responder qualquer coisa.
- **Nível 4 — risco legal ou de segurança**: acusação de crime, fraude,
  dano à saúde, vazamento de dados ou ameaça. Não responda no impulso:
  fale com um advogado antes de qualquer manifestação pública.

Se não souber o nível, trate como o nível acima. Subestimar uma crise
custa mais que exagerar na resposta.

## Checklist de resposta em 1 hora

- [ ] Pause os posts agendados: nada de conteúdo leve no meio da crise.
- [ ] Leia tudo antes de responder: o post original, os comentários e
  os compartilhamentos. Não responda pelo resumo de alguém.
- [ ] Responda no lugar onde a crise está, não só no direct. Quem está
  assistindo precisa ver que você respondeu.
- [ ] Reconheça o fato, sem admitir culpa que você não apurou: "vimos o
  relato, estamos apurando e voltamos com uma resposta".
- [ ] Diga quando volta: hora e canal. E volte na hora dita.
- [ ] Leve o caso individual para o direct, com nome de quem atende.

## Checklist de resposta em 24 horas

- [ ] Apure o que aconteceu com quem estava envolvido, antes de
  escrever a versão final.
- [ ] Publique a resposta completa: o que aconteceu, o que foi feito e
  o que muda para não acontecer de novo. Sem jargão, sem "lamentamos o
  ocorrido" genérico.
- [ ] Responda quem comentou na primeira resposta e não recebeu retorno.
- [ ] Revise os posts agendados da semana: adie o que soar insensível.
- [ ] Registre o caso no histórico da conta: o que foi, como respondeu,
  o que aprendeu. A próxima crise começa com esse registro.

## O que nunca fazer

- Nunca apague o comentário ou o post criticado para "sumir com o
  problema": o print já existe e apagar vira a segunda crise.
- Nunca bloqueie quem reclamou em público, nem responda com ironia ou
  com "manda no direct" seco, sem reconhecer o problema.
- Nunca culpe o cliente, o algoritmo ou um funcionário pelo nome.
- Nunca prometa o que não pode cumprir, nem invente um fato para
  encerrar a conversa.
- Nunca responda no calor: escreva, espere dez minutos, releia e só
  então publique.
- Nunca use a crise para vender: post de desculpa com link de produto
  é a pior resposta possível.

## LGPD: dados de quem reclamou

Quem reclamou é um titular de dados, e a conversa é dado pessoal.

- Não publique print de direct, documento, endereço ou telefone de
  quem reclamou, nem para "provar" que você está certo.
- Não compartilhe os dados do reclamante com a equipe inteira: só quem
  precisa resolver o caso.
- Se o caso envolver dado sensível (saúde, documento, dado de menor de
  idade), redobre o cuidado e, em caso de dúvida, fale com um advogado
  antes de responder.
- Se alguém pedir a exclusão dos próprios dados, registre o pedido e
  trate como solicitação formal, não como comentário.

## Saída

```text
CRISE · nível 2 — reclamação pública

O que aconteceu: ...
Primeira resposta (em até 1h): ...
Resposta completa (em até 24h): ...
Posts pausados: ...
```

Nada é apagado nem bloqueado sem o usuário decidir. A skill organiza a
resposta; a decisão é dele.
