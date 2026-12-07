"""Comando único ig (ig.py): verbos, auditar e rotina.

Os scripts da raiz (ig.py, verificar.py) não ficam em skills/, então são
carregados e rodados pelo caminho da raiz, não pelo conftest.rodar.
"""

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent


def carregar_raiz(nome):
    caminho = RAIZ / nome
    spec = importlib.util.spec_from_file_location("t_" + caminho.stem, caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def rodar_raiz(nome, *args, env=None):
    ambiente = dict(os.environ, PYTHONIOENCODING="utf-8", **(env or {}))
    return subprocess.run([sys.executable, str(RAIZ / nome), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8",
                          env=ambiente, timeout=60)


ig = carregar_raiz("ig.py")

EXPORT = (
    "post\tvisualizacoes\talcance\tcompartilhamentos\tseguidores_ganhos\tretencao_3s\n"
    "Reel A\t74.600\t120.000\t128\t320\t71%\n"
    "Reel B\t1.200\t3.000\t2\t1\t31%\n"
    "Reel C\t26.300\t40.000\t71\t90\t64%\n"
)

COLETADOS = (
    "conta\tseguidores\tmediana\tviews\tgancho\n"
    "@lia\t10 mil\t2 mil\t30 mil\tNinguém te conta o que mudou no feed\n"
    "@lia\t10 mil\t2 mil\t1.500\tMinha rotina de posts da semana\n"
)


def criar_conta(base, nome="lia", arroba="@lia"):
    r = rodar_raiz("ig.py", "contas", "criar", nome, "--arroba", arroba,
                   env={"IG_BR_DIR": str(base)})
    assert r.returncode == 0, r.stderr
    return base / "contas" / nome


# ---------- ajuda e despacho ----------

def test_ajuda_lista_os_verbos():
    r = rodar_raiz("ig.py", "ajuda")
    assert r.returncode == 0
    for verbo in ("ig contas", "ig painel", "ig auditar", "ig pautas", "ig swipe",
                  "ig gancho", "ig legenda", "ig anuncios", "ig rotina", "ig verificar"):
        assert verbo in r.stdout


def test_sem_argumento_mostra_a_ajuda():
    assert rodar_raiz("ig.py").returncode == 0
    assert "ig pautas" in rodar_raiz("ig.py").stdout


def test_ajuda_com_dois_tracos_tambem_funciona():
    r = rodar_raiz("ig.py", "--ajuda")
    assert r.returncode == 0
    assert "ig pautas" in r.stdout


def test_verbo_desconhecido_e_erro():
    r = rodar_raiz("ig.py", "naoexiste")
    assert r.returncode == 2
    assert "não conheço" in r.stdout


def test_apelido_conta_vai_para_contas(base_contas):
    r = rodar_raiz("ig.py", "conta", "listar", "--json", env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0, r.stderr


def test_despacho_para_o_gancho():
    r = rodar_raiz("ig.py", "gancho", "--gancho", "Ninguém te conta nada")
    assert r.returncode in (0, 1), r.stderr   # 1 quando o gancho é FRACO: o despacho funcionou
    assert "NOTA DO GANCHO" in r.stdout


# ---------- auditar ----------

def test_auditar_sem_conta_e_erro():
    r = rodar_raiz("ig.py", "auditar")
    assert r.returncode == 2
    assert "uso: ig auditar" in r.stdout


def test_auditar_conta_inexistente_e_erro(base_contas):
    r = rodar_raiz("ig.py", "auditar", "nao-existe", env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 2
    assert "não encontrada" in r.stdout


def test_auditar_sem_export_sem_dados_explica_o_export(base_contas):
    criar_conta(base_contas)
    r = rodar_raiz("ig.py", "auditar", "lia", env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 2
    assert "Meta Business Suite" in r.stdout
    assert "--export" in r.stdout


def test_auditar_com_export_grava_auditoria_json(base_contas, arquivo):
    pasta = criar_conta(base_contas)
    export = arquivo(EXPORT, nome="insights.tsv")
    r = rodar_raiz("ig.py", "auditar", "lia", "--export", str(export),
                   env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0, r.stderr
    assert (pasta / "auditoria.json").exists()
    assert "mediana de 26.300 views" in r.stdout
    assert "2,8x" in r.stdout


def test_auditar_com_export_inexistente_e_erro(base_contas):
    criar_conta(base_contas)
    r = rodar_raiz("ig.py", "auditar", "lia", "--export", "nao-existe.csv",
                   env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 2
    assert "não encontrado" in r.stdout


def test_auditar_rele_o_que_ja_existe(base_contas, arquivo):
    pasta = criar_conta(base_contas)
    export = arquivo(EXPORT, nome="insights2.tsv")
    assert rodar_raiz("ig.py", "auditar", "lia", "--export", str(export),
                      env={"IG_BR_DIR": str(base_contas)}).returncode == 0
    r = rodar_raiz("ig.py", "auditar", "lia", env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0, r.stderr
    assert "3 post(s)" in r.stdout


# ---------- rotina: comandos agendados ----------

def test_linha_cron_tem_a_marca_e_o_rodar():
    linha = ig.linha_cron("seg", "08:00")
    assert linha.startswith("0 8 * * 1 ")
    assert "instagram-agent-br" in linha
    assert '"rotina"' in linha and '"rodar"' in linha


def test_schtasks_criar_tem_a_marca_e_o_rodar():
    cmd = ig.schtasks_criar("qua", "09:30")
    assert cmd[:3] == ["schtasks", "/Create", "/F"]
    assert "WEEKLY" in cmd and "WED" in cmd and "09:30" in cmd
    assert "instagram-agent-br" in cmd
    assert "rotina" in cmd[cmd.index("/TR") + 1] and "rodar" in cmd[cmd.index("/TR") + 1]


def test_comando_agendado_roda_a_rotina():
    cmd = ig.comando_agendado()
    assert cmd[-2:] == ["rotina", "rodar"]
    assert cmd[1].endswith("ig.py")


def test_rotina_instalar_com_dia_invalido_e_erro():
    assert ig.rotina_instalar(["--dia", "ontem"]) == 2


# ---------- rotina: rodar ----------

def test_rotina_sem_contas_e_erro(base_contas):
    r = rodar_raiz("ig.py", "rotina", "rodar", env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 2
    assert "Nenhuma conta" in r.stdout


def test_rotina_rodar_simular_nao_grava_nada(base_contas):
    pasta = criar_conta(base_contas)
    (pasta / "coletados.tsv").write_text(COLETADOS, encoding="utf-8")
    r = rodar_raiz("ig.py", "rotina", "rodar", "--simular", env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0, r.stderr
    assert "[simulação]" in r.stdout
    assert "pautas de lia" in r.stdout
    assert not (base_contas / "rotina.log").exists()
    assert not (pasta / "pautas.md").exists()


def test_rotina_rodar_atualiza_pautas_painel_e_log(base_contas):
    pasta = criar_conta(base_contas)
    (pasta / "coletados.tsv").write_text(COLETADOS, encoding="utf-8")
    r = rodar_raiz("ig.py", "rotina", "rodar", env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0, r.stderr
    assert (pasta / "pautas.md").exists()
    assert (base_contas / "painel.html").exists()
    log = base_contas / "rotina.log"
    assert log.exists()
    assert "pautas de lia (coletados)" in log.read_text(encoding="utf-8")
    assert "painel" in log.read_text(encoding="utf-8")


def test_rotina_rodar_com_export_reimporta(base_contas, arquivo):
    pasta = criar_conta(base_contas)
    (pasta / "insights.tsv").write_text(EXPORT, encoding="utf-8")
    r = rodar_raiz("ig.py", "rotina", "rodar", env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0, r.stderr
    assert (pasta / "auditoria.json").exists()
    assert (pasta / "pautas.md").exists()


def test_rotina_status_sem_agendamento(base_contas):
    r = rodar_raiz("ig.py", "rotina", "status", env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0
    assert "não" in r.stdout.lower()


@pytest.mark.skipif(os.name == "nt", reason="sem cron no Windows: remover usa schtasks")
def test_rotina_remover_sem_agendamento(base_contas):
    r = rodar_raiz("ig.py", "rotina", "remover", env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0
    assert "Nenhuma rotina agendada" in r.stdout
