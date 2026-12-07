#!/usr/bin/env python3
"""
exportar.py - exporta o plano semanal do /ig-plano para .ics (calendário) e
CSV, para o usuário importar no calendário dele em vez de copiar à mão.

Entrada: um JSON com os posts da semana, no formato que o /ig-plano grava
em plano.md (aqui em JSON, para a máquina ler sem ambiguidade):

  {"conta": "@sua_conta", "semana": "2026-12-14",
   "itens": [{"data": "2026-12-15", "hora": "19:30", "formato": "REEL",
              "tipo": "PROVA", "titulo": "A proposta de 5h pra 20 min",
              "gancho": "#5 Tempo Encolhido", "duracao_min": 30},
             {"data": "2026-12-17", "hora": "19:00", "formato": "CARROSSEL",
              "tipo": "ENSINO", "titulo": "A cláusula em 4 slides"}]}

"data" é obrigatória (AAAA-MM-DD); "hora" é opcional (padrão 19:30, horário
de Brasília, America/Sao_Paulo — o Brasil não tem horário de verão desde
2019). "duracao_min" é opcional (padrão 30). Itens sem data vão só para o
CSV, com a data em branco, e o script avisa.

Nada é agendado nem postado em lugar nenhum: o .ics é um arquivo para o
usuário importar no calendário dele. O plano continua sendo um plano.

Uso
  python3 exportar.py plano.json --ics plano.ics --csv plano.csv
  python3 exportar.py plano.json --ics plano.ics
  python3 exportar.py plano.json --csv plano.csv --json
"""

import argparse
import csv
import datetime
import json
import sys
import uuid

FUSO = "America/Sao_Paulo"
HORA_PADRAO = "19:30"
DURACAO_PADRAO = 30


def carregar(caminho):
    with open(caminho, encoding="utf-8") as fh:
        d = json.load(fh)
    if not isinstance(d, dict) or not isinstance(d.get("itens"), list):
        raise ValueError("o JSON precisa de uma lista 'itens'")
    return d


def normalizar(item, i):
    """Valida um item. Devolve (normalizado, erro ou None)."""
    data = (item.get("data") or "").strip()
    hora = (item.get("hora") or HORA_PADRAO).strip()
    try:
        dia = datetime.date.fromisoformat(data) if data else None
    except ValueError:
        return None, f"item {i}: data inválida {data!r} (use AAAA-MM-DD)"
    try:
        h, m = (int(x) for x in hora.split(":"))
        datetime.time(h, m)
    except (ValueError, TypeError):
        return None, f"item {i}: hora inválida {hora!r} (use HH:MM)"
    try:
        duracao = int(item.get("duracao_min") or DURACAO_PADRAO)
    except (ValueError, TypeError):
        return None, f"item {i}: duracao_min inválida {item.get('duracao_min')!r}"
    if duracao <= 0:
        return None, f"item {i}: duracao_min precisa ser maior que zero"
    titulo = (item.get("titulo") or "").strip()
    if not titulo:
        return None, f"item {i}: sem título"
    return {"data": data, "dia": dia, "hora": hora, "duracao_min": duracao,
            "formato": (item.get("formato") or "").strip(),
            "tipo": (item.get("tipo") or "").strip(),
            "titulo": titulo,
            "gancho": (item.get("gancho") or "").strip()}, None


def escapar_ics(texto):
    return (texto.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
                 .replace("\n", "\\n"))


# O RFC 5545 exige um VTIMEZONE para todo TZID usado nos eventos. Sem ele,
# Outlook e Apple Calendar podem ler o horário como UTC ou como o fuso do
# aparelho. São Paulo é UTC-3 fixo desde 2019 (sem horário de verão), então
# basta um bloco STANDARD.
VTIMEZONE = ["BEGIN:VTIMEZONE", f"TZID:{FUSO}", "X-LIC-LOCATION:" + FUSO,
             "BEGIN:STANDARD", "DTSTART:19700101T000000",
             "TZOFFSETFROM:-0300", "TZOFFSETTO:-0300", "TZNAME:-03",
             "END:STANDARD", "END:VTIMEZONE"]


