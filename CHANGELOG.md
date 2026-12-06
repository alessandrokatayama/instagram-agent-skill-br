# CHANGELOG — instagram-agent-skill-br

## 1.2.0 — não lançado (branch `p0-correcoes-instagram`)

Correções P0 da análise crítica de 06/12/2026. Tag `v1.2.0` a criar depois
do merge do PR — não criar a tag antes, para a versão publicada ser a que
passou nos testes da branch.

### Adicionado

- `ig-reel/calibrar.py` + `corpus_semente.json`: mede a nota do gancho
  (AUC) num acervo brasileiro montado pelo usuário (TSV com conta, grupo
  bom/ruim e gancho). O corpus-semente é só um teste do pipeline — os 26
  "bons" são os exemplos das fórmulas de `ganchos.json`, não Reels que
  performaram — e o `--gravar` recusa a semente e exige 60 ganchos ou mais.
- `ig-perfil/pontuar.py` + `exemplo_avaliacao.json`: soma a nota do perfil
  pela `rubrica.json` (12 itens, 100 pontos) e recusa avaliação incompleta,
  nota acima do peso e item fora da rubrica.
- `ig-auditoria/importar.py` + `exemplo_insights.tsv`: importa CSV/TSV do
  Meta Business Suite e calcula múltiplo sobre a mediana, envios por
  alcance e seguidores por alcance, em vez de print de insights colado.
- `ig-carrossel/render.py` + `template.html` + `exemplo_carrossel.json`:
  gera os slides 1080x1350 a partir de um JSON, conferindo as regras
  (6 a 10 slides, capa com 6 palavras ou menos, no máximo 25 palavras por
  slide) e escapando o texto.
- `ig-plano/exportar.py` + `exemplo_plano.json`: exporta o plano semanal
  para .ics (horário de Brasília, America/Sao_Paulo) e CSV.
- `SOURCES.md`: fonte e data de verificação (06/12/2026) de cada afirmação
  de plataforma e lei do pacote.
- `docs/politica-fork.md`: como o núcleo compartilhado com o pacote de
  YouTube (`humano` / `gancho` / `batidas`) é sincronizado.
- 37 testes novos (testes passam de 213 para 250), incluindo testes dos
  quatro arquivos de exemplo.

### Corrigido

- Área segura unificada em `ig-reel` e `ig-stories`: texto essencial entre
  y=269 e y=1248, com 65 pixels livres de cada lado (margem conservadora do
  Guia de Anúncios da Meta: 14% em cima, 35% embaixo, 6% dos lados). Antes
  o Reel dizia y=230/y=1440 e os Stories y=250/y=1600, sem explicação.
- `ig-viral/SKILL.md`: o exemplo de saída agora é o que o `swipe.py`
  realmente imprime (`SWIPE FILE · N reels`, com as linhas de gancho e a
  seção `O QUE ESTÁ FUNCIONANDO NESTE LOTE`), e o exemplo do README foi
  corrigido da mesma forma.
- `ig-reel/SKILL.md`: "Reels vão até 3 minutos" virou a regra precisa —
  3 minutos é o limite para continuar sendo recomendado para não
  seguidores; o aplicativo aceita gravar vídeos mais longos.

### Mudado

- Versão do plugin: 1.1.0 → 1.2.0.
- README: contagem de scripts (7 → 12) e de testes (mais de 200 → 250),
  lista de arquivos atualizada e menção ao `calibrar.py` na "Letra miúda".

## 1.1.0 — 2026-11-25

Primeira versão publicada (commit `1d0b475`): catorze skills de Instagram
para o Claude em português do Brasil — Reels com nota de gancho, legenda,
carrossel, stories, perfil, plano semanal e humanizador de texto de IA,
para uma ou várias contas. Nada é postado sem o usuário.
