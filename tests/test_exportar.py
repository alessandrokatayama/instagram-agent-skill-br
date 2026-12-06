"""Exportador do plano semanal (ig-plano/exportar.py)."""

import csv
import json

import pytest

from conftest import SKILLS, carregar, rodar

exportar = carregar("ig-plano/exportar.py")

DADOS = {"conta": "@teste", "semana": "2026-12-14", "itens": [
    {"data": "2026-12-15", "hora": "19:30", "formato": "REEL", "tipo": "PROVA",
     "titulo": "A proposta de 5h", "gancho": "#5 Tempo Encolhido"},
    {"data": "2026-12-17", "hora": "19:00", "formato": "CARROSSEL", "tipo": "ENSINO",
     "titulo": "A cláusula em 4 slides"},
]}


def test_ics_tem_dois_eventos_no_fuso_de_brasilia(arquivo, tmp_path):
    p = arquivo(json.dumps(DADOS, ensure_ascii=False), nome="plano.json")
    ics = tmp_path / "plano.ics"
    r = rodar("ig-plano/exportar.py", str(p), "--ics", str(ics))
    assert r.returncode == 0, r.stderr
    texto = ics.read_text(encoding="utf-8")
    assert texto.count("BEGIN:VEVENT") == 2
    assert "DTSTART;TZID=America/Sao_Paulo:20261215T193000" in texto
    assert "DTSTART;TZID=America/Sao_Paulo:20261217T190000" in texto
    assert "SUMMARY:REEL PROVA A proposta de 5h" in texto


def test_csv_tem_os_itens(arquivo, tmp_path):
    p = arquivo(json.dumps(DADOS, ensure_ascii=False), nome="plano2.json")
    saida = tmp_path / "plano.csv"
    r = rodar("ig-plano/exportar.py", str(p), "--csv", str(saida))
    assert r.returncode == 0, r.stderr
    with open(saida, encoding="utf-8", newline="") as fh:
        linhas = list(csv.DictReader(fh))
    assert len(linhas) == 2
    assert linhas[0]["titulo"] == "A proposta de 5h"
    assert linhas[0]["gancho"] == "#5 Tempo Encolhido"


def test_data_invalida_e_erro(arquivo, tmp_path):
    dados = {"itens": [{"data": "15/12/2026", "titulo": "X"}]}
    p = arquivo(json.dumps(dados, ensure_ascii=False), nome="ruim.json")
    r = rodar("ig-plano/exportar.py", str(p), "--ics", str(tmp_path / "ruim.ics"))
    assert r.returncode == 2
    assert "data inválida" in r.stderr


def test_item_sem_data_vai_so_para_o_csv(arquivo, tmp_path):
    dados = {"itens": [{"titulo": "Sem data ainda", "formato": "REEL"},
                       {"data": "2026-12-15", "titulo": "Com data"}]}
    p = arquivo(json.dumps(dados, ensure_ascii=False), nome="sem-data.json")
    ics, saida_csv = tmp_path / "s.ics", tmp_path / "s.csv"
    r = rodar("ig-plano/exportar.py", str(p), "--ics", str(ics), "--csv", str(saida_csv))
    assert r.returncode == 0
    assert "só para o CSV" in r.stderr
    assert ics.read_text(encoding="utf-8").count("BEGIN:VEVENT") == 1
    with open(saida_csv, encoding="utf-8", newline="") as fh:
        assert len(list(csv.DictReader(fh))) == 2


def test_sem_saida_e_erro(arquivo):
    p = arquivo(json.dumps(DADOS, ensure_ascii=False), nome="plano3.json")
    r = rodar("ig-plano/exportar.py", str(p))
    assert r.returncode == 2


def test_exemplo_plano(tmp_path):
    ics = tmp_path / "exemplo.ics"
    r = rodar("ig-plano/exportar.py",
              str(SKILLS / "ig-plano" / "exemplo_plano.json"), "--ics", str(ics))
    assert r.returncode == 0, r.stderr
    assert ics.read_text(encoding="utf-8").count("BEGIN:VEVENT") == 2
