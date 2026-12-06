"""anuncios.py: leitura do export do Meta Business Manager, métricas,
ranque e propostas em rascunho. Nenhum teste toca a rede."""

import json

import pytest

from conftest import SKILLS, carregar, rodar

anuncios = carregar("ig-anuncios/anuncios.py")
FIXTURE = SKILLS / "ig-anuncios" / "exemplo_campanhas.tsv"


@pytest.mark.parametrize("texto,esperado", [
    ("R$ 18.000", 18000.0),
    ("1,2 mi", 1_200_000.0),
    ("48 mil", 48000.0),
    ("1.234,56", 1234.56),
    ("0,45", 0.45),
    ("300", 300.0),
    ("1.5k", 1500.0),
    ("", None),
    ("não é número", None),
])
def test_to_num_le_como_o_meta_mostra(texto, esperado):
    assert anuncios.to_num(texto) == esperado


def test_fixture_ficticia_tem_cinco_campanhas():
    campanhas, avisos = anuncios.ler_export(str(FIXTURE))
    assert len(campanhas) == 5
    assert [c["campanha"] for c in campanhas] == [
        "Lançamento — turma de maio",
        "Reels — melhor post do mês",
        "Tráfego — perfil novo",
        "Remarketing — carrinho",
        "Teste — público parecido",
    ]
    # Sem coluna de receita não haveria ROAS; a fixture tem receita.
    assert not any("ROAS" in a for a in avisos)


def test_metricas_da_fixture():
    campanhas, _ = anuncios.ler_export(str(FIXTURE))
    relatorio = {c["campanha"]: c for c in anuncios.analisar(campanhas)}
    lancamento = relatorio["Lançamento — turma de maio"]
    assert lancamento["cpm"] == pytest.approx(25.0)
    assert lancamento["cpc"] == pytest.approx(0.65)
    assert lancamento["custo_por_resultado"] == pytest.approx(19.35)
    assert lancamento["roas"] == pytest.approx(4.13)
    reels = relatorio["Reels — melhor post do mês"]
    assert reels["custo_por_resultado"] == pytest.approx(16.67)
    assert reels["roas"] == pytest.approx(3.6)


def test_ranque_e_por_custo_por_resultado_e_sem_resultado_vai_pro_fim():
    campanhas, _ = anuncios.ler_export(str(FIXTURE))
    relatorio = anuncios.analisar(campanhas)
    assert [c["campanha"] for c in relatorio] == [
        "Reels — melhor post do mês",
        "Lançamento — turma de maio",
        "Remarketing — carrinho",
        "Teste — público parecido",
        "Tráfego — perfil novo",
    ]
    assert [c["posicao"] for c in relatorio] == [1, 2, 3, 4, 5]
    trafego = relatorio[-1]
    assert trafego["custo_por_resultado"] is None
    assert trafego["roas"] is None


def test_sem_receita_nao_ha_roas(arquivo):
    caminho = arquivo("campanha\tgasto\timpressoes\tcliques\tresultados\n"
                      "A\t100\t10000\t100\t10\n", "sem_receita.tsv")
    campanhas, avisos = anuncios.ler_export(str(caminho))
    relatorio = anuncios.analisar(campanhas)
    assert relatorio[0]["roas"] is None
    assert any("ROAS" in a for a in avisos)


def test_colunas_em_ingles_sao_reconhecidas(arquivo):
    caminho = arquivo("campaign\tspend\timpressions\tclicks\tresults\n"
                      "A\t200\t20000\t200\t20\n", "en.tsv")
    campanhas, _ = anuncios.ler_export(str(caminho))
    assert anuncios.analisar(campanhas)[0]["custo_por_resultado"] == pytest.approx(10.0)


def test_export_sem_campanha_ou_gasto_falha(arquivo):
    caminho = arquivo("impressions\tclicks\n1000\t10\n", "ruim.tsv")
    with pytest.raises(ValueError, match="campanha.*gasto"):
        anuncios.ler_export(str(caminho))


