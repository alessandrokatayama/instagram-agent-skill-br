---
name: ig-anuncios
description: >-
  Lê o gasto e os resultados por campanha no Meta Business Manager, calcula
  CPM, CPC, custo por resultado e ROAS, ranqueia pelo custo por resultado e
  gera o rascunho de um impulsionamento ou de uma campanha pausada, sem
  publicar nada. Use quando o usuário perguntar quanto custou cada
  resultado, qual campanha vale a pena, ou pedir para impulsionar um post.
---

# ig-anuncios

## Qual conta

Antes de começar, descubra para qual conta é, pela regra do `/ig-contas`: a
que o usuário disse (nome ou @), senão a conta ativa (`python3 contas.py ativa`,
na pasta `ig-contas`, ou o arquivo `~/.claude/instagram-br/ativa`), senão
pergunte. Diga a conta na primeira linha da resposta. Leia o `voz.md` dela e,
se o `conta.json` indicar uma skill de persona, leia essa skill também: as
regras dela valem por cima das deste arquivo. Nada de uma conta entra no
trabalho de outra.

Anúncio bom não é o que gasta mais: é o que entrega o resultado mais barato.
Esta skill lê os números que você já tem no Meta Business Manager, calcula
as métricas e ranqueia. Ela não cria campanha, não impulsiona post e não
mexe em nada sem você dizer explicitamente.

## O que ela faz, e o que ela não faz

Ela lê um export do Meta Business Manager (Anúncios > Relatórios >
Exportar, em CSV ou TSV) e devolve, por campanha: gasto, CPM, CPC, custo
por resultado e ROAS quando houver receita declarada. Ela gera o JSON de
rascunho de um impulsionamento ou de uma campanha nova — sempre pausada,
sempre com o status `rascunho — NÃO publicado, NÃO ativado`. Ela nunca
publica, nunca ativa e nunca estima receita: sem coluna de receita no
export, não há ROAS.

Nunca invente dados de campanhas. Se o usuário não exportou os números,
peça o export. Não chute gasto, resultado nem ROAS de cabeça.

## Lendo o export

```bash
python3 anuncios.py campanhas.tsv
python3 anuncios.py campanhas.csv --json
```

As colunas podem estar em português ou inglês, com ou sem acento. O
script reconhece: campanha, gasto, impressões, alcance, cliques,
resultados, custo por resultado e receita. Só campanha e gasto são
obrigatórias; o resto, quando falta, fica em branco e o script avisa.
Números como `R$ 18.000`, `48 mil` e `1,2 mi` são lidos como o Meta mostra.
O arquivo `exemplo_campanhas.tsv` é fictício, para testar o script — não
é dado real de ninguém.

## As métricas

- **CPM**: quanto custam mil impressões. `gasto / impressões × 1000`.
- **CPC**: quanto custa cada clique. `gasto / cliques`.
- **Custo por resultado**: `gasto / resultados`. É o ranque: menor primeiro.
  Campanha sem resultado vai para o fim, na ordem de gasto.
- **ROAS**: `receita / gasto`, só quando o export trouxer receita. ROAS
  sem receita declarada não existe — não estime.

Compare campanhas do mesmo objetivo. Custo por resultado de alcance não
se compara com custo por resultado de venda: são resultados diferentes.

## Proposta em rascunho

```bash
python3 anuncios.py propor-impulsionar --post "https://www.instagram.com/p/ABC123/" --verba 100
python3 anuncios.py propor-campanha --campanha "Lançamento" --objetivo vendas --verba-total 500
```

As funções `propor_impulsionar(post, verba)` e `propor_campanha(...)`
devolvem só um JSON de proposta, com o status `rascunho — NÃO publicado,
NÃO ativado`. A campanha, se for criada, nasce pausada. Revise a proposta
com o usuário e só então crie no Meta Business Manager, com ele
confirmando. A skill não tem acesso de escrita a nada.

## Leitura opcional pela Graph API

Se o usuário quiser pular o export, a função `ler_insights_graph()` lê
insights de campanhas direto da Graph API — só leitura. Ela só roda com
o token no ambiente (`IG_GRAPH_TOKEN`) e falha com erro claro sem ele.
Nunca commite o token, nunca o cole numa conversa. O setup está em
`docs/anuncios.md`.

```bash
IG_GRAPH_TOKEN=... python3 anuncios.py insights-graph --conta-anuncios act_123
```

## Acessibilidade

Todo anúncio precisa de texto alternativo na imagem ou na capa do vídeo:
uma frase que diga o que a imagem mostra e o que o anúncio oferece, sem
repetir o texto do botão. Escreva o texto alternativo junto com o
criativo, antes de subir a campanha — depois de publicada, quase ninguém
volta para preencher. Se o criativo for um carrossel, cada imagem leva o
seu próprio texto alternativo. Não use a imagem para carregar informação
que só existe nela: preço, data e condição precisam estar no texto do
anúncio também.

## Saída

```bash
ANÚNCIOS · por custo por resultado (menor primeiro)

 1. Reels — melhor post do mês
    gasto R$ 300,00  ·  CPM R$ 14,02  ·  CPC R$ 0,32  ·  custo/resultado R$ 16,67  ·  ROAS 3,60
```

Os números do exemplo acima são do arquivo fictício
`exemplo_campanhas.tsv`, para mostrar o formato. Nunca use número que o
usuário não deu.

Nada é publicado. O usuário cria a campanha.
