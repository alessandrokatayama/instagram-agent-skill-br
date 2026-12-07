#!/bin/sh
# Instala o instagram-agent-skill-br no Mac ou no Linux: pytest e o comando "ig".
set -e
cd "$(dirname "$0")"
echo "Instalando o instagram-agent-skill-br..."
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 não encontrado. Instale em https://www.python.org/downloads/ e rode de novo."
  exit 1
fi
if python3 -m pytest --version >/dev/null 2>&1; then
  echo "pytest já instalado."
else
  python3 -m pip install --user --upgrade pytest 2>/dev/null \
    || python3 -m pip install --user --upgrade --break-system-packages pytest
fi
chmod +x ig ig.py verificar.py
mkdir -p "$HOME/.local/bin"
ln -sf "$(pwd)/ig" "$HOME/.local/bin/ig"
case ":$PATH:" in
  *":$HOME/.local/bin:"*) echo "Comando ig instalado." ;;
  *) echo "Comando ig instalado em ~/.local/bin. Para usar de qualquer pasta, ponha no ~/.zshrc ou ~/.bashrc:"
     echo '  export PATH="$HOME/.local/bin:$PATH"' ;;
esac
python3 verificar.py || true
