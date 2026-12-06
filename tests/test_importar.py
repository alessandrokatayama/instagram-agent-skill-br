"""Importador de insights (ig-auditoria/importar.py)."""

import json

import pytest

from conftest import SKILLS, carregar, rodar

importar = carregar("ig-auditoria/importar.py")

CABECALHO = "post\tvisualizacoes\talcance\tcompartilhamentos\tseguidores_ganhos\n"
LINHAS = ("Reel A\t74.600\t120.000\t128\t320\n"
          "Reel B\t1.200\t3.000\t2\t1\n"
          "Reel C\t26.300\t40.000\t71\t90\n")


def test_numeros_como_o_instagram_mostra():
    assert importar.to_num("4.100") == 4100
    assert importar.to_num("48 mil") == 48000
    assert importar.to_num("1,2 mi") == 1200000
    assert importar.to_num("62%") == 62.0
    assert importar.to_num("") is None


def test_mediana_e_multiplo_e_ranking(arquivo):
    p = arquivo(CABECALHO + LINHAS, nome="insights.tsv")
    r = rodar("ig-auditoria/importar.py", str(p), "--json")
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert d["posts"] == 3
    assert d["mediana_views"] == 26300
    nomes = [x["post"] for x in d["ranqueados"]]
    assert nomes == ["Reel A", "Reel C", "Reel B"]
    assert d["ranqueados"][0]["multiplo"] == pytest.approx(74600 / 26300, rel=0.01)
    assert d["ranqueados"][0]["envios_por_alcance"] == 0.0011


def test_csv_com_virgula_e_colunas_em_ingles(arquivo):
    p = arquivo("title,views,reach,shares\nA,10000,20000,50\nB,5000,8000,10\n",
                nome="insights.csv")
    r = rodar("ig-auditoria/importar.py", str(p), "--json")
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert d["mediana_views"] == 7500
    assert d["ranqueados"][0]["post"] == "A"


def test_sem_coluna_de_views_e_erro(arquivo):
    p = arquivo("post\talcance\nA\t1000\n", nome="sem-views.tsv")
    r = rodar("ig-auditoria/importar.py", str(p))
    assert r.returncode == 2
    assert "visualizações" in r.stderr


def test_saida_em_texto_mostra_a_mediana(arquivo):
    p = arquivo(CABECALHO + LINHAS, nome="insights2.tsv")
    r = rodar("ig-auditoria/importar.py", str(p))
    assert r.returncode == 0
    assert "mediana de 26.300 views" in r.stdout
    assert "Reel A" in r.stdout


def test_exemplo_insights():
    r = rodar("ig-auditoria/importar.py",
              str(SKILLS / "ig-auditoria" / "exemplo-insights.tsv"), "--json")
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert d["posts"] == 3 and d["mediana_views"] == 26300
