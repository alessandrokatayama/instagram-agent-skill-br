# CHANGELOG — instagram-agent-skill-br

## 1.4.0 — não lançado

Paridade com o youtube-agent-skill-br 1.8.0/1.8.1: comando único, caçador
de pautas, painel, instaladores e rotina semanal. Tag `v1.4.0` a criar
depois do merge do PR — não criar a tag antes, para a versão publicada
ser a que passou nos testes da branch.

### Adicionado

- `ig.py` + `ig` + `ig.bat`: comando único com verbos em português
  (`ig painel`, `ig pautas`, `ig gancho`, `ig auditar CONTA`, `ig rotina`...),
  espelhando o `yt` do pacote de YouTube. O `@` da conta é opcional.
- `ig auditar CONTA [--export insights.csv]`: auditoria a partir do
  export do Meta Business Suite (grava `auditoria.json` na pasta da
  conta); sem export, mostra o que já existe e como atualizar. Não há
  busca, scraping ou API: o Instagram não oferece nenhuma.
- `skills/ig-viral/pautas.py` + `exemplo_coletados.tsv`: os reels que
  explodiram, contra o normal da própria conta. O fluxo é manual —
  achar os reels no Painel profissional → Inspiração ou no app Edits,
  anotar conta, seguidores, mediana, views e gancho num TSV — e o script
  ranqueia pelo múltiplo (a mesma lógica do `swipe.py`), dá nome à
  fórmula do gancho e mostra o que se repete. O export do Meta Business
  Suite entra como segunda opção, detectado pelo cabeçalho. A fixture é
  fictícia e a saída diz "SEMENTE — exemplo fictício, teste do
  pipeline, não medição". Documenta as fontes oficiais da Meta e os
  limites de cada uma (Inspiração só conta profissional; Tendências do
  Reels possivelmente só EUA; CrowdTangle encerrado em agosto de 2024;
  Content Library só pesquisadores/checadores; Biblioteca de Anúncios só
  anúncios).
- `skills/ig-auditoria/painel.py`: todas as contas numa página HTML
  (`painel.html`), com mediana, melhores posts por múltiplo e as pautas
  de cada conta. Não baixa nada: lê os arquivos já gerados.
- `instalar.sh` e `instalar.bat`: instalam só o pytest, criam o comando
  `ig` e rodam o `verificar.py` no fim.
- `ig rotina instalar | rodar | remover | status`: reimporta o export
  de cada conta, atualiza as pautas do TSV coletado e regenera o painel,
  e grava o `rotina.log`. Agendada no Agendador de Tarefas do Windows ou
  no cron, como tarefa `instagram-agent-br`.
- `verificar.py`: confere Python >= 3.10, pytest, pasta das contas,
  conta ativa, GitHub e o comando `ig` no PATH; diz se o `IG_GRAPH_TOKEN`
  está configurado, sem nunca imprimir o valor.
- Testes passam de 351 para 409 no total desta versão.

### Corrigido

- `--dias` do `pautas.py` não tem padrão de 30 dias (diferente do
  YouTube): o TSV coletado raramente traz datas, e um padrão só faria o
  script avisar em toda execução. Sem `--dias`, não há limite de idade.
- `exemplo_insights.tsv` do caçador renomeado para
  `exemplo_coletados.tsv`: o conteúdo é o TSV coletado, e o nome antigo
  confundia com o `exemplo-insights.tsv` do `importar.py`.

## 1.3.1 — 7 de dezembro de 2026

Correções da validação de 07/12/2026. Testes em `tests/test_correcoes_131.py`.

### Corrigido

- `anuncios.py` e `importar.py`: números em formato inglês ("1,234.56",
  "1,234", "12,500,000") eram lidos mil vezes menores, o que errava CPM,
  CPC, custo por resultado e views de exports do Meta em inglês, sem aviso.
  Agora o separador decimal é o último que aparece; vírgula seguida de
  grupos de três dígitos, sem sufixo, é milhar. O formato brasileiro
  continua igual.
- `exportar.py`: o `.ics` usava `TZID=America/Sao_Paulo` sem o bloco
  `VTIMEZONE` que o RFC 5545 exige, e Outlook ou Apple Calendar podiam pôr
  o post no horário errado. Também passa a quebrar linhas acima de 75
  bytes, sem cortar caractere acentuado no meio.
- Nove scripts tinham perdido a permissão de execução na 1.3.0; os 13
  voltam a ser executáveis (`./script.py` funciona de novo).
