# Política de fork — instagram-agent-skill-br × youtube-agent-skill-br

Os dois pacotes são do mesmo autor e compartilham um núcleo: as skills de
humanização, de nota de gancho e de mapa de batidas. Eles nasceram de
adaptações diferentes e já divergiram — esta política existe para a
divergência ser uma decisão, não um acidente.

## O núcleo compartilhado

| núcleo | Instagram | YouTube | estado em 06/12/2026 |
| --- | --- | --- | --- |
| humanizar / detectar | `ig-humano` | `yt-humano` | quase cópias: mesmos 5 critérios, mesma fórmula 60/40, mesmo PASSA ≥70; só muda o léxico (IG tem "instagram", YT tem "youtube") e o número de estruturas (16 vs 18) |
| nota de gancho | `ig-reel/gancho.py` | `yt-roteiro/gancho.py` | mesmo esqueleto (`WORD_RE`, `NUMBER_RE`, números por extenso), critérios diferentes: IG avalia TAMANHO, CONCRETO, EM JOGO, NA FRENTE e DIREÇÃO; YT avalia CONCRETO, DIREÇÃO, EM JOGO, CURIOSIDADE e TAMANHO |
| batidas | `ig-reel/batidas.py` | `yt-edicao/cortes.py` | mesma ideia (mapa de batidas cronometrado), implementações separadas |
| calibragem | `ig-reel/calibrar.py` | `yt-roteiro/calibrar.py` | portado do YouTube em 06/12/2026 (v1.2.0); o de YouTube coleta com `yt-dlp`, o de Instagram mede de TSV/JSON montado à mão, porque o Instagram não expõe transcrição pública |

## Regras

1. **Mudança no núcleo vai para os dois pacotes na mesma versão.** Corrigir
   um critério, um peso ou um bug de `gancho.py`, `humanizar.py`,
   `detectar.py` ou `batidas.py` num pacote e não no outro é dívida — anote
   no CHANGELOG do outro como pendência, com a versão em que entra.
2. **Divergência precisa de motivo escrito aqui.** Se um critério só faz
   sentido numa plataforma (ex.: CURIOSIDADE no YouTube, NA FRENTE no
   Instagram), escreva o motivo nesta tabela, com a data. Divergência sem
   motivo é bug adiado.
3. **O léxico (`cliches.json`) é por plataforma.** Regra de hashtag do
   Instagram não entra no pacote de YouTube e vice-versa. Cada pacote tem
   o seu arquivo; não copie o arquivo inteiro de um para o outro.
4. **A calibragem não se transfere.** Faixas medidas no YouTube (61 vídeos,
   AUC 0,60) não valem para o Instagram, e vice-versa. Cada pacote mede no
   seu próprio acervo e publica o seu próprio AUC.
5. **Versões andam separadas.** Não há obrigação de mesmo número de versão;
   há obrigação de registrar no CHANGELOG quando uma correção do núcleo é
   portada (ou deliberadamente não portada).

## Divergências conhecidas (06/12/2026)

- `ig-humano` e `yt-humano` têm o mesmo esqueleto e léxicos diferentes por
  plataforma — divergência intencional, mantida.
- `gancho.py`: critérios diferentes por plataforma (tabela acima) —
  divergência intencional, mantida. A fórmula de nota (60% média + 40%
  mínimo − penalidade por eliminatório) é igual nos dois.
- `calibrar.py`: coleta automática só existe no YouTube; o de Instagram
  mede de acervo montado à mão — divergência forçada pela plataforma,
  mantida.
