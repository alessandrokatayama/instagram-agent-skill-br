#!/usr/bin/env python3
"""ig - um comando só para todas as ferramentas do instagram-agent-skill-br.

Em vez de lembrar o caminho de cada script, use os verbos:

  ig verificar                       confere a instalação e diz o que falta
  ig contas criar lia --arroba @lia  cria, lista, troca e configura contas
  ig painel [--abrir]                todas as suas contas numa página
  ig auditar lia [--export insights.csv]  auditoria a partir do export do Meta Business Suite
  ig pautas --de coletados.tsv       os reels que explodiram, contra o normal da própria conta
  ig swipe coletados.tsv             ranking de reels coletados pelo múltiplo
  ig gancho ganchos.txt              e os outros: roteiro, calibrar, legenda, perfil, plano,
                                     carrossel, humanizar, detectar, anuncios, importar
  ig rotina instalar                 roda tudo sozinho toda semana (e: rodar, remover, status)

No Windows, use ig.bat (ou "ig", depois do instalar.bat). O @ da conta é opcional:
"ig auditar lia" funciona igual, e evita a armadilha do @ no PowerShell.

Não há busca, scraping ou API aqui: o Instagram não oferece nenhuma. O que
precisa de dado (auditoria, pautas, painel) lê o export do Meta Business
Suite ou o TSV que você preencheu na mão. Nada é postado sem você.
"""

import datetime
import json
import os
import re
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

AQUI = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(AQUI, "skills")
MARCA = "instagram-agent-br"

FERRAMENTAS = {
    "verificar": (os.path.join(AQUI, "verificar.py"), "confere a instalação"),
    "contas": (os.path.join(S, "ig-contas", "contas.py"), "cria, lista, troca e configura contas"),
    "painel": (os.path.join(S, "ig-auditoria", "painel.py"), "todas as suas contas numa página"),
    "importar": (os.path.join(S, "ig-auditoria", "importar.py"), "importa insights do Meta Business Suite"),
    "pautas": (os.path.join(S, "ig-viral", "pautas.py"), "os reels que explodiram, contra a própria conta"),
    "swipe": (os.path.join(S, "ig-viral", "swipe.py"), "ranking de reels coletados pelo múltiplo"),
    "gancho": (os.path.join(S, "ig-reel", "gancho.py"), "nota do gancho"),
    "roteiro": (os.path.join(S, "ig-reel", "batidas.py"), "mapa de batidas do roteiro"),
    "calibrar": (os.path.join(S, "ig-reel", "calibrar.py"), "calibra a nota do gancho no seu acervo"),
    "legenda": (os.path.join(S, "ig-legenda", "legenda.py"), "revisa a legenda e o corte do feed"),
    "perfil": (os.path.join(S, "ig-perfil", "pontuar.py"), "nota do perfil"),
    "plano": (os.path.join(S, "ig-plano", "exportar.py"), "exporta o plano semanal para .ics e CSV"),
    "carrossel": (os.path.join(S, "ig-carrossel", "render.py"), "gera os slides do carrossel"),
    "humanizar": (os.path.join(S, "ig-humano", "humanizar.py"), "tira o jeito de texto de IA"),
    "detectar": (os.path.join(S, "ig-humano", "detectar.py"), "mede o jeito de texto de IA"),
    "anuncios": (os.path.join(S, "ig-anuncios", "anuncios.py"), "anúncios: CPM, CPC, custo por resultado e ROAS"),
}
APELIDOS = {"conta": "contas", "auditoria": "importar"}


def rodar(script, args, simular=False):
    cmd = [sys.executable, script] + list(args)
    if simular:
        print("  [simulação] " + " ".join(f'"{c}"' if " " in c else c for c in cmd))
        return 0
    return subprocess.run(cmd).returncode


def ajuda():
    print(__doc__.split("\n\n", 1)[1].split("No Windows")[0].rstrip())
    print("\n  Todas as ferramentas:")
    for nome, (_, o_que) in FERRAMENTAS.items():
        print(f"    ig {nome:<12} {o_que}")
    print("    ig auditar     auditoria de uma conta a partir do export")
    print("    ig rotina      rodar | instalar | remover | status")
    print("\n  Ajuda de cada uma: ig <ferramenta> --help")
    return 0


def slug(t):
    return re.sub(r"[^a-z0-9-]+", "-", t.lower().lstrip("@")).strip("-") or "conta"


def _contas():
    sys.path.insert(0, os.path.join(S, "ig-contas"))
    import contas                                                        # noqa: E402
    return contas


# ---------------------------------------------------------------- auditar

EXPORTS = ("insights.csv", "insights.tsv", "export.csv", "export.tsv")