- `importar.py`: taxas por alcance e múltiplo com vírgula decimal, como o
  resto do pacote; a coluna "Seguidores" (e "Follows") do export por post
  passa a contar como seguidores ganhos.
- Textos: `marketplace.json` ainda dizia "Catorze skills" (são dezesseis);
  `ig-contas` dizia "outras 13 skills" (são 15); a entrada do `install.sh`
  neste CHANGELOG dizia que ele instala as skills, mas ele só confere.

## 1.3.0 — lançado em 6 de dezembro de 2026

Correções P1 e P2 da análise crítica de 06/12/2026. Tag `v1.3.0` publicada em 6 de dezembro de 2026.

### Adicionado (P1)

- `install.sh`: confere a instalação (Python 3.10 ou mais novo, layout
  intacto e todos os scripts citados presentes) e roda os testes. Não copia
  as skills: isso continua sendo o `cp -r` do README.
- `pyproject.toml`: declara `requires-python >= 3.10` e o pytest como
  dependência de desenvolvimento; o CI verifica o piso de Python.
- `tests/test_dados.py`: valida `rubrica.json`, a contagem do léxico e os
  números de área segura.
- Teste de igualdade byte a byte do bloco "Qual conta" em todas as skills
  (exceto `ig-contas`), com o bloco canônico em `ig-reel/SKILL.md`.
- Testes passam de 250 para 313 no total desta versão (279 ao fim do P1, mais 34 no P2).

### Corrigido (P1)

- `ig-reel/gancho.py`: termos genéricos removidos de `STAKES` (`não`, `mas`,
  `já`, `ainda`, `sem`, `antes`, `até`, `nada`, `primeira` e outros) e
  retornos decrescentes em especificidade, no lugar de `45 + hits*30`.
- `ig-viral/swipe.py`: independente de `ig-reel` — não quebra mais a nota
  em silêncio se só a pasta `ig-viral` for copiada.
- Escritas destrutivas corrigidas: `swipe.py --conta` e `humanizar.py -o`
  não sobrescrevem mais sem confirmar; `contas.py:ler_meta()` não engole
  mais JSON corrompido em silêncio.

### Adicionado (P2)

- `ig-anuncios` (skill nova): `anuncios.py` + `exemplo_campanhas.tsv`
  (fixture fictícia) + `tests/test_anuncios.py`. Lê o CSV/TSV exportado do
  Meta Business Manager (colunas em PT/EN, números `R$ 18.000`, `48 mil`,
  `1,2 mi`), calcula CPM, CPC, custo por resultado e ROAS quando houver
  receita, e ranqueia por custo por resultado. As funções
  `propor_impulsionar(post, verba)` e `propor_campanha(...)` geram apenas
  um JSON de rascunho (`rascunho — NÃO publicado, NÃO ativado`); nada é
  impulsionado, criado ou ativado. Leitor opcional via Graph API
  (`ler_insights_graph()`), só com `IG_GRAPH_TOKEN` no ambiente, e que
  falha com erro claro sem o token.
- `ig-crise` (skill nova): guia de crise e reputação — classificação de
  severidade em 4 níveis, checklist de resposta em 1h e 24h, o que nunca
  fazer, e cuidados da LGPD com dados de quem reclamou.
- `docs/anuncios.md`: setup da Graph API (criar o app Meta, token de
  acesso, permissão `ads_read`, nunca commitar o token) e a regra de que
  nada é publicado sem confirmação explícita do usuário.
- `docs/guia-formatos.md`: collab, Shopping e Live — regras e checklist
  por formato.
- Checklist de acessibilidade (texto alternativo) em `ig-carrossel`,
  `ig-reel`, `ig-stories` e `ig-anuncios`.
- `.github/workflows/benchmark-mensal.yml`: job mensal (dia 1, 06:00 UTC)
  que roda `calibrar.py medir --json` e falha se a AUC dentro da conta
  for menor que 0,55. Até haver corpus real, roda sobre o corpus-semente
  (teste do pipeline, não medição) e avisa que o resultado sobre a
  semente não é evidência.
- 34 testes novos (testes passam de 279 para 313), incluindo os 26 de
  `test_anuncios.py`.

### Mudado (P2)

- Versão do plugin: 1.2.0 → 1.3.0.
- README: contagem de skills (14 → 16), de scripts (12 → 13) e de testes
  (279 → 313), lista de arquivos atualizada e menção ao `anuncios.py` e
  ao benchmark mensal.

## 1.2.0 — lançado em 6 de dezembro de 2026

Correções P0 da análise crítica de 06/12/2026. Tag `v1.2.0` publicada em 6 de dezembro de 2026.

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
