#!/usr/bin/env bash
# install.sh - verifica a instalação do instagram-agent-skill-br.
#
# Não instala nada no sistema e não precisa de internet quando o pytest já
# existe. Só usa bash e python3. O que ele faz, nesta ordem:
#   1. confirma que existe python3 >= 3.10;
#   2. confirma que o layout está intacto (as 16 pastas skills/ig-* e todos
#      os scripts .py citados nos SKILL.md existem);
#   3. roda a suíte de testes com pytest (se o pytest não existir, tenta
#      instalá-lo num venv temporário; se nem isso funcionar, avisa e falha);
#   4. imprime um resumo.
#
# Uso: ./install.sh   (a partir da raiz do repositório clonado)

set -u
RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$RAIZ" || exit 1

falhas=0
dizer() { printf '%s\n' "$*"; }

# 1. python3 >= 3.10
if ! command -v python3 >/dev/null 2>&1; then
    dizer "ERRO: python3 não encontrado. Instale o Python 3.10 ou mais novo."
    exit 1
fi
VERSAO_PY="$(python3 --version 2>&1)"
if ! python3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"; then
    dizer "ERRO: $VERSAO_PY é velho demais. Este pacote exige Python >= 3.10 (ver pyproject.toml)."
    exit 1
fi
dizer "Python: $VERSAO_PY (ok, >= 3.10)"

# 2. layout intacto: pastas ig-* e scripts .py citados nos SKILL.md
if ! python3 - "$RAIZ" <<'PY'; then
import re
import sys
from pathlib import Path

raiz = Path(sys.argv[1])
skills = raiz / "skills"
erros = []

pastas = sorted(p for p in skills.glob("ig-*") if p.is_dir())
if len(pastas) != 16:
    erros.append(f"esperava 16 pastas skills/ig-*, achei {len(pastas)}")
for pasta in pastas:
    if not (pasta / "SKILL.md").is_file():
        erros.append(f"{pasta.name}/SKILL.md ausente")

existentes = {p.name for p in skills.rglob("*.py")}
for md in sorted(skills.glob("*/SKILL.md")):
    corpo = md.read_text(encoding="utf-8")
    for arq in sorted(set(re.findall(r"\b([a-z_]+\.py)\b", corpo))):
        if arq not in existentes:
            erros.append(f"{md.parent.name} cita {arq}, que não existe em skills/")

if erros:
    print("ERRO: layout incompleto:")
    for e in erros:
        print(f"  - {e}")
    sys.exit(1)
print(f"Layout: {len(pastas)} skills, {len(existentes)} scripts .py, todos os citados existem (ok)")
PY
    falhas=1
fi

# 3. testes com pytest
PYTEST=""
if python3 -m pytest --version >/dev/null 2>&1; then
    PYTEST="python3 -m pytest"
else
    dizer "pytest não encontrado; tentando instalá-lo num venv temporário..."
    VENV_DIR="$(mktemp -d)/venv-ig-install"
    if python3 -m venv "$VENV_DIR" >/dev/null 2>&1 \
        && "$VENV_DIR/bin/python" -m pip install -q pytest >/dev/null 2>&1; then
        PYTEST="$VENV_DIR/bin/python -m pytest"
        # O venv é temporário: some junto com o diretório no fim.
        trap 'rm -rf "$(dirname "$VENV_DIR")"' EXIT
    else
        rm -rf "$(dirname "$VENV_DIR")" 2>/dev/null || true
        dizer "ERRO: pytest não encontrado e não foi possível instalá-lo num venv temporário."
        dizer "Instale com: python3 -m pip install pytest   e rode ./install.sh de novo."
        exit 1
    fi
fi

dizer "Rodando os testes ($PYTEST -q tests)..."
if $PYTEST -q tests; then
    dizer "Testes: passaram (ok)"
else
    dizer "ERRO: testes falharam (ver a saída acima)."
    falhas=1
fi

# 4. resumo
N_SKILLS="$(find skills -maxdepth 1 -type d -name 'ig-*' | wc -l | tr -d ' ')"
N_SCRIPTS="$(find skills -name '*.py' -not -path '*__pycache__*' | wc -l | tr -d ' ')"
dizer ""
dizer "Resumo da instalação"
dizer "  Python:  $VERSAO_PY"
dizer "  Skills:  $N_SKILLS pastas em skills/"
dizer "  Scripts: $N_SCRIPTS arquivos .py"
if [ "$falhas" -eq 0 ]; then
    dizer "  Status:  OK — layout intacto e testes passando."
    exit 0
else
    dizer "  Status:  FALHOU — corrija os erros acima e rode ./install.sh de novo."
    exit 1
fi
