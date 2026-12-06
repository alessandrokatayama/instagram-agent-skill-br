"""Template e renderização do carrossel (ig-carrossel/template.html e render.py)."""

import json

import pytest

from conftest import SKILLS, carregar, rodar

render = carregar("ig-carrossel/render.py")

DADOS = {"titulo": "A cláusula", "arroba": "@teste", "slides": [
    {"tipo": "capa", "titulo": "A CLÁUSULA DE R$ 18 MIL",
     "texto": "A frase de todo contrato."},
    {"tipo": "conteudo", "titulo": "O QUE ELA DIZ",
     "texto": "Pagamento na entrega."},
    {"tipo": "conteudo", "titulo": "POR QUE FUNCIONA",
     "texto": "Data escrita vale mais."},
    {"tipo": "conteudo", "titulo": "O ERRO COMUM",
     "texto": "Aprovar sem data."},
    {"tipo": "resumo", "titulo": "RESUMO",
     "itens": ["Pague na entrega.", "Escreva a data."]},
    {"tipo": "cta", "titulo": "COMENTA CONTRATO",
     "texto": "Que eu te mando tudo."},
]}


def test_template_tem_1080x1350():
    texto = (SKILLS / "ig-carrossel" / "template.html").read_text(encoding="utf-8")
    assert "1080px" in texto and "1350px" in texto
    assert "<!--SLIDES-->" in texto


def test_render_gera_6_slides_e_escapa_html(arquivo, tmp_path):
    dados = json.loads(json.dumps(DADOS))
    dados["slides"][1]["titulo"] = "<script>alert(1)</script> O QUE ELA DIZ"
    p = arquivo(json.dumps(dados, ensure_ascii=False), nome="carrossel.json")
    saida = tmp_path / "carrossel.html"
    r = rodar("ig-carrossel/render.py", str(p), "--saida", str(saida))
    assert r.returncode == 0, r.stderr
    texto = saida.read_text(encoding="utf-8")
    assert texto.count('<section class="slide') == 6
    assert "<script>alert(1)</script>" not in texto
    assert "&lt;script&gt;" in texto
    assert "@teste" in texto


def test_mais_de_20_slides_e_erro(arquivo, tmp_path):
    dados = {"titulo": "Longo", "slides": [
        {"tipo": "conteudo", "titulo": "Slide numero um", "texto": "x"} for _ in range(21)]}
    p = arquivo(json.dumps(dados, ensure_ascii=False), nome="longo.json")
    r = rodar("ig-carrossel/render.py", str(p), "--saida", str(tmp_path / "longo.html"))
    assert r.returncode == 2
    assert "limite" in r.stderr


def test_resumo_sem_itens_e_erro(arquivo, tmp_path):
    dados = {"titulo": "T", "slides": [{"tipo": "resumo", "titulo": "RESUMO"}]}
    p = arquivo(json.dumps(dados, ensure_ascii=False), nome="resumo.json")
    r = rodar("ig-carrossel/render.py", str(p), "--saida", str(tmp_path / "r.html"))
    assert r.returncode == 2


def test_poucos_slides_so_avisa(arquivo, tmp_path):
    dados = {"titulo": "T", "slides": [
        {"tipo": "capa", "titulo": "CAPA CURTA", "texto": "Oi."},
        {"tipo": "cta", "titulo": "COMENTA AQUI", "texto": "Vai."}]}
    p = arquivo(json.dumps(dados, ensure_ascii=False), nome="curto.json")
    r = rodar("ig-carrossel/render.py", str(p), "--saida", str(tmp_path / "curto.html"))
    assert r.returncode == 0
    assert "arraste nem começa" in r.stderr


def test_exemplo_carrossel(tmp_path):
    saida = tmp_path / "exemplo.html"
    r = rodar("ig-carrossel/render.py",
              str(SKILLS / "ig-carrossel" / "exemplo_carrossel.json"),
              "--saida", str(saida))
    assert r.returncode == 0, r.stderr
    assert saida.read_text(encoding="utf-8").count('<section class="slide') == 6
