#!/usr/bin/env python3
"""
pontuar.py - dá a nota de um perfil de Instagram numa rubrica de 12 partes,
sem avaliar no olho: lê rubrica.json, soma as notas que o usuário deu para
cada item e mostra a tabela com o total.

A nota de cada item é dada por quem avaliou o perfil (o usuário ou o Claude
lendo o perfil colado), de 0 até o peso do item. O script só soma, valida e
formata — ele não inventa a avaliação. Um item sem nota é erro: pontue os
doze, ou a tabela mente.

Entrada: um JSON com as notas. Dois formatos aceitos:
  {"campo_nome": 8, "bio_primeira_linha": 10, ...}              # só as notas
  {"itens": {"campo_nome": {"nota": 8, "motivo": "..."}, ...}}  # nota + motivo

Uso
  python3 pontuar.py avaliacao.json
  python3 pontuar.py avaliacao.json --json
  python3 pontuar.py --modelo            # imprime um modelo vazio para preencher
  python3 pontuar.py avaliacao.json --rubrica rubrica.json
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUBRICA = os.path.join(HERE, "rubrica.json")


def carregar_rubrica(caminho):
    with open(caminho, encoding="utf-8") as fh:
        d = json.load(fh)
    itens = d["items"]
    total = sum(i["points"] for i in itens)
    assert total == d.get("total", total), "rubrica.json não soma o total declarado"
    return d, itens


def ler_avaliacao(caminho):
    with open(caminho, encoding="utf-8") as fh:
        d = json.load(fh)
    if isinstance(d, dict) and isinstance(d.get("itens"), dict):
        out = {}
        for k, v in d["itens"].items():
            if isinstance(v, dict):
                out[k] = (v.get("nota"), v.get("motivo", ""))
            else:
                out[k] = (v, "")
        return out, d.get("conta", "")
    if isinstance(d, dict):
        return {k: (v, "") for k, v in d.items() if k != "conta"}, d.get("conta", "")
    raise ValueError("avaliação precisa ser um objeto JSON")


def pontuar(rubrica_itens, avaliacao):
    """Valida e soma. Devolve (linhas, total, maximo, erros)."""
    linhas, erros = [], []
    total = 0
    for item in rubrica_itens:
        ident, peso = item["id"], item["points"]
        if ident not in avaliacao:
            erros.append(f"falta a nota de {ident} (0 a {peso})")
            continue
        nota, motivo = avaliacao[ident]
        if isinstance(nota, bool) or not isinstance(nota, (int, float)):
            erros.append(f"{ident}: nota precisa ser número, não {nota!r}")
            continue
        if nota < 0 or nota > peso:
            erros.append(f"{ident}: nota {nota:g} fora de 0 a {peso}")
            continue
        total += nota
        linhas.append({"id": ident, "peso": peso, "nota": nota, "motivo": motivo or ""})
    desconhecidos = sorted(set(avaliacao) - {i["id"] for i in rubrica_itens})
    for ident in desconhecidos:
        erros.append(f"item desconhecido: {ident} (não está na rubrica)")
    return linhas, total, erros


def render(linhas, total, maximo, conta, out=sys.stdout):
    print("\nNOTA DO PERFIL  " + (f"{conta}  " if conta else "") + f"{total:g}/{maximo}\n", file=out)
    for l in linhas:
        print(f"  {l['id']:<20} {l['nota']:>4g}/{l['peso']:<3}  {l['motivo']}", file=out)
    print(file=out)


def modelo(rubrica_itens):
    return {"conta": "@sua_conta",
            "itens": {i["id"]: {"nota": 0, "motivo": ""} for i in rubrica_itens}}


def main():
    ap = argparse.ArgumentParser(description="Soma a nota do perfil pela rubrica de 12 itens.")
    ap.add_argument("avaliacao", nargs="?", help="JSON com as notas (ver --modelo)")
    ap.add_argument("--rubrica", default=RUBRICA)
    ap.add_argument("--modelo", action="store_true", help="imprime um modelo vazio para preencher")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    try:
        _d, itens = carregar_rubrica(args.rubrica)
    except (OSError, ValueError, KeyError, AssertionError) as e:
        print(f"rubrica inválida: {e}", file=sys.stderr)
        sys.exit(2)
    maximo = sum(i["points"] for i in itens)
    if args.modelo:
        print(json.dumps(modelo(itens), indent=2, ensure_ascii=False))
        return
    if not args.avaliacao:
        print("passe o JSON com as notas, ou use --modelo para ver o formato", file=sys.stderr)
        sys.exit(2)
    try:
        avaliacao, conta = ler_avaliacao(args.avaliacao)
    except (OSError, ValueError) as e:
        print(f"avaliação inválida: {e}", file=sys.stderr)
        sys.exit(2)
    linhas, total, erros = pontuar(itens, avaliacao)
    if erros:
        for e in erros:
            print(f"ERRO  {e}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps({"conta": conta, "total": total, "maximo": maximo,
                          "itens": linhas}, indent=2, ensure_ascii=False))
    else:
        render(linhas, total, maximo, conta)


if __name__ == "__main__":
    main()
