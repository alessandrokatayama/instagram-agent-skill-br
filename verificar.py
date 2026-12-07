#!/usr/bin/env python3
"""verificar.py - confere se o computador está pronto para usar o pacote, e diz o que falta.

Uso (na pasta do pacote)
  python3 verificar.py          (no Windows: python verificar.py)

Confere o Python, o pytest, a pasta das contas, a conta ativa, se a pasta
está ligada ao GitHub (para atualizar com git pull) e se o comando ig está
no PATH. Sobre a Graph API (opcional, só para o /ig-anuncios): diz se o
token IG_GRAPH_TOKEN está configurado, sem nunca imprimir o valor.

Nada aqui instala ou muda coisa alguma: só lê e avisa.
"""

import os
import platform
import shutil
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

AQUI = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(AQUI, "skills")
PY = "python" if os.name == "nt" else "python3"
VERSAO_MIN = (3, 10)


def linha(estado, o_que, detalhe=""):
    print(f"  {estado:<8} {o_que}" + (f"\n           {detalhe}" if detalhe else ""))
    return estado


def importar(pasta, modulo):
    sys.path.insert(0, os.path.join(SKILLS, pasta))
    try:
        return __import__(modulo)
    finally:
        sys.path.pop(0)


def checar_python():
    v = sys.version_info
    if v[:2] < VERSAO_MIN:
        return linha("ERRO", f"Python {v.major}.{v.minor}", f"o pacote precisa do {VERSAO_MIN[0]}.{VERSAO_MIN[1]} ou mais novo: "
                     "baixe em python.org")
    return linha("OK", f"Python {v.major}.{v.minor}.{v.micro}")


def checar_pytest():
    try:
        import pytest
        return linha("OK", f"pytest {pytest.__version__} (testes)")
    except ImportError:
        pass
    if shutil.which("pytest"):
        return linha("OK", "pytest disponível")
    return linha("FALTA", "pytest (para rodar os testes)",
                 f"instale com: {PY} -m pip install pytest")


def checar_contas():
    try:
        contas = importar("ig-contas", "contas")
    except Exception as e:                                               # pragma: no cover
        return [linha("ERRO", "não abriu o contas.py", str(e))]
    estados = []
    base = contas.base_dir()
    if not os.path.isdir(base):
        estados.append(linha("AVISO", f"pasta das contas ainda não existe ({base})",
                             "crie a primeira conta: ig contas criar minha-conta --arroba @minhaconta"))
        return estados
    try:
        teste = os.path.join(base, ".verificar")
        with open(teste, "w", encoding="utf-8") as fh:
            fh.write("ok")
        os.remove(teste)
        estados.append(linha("OK", f"pasta das contas: {base}"))
    except OSError as e:
        estados.append(linha("ERRO", f"não consigo gravar em {base}", str(e)))
    todas = contas.todas()
    ativa = contas.ativa()
    if not todas:
        estados.append(linha("AVISO", "nenhuma conta criada",
                             "ig contas criar minha-conta --arroba @minhaconta"))
    elif not ativa:
        estados.append(linha("AVISO", f"{len(todas)} conta(s), nenhuma ativa",
                             f"ig contas usar {todas[0]}"))
    else:
        m = contas.ler_meta(ativa)
        if m.get("arroba"):
            estados.append(linha("OK", f"conta ativa: {ativa} ({m['arroba']})"))
        else:
            estados.append(linha("AVISO", f"conta ativa: {ativa}, sem @",
                                 f"ig contas criar {ativa} --arroba @conta"))
    return estados


def checar_grafo():
    """Token da Graph API (opcional, só para o /ig-anuncios ler insights
    direto; sem ele, o anuncios.py usa o export CSV/TSV). O valor nunca é
    impresso: só digo se está configurado."""
    if not os.environ.get("IG_GRAPH_TOKEN"):
        return None                                   # opcional: sem token, nada a conferir
    return linha("OK", "IG_GRAPH_TOKEN configurado (não mostro o valor)",
                 "sem ele, o ig-anuncios usa o export do Meta Business Manager")


def checar_git():
    if os.path.isdir(os.path.join(AQUI, ".git")):
        return linha("OK", "pasta ligada ao GitHub: atualize com git pull")
    return linha("AVISO", "a pasta não está ligada ao GitHub (veio de um .zip)",
                 "para atualizar com git pull, rode nesta pasta: git init; git remote add origin "
                 "https://github.com/alessandrokatayama/instagram-agent-skill-br.git; git fetch origin; "
                 "git reset --hard origin/main; git branch --set-upstream-to=origin/main")


def checar_ig():
    """O comando ig no PATH (o instalar.bat/instalar.sh põe)."""
    if shutil.which("ig"):
        return linha("OK", "comando ig disponível em qualquer pasta")
    inst = "instalar.bat" if os.name == "nt" else "./instalar.sh"
    return linha("AVISO", "comando ig ainda não está no PATH",
                 f"rode o {inst} uma vez e abra um terminal novo (ou use {PY} ig.py nesta pasta)")


def checar_terminal():
    if os.name != "nt":
        return None
    if os.environ.get("PSModulePath"):
        linha("DICA", "PowerShell: no comando ig, escreva a conta sem @ (ig auditar lia)",
              "o PowerShell apaga uma palavra que começa com @; com os scripts diretos, use aspas: \"@lia\"")
    linha("DICA", "Windows: para gravar a saída num arquivo, use a opção --saida das ferramentas",
          "o > do PowerShell grava em UTF-16; as ferramentas leem, mas outros programas podem não ler")
    return "DICA"


def main():
    print(f"\n  VERIFICAÇÃO  ·  {platform.system()} {platform.release()}  ·  {AQUI}\n")
    estados = [checar_python(), checar_pytest()]
    estados += checar_contas()
    estados += [checar_grafo(), checar_git(), checar_ig()]
    checar_terminal()
    erros = estados.count("ERRO")
    faltas = estados.count("FALTA")
    print()
    if erros:
        print(f"  {erros} erro(s): resolva antes de usar o pacote.")
    else:
        avisos = estados.count("AVISO")
        extra = f" {avisos} aviso(s) acima, que não impedem o uso." if avisos else ""
        if faltas:
            print(f"  Pronto para o básico. {faltas} item(ns) opcional(is) faltando (veja FALTA acima).{extra}")
        else:
            print("  Tudo pronto." + extra)
        print("  Próximo passo: ig painel --abrir   (ig ajuda lista tudo)")
    sys.exit(1 if erros else 0)


if __name__ == "__main__":
    main()
