#!/usr/bin/env python3
"""painel.py - uma página com todas as suas contas de Instagram: como cada
uma está indo e o que fazer.

Junta o que as outras ferramentas já sabem de cada conta cadastrada
(contas.py) e grava uma página HTML na pasta base, para abrir no navegador:

  - @, tipo e mediana de views (do JSON que o importar.py grava);
  - os 3 melhores posts pelo múltiplo sobre a própria conta;
  - as pautas que explodiram, quando há um pautas.md na pasta da conta.

Uso
  python3 painel.py              # usa os dados já gerados de cada conta
  python3 painel.py --atualizar  # o mesmo: não há nada para baixar
  python3 painel.py --abrir      # abre a página no navegador no fim

Não há rede aqui: o Instagram não tem busca pública nem API para isso, e o
painel não baixa nada. Para atualizar os dados, exporte de novo do Meta
Business Suite e rode o importar.py (ou o pautas.py) antes. Conta sem dados
aparece com a nota "sem dados — exporte do Meta Business Suite".
"""

import argparse
import datetime
import html
import json
import os
import pathlib
import sys
import webbrowser

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "ig-contas"))
import contas  # noqa: E402


def br(x, casas=0):
    if x is None:
        return "-"
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def mil(n):
    if n is None:
        return "-"
    if n >= 1_000_000:
        return br(n / 1_000_000, 1) + " mi"
    if n >= 1_000:
        return br(n / 1_000, 1) + " mil"
    return br(n)


# ---------------------------------------------------------------- dados de uma conta

def ler_pautas(pasta):
    """As linhas do pautas.md (escrito pelo pautas.py --conta), sem o
    cabeçalho: só o que é pauta, no máximo 5."""
    caminho = os.path.join(pasta, "pautas.md")
    try:
        with open(caminho, encoding="utf-8") as fh:
            linhas = fh.read().splitlines()
    except OSError:
        return [], None
    gerado = None
    for l in linhas:
        if l.startswith("Gerado em "):
            gerado = l[len("Gerado em "):].split(" a partir")[0]
            break
    pautas = [l[2:].strip() for l in linhas if l.startswith("- ")]
    return pautas[:5], gerado


def dados_conta(nome, hoje):
    meta = contas.ler_meta(nome)
    pasta = contas.pasta(nome)
    d = {"nome": nome, "meta": meta, "mediana": None, "posts": 0, "top": [],
         "pautas": [], "pautas_data": None, "erro": None}
    aud = os.path.join(pasta, "auditoria.json")
    if os.path.exists(aud):
        try:
            with open(aud, encoding="utf-8") as fh:
                a = json.load(fh)
            d["mediana"] = a.get("mediana_views")
            d["posts"] = a.get("posts") or 0
            d["top"] = [p for p in (a.get("ranqueados") or [])[:3]
                        if p.get("multiplo") is not None]
            d["atualizado"] = datetime.date.fromtimestamp(os.path.getmtime(aud)).isoformat()
        except Exception as e:  # uma conta com erro não derruba o painel
            d["erro"] = f"não consegui ler auditoria.json: {e}"
    d["pautas"], d["pautas_data"] = ler_pautas(pasta)
    return d


def o_que_fazer(d):
    """Uma linha: a coisa mais importante a fazer nesta conta agora."""
    if d.get("erro"):
        return "Corrija o arquivo da auditoria e rode o importar.py de novo."
    if not d["posts"]:
        return "Sem dados — exporte do Meta Business Suite e rode o importar.py."
    if d["posts"] < 6:
        return f"São {d['posts']} post(s): mantenha o ritmo; conclusão só a partir de 6."
    if d["top"]:
        return f"O melhor post fez {br(d['top'][0]['multiplo'], 1)}x a mediana: faça mais do que ele tem em comum."
    return "Rode a auditoria (/ig-auditoria) antes do próximo post."


# ---------------------------------------------------------------- HTML

CSS = """
:root{--bg:#f6f5f2;--card:#fff;--tx:#1d1d1f;--mut:#6b6b70;--lin:#e4e2dd;--ac:#c4302b;--ok:#2f7d4a;--av:#b26b00}
@media (prefers-color-scheme:dark){:root{--bg:#141415;--card:#1e1e20;--tx:#eceae6;--mut:#9a9aa0;--lin:#2d2d30;--ac:#ff5a4f;--ok:#5cc184;--av:#f0a64a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1000px;margin:0 auto;padding:24px 16px 48px}h1{font-size:26px;margin:0 0 4px}.mut{color:var(--mut)}
.grade{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin:14px 0}
.card{background:var(--card);border:1px solid var(--lin);border-radius:14px;padding:18px;margin:18px 0}
.topo{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:baseline}.topo h2{margin:0;font-size:21px}
.tag{font-size:12px;border:1px solid var(--lin);border-radius:99px;padding:2px 9px;color:var(--mut)}
.kpi{border:1px solid var(--lin);border-radius:10px;padding:10px 12px}.kpi b{display:block;font-size:20px}
.kpi>span{font-size:12px;color:var(--mut)}.acao{border-left:4px solid var(--ac);padding:8px 12px;margin:12px 0;background:color-mix(in srgb,var(--ac) 8%,transparent);border-radius:6px}
.bom{color:var(--ok)}.ruim{color:var(--ac)}.aviso{color:var(--av)}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:5px 6px;border-bottom:1px solid var(--lin);text-align:left;vertical-align:top}
th{font-weight:600;color:var(--mut);font-size:12px}td.n{text-align:right;white-space:nowrap}
"""


