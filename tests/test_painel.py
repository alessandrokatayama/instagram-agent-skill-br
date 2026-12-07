"""Painel do Instagram (ig-auditoria/painel.py): uma página por conta."""

import json
import sys
import webbrowser

from conftest import carregar, rodar

EXPORT = (
    "post\tvisualizacoes\talcance\tcompartilhamentos\tseguidores_ganhos\tretencao_3s\n"
    "Reel A\t74.600\t120.000\t128\t320\t71%\n"
    "Reel B\t1.200\t3.000\t2\t1\t31%\n"
    "Reel C\t26.300\t40.000\t71\t90\t64%\n"
)


def criar_conta(base, nome="lia", arroba="@lia"):
    r = rodar("ig-contas/contas.py", "criar", nome, "--arroba", arroba,
              env={"IG_BR_DIR": str(base)})
    assert r.returncode == 0, r.stderr
    return base / "contas" / nome


def gerar_auditoria(base, pasta):
    p = pasta / "insights.tsv"
    p.write_text(EXPORT, encoding="utf-8")
    r = rodar("ig-auditoria/importar.py", str(p), "--saida", str(pasta / "auditoria.json"))
    assert r.returncode == 0, r.stderr


def test_gera_painel_sem_contas(base_contas):
    r = rodar("ig-auditoria/painel.py", env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0, r.stderr
    html = (base_contas / "painel.html").read_text(encoding="utf-8")
    assert "Nenhuma conta cadastrada" in html
    assert f"painel gravado em {base_contas / 'painel.html'}" in r.stdout


def test_gera_painel_com_dados(base_contas):
    pasta = criar_conta(base_contas)
    gerar_auditoria(base_contas, pasta)
    r = rodar("ig-viral/pautas.py", "--exemplo", "--conta", "lia",
              env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0, r.stderr
    r = rodar("ig-auditoria/painel.py", env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0, r.stderr
    html = (base_contas / "painel.html").read_text(encoding="utf-8")
    assert "lia" in html and "@lia" in html
    assert "26,3 mil" in html                       # mediana de views do export
    assert "Reel A" in html and "74,6 mil" in html   # melhor por múltiplo
    assert "2,8x" in html                          # 74.600 / 26.300
    assert "Pautas que explodiram" in html
    assert "@doces_bia" in html
    assert "Sem dados" not in html


def test_conta_sem_dados_mostra_a_nota(base_contas):
    criar_conta(base_contas)
    r = rodar("ig-auditoria/painel.py", env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0, r.stderr
    html = (base_contas / "painel.html").read_text(encoding="utf-8")
    assert "Sem dados — exporte do Meta Business Suite" in html
    assert "O melhor post fez" not in html


def test_escapa_html_dos_dados(base_contas):
    pasta = criar_conta(base_contas)
    auditoria = {"posts": 1, "mediana_views": 1000, "ranqueados": [
        {"post": "<script>alert(1)</script> & \"teste\"", "views": 5000, "multiplo": 5.0}]}
    (pasta / "auditoria.json").write_text(json.dumps(auditoria, ensure_ascii=False),
                                          encoding="utf-8")
    r = rodar("ig-auditoria/painel.py", env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0, r.stderr
    html = (base_contas / "painel.html").read_text(encoding="utf-8")
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "&amp;" in html and "&quot;teste&quot;" in html


def test_atualizar_nao_baixa_nada_e_gera_igual(base_contas):
    criar_conta(base_contas)
    r = rodar("ig-auditoria/painel.py", "--atualizar", env={"IG_BR_DIR": str(base_contas)})
    assert r.returncode == 0, r.stderr
    assert "não há nada para baixar" in r.stderr
    assert (base_contas / "painel.html").exists()


def test_abrir_abre_o_navegador_sem_sair_da_pasta(base_contas, monkeypatch):
    painel = carregar("ig-auditoria/painel.py")
    aberto = []
    monkeypatch.setattr(webbrowser, "open", lambda url: aberto.append(url))
    monkeypatch.setattr(sys, "argv", ["painel.py", "--abrir"])
    painel.main()
    assert len(aberto) == 1
    assert aberto[0].endswith("painel.html")
    assert (base_contas / "painel.html").exists()
