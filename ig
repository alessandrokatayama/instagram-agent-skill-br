#!/bin/sh
# ig: atalho para o ig.py (Mac e Linux). Rode o instalar.sh uma vez para usar de qualquer pasta.
AQUI="$(python3 -c 'import os,sys; print(os.path.dirname(os.path.realpath(sys.argv[1])))' "$0")"
exec python3 "$AQUI/ig.py" "$@"
