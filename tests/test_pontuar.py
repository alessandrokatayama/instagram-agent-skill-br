"""Pontuador do perfil (ig-perfil/pontuar.py e rubrica.json)."""

import json

import pytest

from conftest import SKILLS, carregar, ler_json, rodar

pontuar = carregar("ig-perfil/pontuar.py")
RUBRICA = ler_json("ig-perfil/rubrica.json")


def test_rubrica_soma_100_com_12_itens():
    assert len(RUBRICA["items"]) == 12
    assert sum(i["points"] for i in RUBRICA["items"]) == 100
    assert RUBRICA["total"] == 100


def avaliacao_maxima(arquivo):
    dados = {i["id"]: i["points"] for i in RUBRICA["items"]}
    return arquivo(json.dumps(dados, ensure_ascii=False), nome="avaliacao.json")


def test_nota_maxima_soma_100(arquivo):
    r = rodar("ig-perfil/pontuar.py", str(avaliacao_maxima(arquivo)), "--json")
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)["total"] == 100


def test_modelo_tem_os_12_itens():
    r = rodar("ig-perfil/pontuar.py", "--modelo")
    assert r.returncode == 0
    d = json.loads(r.stdout)
    assert sorted(d["itens"]) == sorted(i["id"] for i in RUBRICA["items"])


def test_nota_com_motivo_e_total(arquivo):
    dados = {"itens": {i["id"]: {"nota": i["points"] // 2, "motivo": "ok"} for i in RUBRICA["items"]}}
    p = arquivo(json.dumps(dados, ensure_ascii=False), nome="metade.json")
    r = rodar("ig-perfil/pontuar.py", str(p), "--json")
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert d["total"] == sum(i["points"] // 2 for i in RUBRICA["items"])
    assert d["itens"][0]["motivo"] == "ok"


def test_falta_um_item_e_erro(arquivo):
    dados = {i["id"]: i["points"] for i in RUBRICA["items"][:-1]}
    p = arquivo(json.dumps(dados, ensure_ascii=False), nome="falta.json")
    r = rodar("ig-perfil/pontuar.py", str(p))
    assert r.returncode == 2
    assert "falta a nota" in r.stderr


def test_nota_acima_do_peso_e_erro(arquivo):
    dados = {i["id"]: i["points"] for i in RUBRICA["items"]}
    dados["campo_nome"] = 13
    p = arquivo(json.dumps(dados, ensure_ascii=False), nome="acima.json")
    r = rodar("ig-perfil/pontuar.py", str(p))
    assert r.returncode == 2
    assert "fora de 0 a 12" in r.stderr


def test_item_desconhecido_e_erro(arquivo):
    dados = {i["id"]: 0 for i in RUBRICA["items"]}
    dados["foto_de_capa"] = 5
    p = arquivo(json.dumps(dados, ensure_ascii=False), nome="extra.json")
    r = rodar("ig-perfil/pontuar.py", str(p))
    assert r.returncode == 2
    assert "desconhecido" in r.stderr


def test_saida_em_texto_mostra_a_tabela(arquivo):
    r = rodar("ig-perfil/pontuar.py", str(avaliacao_maxima(arquivo)))
    assert r.returncode == 0
    assert "NOTA DO PERFIL" in r.stdout and "100/100" in r.stdout


def test_exemplo_avaliacao_soma_38():
    r = rodar("ig-perfil/pontuar.py", str(SKILLS / "ig-perfil" / "exemplo_avaliacao.json"),
              "--json")
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)["total"] == 38
