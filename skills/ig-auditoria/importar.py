#!/usr/bin/env python3
"""
importar.py - lê os insights exportados do Meta Business Suite e calcula o
que a /ig-auditoria precisa, sem colar print: múltiplo sobre a mediana da
conta, envios por alcance e seguidores por alcance, ranqueados por múltiplo.

Formato esperado: CSV ou TSV exportado do Meta Business Suite (Insights por
post), com linha de cabeçalho. Os nomes das colunas podem estar em português
ou inglês, com ou sem acento; o script reconhece pelos sinônimos abaixo.
Só a coluna de visualizações é obrigatória — as outras, quando faltam, ficam
em branco e o script avisa.

  Colunas reconhecidas (qualquer uma das formas):
    post:         post, titulo, título, url, link, data, id
    visualizacoes: visualizacoes, visualizações, views, exibicoes, exibições
    alcance:      alcance, reach, contas_alcancadas, contas alcançadas
    interacoes:   interacoes, interações, interactions
    salvamentos:  salvamentos, saves, salvos
    compartilhamentos: compartilhamentos, shares, envios
    seguidores_ganhos: seguidores_ganhos, novos_seguidores, followers_gained
    retencao_3s:  retencao_3s, retencao_3, retencao, retention_3s (em % ou fração)
    tempo_medio:  tempo_medio, avg_watch_time
    formato:      formato, format, tipo
    nao_seguidores_pct: nao_seguidores, pct_nao_seguidores, %_nao_seguidores

Números são lidos como o Instagram mostra: "4.100", "48 mil", "1,2 mi",
"62%". A mediana é da própria conta, nunca de outra.

Uso
  python3 importar.py insights.csv
  python3 importar.py insights.tsv --json
  python3 importar.py insights.csv --saida auditoria.json
"""

import argparse
import csv
import json
import re
import statistics
import sys
import unicodedata

SINONIMOS = {
    "post": ("post", "titulo", "title", "url", "link", "data", "id"),
    "views": ("visualizacoes", "views", "exibicoes"),
    "alcance": ("alcance", "reach", "contas_alcancadas"),
    "interacoes": ("interacoes", "interactions"),
    "salvamentos": ("salvamentos", "saves", "salvos"),
    "compartilhamentos": ("compartilhamentos", "shares", "envios"),
    "seguidores_ganhos": ("seguidores_ganhos", "novos_seguidores", "followers_gained"),
    "retencao_3s": ("retencao_3s", "retencao_3", "retencao", "retention_3s"),
    "tempo_medio": ("tempo_medio", "avg_watch_time"),
    "formato": ("formato", "format", "tipo"),
    "nao_seguidores_pct": ("nao_seguidores", "pct_nao_seguidores"),
}


