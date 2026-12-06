#!/usr/bin/env python3
"""
calibrar.py - mede se a nota do gancho.py separa gancho bom de gancho ruim
num acervo brasileiro, e sugere as faixas FORTE / OK / FRACO a partir do
resultado.

É o mesmo teste que o pacote de YouTube faz com o calibrar.py dele, adaptado
para Reels: lá os extremos vêm das legendas dos vídeos mais e menos vistos de
cada canal; aqui não existe essa coleta automática, porque o Instagram não
expõe transcrição nem views por API pública. O acervo é montado à mão pelo
usuário, num TSV ou JSON com três colunas: conta, grupo (bom/ruim), gancho.

Como montar o acervo real (a medição que importa)
  1. Pegue os Reels da conta: os de melhor e os de pior desempenho, medidos
     pelo múltiplo sobre a mediana da conta (ver /ig-auditoria), não por views.
  2. Anote a primeira frase falada de cada um, literal. Grupo "bom" para os
     de melhor múltiplo, "ruim" para os de pior. Meta: 30 de cada lado, de
     preferência de mais de um nicho.
  3. Rode:  python3 calibrar.py medir --tsv meus_ganchos.tsv

O que a medição NÃO diz: views dependem de assunto, época, edição e sorte,
não só da primeira frase. Uma AUC baixa entre os Reels de uma mesma conta é
o resultado esperado e honesto, não um defeito a esconder.

O corpus-semente que vem no pacote (corpus_semente.json) NÃO é uma medição:
são os 26 exemplos das fórmulas de ganchos.json contra ganchos ruins de
propósito. Ele existe só para testar o pipeline — rode sem argumento e veja
se tudo funciona. Qualquer AUC saída dele é teste de fumaça, não evidência.

Uso
  python3 calibrar.py medir                                  # corpus-semente (teste do pipeline)
  python3 calibrar.py medir --tsv meus_ganchos.tsv           # acervo à mão
  python3 calibrar.py medir --de-json corpus.json --json --detalhes --saida resultado.json
  python3 calibrar.py medir --de-json corpus.json --gravar --saida-faixas faixas.json
"""

import argparse
import csv
import json
import os
import re
import statistics
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gancho import CHECKS, run  # noqa: E402

SEMENTE = os.path.join(HERE, "corpus_semente.json")

# Ganchos ruins de propósito: o painel tem que separar estes dos reais.
RUINS = [
    "Oi gente, tudo bem? Hoje eu vou falar sobre produtividade.",
    "E aí, pessoal, sejam muito bem-vindos.",
    "Bom dia, boa tarde, boa noite, dependendo de quando você assiste.",
    "Antes de começar, me segue aqui e ativa as notificações.",
    "Nesse vídeo eu vou falar sobre um assunto muito importante.",
    "Hoje eu trouxe um conteúdo diferente pra vocês.",
    "Meu nome é Carlos e esse é o meu perfil de tecnologia.",
    "Esse post é sobre marketing digital e redes sociais.",
    "Vamos falar sobre um tema incrível e muito poderoso.",
    "Deixa seu like e comenta aqui embaixo o que você achou.",
    "Seja bem-vindo de volta, hoje tem post novo.",
    "Então, gente, hoje o conteúdo vai ser rapidinho.",
    "Produtividade é importante porque ajuda a fazer mais coisas.",
    "Tipo, eu queria falar com vocês sobre uma coisa.",
    "Hoje eu vou mostrar algumas dicas legais pra vocês.",
    "Bom, basicamente, esse é um conteúdo sobre edição.",
    "Salve, salve, família, mais um post pra vocês.",
    "No post de hoje a gente vai ver um pouco de tudo.",
    "Olá, tudo bem? Espero que sim. Vamos lá.",
    "Segue o perfil para mais dicas como essa.",
]


# ---------- carregar ----------

