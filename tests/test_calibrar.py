"""Calibração da nota do gancho (ig-reel/calibrar.py e corpus_semente.json)."""

import json

import pytest

from conftest import SKILLS, carregar, ler_json, rodar

calibrar = carregar("ig-reel/calibrar.py")
SEMENTE = ler_json("ig-reel/corpus_semente.json")


def test_semente_tem_26_bons_e_20_ruins():
    itens = SEMENTE["itens"]
    assert len(itens) == 46
    assert sum(1 for i in itens if i["grupo"] == "bom") == 26
    assert sum(1 for i in itens if i["grupo"] == "ruim") == 20


def test_semente_usa_so_exemplos_existentes():
    dados = ler_json("ig-reel/ganchos.json")
    exemplos = {h["example"] for h in dados["hooks"]}
    bons = [i for i in SEMENTE["itens"] if i["grupo"] == "bom"]
    assert {i["gancho"] for i in bons} == exemplos
    ruins = [i for i in SEMENTE["itens"] if i["grupo"] == "ruim"]
    assert {i["gancho"] for i in ruins} == set(calibrar.RUINS)


def test_semente_se_diz_semente():
    assert SEMENTE["tipo"] == "corpus-semente"
    assert "NÃO É UMA MEDIÇÃO" in SEMENTE["aviso"]


def test_auc():
    assert calibrar.auc([3, 2], [1]) == 1.0
    assert calibrar.auc([1], [2]) == 0.0
    assert calibrar.auc([1], [1]) == 0.5
    assert calibrar.auc([], [1]) is None


def test_medir_na_semente():
    itens = [{"conta": i["conta"], "grupo": i["grupo"], "gancho": i["gancho"]}
             for i in SEMENTE["itens"]]
    m = calibrar.medir(itens)
    assert m["ganchos"] == 46
    assert m["auc_bom_contra_ruim"] is not None and m["auc_bom_contra_ruim"] > 0.5
    assert m["faixas_sugeridas"] is not None


def test_gancho_repetido_em_grupos_opostos_e_removido():
    itens = [{"conta": "a", "grupo": "bom", "gancho": "Perdi R$ 18 mil por causa de um contrato."},
             {"conta": "a", "grupo": "ruim", "gancho": "Perdi R$ 18 mil por causa de um contrato."}]
    limpos, removidos = calibrar.deduplicar(itens)
    assert removidos == 2 and limpos == []


def test_cli_medir_semente_avisa_que_nao_e_medicao():
    r = rodar("ig-reel/calibrar.py", "medir")
    assert r.returncode == 0
    assert "CORPUS-SEMENTE" in r.stdout


def test_cli_gravar_recusa_semente(tmp_path):
    r = rodar("ig-reel/calibrar.py", "medir", "--gravar",
              "--saida-faixas", str(tmp_path / "faixas.json"))
    assert r.returncode == 1
    assert "corpus-semente" in r.stderr
    assert not (tmp_path / "faixas.json").exists()


def test_cli_medir_tsv_a_mao(arquivo, tmp_path):
    tsv = arquivo("conta\tgrupo\tgancho\n"
                  "a\tbom\tPerdi R$ 18 mil por causa de um contrato.\n"
                  "a\tbom\tNinguém te conta que as 20 primeiras propostas são pra perder.\n"
                  "a\tbom\tRouba esse roteiro de três linhas.\n"
                  "a\tbom\tPare de postar todo dia.\n"
                  "a\tbom\tEu cobrava quatro horas por semana só de formatação. Por dois anos.\n"
                  "a\tbom\tProposta me tomava cinco horas. Hoje leva vinte minutos.\n"
                  "a\tbom\tVocê não precisa de mil seguidores pra vender.\n"
                  "a\tbom\tSe você vende bolo de pote, presta atenção.\n"
                  "a\truim\tOi gente, tudo bem? Hoje eu vou falar sobre produtividade.\n"
                  "a\truim\tE aí, pessoal, sejam muito bem-vindos.\n"
                  "a\truim\tBom dia, boa tarde, boa noite, dependendo de quando você assiste.\n"
                  "a\truim\tAntes de começar, me segue aqui e ativa as notificações.\n"
                  "a\truim\tNesse vídeo eu vou falar sobre um assunto muito importante.\n"
                  "a\truim\tHoje eu trouxe um conteúdo diferente pra vocês.\n"
                  "a\truim\tMeu nome é Carlos e esse é o meu perfil de tecnologia.\n"
                  "a\truim\tEsse post é sobre marketing digital e redes sociais.\n",
                  nome="ganchos.tsv")
    saida = tmp_path / "resultado.json"
    r = rodar("ig-reel/calibrar.py", "medir", "--tsv", str(tsv),
              "--json", "--saida", str(saida))
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert d["ganchos"] == 16
    assert d["corpus_semente"] is False
    assert d["auc_bom_contra_ruim"] > 0.5
    assert json.loads(saida.read_text(encoding="utf-8"))["ganchos"] == 16


def test_cli_medir_com_poucos_ganchos_recusa(arquivo):
    tsv = arquivo("conta\tgrupo\tgancho\na\tbom\tPerdi R$ 18 mil.\n", nome="poucos.tsv")
    r = rodar("ig-reel/calibrar.py", "medir", "--tsv", str(tsv))
    assert r.returncode == 2