def normalizar(s):
    s = unicodedata.normalize("NFD", (s or "").strip().lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def to_num(value):
    """Número como o Instagram mostra: '4.100', '48 mil', '1,2 mi', '62%'."""
    v = (value or "").strip().lower().replace(" ", "")
    if not v:
        return None
    if v.endswith("%"):
        try:
            return float(v[:-1].replace(",", "."))
        except ValueError:
            return None
    mult = 1
    if v.endswith(("mil", "k")):
        mult, v = 1000, re.sub(r"(mil|k)$", "", v)
    elif v.endswith(("mi", "m")):
        mult, v = 1_000_000, re.sub(r"(mi|m)$", "", v)
    if mult > 1 and re.fullmatch(r"\d+[.,]\d{1,2}", v):
        return float(v.replace(",", ".")) * mult
    digitos = re.sub(r"[^\d]", "", v)
    if not digitos:
        return None
    if "," in v and "." not in v:                      # "18,2" sem sufixo é decimal
        try:
            return float(v.replace(",", "."))
        except ValueError:
            pass
    return float(digitos) * mult


def mapear_colunas(cabecalho):
    norm = [normalizar(c) for c in cabecalho]
    mapa = {}
    for campo, sinonimos in SINONIMOS.items():
        for i, c in enumerate(norm):
            if c in sinonimos:
                mapa[campo] = i
                break
    return mapa


def detectar_delimitador(caminho):
    if caminho.lower().endswith(".tsv"):
        return "\t"
    with open(caminho, encoding="utf-8-sig") as fh:
        amostra = fh.read(4096)
    try:
        return csv.Sniffer().sniff(amostra, delimiters=",;\t").delimiter
    except csv.Error:
        return ","


def ler(caminho):
    with open(caminho, encoding="utf-8-sig", newline="") as fh:
        linhas = list(csv.reader(fh, delimiter=detectar_delimitador(caminho)))
    linhas = [l for l in linhas if any(c.strip() for c in l)]
    if not linhas:
        raise ValueError("arquivo vazio")
    mapa = mapear_colunas(linhas[0])
    if "views" not in mapa:
        raise ValueError("não achei a coluna de visualizações (views/visualizações)")
    posts = []
    for linha in linhas[1:]:
        linha = linha + [""] * (len(linhas[0]) - len(linha))
        views = to_num(linha[mapa["views"]])
        if views is None:
            continue
        p = {"views": views}
        for campo, i in mapa.items():
            if campo == "views":
                continue
            p[campo] = linha[i].strip() if campo in ("post", "formato") else to_num(linha[i])
        posts.append(p)
    if not posts:
        raise ValueError("nenhuma linha com visualizações válida")
    return posts, mapa


def auditar(posts):
    views = sorted(p["views"] for p in posts)
    mediana = statistics.median(views)
    for p in posts:
        p["multiplo"] = round(p["views"] / mediana, 2) if mediana else None
        alc = p.get("alcance")
        p["envios_por_alcance"] = round(p["compartilhamentos"] / alc, 4) if alc and p.get("compartilhamentos") is not None else None
        p["seguidores_por_alcance"] = round(p["seguidores_ganhos"] / alc, 4) if alc and p.get("seguidores_ganhos") is not None else None
    ranqueados = sorted(posts, key=lambda p: (-(p["multiplo"] or 0),
                                              -(p["envios_por_alcance"] or 0)))
    return {"posts": len(posts), "mediana_views": mediana, "ranqueados": ranqueados}


def br(n):
    if n is None:
        return "-"
    if isinstance(n, float) and n != int(n):
        return f"{n:.2f}".replace(".", ",")
    return f"{int(n):,}".replace(",", ".")


def render(a, faltando, out=sys.stdout):
    print(f"\n  AUDITORIA  ·  {a['posts']} posts  ·  mediana de {br(a['mediana_views'])} views\n", file=out)
    print("  POR MÚLTIPLO (views / mediana da conta)", file=out)
    for p in a["ranqueados"]:
        nome = (p.get("post") or "(sem título)")[:44]
        print(f"  {p['multiplo']:>6.1f}x  {br(p['views']):>10} views  "
              f"envios/alcance {p['envios_por_alcance'] if p['envios_por_alcance'] is not None else '-':>6}  "
              f"seg/alcance {p['seguidores_por_alcance'] if p['seguidores_por_alcance'] is not None else '-':>6}  {nome}",
              file=out)
    if faltando:
        print("\n  Sem coluna para: " + ", ".join(faltando) +
              " — essas métricas ficaram em branco. Exporte de novo com elas, se quiser.", file=out)
    print(file=out)


def main():
    ap = argparse.ArgumentParser(description="Importa insights do Meta Business Suite e ranqueia por múltiplo.")
    ap.add_argument("arquivo", help="CSV ou TSV exportado do Meta Business Suite")
    ap.add_argument("--saida", help="grava o resultado completo em JSON UTF-8")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    try:
        posts, mapa = ler(args.arquivo)
    except (OSError, ValueError) as e:
        print(f"não consegui importar: {e}", file=sys.stderr)
        sys.exit(2)
    a = auditar(posts)
    faltando = [c for c in ("alcance", "compartilhamentos", "seguidores_ganhos", "retencao_3s")
                if c not in mapa]
    if args.saida:
        with open(args.saida, "w", encoding="utf-8") as fh:
            json.dump(a, fh, indent=2, ensure_ascii=False)
        print(f"gravado em {args.saida}", file=sys.stderr)
    if args.json:
        print(json.dumps(a, indent=2, ensure_ascii=False))
    else:
        render(a, faltando)


if __name__ == "__main__":
    main()
