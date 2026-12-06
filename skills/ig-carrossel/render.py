#!/usr/bin/env python3
"""
render.py - gera os slides de um carrossel a partir do template.html desta
pasta (1080x1350, 4:5), sem montar o HTML na mão.

Entrada: um JSON com o texto slide a slide, já aprovado pelo usuário:

  {"titulo": "A cláusula de R$ 18 mil", "arroba": "@sua_conta", "cor": "#111111",
   "slides": [{"tipo": "capa", "titulo": "A CLÁUSULA DE R$ 18 MIL",
               "texto": "A frase que eu coloco hoje em todo contrato."},
              {"tipo": "conteudo", "titulo": "O QUE ELA DIZ",
               "texto": "Pagamento na entrega, não na aprovação."},
              {"tipo": "resumo", "titulo": "RESUMO",
               "itens": ["Pague na entrega.", "Escreva a data.", "Guarde a prova."]},
              {"tipo": "cta", "titulo": "COMENTA CONTRATO",
               "texto": "Que eu te mando a cláusula inteira."}]}

Tipos: capa, conteudo, resumo (com "itens", um por linha) e cta.
Regras da /ig-carrossel, conferidas aqui: 6 a 10 slides (o limite é 20, e
abaixo de 5 o arraste nem começa); capa com 6 palavras ou menos; título de
3 a 7 palavras; no máximo 25 palavras por slide de conteúdo. O script avisa
quando uma regra estoura, mas só recusa quando não dá para gerar: zero
slides, ou mais de 20.

Uso
  python3 render.py carrossel.json --saida carrossel.html
  python3 render.py carrossel.json --saida carrossel.html --json
"""

import argparse
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "template.html")

TIPOS = ("capa", "conteudo", "resumo", "cta")


def palavras(texto):
    return len((texto or "").split())


def validar(dados):
    """Devolve (avisos, erros)."""
    avisos, erros = [], []
    slides = dados.get("slides")
    if not isinstance(slides, list) or not slides:
        return avisos, ["o JSON precisa de uma lista 'slides' com pelo menos um slide"]
    if len(slides) > 20:
        erros.append(f"{len(slides)} slides: o limite do carrossel é 20")
    if len(slides) < 5:
        avisos.append(f"só {len(slides)} slides: abaixo de 5, o arraste nem começa")
    if len(slides) > 10:
        avisos.append(f"{len(slides)} slides: 6 a 10 é a faixa que funciona; 20 é um livro")
    for i, s in enumerate(slides, 1):
        if not isinstance(s, dict):
            erros.append(f"slide {i}: precisa ser um objeto com 'tipo' e 'titulo'")
            continue
        if s.get("tipo") not in TIPOS:
            erros.append(f"slide {i}: tipo precisa ser um de {', '.join(TIPOS)}, não {s.get('tipo')!r}")
        if not (s.get("titulo") or "").strip():
            erros.append(f"slide {i}: sem título")
        if s.get("tipo") == "capa" and palavras(s.get("titulo")) > 6:
            avisos.append(f"slide {i} (capa): {palavras(s.get('titulo'))} palavras no título; a capa é 6 ou menos")
        if s.get("tipo") == "conteudo":
            if not (3 <= palavras(s.get("titulo")) <= 7):
                avisos.append(f"slide {i}: título com {palavras(s.get('titulo'))} palavras; o ideal é 3 a 7")
            if palavras(s.get("texto")) > 25:
                avisos.append(f"slide {i}: {palavras(s.get('texto'))} palavras no texto; o limite é 25")
        if s.get("tipo") == "resumo" and not s.get("itens"):
            erros.append(f"slide {i} (resumo): precisa de uma lista 'itens'")
    return avisos, erros


def slide_html(s, i, total, arroba):
    tipo = s["tipo"]
    titulo = html.escape(s["titulo"])
    numero = f'<div class="numero">{i}/{total}</div>'
    marca = f'<div class="arroba">{html.escape(arroba)}</div>' if arroba else ""
    if tipo == "resumo":
        itens = "".join(f"<li>{html.escape(str(x))}</li>" for x in s["itens"])
        corpo = f"<h2>{titulo}</h2><ul>{itens}</ul>"
    else:
        texto = html.escape(s.get("texto") or "")
        tag = "h1" if tipo == "capa" else "h2"
        classe = "promessa" if tipo == "capa" else ""
        corpo = f"<{tag}>{titulo}</{tag}>" + (f'<p class="{classe}">{texto}</p>' if texto else "")
    return f'<section class="slide {tipo}">\n{numero}\n{corpo}\n{marca}\n</section>'


def render(dados, template):
    titulo = html.escape(dados.get("titulo") or "Carrossel")
    slides = "\n".join(slide_html(s, i, len(dados["slides"]), dados.get("arroba", ""))
                       for i, s in enumerate(dados["slides"], 1))
    out = template.replace("{{TITULO}}", titulo).replace("<!--SLIDES-->", slides)
    cor = dados.get("cor")
    if cor:
        out = out.replace("--destaque: #111111;", f"--destaque: {html.escape(cor)};")
    return out


def main():
    ap = argparse.ArgumentParser(description="Gera os slides do carrossel a partir do template.html.")
    ap.add_argument("arquivo", help="JSON com os slides (ver o docstring)")
    ap.add_argument("--saida", required=True, help="arquivo HTML gerado")
    ap.add_argument("--template", default=TEMPLATE)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    try:
        with open(args.arquivo, encoding="utf-8") as fh:
            dados = json.load(fh)
        with open(args.template, encoding="utf-8") as fh:
            template = fh.read()
    except (OSError, ValueError) as e:
        print(f"não consegui ler: {e}", file=sys.stderr)
        sys.exit(2)
    avisos, erros = validar(dados)
    for a in avisos:
        print(f"AVISO  {a}", file=sys.stderr)
    if erros:
        for e in erros:
            print(f"ERRO  {e}", file=sys.stderr)
        sys.exit(2)
    saida = render(dados, template)
    with open(args.saida, "w", encoding="utf-8") as fh:
        fh.write(saida)
    if args.json:
        print(json.dumps({"saida": args.saida, "slides": len(dados["slides"]),
                          "avisos": avisos}, indent=2, ensure_ascii=False))
    else:
        print(f"{len(dados['slides'])} slides em {args.saida} (1080x1350 cada)")
    sys.exit(0)


if __name__ == "__main__":
    main()