def br(x, casas=0):
    if x is None:
        return "-"
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def resumo_auditoria(pasta):
    """Mediana, posts e melhor múltiplo do auditoria.json, se existir."""
    caminho = os.path.join(pasta, "auditoria.json")
    try:
        with open(caminho, encoding="utf-8") as fh:
            a = json.load(fh)
    except (OSError, ValueError):
        return None
    top = [p for p in (a.get("ranqueados") or []) if p.get("multiplo") is not None]
    return {"posts": a.get("posts") or 0, "mediana": a.get("mediana_views"),
            "top": top[0] if top else None}


def auditar(args):
    """Auditoria de uma conta a partir do export do Meta Business Suite.

    O Instagram não tem busca pública nem API para isso: a auditoria lê o
    export (Insights, exportar os insights por post) e grava auditoria.json
    na pasta da conta. Sem export, mostra o que já existe e como atualizar.
    """
    simular = "--simular" in args
    args = [a for a in args if a != "--simular"]
    if not args or args[0].startswith("-"):
        print("uso: ig auditar CONTA [--export insights.csv]   (com ou sem @; no PowerShell, sem @ ou entre aspas)")
        return 2
    contas = _contas()
    nome = contas.resolver(args[0])
    if not nome:
        print(f'conta "{args[0]}" não encontrada. Crie com: ig contas criar {slug(args[0])} --arroba @{slug(args[0])}')
        return 2
    pasta = contas.pasta(nome)
    meta = contas.ler_meta(nome)
    export = args[args.index("--export") + 1] if "--export" in args else None
    if export and not os.path.isfile(export):
        print(f"export não encontrado: {export}")
        return 2
    print(f"\n  AUDITORIA de {meta.get('arroba', '@' + nome)}  ·  arquivos em {pasta}\n")
    if export:
        rc = rodar(FERRAMENTAS["importar"][0],
                   [export, "--saida", os.path.join(pasta, "auditoria.json")], simular)
        if rc:
            print("  Não consegui importar o export. Confira o arquivo e rode: ig importar --help")
            return rc
    r = resumo_auditoria(pasta) if not simular else None
    if r is None:
        print("  Sem dados ainda. Exporte do Meta Business Suite (Insights, exportar os insights por post)\n"
              "  e rode de novo com o arquivo:\n"
              f"    ig auditar {nome} --export insights.csv\n"
              "  Depois: ig pautas --de coletados.tsv --conta " + nome + "  e  ig painel")
        return 2
    med = r["mediana"]
    print(f"  {r['posts']} post(s)" + (f" · mediana de {br(med)} views" if med is not None else ""))
    if r["top"]:
        print(f"  melhor por múltiplo: {br(r['top'].get('multiplo'), 1)}x — {r['top'].get('post') or '(sem título)'}")
    print(f"\n  Pronto. Peça ao Claude a /ig-auditoria com {os.path.join(pasta, 'auditoria.json')}.")
    return 0


# ---------------------------------------------------------------- rotina semanal

def _export_da_conta(pasta):
    for nome in EXPORTS:
        caminho = os.path.join(pasta, nome)
        if os.path.isfile(caminho):
            return caminho
    return None


def passos_rotina():
    """O que a rotina faz, na ordem: reimporta o export de cada conta (se
    houver um na pasta dela), atualiza as pautas do TSV coletado (se houver)
    e regenera o painel. Nada aqui baixa nada: o export e a coleta continuam
    manuais, porque o Instagram não oferece busca nem API."""
    contas = _contas()
    passos = []
    for nome in contas.todas():
        pasta = contas.pasta(nome)
        export = _export_da_conta(pasta)
        if export:
            passos.append((f"importar de {nome}", FERRAMENTAS["importar"][0],
                           [export, "--saida", os.path.join(pasta, "auditoria.json")]))
            passos.append((f"pautas de {nome}", FERRAMENTAS["pautas"][0],
                           ["--de", export, "--conta", nome]))
        coletados = os.path.join(pasta, "coletados.tsv")
        if os.path.isfile(coletados):
            passos.append((f"pautas de {nome} (coletados)", FERRAMENTAS["pautas"][0],
                           ["--de", coletados, "--conta", nome]))
    passos.append(("painel", FERRAMENTAS["painel"][0], []))
    return passos


def rotina_rodar(simular=False):
    contas = _contas()
    log = os.path.join(contas.base_dir(), "rotina.log")
    if not contas.todas():
        print("Nenhuma conta cadastrada: crie com ig contas criar NOME --arroba @conta")
        return 2
    linhas = [f"\n== rotina de {datetime.datetime.now():%d/%m/%Y %H:%M} =="]
    erros = 0
    for nome, script, a in passos_rotina():
        print(f"\n  ===== {nome} =====")
        rc = rodar(script, a, simular)
        erros += bool(rc)
        linhas.append(f"{'OK  ' if rc == 0 else f'rc={rc}'} {nome}")
    linhas.append(f"painel: {os.path.join(contas.base_dir(), 'painel.html')}")
    if not simular:
        os.makedirs(contas.base_dir(), exist_ok=True)
        with open(log, "a", encoding="utf-8") as fh:
            fh.write("\n".join(linhas) + "\n")
    print("\n" + "\n".join(linhas[1:]))
    return 1 if erros else 0


