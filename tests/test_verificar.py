"""Verificação da instalação (verificar.py): o que falta, sem mudar nada."""

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def carregar_raiz(nome):
    caminho = RAIZ / nome
    spec = importlib.util.spec_from_file_location("t_" + caminho.stem, caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


verificar = carregar_raiz("verificar.py")


def rodar_raiz(nome, *args, env=None):
    ambiente = dict(os.environ, PYTHONIOENCODING="utf-8", **(env or {}))
    return subprocess.run([sys.executable, str(RAIZ / nome), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8",
                          env=ambiente, timeout=60)


def test_checar_python_ok():
    assert verificar.checar_python() == "OK"


def test_checar_pytest_ok():
    assert verificar.checar_pytest() == "OK"


def test_checar_contas_sem_pasta_avisa(monkeypatch, tmp_path):
    monkeypatch.setenv("IG_BR_DIR", str(tmp_path / "sem-pasta"))
    estados = verificar.checar_contas()
    assert estados == ["AVISO"]


def test_checar_contas_com_conta_ativa_ok(monkeypatch, tmp_path):
    base = tmp_path / "instagram-br"
    monkeypatch.setenv("IG_BR_DIR", str(base))
    assert rodar_raiz("ig.py", "contas", "criar", "lia", "--arroba", "@lia",
                      env={"IG_BR_DIR": str(base)}).returncode == 0
    estados = verificar.checar_contas()
    assert "OK" in estados


def test_checar_grafo_sem_token_e_silencio(monkeypatch):
    monkeypatch.delenv("IG_GRAPH_TOKEN", raising=False)
    assert verificar.checar_grafo() is None


def test_checar_grafo_com_token_nao_imprime_o_valor(monkeypatch, capsys):
    monkeypatch.setenv("IG_GRAPH_TOKEN", "TOKEN-FAKE-123")
    assert verificar.checar_grafo() == "OK"
    assert "TOKEN-FAKE-123" not in capsys.readouterr().out


def test_checar_ig_sem_comando_avisa(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda *a, **k: None)
    assert verificar.checar_ig() == "AVISO"


def test_checar_ig_com_comando_ok(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda *a, **k: "/usr/local/bin/ig")
    assert verificar.checar_ig() == "OK"


def test_main_com_conta_criada_sai_zero(monkeypatch, tmp_path):
    base = tmp_path / "instagram-br"
    monkeypatch.setenv("IG_BR_DIR", str(base))
    assert rodar_raiz("ig.py", "contas", "criar", "lia", "--arroba", "@lia",
                      env={"IG_BR_DIR": str(base)}).returncode == 0
    r = rodar_raiz("verificar.py", env={"IG_BR_DIR": str(base)})
    assert r.returncode == 0, r.stdout + r.stderr
    assert "VERIFICAÇÃO" in r.stdout
    assert "ig painel --abrir" in r.stdout


def test_main_sem_conta_tambem_sai_zero(monkeypatch, tmp_path):
    base = tmp_path / "vazio"
    base.mkdir()                     # pasta existe, mas sem contas: cai no aviso certo
    r = rodar_raiz("verificar.py", env={"IG_BR_DIR": str(base)})
    assert r.returncode == 0, r.stdout + r.stderr
    assert "nenhuma conta criada" in r.stdout