def e(t):
    """Escapa todo dado de conta antes de ir para o HTML: nome, @, título de
    post e linha de pautas passam por aqui — nada que veio de um arquivo do
    usuário entra cru na página. É o que impede um título com <script> de
    virar código no painel."""
    return html.escape(str(t if t is not None else ""))


def bloco(d):
    m = d["meta"]
    out = [f'<section class="card"><div class="topo"><h2>{e(d["nome"])}</h2>',
           f'<span class="mut">{e(m.get("arroba", ""))}</span><span class="tag">{e(m.get("tipo", ""))}</span>']
    if d.get("atualizado"):
        out.append(f'<span class="mut" style="margin-left:auto;font-size:12px">dados de {e(d["atualizado"])}</span>')
    out.append(f'</div><div class="acao"><b>O que fazer agora:</b> {e(o_que_fazer(d))}</div>')
    if d.get("erro"):
        out.append(f'<p class="ruim">{e(d["erro"])}</p>')
    if d["posts"]:
        kpis = [("posts", br(d["posts"])), ("mediana de views", mil(d["mediana"]))]
        out.append('<div class="grade">' + "".join(f'<div class="kpi"><b>{v}</b><span>{e(k)}</span></div>'
                                                    for k, v in kpis) + "</div>")
        if d["top"]:
            linhas = "".join(f'<tr><td>{e(p.get("post") or "(sem título)")}</td><td class="n">{mil(p.get("views"))}</td>'
                             f'<td class="n">{br(p.get("multiplo"), 1)}x</td></tr>' for p in d["top"])
            out.append("<h3>Melhores por múltiplo</h3><table><tr><th>post</th><th>views</th><th>múltiplo</th></tr>"
                       + linhas + "</table>")
    else:
        out.append("<p class=\"mut\">Sem dados — exporte do Meta Business Suite e rode o importar.py "
                   "para esta conta.</p>")
    if d["pautas"]:
        data = f" ({e(d['pautas_data'])})" if d.get("pautas_data") else ""
        out.append(f"<h3>Pautas que explodiram{data}</h3><ul>" +
                   "".join(f"<li>{e(p)}</li>" for p in d["pautas"]) + "</ul>")
    out.append("</section>")
    return "".join(out)


def pagina(dados, hoje):
    corpo = "".join(bloco(d) for d in dados) or "<p>Nenhuma conta cadastrada. Crie com <code>contas.py criar</code>.</p>"
    return (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>Painel do Instagram</title>'
            f'<style>{CSS}</style></head><body><main><h1>Painel do Instagram</h1>'
            f'<p class="mut">{len(dados)} conta(s) · gerado em {hoje.strftime("%d/%m/%Y")} pelo instagram-agent-skill-br</p>'
            f'<p class="mut">Os números são os seus, exportados do Meta Business Suite. '
            f'Nada aqui veio de busca, scraping ou API: o Instagram não oferece nenhuma.</p>'
            f'{corpo}</main></body></html>')


def main():
    ap = argparse.ArgumentParser(description="Uma página com todas as suas contas de Instagram.")
    ap.add_argument("--atualizar", action="store_true",
                    help="não baixa nada: o painel lê os arquivos já gerados de cada conta")
    ap.add_argument("--abrir", action="store_true", help="abre a página no navegador no fim")
    a = ap.parse_args()
    if a.atualizar:
        print("aviso: não há nada para baixar — o Instagram não tem busca pública nem API. "
              "O painel lê os arquivos já gerados de cada conta; para atualizar, exporte de novo "
              "do Meta Business Suite e rode o importar.py ou o pautas.py.", file=sys.stderr)
    hoje = datetime.date.today()
    nomes = contas.todas()
    dados = [dados_conta(n, hoje) for n in nomes]
    saida = os.path.join(contas.base_dir(), "painel.html")
    os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
    with open(saida, "w", encoding="utf-8") as fh:
        fh.write(pagina(dados, hoje))
    for d in dados:
        print(f"  {d['nome']:<20} {o_que_fazer(d)}")
    print(f"\n  painel gravado em {saida}")
    if a.abrir:
        webbrowser.open(pathlib.Path(saida).resolve().as_uri())        # file:///C:/... certo também no Windows


if __name__ == "__main__":
    main()
