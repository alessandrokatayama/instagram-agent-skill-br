# Anúncios — setup da Graph API (opcional)

A `/ig-anuncios` funciona sem nenhuma conta conectada: ela lê o CSV ou TSV
que você exporta do Meta Business Manager (Anúncios > Relatórios >
Exportar). A leitura pela Graph API é opcional, só para pular o export —
e continua sendo só leitura. Nada é publicado, criado ou ativado por
aqui, com token ou sem ele.

## Criar o app Meta

1. Abra [developers.facebook.com](https://developers.facebook.com) e crie
   um app do tipo **Empresa** (Business).
2. Em **Configurações > Básico**, anote o ID do app.
3. Adicione o produto **API de Marketing** (Marketing API) ao app.
4. Vincule o app à sua empresa no Meta Business Manager
   (**Configurações do negócio > Apps**).

## Token de acesso

1. No app, vá em **Ferramentas > Explorador da Graph API**.
2. Gere um token de usuário com a permissão **`ads_read`** (leitura de
   anúncios e insights). Sem ela, a leitura falha.
3. Para uso contínuo, troque o token curto por um token de longa duração
   (válido por cerca de 60 dias) em **Ferramentas > Depurador de token de
   acesso** — e renove antes de vencer. Token vencido falha com erro
   claro, não com dado errado.

## Usar o token

```bash
export IG_GRAPH_TOKEN="seu-token-aqui"
export IG_AD_ACCOUNT_ID="act_123456789"
python3 skills/ig-anuncios/anuncios.py insights-graph
```

O ID da conta de anúncios aparece no Meta Business Manager, em
**Configurações da conta de anúncios** (o número depois de `act_`).

## Regras que não mudam

- **Nunca commite o token.** Não vai para o repositório, não vai para
  arquivo `.env` versionado, não vai para conversa colada em print.
  Se vazar, revogue em **Configurações > Básico > Redefinir o segredo
  do app** e gere outro.
- **O token não é salvo por este pacote.** O script lê da variável de
  ambiente a cada execução e não grava nada em disco.
- **Nada é publicado sem confirmação explícita do usuário.** A função
  de leitura só faz GET. As propostas de impulsionamento e de campanha
  são JSON de rascunho com o status `rascunho — NÃO publicado, NÃO
  ativado`, e a campanha, se for criada, nasce pausada. Criar qualquer
  coisa no Meta Business Manager é um passo manual, com o usuário
  confirmando.
- **Permissão mínima.** O token só precisa de `ads_read`. Não peça
  `ads_management` (escrita) para esta skill: ela não escreve nada.