def test_linha_com_gasto_ilegivel_e_ignorada_com_aviso(arquivo):
    caminho = arquivo("campanha\tgasto\nA\t100\nB\tnão é número\n",
                      "gasto_ruim.tsv")
    campanhas, avisos = anuncios.ler_export(str(caminho))
    assert [c["campanha"] for c in campanhas] == ["A"]
    assert avisos and "B" in avisos[0]


def test_propor_impulsionar_e_so_rascunho():
    proposta = anuncios.propor_impulsionar(
        "https://www.instagram.com/p/ABC123/", "R$ 100,00")
    assert proposta["status"] == anuncios.STATUS_RASCUNHO
    assert "NÃO publicado" in proposta["status"]
    assert proposta["verba_total_rs"] == 100.0
    assert proposta["post"].endswith("/ABC123/")


def test_propor_impulsionar_recusa_verba_ilegivel_ou_zero():
    with pytest.raises(ValueError, match="verba"):
        anuncios.propor_impulsionar("https://www.instagram.com/p/X/", "nada")
    with pytest.raises(ValueError, match="maior que zero"):
        anuncios.propor_impulsionar("https://www.instagram.com/p/X/", 0)


def test_propor_campanha_nasce_pausada_e_em_rascunho():
    proposta = anuncios.propor_campanha("Lançamento", "vendas",
                                        verba_total="500",
                                        publico="parecido com compradores")
    assert proposta["status"] == anuncios.STATUS_RASCUNHO
    assert proposta["estado_ao_criar"] == "pausada"
    assert proposta["verba_total_rs"] == 500.0
    assert proposta["verba_diaria_rs"] is None


def test_propor_campanha_exige_nome_objetivo_e_verba():
    with pytest.raises(ValueError, match="nome da campanha"):
        anuncios.propor_campanha("", "vendas", verba_total=100)
    with pytest.raises(ValueError, match="objetivo"):
        anuncios.propor_campanha("X", "", verba_total=100)
    with pytest.raises(ValueError, match="verba"):
        anuncios.propor_campanha("X", "vendas")


def test_graph_api_sem_token_falha_claro_e_sem_rede(monkeypatch):
    monkeypatch.delenv("IG_GRAPH_TOKEN", raising=False)
    monkeypatch.delenv("IG_AD_ACCOUNT_ID", raising=False)
    with pytest.raises(RuntimeError, match="IG_GRAPH_TOKEN"):
        anuncios.ler_insights_graph("act_123")


def test_graph_api_sem_conta_falha_claro(monkeypatch):
    monkeypatch.setenv("IG_GRAPH_TOKEN", "token-falso-de-teste")
    monkeypatch.delenv("IG_AD_ACCOUNT_ID", raising=False)
    with pytest.raises(RuntimeError, match="conta de anúncios"):
        anuncios.ler_insights_graph()


def test_cli_analisar_json():
    proc = rodar("ig-anuncios/anuncios.py", "analisar", str(FIXTURE), "--json")
    assert proc.returncode == 0, proc.stderr
    dados = json.loads(proc.stdout)
    assert len(dados["campanhas"]) == 5
    assert dados["campanhas"][0]["campanha"] == "Reels — melhor post do mês"


def test_cli_analisar_texto_mostra_ranque():
    proc = rodar("ig-anuncios/anuncios.py", str(FIXTURE))
    assert proc.returncode == 0, proc.stderr
    assert "por custo por resultado" in proc.stdout
    assert proc.stdout.index("Reels — melhor post do mês") < \
        proc.stdout.index("Tráfego — perfil novo")


def test_cli_propor_impulsionar_imprime_rascunho():
    proc = rodar("ig-anuncios/anuncios.py", "propor-impulsionar",
                 "--post", "https://www.instagram.com/p/ABC123/",
                 "--verba", "100")
    assert proc.returncode == 0, proc.stderr
    proposta = json.loads(proc.stdout)
    assert proposta["status"] == anuncios.STATUS_RASCUNHO


def test_cli_insights_graph_sem_token_falha(monkeypatch):
    monkeypatch.delenv("IG_GRAPH_TOKEN", raising=False)
    proc = rodar("ig-anuncios/anuncios.py", "insights-graph",
                 "--conta-anuncios", "act_123")
    assert proc.returncode == 1
    assert "IG_GRAPH_TOKEN" in proc.stderr
