# SOURCES.md — fontes das regras de plataforma e lei

Cada afirmação de plataforma ou lei que este pacote usa, com a fonte e a
data em que foi verificada. Regra de plataforma envelhece: se algo aqui
contradiz o que o Instagram estiver fazendo quando você ler, o Instagram
está certo. Verificado em **06/12/2026**, salvo indicação em contrário.

## Confirmado

### Limite de 5 hashtags por post ou Reel

- **Afirmação no pacote:** o Instagram limita posts e Reels a 5 hashtags,
  no lugar do antigo limite de 30. (`ig-legenda`, README)
- **Fonte:** conta oficial @creators, no Threads, em 18/12/2025, anunciando
  que o Instagram passaria a permitir até 5 hashtags por post ou Reel; a
  Central de Ajuda do Instagram diz "You can use up to 5 tags on a post".
- **Verificação:** 06/12/2026, por fontes secundárias que citam o anúncio e
  a Central de Ajuda:
  - https://aubrium.com/blog/how-many-hashtags-on-instagram
  - https://www.biogpt.io/how-many-hashtags-should-you-use-on-instagram/
  - https://eksis.io/blog/how-many-hashtags-to-use

### Guia do CONAR para publicidade por influenciadores (2026)

- **Afirmação no pacote:** o guia do CONAR foi atualizado em maio de 2026
  e vale desde 01/06/2026; publicidade precisa de identificação visível e
  imediata, sem exigir clique em "... mais"; afiliados e links rastreáveis
  contam como publicidade. (`ig-legenda`, `ig-reel`, `ig-stories`, README)
- **Fonte:** nova edição do Guia de Marketing e Publicidade por
  Influenciadores Digitais do CONAR, aprovada em 11/05/2026, publicada em
  12/05/2026, com efeitos a partir de 01/06/2026.
- **Verificação:** 06/12/2026:
  - https://cesconbarrieu.com.br/marketing-de-influencia-conar/
  - https://www.pdka.com.br/novo-guia-do-conar-atualiza-publicidade-com-influenciadores-afiliados-e-inteligencia-artificial/

### Sorteio: autorização prévia e prazo

- **Afirmação no pacote:** sorteio de empresa para divulgar a marca depende
  de autorização prévia da Secretaria de Prêmios e Apostas (SPA) do
  Ministério da Fazenda, e a concessão leva em média 15 dias.
  (`ig-legenda`, `ig-plano`, README)
- **Fonte:** Lei 5.768/1971, art. 1º (distribuição gratuita de prêmios a
  título de propaganda depende de prévia autorização do Ministério da
  Fazenda); pedido feito no Sistema de Controle de Promoção Comercial
  (SCPC). A página do serviço no gov.br informa concessão em média de 15
  dias corridos.
- **Verificação:** 06/12/2026, por fontes secundárias que citam a lei e a
  página do gov.br:
  - https://blog.ton.com.br/como-fazer-um-sorteio-online/
  - https://trakto.studio/blog/instagram-giveaway-post
- **Nuance:** os "15 dias" são uma média informada pelo gov.br, não um
  prazo legal. Outras fontes citam 15 dias úteis, e há regra de pedir com
  40 a 120 dias de antecedência, com decisão em até 30 dias. Não prometa
  data de sorteio antes de confirmar no gov.br — e isto não é assessoria
  jurídica.

### Duração do Reel: 3 minutos é o limite de recomendação

- **Afirmação no pacote:** 3 minutos é o limite para o Reel continuar
  sendo recomendado para quem não segue a conta; o aplicativo aceita
  gravar vídeos mais longos. (`ig-reel`)
- **Fonte:** Central de Ajuda do Instagram ("Reels over 3 minutes won't be
  recommended to new audiences") e guia oficial de Reels ("de três segundos
  a três minutos"). A Central de Ajuda também diz que dá para gravar e
  editar vídeos de até 20 minutos — ou seja, 3 minutos é o limite de
  recomendação, não o máximo absoluto do aplicativo.
- **Verificação:** 06/12/2026:
  - https://about.instagram.com/blog/tips-and-tricks/how-to-make-instagram-reels?locale=pt_BR
  - https://www.feedhive.com/blog/instagram-reels-length
  - https://aubrium.com/blog/how-long-should-instagram-reels-be

### Área segura de Reels e Stories (1080x1920)

- **Afirmação no pacote:** texto essencial entre y=269 e y=1248, com 65
  pixels livres de cada lado, e 130 pixels livres na direita na metade de
  baixo (botões de ação). (`ig-reel`, `ig-stories`)
- **Fonte:** Guia de Anúncios da Meta para Reels e Stories: deixar livres
  14% do topo, 35% da base e 6% de cada lado. Em 1080x1920, isso dá 269 px
  em cima, 672 px embaixo (y=1248) e 65 px dos lados. É uma margem
  conservadora, feita para anúncios; no orgânico a interface cobre menos,
  mas usar a mesma margem nos dois formatos evita retrabalho.
- **Verificação:** 06/12/2026, por fontes secundárias que citam o Guia de
  Anúncios da Meta e convertem as porcentagens para pixels:
  - https://uplads.com/tools/safe-zone-checker/instagram-reels
  - https://www.wavevision.io/blog/tiktok-reels-shorts-safe-zones
- **Status:** a página oficial da Meta não foi aberta diretamente nesta
  sessão — a porcentagem (14% / 35% / 6%) está confirmada por várias
  fontes secundárias independentes, mas confira o Guia de Anúncios antes
  de citar como regra oficial da Meta.

## Não verificado nesta sessão

- **LGPD** (mencionada em `ig-stories`, `ig-dm` e no README): não foi
  re-verificada em 06/12/2026. As afirmações do pacote são genéricas
  (não guardar telefone de quem respondeu enquete, não pedir CPF) e não
  fazem promessa de prazo ou artigo.
- **Limite de 2.200 caracteres da legenda e corte de 125 caracteres no
  feed** (`ig-legenda`): não foram re-verificados nesta sessão.
- **Limite de 20 slides por carrossel** (`ig-carrossel`): não foi
  re-verificado nesta sessão.