def comando_agendado():
    return [sys.executable, os.path.abspath(__file__), "rotina", "rodar"]


DIAS = {"seg": ("MON", 1), "ter": ("TUE", 2), "qua": ("WED", 3), "qui": ("THU", 4), "sex": ("FRI", 5),
        "sab": ("SAT", 6), "sáb": ("SAT", 6), "dom": ("SUN", 0)}


def schtasks_criar(dia="seg", hora="08:00"):
    d = DIAS[dia][0]
    tr = " ".join(f'"{c}"' if " " in c or "\\" in c else c for c in comando_agendado())
    return ["schtasks", "/Create", "/F", "/SC", "WEEKLY", "/D", d, "/ST", hora, "/TN", MARCA, "/TR", tr]


def linha_cron(dia="seg", hora="08:00"):
    h, m = hora.split(":")
    cmd = " ".join(f'"{c}"' for c in comando_agendado())
    return f"{int(m)} {int(h)} * * {DIAS[dia][1]} {cmd} >/dev/null 2>&1  # {MARCA}"


def ler_cron():
    try:
        r = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    except OSError:                       # sem cron instalado: não há nada agendado
        return ""
    return r.stdout if r.returncode == 0 else ""


def gravar_cron(texto):
    try:
        return subprocess.run(["crontab", "-"], input=texto, text=True).returncode
    except OSError:                       # sem cron instalado: não dá para agendar
        return 1


def rotina_instalar(args):
    dia = args[args.index("--dia") + 1].lower() if "--dia" in args else "seg"
    hora = args[args.index("--hora") + 1] if "--hora" in args else "08:00"
    if dia not in DIAS or not re.fullmatch(r"([01]?\d|2[0-3]):[0-5]\d", hora):
        print("uso: ig rotina instalar [--dia seg|ter|qua|qui|sex|sab|dom] [--hora 08:00]")
        return 2
    if os.name == "nt":
        rc = subprocess.run(schtasks_criar(dia, hora)).returncode
        if rc == 0:
            print(f"Rotina agendada no Agendador de Tarefas do Windows: toda {dia} às {hora}, tarefa \"{MARCA}\".\n"
                  "O computador precisa estar ligado nesse horário. Para tirar: ig rotina remover")
        return rc
    atual = "\n".join(l for l in ler_cron().splitlines() if MARCA not in l)
    rc = gravar_cron((atual + "\n" if atual else "") + linha_cron(dia, hora) + "\n")
    if rc == 0:
        print(f"Rotina agendada no cron: toda {dia} às {hora}. O computador precisa estar ligado.\n"
              "Para tirar: ig rotina remover")
    else:
        print("não consegui gravar no cron (o comando crontab não existe neste computador?).")
    return rc


def rotina_remover():
    if os.name == "nt":
        return subprocess.run(["schtasks", "/Delete", "/F", "/TN", MARCA]).returncode
    atual = ler_cron()
    if MARCA not in atual:
        print("Nenhuma rotina agendada.")
        return 0
    rc = gravar_cron("\n".join(l for l in atual.splitlines() if MARCA not in l) + "\n")
    if rc == 0:
        print("Rotina removida do cron.")
    return rc


def rotina_status():
    contas = _contas()
    if os.name == "nt":
        r = subprocess.run(["schtasks", "/Query", "/TN", MARCA], capture_output=True, text=True)
        print("Agendada no Windows." if r.returncode == 0 else "Não agendada.")
    else:
        print("Agendada: " + next((l for l in ler_cron().splitlines() if MARCA in l), "não"))
    log = os.path.join(contas.base_dir(), "rotina.log")
    if os.path.exists(log):
        with open(log, encoding="utf-8") as fh:
            print("Última execução:\n" + "".join(fh.readlines()[-12:]))
    return 0


def rotina(args):
    sub = args[0] if args else "status"
    if sub == "rodar":
        return rotina_rodar("--simular" in args)
    if sub == "instalar":
        return rotina_instalar(args[1:])
    if sub == "remover":
        return rotina_remover()
    if sub == "status":
        return rotina_status()
    print("uso: ig rotina rodar | instalar [--dia seg --hora 08:00] | remover | status")
    return 2


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("ajuda", "--ajuda", "-h", "--help", "help"):
        return ajuda()
    cmd, resto = argv[0].lower(), argv[1:]
    cmd = APELIDOS.get(cmd, cmd)
    if cmd == "auditar":
        return auditar(resto)
    if cmd == "rotina":
        return rotina(resto)
    if cmd in FERRAMENTAS:
        return rodar(FERRAMENTAS[cmd][0], resto)
    print(f"não conheço \"{argv[0]}\". Veja: ig ajuda")
    return 2


if __name__ == "__main__":
    sys.exit(main())