def ler_texto(caminho):
    """Lê UTF-8 ou UTF-16 (o '>' do Windows PowerShell grava UTF-16)."""
    with open(caminho, "rb") as fh:
        dados = fh.read()
    if dados[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return dados.decode("utf-16")
    if len(dados) > 1 and dados[1:2] == b"\x00":
        return dados.decode("utf-16-le")
    return dados.decode("utf-8-sig", errors="replace")


def sem_mojibake(t):
    if "├" in t or "┬" in t:
        try:
            return t.encode("cp850").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return t
    return t


def carregar(a):
    """Devolve (itens, meta). Cada item: conta, grupo (bom/ruim), gancho."""
    if getattr(a, "de_json", None):
        d = json.loads(sem_mojibake(ler_texto(a.de_json)))
        itens = []
        for i in d.get("itens") or []:
            if i.get("gancho") and (i.get("grupo") or "").strip().lower() in ("bom", "ruim"):
                itens.append({"conta": i.get("conta", "?"), "grupo": i["grupo"].strip().lower(),
                              "gancho": i["gancho"], "origem": i.get("origem")})
        return itens, {"tipo": d.get("tipo", "corpus"), "aviso": d.get("aviso", "")}
    if a.tsv:
        itens = []
        with open(a.tsv, encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh, delimiter="\t"):
                g = (r.get("grupo") or "").strip().lower()
                if r.get("gancho") and g in ("bom", "ruim"):
                    itens.append({"conta": r.get("conta") or "?", "grupo": g,
                                  "gancho": r["gancho"].strip()})
        return itens, {"tipo": "corpus", "aviso": ""}
    return [], {"tipo": "corpus", "aviso": ""}


# ---------- medir ----------

def auc(pos, neg):
    """Chance de um valor de 'pos' ser maior que um de 'neg' (empate vale meio)."""
    if not pos or not neg:
        return None
    ganhos = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return ganhos / (len(pos) * len(neg))


def norm8(t):
    return " ".join(re.findall(r"\w+", t.lower())[:8])


def deduplicar(itens):
    """O mesmo gancho em grupos opostos não diz nada sobre o gancho."""
    vistos, fora = {}, set()
    for k, it in enumerate(itens):
        chave = (it["conta"], norm8(it["gancho"]))
        if chave in vistos and itens[vistos[chave]]["grupo"] != it["grupo"]:
            fora |= {k, vistos[chave]}
        vistos.setdefault(chave, k)
    return [it for k, it in enumerate(itens) if k not in fora], len(fora)


def medir(itens, minimo_grupo=4):
    itens, repetidos = deduplicar(itens)
    for it in itens:
        _res, nota, _veredito, _flags = run(it["gancho"])
        it["nota"] = nota
        it["criterios"] = {c: _res[c][0] for c in CHECKS}
    bons = [i["nota"] for i in itens if i["grupo"] == "bom"]
    maus = [i["nota"] for i in itens if i["grupo"] == "ruim"]
    contas = sorted({i["conta"] for i in itens})
    por_conta, poucos = {}, []
    for c in contas:
        b = [i["nota"] for i in itens if i["conta"] == c and i["grupo"] == "bom"]
        m_ = [i["nota"] for i in itens if i["conta"] == c and i["grupo"] == "ruim"]
        if min(len(b), len(m_)) < minimo_grupo:
            poucos.append(f"{c} ({len(b)} bons, {len(m_)} ruins)")
            continue
        por_conta[c] = round(auc(b, m_), 3)
    reais = [i["nota"] for i in itens]
    ruins = [run(t)[1] for t in RUINS]
    crit = {}
    for p in CHECKS:
        vals = [auc([i["criterios"][p] for i in itens if i["conta"] == c and i["grupo"] == "bom"],
                    [i["criterios"][p] for i in itens if i["conta"] == c and i["grupo"] == "ruim"])
                for c in por_conta]
        vals = [v for v in vals if v is not None]
        crit[p] = round(statistics.mean(vals), 3) if vals else None
    faixas = None
    if reais and bons:
        def youden(c):
            return sum(r >= c for r in reais) / len(reais) - sum(x >= c for x in ruins) / len(ruins)
        ok = max(range(0, 101), key=lambda c: (youden(c), -c))
        faixas = {"ok": ok, "forte": max(ok + 5, round(statistics.median(bons)))}
    return {
        "data": date.today().isoformat(), "ganchos": len(itens), "contas": len(contas),
        "auc_real_contra_ruim": round(auc(reais, ruins), 3) if reais else None,
        "auc_bom_contra_ruim": round(auc(bons, maus), 3) if bons and maus else None,
        "auc_dentro_da_conta": round(statistics.mean(por_conta.values()), 3) if por_conta else None,
        "auc_por_conta": por_conta, "contas_com_poucos_ganchos": poucos,
        "repetidos_removidos": repetidos,
        "auc_por_criterio_dentro_da_conta": crit,
        "mediana_bons": statistics.median(bons) if bons else None,
        "mediana_ruins": statistics.median(maus) if maus else None,
        "mediana_ruins_de_proposito": statistics.median(ruins),
        "faixas_sugeridas": faixas,
    }


def leitura(x):
    if x is None:
        return "sem dados"
    return ("separa bem" if x >= 0.75 else "separa um pouco" if x >= 0.6 else
            "quase cara ou coroa" if x >= 0.45 else "ao contrário")


def render(m, semente, out=sys.stdout):
    br = lambda v: "-" if v is None else f"{v:.2f}".replace(".", ",")      # noqa: E731
    print(f"\n  CALIBRAGEM DO GANCHO  ·  {m['ganchos']} ganchos  ·  {m['contas']} contas  ·  {m['data']}\n",
          file=out)
    print(f"  real x ruim de propósito   AUC {br(m['auc_real_contra_ruim'])}   {leitura(m['auc_real_contra_ruim'])}",
          file=out)
    print(f"  gancho bom x gancho ruim   AUC {br(m['auc_bom_contra_ruim'])}   {leitura(m['auc_bom_contra_ruim'])}",
          file=out)
    print(f"  dentro da mesma conta     AUC {br(m['auc_dentro_da_conta'])}   {leitura(m['auc_dentro_da_conta'])}\n",
          file=out)
    for c, v in m["auc_por_conta"].items():
        print(f"    {c[:26]:<26} {br(v):>5}   {leitura(v)}", file=out)
    if m["contas_com_poucos_ganchos"]:
        print("    fora da conta por conta (menos de 4 por grupo): " +
              ", ".join(m["contas_com_poucos_ganchos"]), file=out)
    if m["repetidos_removidos"]:
        print(f"    {m['repetidos_removidos']} gancho(s) igual(is) em grupos opostos removidos", file=out)
    print(file=out)
    print("  por critério, dentro da conta", file=out)
    for k, v in m["auc_por_criterio_dentro_da_conta"].items():
        print(f"    {k:<12} {br(v):>5}   {leitura(v)}", file=out)
    n = lambda v: "-" if v is None else f"{v:g}".replace(".", ",")      # noqa: E731
    print(f"\n  nota mediana: ganchos bons {n(m['mediana_bons'])}, ganchos ruins {n(m['mediana_ruins'])}, "
          f"ruins de propósito {n(m['mediana_ruins_de_proposito'])}", file=out)
    if m["faixas_sugeridas"]:
        f = m["faixas_sugeridas"]
        print(f"  faixas sugeridas: OK a partir de {f['ok']} (o corte que mais separa real de ruim de propósito),\n"
              f"                   FORTE a partir de {f['forte']} (a mediana dos ganchos bons)", file=out)
    if m["ganchos"] < 60:
        print("\n  Menos de 60 ganchos: trate como indício, não como medida.", file=out)
    if semente:
        print("\n  CORPUS-SEMENTE: isto é um teste do pipeline, não uma medição. Os 'bons' são os\n"
              "  exemplos das fórmulas de ganchos.json, não Reels que performaram. Monte o acervo\n"
              "  real (30 bons + 30 ruins, pelo múltiplo da conta) antes de acreditar em qualquer AUC.",
              file=out)
    print(file=out)


def cmd_medir(a):
    caminho = a.de_json or (SEMENTE if not a.tsv else None)
    if not a.tsv and not caminho:
        print("passe --tsv ou --de-json", file=sys.stderr)
        sys.exit(2)
    if caminho:
        a.de_json = caminho
    itens, meta = carregar(a)
    if len(itens) < 8:
        print(f"só {len(itens)} ganchos legíveis - monte um acervo maior antes de medir", file=sys.stderr)
        sys.exit(2)
    semente = meta.get("tipo") == "corpus-semente"
    m = medir(itens)
    itens = [i for i in itens if "nota" in i]
    if a.saida:
        with open(a.saida, "w", encoding="utf-8") as fh:
            json.dump(dict(m, itens=itens, corpus_semente=semente), fh, indent=2, ensure_ascii=False)
        print(f"gravado em {a.saida} (UTF-8, com a nota de cada gancho)", file=sys.stderr)
    if a.json:
        print(json.dumps(dict(m, itens=itens if a.detalhes else None,
                              corpus_semente=semente), indent=2, ensure_ascii=False))
    else:
        render(m, semente)
    if a.gravar:
        if semente:
            print("não gravei: o corpus-semente é teste do pipeline, não medição. "
                  "Meça um acervo real antes de gravar faixas.", file=sys.stderr)
            sys.exit(1)
        if not a.saida_faixas:
            print("não gravei: diga onde gravar com --saida-faixas (ex.: --saida-faixas faixas.json).",
                  file=sys.stderr)
            sys.exit(2)
        if m["ganchos"] < 60:
            print("não gravei: com menos de 60 ganchos as faixas mudariam por ruído. Colete mais.",
                  file=sys.stderr)
            sys.exit(1)
        if not m["faixas_sugeridas"]:
            print("não gravei: a medição não separou os grupos o bastante para sugerir faixas.",
                  file=sys.stderr)
            sys.exit(1)
        f = m["faixas_sugeridas"]
        with open(a.saida_faixas, "w", encoding="utf-8") as fh:
            json.dump({"forte": f["forte"], "ok": f["ok"], "medido_em": m["data"],
                       "ganchos": m["ganchos"], "contas": m["contas"],
                       "auc_real_contra_ruim": m["auc_real_contra_ruim"],
                       "auc_dentro_da_conta": m["auc_dentro_da_conta"]}, fh, indent=1, ensure_ascii=False)
            fh.write("\n")
        print(f"faixas gravadas em {a.saida_faixas}.", file=sys.stderr)


def main():
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Calibra a nota do gancho num acervo brasileiro.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("medir", help="calcula a AUC e sugere as faixas (offline)")
    s.add_argument("--tsv", help="acervo feito à mão: colunas conta, grupo (bom/ruim), gancho")
    s.add_argument("--de-json", help="corpus em JSON (padrão: corpus_semente.json, teste do pipeline)")
    s.add_argument("--saida", help="grava o resultado completo em JSON UTF-8")
    s.add_argument("--gravar", action="store_true", help="grava as faixas sugeridas em --saida-faixas")
    s.add_argument("--saida-faixas", help="arquivo JSON com as faixas medidas")
    s.add_argument("--json", action="store_true")
    s.add_argument("--detalhes", action="store_true", help="com --json, inclui a nota de cada gancho")
    s.set_defaults(fn=cmd_medir)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