def dobrar(linha):
    """Quebra linhas acima de 75 bytes, como manda o RFC 5545 (seção 3.1):
    a continuação começa com um espaço. Não corta caractere UTF-8 no meio."""
    partes, atual = [], b""
    for ch in linha:
        cb = ch.encode("utf-8")
        limite = 75 if not partes else 74          # a continuação leva o espaço
        if len(atual) + len(cb) > limite:
            partes.append(atual.decode("utf-8"))
            atual = b""
        atual += cb
    partes.append(atual.decode("utf-8"))
    return "\r\n ".join(partes)


def para_ics(dados, itens):
    linhas = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//instagram-agent-br//ig-plano//PT-BR",
               "CALSCALE:GREGORIAN", "METHOD:PUBLISH"] + VTIMEZONE
    for it in itens:
        if not it["dia"]:
            continue
        inicio = datetime.datetime.combine(it["dia"], datetime.time(*[int(x) for x in it["hora"].split(":")]))
        fim = inicio + datetime.timedelta(minutes=it["duracao_min"])
        resumo = " ".join(x for x in [it["formato"], it["tipo"], it["titulo"]] if x)
        desc = " ".join(x for x in [f"Gancho: {it['gancho']}" if it["gancho"] else "",
                                     f"Conta: {dados.get('conta', '')}" if dados.get("conta") else ""] if x)
        linhas += ["BEGIN:VEVENT",
                    f"UID:{uuid.uuid4()}@instagram-agent-br",
                    f"DTSTAMP:{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
                    f"DTSTART;TZID={FUSO}:{inicio.strftime('%Y%m%dT%H%M%S')}",
                    f"DTEND;TZID={FUSO}:{fim.strftime('%Y%m%dT%H%M%S')}",
                    f"SUMMARY:{escapar_ics(resumo)}",
                    f"DESCRIPTION:{escapar_ics(desc)}",
                    "END:VEVENT"]
    linhas.append("END:VCALENDAR")
    return "\r\n".join(dobrar(l) for l in linhas) + "\r\n"


def para_csv(itens):
    out = []
    for it in itens:
        out.append({"data": it["data"], "hora": it["hora"], "formato": it["formato"],
                    "tipo": it["tipo"], "titulo": it["titulo"], "gancho": it["gancho"],
                    "duracao_min": it["duracao_min"]})
    return out


def main():
    ap = argparse.ArgumentParser(description="Exporta o plano semanal para .ics e CSV.")
    ap.add_argument("arquivo", help="JSON com os itens do plano (ver o docstring)")
    ap.add_argument("--ics", help="arquivo .ics gerado")
    ap.add_argument("--csv", help="arquivo .csv gerado (destino: --csv)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if not args.ics and not args.csv:
        print("passe --ics, --csv ou os dois", file=sys.stderr)
        sys.exit(2)
    try:
        dados = carregar(args.arquivo)
    except (OSError, ValueError) as e:
        print(f"não consegui ler o plano: {e}", file=sys.stderr)
        sys.exit(2)
    itens, erros, sem_data = [], [], 0
    for i, bruto in enumerate(dados["itens"], 1):
        it, erro = normalizar(bruto, i)
        if erro:
            erros.append(erro)
        else:
            itens.append(it)
            if not it["dia"]:
                sem_data += 1
    if erros:
        for e in erros:
            print(f"ERRO  {e}", file=sys.stderr)
        sys.exit(2)
    if sem_data:
        print(f"AVISO  {sem_data} item(ns) sem data: vão só para o CSV, não para o .ics",
              file=sys.stderr)
    if args.ics:
        with open(args.ics, "w", encoding="utf-8", newline="") as fh:
            fh.write(para_ics(dados, itens))
    if args.csv:
        with open(args.csv, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["data", "hora", "formato", "tipo", "titulo",
                                               "gancho", "duracao_min"])
            w.writeheader()
            w.writerows(para_csv(itens))
    if args.json:
        print(json.dumps({"itens": len(itens), "com_data": len(itens) - sem_data,
                          "ics": args.ics, "csv": args.csv}, indent=2, ensure_ascii=False))
    else:
        saidas = ", ".join(x for x in [args.ics, args.csv] if x)
        print(f"{len(itens)} itens exportados para {saidas}")


if __name__ == "__main__":
    main()
